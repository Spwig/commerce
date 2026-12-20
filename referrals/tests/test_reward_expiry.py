"""Expired referral store credit is taken back — only what is unspent, and only once.

The nightly task used to flip an expired reward's status and leave its store
credit in the customer's wallet, and the service that would have taken it back
had no caller and stopped the whole run at the first customer who had spent it.

Pinned here:

* expiry takes back only the unspent part of the reward's credit;
* one failing reward (credit held at checkout) never stops the others, and is
  retried on the next run;
* running the expiry twice takes nothing twice;
* credit that expired before the upgrade is left for the merchant, and only
  ``expiry_backlog --apply`` takes it back;
* coupon rewards still expire as before.
"""

from datetime import timedelta
from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone
from djmoney.money import Money

from loyalty.models import ExpiryEnforcement
from referrals.services.rewards import (
    expire_due_referral_rewards,
    expire_referral_credit_backlog,
    find_referral_credit_backlog,
)
from referrals.tasks import expire_old_rewards
from wallet.models import CustomerWallet, WalletTransaction
from wallet.services import WalletService

from ..models import ReferralProgram
from .factories import (
    create_referral_attribution,
    create_referral_program,
    create_referral_reward,
    create_user,
)

pytestmark = pytest.mark.django_db


def _start_expiry_at(when):
    """Pretend the store upgraded (and started enforcing expiry) at ``when``."""
    for kind, _label in ExpiryEnforcement.KIND_CHOICES:
        ExpiryEnforcement.objects.update_or_create(
            kind=kind, defaults={"enforced_from": when, "processed_through": None}
        )


@pytest.fixture
def upgraded_a_month_ago():
    _start_expiry_at(timezone.now() - timedelta(days=30))


def _attribution():
    """An attribution on the store's one referral program (a new program replaces the old)."""
    program = ReferralProgram.objects.first() or create_referral_program()
    return create_referral_attribution(program=program)


def _credit_reward(customer=None, amount="10.00", expires_at=None):
    """An issued referral reward whose credit is in the customer's wallet."""
    customer = customer or create_user()
    reward = create_referral_reward(
        attribution=_attribution(),
        customer=customer,
        status="issued",
        kind="credit",
        amount=Decimal(amount),
        expires_at=expires_at or timezone.now() - timedelta(days=1),
    )
    credit = WalletService.credit(
        customer,
        Decimal(amount),
        str(reward.amount.currency),
        "referral",
        "Referral reward",
        reference_id=str(reward.id),
    )
    reward.wallet_transaction = credit
    reward.save(update_fields=["wallet_transaction"])
    return reward


def _balance(user):
    return CustomerWallet.objects.get(customer=user).available_balance.amount


def _spend(user, amount):
    currency = str(CustomerWallet.objects.get(customer=user).available_balance.currency)
    WalletService.debit(user, Decimal(amount), currency, "order", "Order")


def _hold_at_checkout(user, amount):
    from cart.models import CheckoutSession
    from tests.factories import CartFactory
    from wallet.tender_service import WalletTenderService

    currency = str(CustomerWallet.objects.get(customer=user).available_balance.currency)
    session = CheckoutSession.objects.create(
        cart=CartFactory(user=user), expires_at=timezone.now() + timedelta(hours=1)
    )
    session.total_amount = Money(Decimal("80.00"), currency)
    session.save(update_fields=["total_amount"])
    WalletTenderService.authorize_for_session(
        session, user, amount=Money(Decimal(amount), currency)
    )
    return session


class TestExpiredCreditIsTakenBack:
    def test_expired_referral_credit_takes_back_only_the_unspent_part(self, upgraded_a_month_ago):
        reward = _credit_reward(amount="10.00")
        _spend(reward.customer, "7.50")

        result = expire_due_referral_rewards()

        reward.refresh_from_db()
        assert reward.status == "expired"
        assert result["expired"] == 1
        assert result["taken_back"] == {"USD": Decimal("2.50")}
        assert _balance(reward.customer) == Decimal("0.00")

    def test_unspent_expired_credit_is_taken_back_in_full(self, upgraded_a_month_ago):
        reward = _credit_reward(amount="10.00")

        expire_due_referral_rewards()

        assert _balance(reward.customer) == Decimal("0.00")

    def test_other_credit_in_the_wallet_is_left_alone(self, upgraded_a_month_ago):
        reward = _credit_reward(amount="10.00")
        _spend(reward.customer, "10.00")
        WalletService.credit(reward.customer, Decimal("25.00"), "USD", "manual", "Goodwill")

        expire_due_referral_rewards()

        reward.refresh_from_db()
        assert reward.status == "expired"
        assert _balance(reward.customer) == Decimal("25.00")

    def test_reward_not_yet_expired_is_left_alone(self, upgraded_a_month_ago):
        reward = _credit_reward(expires_at=timezone.now() + timedelta(days=3))

        expire_due_referral_rewards()

        reward.refresh_from_db()
        assert reward.status == "issued"
        assert _balance(reward.customer) == Decimal("10.00")

    def test_scheduled_task_takes_back_expired_credit(self, upgraded_a_month_ago):
        reward = _credit_reward(amount="10.00")

        result = expire_old_rewards()

        assert result["expired"] == 1
        assert result["taken_back"] == {"USD": "10.00"}
        assert _balance(reward.customer) == Decimal("0.00")

    def test_coupon_rewards_still_expire(self, upgraded_a_month_ago):
        reward = create_referral_reward(
            attribution=_attribution(),
            status="issued",
            kind="coupon",
            expires_at=timezone.now() - timedelta(days=1),
        )

        expire_due_referral_rewards()

        reward.refresh_from_db()
        assert reward.status == "expired"


class TestOneFailureNeverStopsTheOthers:
    def test_credit_held_at_checkout_waits_and_the_rest_expire(self, upgraded_a_month_ago):
        held = _credit_reward(amount="10.00")
        free = _credit_reward(amount="10.00")
        _hold_at_checkout(held.customer, "10.00")

        result = expire_due_referral_rewards()

        held.refresh_from_db()
        free.refresh_from_db()
        assert result == {"expired": 1, "failed": 1, "taken_back": {"USD": Decimal("10.00")}}
        assert held.status == "issued"  # retried on the next run
        assert _balance(held.customer) == Decimal("10.00")
        assert free.status == "expired"
        assert _balance(free.customer) == Decimal("0.00")

    def test_held_credit_is_taken_back_on_a_later_run(self, upgraded_a_month_ago):
        from wallet.tender_service import WalletTenderService

        reward = _credit_reward(amount="10.00")
        session = _hold_at_checkout(reward.customer, "10.00")
        expire_due_referral_rewards()

        WalletTenderService.void_holds(session)
        expire_due_referral_rewards()

        reward.refresh_from_db()
        assert reward.status == "expired"
        assert _balance(reward.customer) == Decimal("0.00")


class TestNeverTakenTwice:
    def test_running_expiry_twice_takes_nothing_twice(self, upgraded_a_month_ago):
        reward = _credit_reward(amount="10.00")
        WalletService.credit(reward.customer, Decimal("40.00"), "USD", "manual", "Goodwill")
        _spend(reward.customer, "4.00")

        first = expire_due_referral_rewards()
        second = expire_due_referral_rewards()

        assert first["taken_back"] == {"USD": Decimal("6.00")}
        assert second == {"expired": 0, "failed": 0, "taken_back": {}}
        assert _balance(reward.customer) == Decimal("40.00")
        assert (
            WalletTransaction.objects.filter(
                wallet__customer=reward.customer,
                transaction_type=WalletTransaction.TYPE_REVERSAL,
            ).count()
            == 1
        )

    def test_applying_the_backlog_after_the_sweep_takes_nothing_more(self, upgraded_a_month_ago):
        reward = _credit_reward(amount="10.00")
        expire_due_referral_rewards()

        assert expire_referral_credit_backlog()["taken_back"] == {}
        assert _balance(reward.customer) == Decimal("0.00")


class TestBacklogBeforeTheUpgrade:
    def test_credit_that_expired_before_the_upgrade_is_left_for_the_merchant(
        self, upgraded_a_month_ago
    ):
        old = _credit_reward(expires_at=timezone.now() - timedelta(days=90))

        result = expire_due_referral_rewards()

        old.refresh_from_db()
        assert result["expired"] == 0
        assert old.status == "issued"
        assert _balance(old.customer) == Decimal("10.00")

    def test_backlog_lists_unspent_old_credit_per_customer(self, upgraded_a_month_ago):
        old = _credit_reward(amount="10.00", expires_at=timezone.now() - timedelta(days=90))
        _spend(old.customer, "3.00")
        spent = _credit_reward(amount="5.00", expires_at=timezone.now() - timedelta(days=90))
        _spend(spent.customer, "5.00")

        backlog = find_referral_credit_backlog()

        assert [(e["reward"].pk, e["unspent"]) for e in backlog] == [
            (old.pk, Money(Decimal("7.00"), "USD"))
        ]

    def test_backlog_report_changes_nothing(self, upgraded_a_month_ago):
        old = _credit_reward(expires_at=timezone.now() - timedelta(days=90))
        out = StringIO()

        call_command("expiry_backlog", "--only", "credit", stdout=out)

        assert old.customer.email in out.getvalue()
        assert "Nothing was changed" in out.getvalue()
        assert _balance(old.customer) == Decimal("10.00")

    def test_backlog_apply_takes_back_old_unspent_credit(self, upgraded_a_month_ago):
        old = _credit_reward(amount="10.00", expires_at=timezone.now() - timedelta(days=90))
        _spend(old.customer, "4.00")

        call_command("expiry_backlog", "--only", "credit", "--apply", stdout=StringIO())
        call_command("expiry_backlog", "--only", "credit", "--apply", stdout=StringIO())

        old.refresh_from_db()
        assert old.status == "expired"
        assert _balance(old.customer) == Decimal("0.00")
        assert find_referral_credit_backlog() == []

    def test_backlog_includes_credit_whose_reward_was_only_marked_expired(
        self, upgraded_a_month_ago
    ):
        # Before the upgrade the nightly task flipped the status and left the money.
        old = _credit_reward(expires_at=timezone.now() - timedelta(days=90))
        old.status = "expired"
        old.save(update_fields=["status"])

        expire_referral_credit_backlog()

        assert _balance(old.customer) == Decimal("0.00")


class TestExpiryReminders:
    """The 7 day reminder follows the same rules as expiry itself."""

    @pytest.fixture(autouse=True)
    def active_program(self):
        from unittest.mock import patch

        with patch("referrals.models.ReferralProgram.is_active", return_value=True):
            yield

    def _remind(self):
        from unittest.mock import patch

        from referrals.tasks import send_reward_expiry_reminders

        with patch(
            "referrals.services.email_notifications.send_reward_expiring_email", return_value=True
        ) as send:
            send_reward_expiry_reminders()
        return send.call_args_list

    def _due_in_a_week(self):
        return timezone.now() + timedelta(days=7)

    def test_reminder_shows_only_the_unspent_credit_of_a_partly_spent_reward(
        self, upgraded_a_month_ago
    ):
        reward = _credit_reward(amount="10.00", expires_at=self._due_in_a_week())
        _spend(reward.customer, "4.00")

        calls = self._remind()

        assert len(calls) == 1
        assert calls[0].kwargs["amount"].amount == Decimal("6.00")

    def test_a_spent_reward_gets_no_reminder(self, upgraded_a_month_ago):
        reward = _credit_reward(amount="10.00", expires_at=self._due_in_a_week())
        _spend(reward.customer, "10.00")

        assert self._remind() == []

    def test_a_backlog_reward_gets_no_reminder(self):
        _start_expiry_at(timezone.now() + timedelta(days=60))
        _credit_reward(amount="10.00", expires_at=self._due_in_a_week())

        assert self._remind() == []

    def test_a_coupon_reward_is_reminded_as_before(self, upgraded_a_month_ago):
        create_referral_reward(
            attribution=_attribution(),
            customer=create_user(),
            status="issued",
            kind="coupon",
            expires_at=self._due_in_a_week(),
        )

        assert len(self._remind()) == 1
