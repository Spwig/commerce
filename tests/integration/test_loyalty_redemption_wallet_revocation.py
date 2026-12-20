"""Cancelling or expiring a confirmed fixed-value loyalty redemption.

A confirmed fixed-value reward is a loyalty credit on the member's wallet.
Cancelling the redemption (from the admin) or letting it expire must take that
credit back with one reversal row and return the points that bought it. The
database's one-credit-per-redemption rule used to catch the reversal row as
well, so every such cancel and expiry failed.

Also pinned here:

* the reversal records the staff member who cancelled (expiry is the system, so
  nobody is recorded);
* the reversal does not reopen the door to a second credit for the redemption;
* a credit the member has already spent blocks the cancel, so the points are not
  refunded on top of spent store credit;
* the wallet reconciles cleanly afterwards.
"""

import uuid
from datetime import timedelta
from decimal import Decimal
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client
from django.utils import timezone
from djmoney.money import Money

from loyalty.models import (
    LoyaltyBalance,
    LoyaltyMember,
    LoyaltyRedemption,
    LoyaltyReward,
    LoyaltyTransaction,
)
from loyalty.services.redemption_engine import RedemptionEngine
from tests.factories import CartFactory, UserFactory
from wallet.models import CustomerWallet, WalletTransaction
from wallet.services import CreditHeldAtCheckout, WalletService
from wallet.tender_service import WalletTenderService

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
REDEMPTIONS_ADMIN = "/en/admin/loyalty/loyaltyredemption/"
STARTING_POINTS = 1000
POINTS_COST = 200
CREDIT = Decimal("10.00")


@pytest.fixture(autouse=True)
def _clean_cache():
    """Loyalty throttles and role lookups are cached; a rollback does not clear them."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def engine():
    return RedemptionEngine()


@pytest.fixture
def owner(db):
    return get_user_model().objects.create_superuser(
        "loyalty-owner", "loyalty-owner@staff.test.invalid", "not-a-real-password"
    )


@pytest.fixture
def owner_client(owner):
    client = Client()
    client.force_login(owner, backend=MODEL_BACKEND)
    return client


def _enrol_member(user, points=STARTING_POINTS):
    """Enrol with an exactly known balance (a signal may already have enrolled them)."""
    member, _ = LoyaltyMember.objects.get_or_create(customer=user, defaults={"is_active": True})
    LoyaltyBalance.objects.update_or_create(
        member=member,
        defaults={
            "available_points": points,
            "pending_points": 0,
            "lifetime_earned": points,
            "lifetime_redeemed": 0,
            "lifetime_expired": 0,
        },
    )
    member.refresh_from_db()
    return member


def _fixed_value_reward():
    return LoyaltyReward.objects.create(
        name="Ten off",
        slug=f"ten-off-{uuid.uuid4().hex[:8]}",
        description="Ten off your next order, as store credit.",
        reward_type=LoyaltyReward.TYPE_DISCOUNT,
        discount_type=LoyaltyReward.DISCOUNT_TYPE_FIXED,
        discount_value=CREDIT,
        points_cost=POINTS_COST,
        is_active=True,
    )


@pytest.fixture
def confirmed(engine):
    """A member whose fixed-value redemption is confirmed and credited to their wallet."""
    member = _enrol_member(UserFactory())
    redemption, _ok, _msg = engine.redeem_reward(member, _fixed_value_reward())
    issued, message = engine.confirm_redemption(redemption)
    assert issued, message
    redemption.refresh_from_db()
    assert redemption.status == LoyaltyRedemption.STATUS_CONFIRMED
    assert _wallet(member).available_balance.amount == CREDIT
    assert _points(member) == STARTING_POINTS - POINTS_COST
    return member, redemption


def _wallet(member):
    return CustomerWallet.objects.get(customer=member.customer)


def _points(member):
    member.balance.refresh_from_db()
    return member.balance.available_points


def _loyalty_rows(redemption, transaction_type):
    return WalletTransaction.objects.filter(
        source=WalletTransaction.SOURCE_LOYALTY,
        reference_id=str(redemption.uuid),
        transaction_type=transaction_type,
    )


def _cancel_in_admin(client, redemption):
    return client.post(
        REDEMPTIONS_ADMIN,
        {"action": "cancel_redemptions", "_selected_action": [redemption.pk]},
    )


def _assert_reconciles_clean(wallet):
    out, err = StringIO(), StringIO()
    call_command("reconcile_wallet_balances", stdout=out, stderr=err)  # SystemExit on drift
    assert f"wallet={wallet.pk} " not in err.getvalue()
    assert f"wallet={wallet.pk}:" not in err.getvalue()
    assert "0 drifted" in out.getvalue()


def _assert_revoked(member, redemption):
    """The credit is reversed by exactly one row, and the points are back."""
    reversals = _loyalty_rows(redemption, WalletTransaction.TYPE_REVERSAL)
    assert reversals.count() == 1
    reversal = reversals.get()
    assert reversal.amount.amount == CREDIT
    credit = _loyalty_rows(redemption, WalletTransaction.TYPE_CREDIT).get()
    assert credit.status == WalletTransaction.STATUS_REVERSED
    assert credit.reversed_by_id == reversal.pk
    assert _wallet(member).available_balance.amount == Decimal("0.00")
    assert _points(member) == STARTING_POINTS
    return reversal


# ---------------------------------------------------------------------------
# Admin cancel
# ---------------------------------------------------------------------------


class TestAdminCancelOfAConfirmedFixedValueRedemption:
    def test_admin_cancel_takes_the_credit_back_and_refunds_the_points(
        self, confirmed, owner_client
    ):
        member, redemption = confirmed

        answer = _cancel_in_admin(owner_client, redemption)

        assert answer.status_code in (200, 302)
        redemption.refresh_from_db()
        assert redemption.status == LoyaltyRedemption.STATUS_CANCELLED
        _assert_revoked(member, redemption)

    def test_admin_cancel_records_the_staff_member_who_cancelled(
        self, confirmed, owner, owner_client
    ):
        member, redemption = confirmed

        _cancel_in_admin(owner_client, redemption)

        reversal = _assert_revoked(member, redemption)
        assert reversal.created_by_id == owner.pk
        points_refund = LoyaltyTransaction.objects.get(reversal_of=redemption.transaction)
        assert points_refund.created_by_id == owner.pk

    def test_admin_cancel_leaves_the_wallet_reconciling_clean(self, confirmed, owner_client):
        member, redemption = confirmed

        _cancel_in_admin(owner_client, redemption)

        redemption.refresh_from_db()
        assert redemption.status == LoyaltyRedemption.STATUS_CANCELLED
        _assert_reconciles_clean(_wallet(member))


# ---------------------------------------------------------------------------
# Expiry
# ---------------------------------------------------------------------------


class TestExpiryOfAConfirmedFixedValueRedemption:
    def _expire(self, engine, redemption):
        LoyaltyRedemption.objects.filter(pk=redemption.pk).update(
            expires_at=timezone.now() - timedelta(minutes=1)
        )
        return engine.process_expired_redemptions()

    def test_expiry_takes_the_credit_back_and_refunds_the_points(self, confirmed, engine):
        member, redemption = confirmed

        stats = self._expire(engine, redemption)

        assert stats["failed"] == 0, stats["errors"]
        redemption.refresh_from_db()
        assert redemption.status == LoyaltyRedemption.STATUS_EXPIRED
        _assert_revoked(member, redemption)

    def test_expiry_records_nobody_as_the_canceller(self, confirmed, engine):
        member, redemption = confirmed

        self._expire(engine, redemption)

        reversal = _assert_revoked(member, redemption)
        assert reversal.created_by_id is None

    def test_expiry_leaves_the_wallet_reconciling_clean(self, confirmed, engine):
        member, redemption = confirmed

        self._expire(engine, redemption)

        redemption.refresh_from_db()
        assert redemption.status == LoyaltyRedemption.STATUS_EXPIRED
        _assert_reconciles_clean(_wallet(member))


# ---------------------------------------------------------------------------
# One credit per redemption
# ---------------------------------------------------------------------------


def _currency(member):
    return str(_wallet(member).available_balance.currency)


def _credit_again(member, redemption):
    with transaction.atomic():
        WalletService.credit(
            member.customer,
            CREDIT,
            _currency(member),
            WalletTransaction.SOURCE_LOYALTY,
            "Loyalty reward: paid twice",
            reference_id=str(redemption.uuid),
        )


class TestOneCreditPerRedemption:
    def test_database_refuses_a_second_credit_for_a_confirmed_redemption(self, confirmed):
        member, redemption = confirmed

        with pytest.raises(IntegrityError):
            _credit_again(member, redemption)

        assert _loyalty_rows(redemption, WalletTransaction.TYPE_CREDIT).count() == 1
        assert _wallet(member).available_balance.amount == CREDIT

    def test_database_still_refuses_a_second_credit_after_the_cancel(self, confirmed, owner_client):
        member, redemption = confirmed
        _cancel_in_admin(owner_client, redemption)
        _assert_revoked(member, redemption)

        with pytest.raises(IntegrityError):
            _credit_again(member, redemption)

        assert _loyalty_rows(redemption, WalletTransaction.TYPE_CREDIT).count() == 1
        assert _wallet(member).available_balance.amount == Decimal("0.00")


# ---------------------------------------------------------------------------
# Spent credit
# ---------------------------------------------------------------------------


class TestSpentCreditBlocksTheCancel:
    def _spend(self, member, amount):
        WalletService.debit(
            member.customer,
            amount,
            _currency(member),
            WalletTransaction.SOURCE_ORDER,
            "Paid towards an order",
        )

    def test_admin_cancel_of_a_spent_credit_changes_nothing(self, confirmed, owner_client):
        member, redemption = confirmed
        self._spend(member, Decimal("6.00"))

        _cancel_in_admin(owner_client, redemption)

        redemption.refresh_from_db()
        assert redemption.status == LoyaltyRedemption.STATUS_CONFIRMED
        assert not _loyalty_rows(redemption, WalletTransaction.TYPE_REVERSAL).exists()
        credit = _loyalty_rows(redemption, WalletTransaction.TYPE_CREDIT).get()
        assert credit.status == WalletTransaction.STATUS_COMPLETED
        assert _wallet(member).available_balance.amount == Decimal("4.00")
        assert _points(member) == STARTING_POINTS - POINTS_COST
        assert not LoyaltyTransaction.objects.filter(reversal_of=redemption.transaction).exists()

    def test_cancel_of_a_spent_credit_reports_why(self, confirmed, engine, owner):
        member, redemption = confirmed
        self._spend(member, Decimal("6.00"))

        cancelled, message = engine.cancel_redemption(
            redemption, reason="Cancelled by admin", cancelled_by=owner
        )

        assert cancelled is False
        assert "could not be reversed" in message.lower()
        redemption.refresh_from_db()
        assert redemption.status == LoyaltyRedemption.STATUS_CONFIRMED
        assert _points(member) == STARTING_POINTS - POINTS_COST
        _assert_reconciles_clean(_wallet(member))


# ---------------------------------------------------------------------------
# Credit held at checkout
# ---------------------------------------------------------------------------


def _hold_at_checkout(member, amount):
    """A checkout in progress holding ``amount`` of the member's wallet."""
    from cart.models import CheckoutSession

    currency = _currency(member)
    session = CheckoutSession.objects.create(
        cart=CartFactory(user=member.customer),
        expires_at=timezone.now() + timedelta(hours=1),
    )
    session.total_amount = Money(Decimal("80.00"), currency)
    session.save(update_fields=["total_amount"])
    hold = WalletTenderService.authorize_for_session(
        session, member.customer, amount=Money(amount, currency)
    )
    assert hold.status == "authorized"
    return session, hold


class TestCreditHeldAtCheckout:
    def _assert_nothing_changed(self, member, redemption, balance=CREDIT):
        assert not _loyalty_rows(redemption, WalletTransaction.TYPE_REVERSAL).exists()
        credit = _loyalty_rows(redemption, WalletTransaction.TYPE_CREDIT).get()
        assert credit.status == WalletTransaction.STATUS_COMPLETED
        assert _wallet(member).available_balance.amount == balance

    def test_reversing_a_held_loyalty_credit_is_refused(self, confirmed):
        member, redemption = confirmed
        _session, hold = _hold_at_checkout(member, CREDIT)
        credit = _loyalty_rows(redemption, WalletTransaction.TYPE_CREDIT).get()

        with pytest.raises(CreditHeldAtCheckout):
            WalletService.reverse_transaction(credit, reason="Cancelled by admin")

        self._assert_nothing_changed(member, redemption)
        hold.refresh_from_db()
        assert hold.status == "authorized"

    def test_cancelling_a_redemption_whose_credit_is_held_changes_nothing(
        self, confirmed, engine, owner
    ):
        member, redemption = confirmed
        _hold_at_checkout(member, CREDIT)

        cancelled, message = engine.cancel_redemption(
            redemption, reason="Cancelled by admin", cancelled_by=owner
        )

        assert cancelled is False
        assert "checkout" in message.lower()
        redemption.refresh_from_db()
        assert redemption.status == LoyaltyRedemption.STATUS_CONFIRMED
        assert _points(member) == STARTING_POINTS - POINTS_COST
        self._assert_nothing_changed(member, redemption)

    def test_admin_cancel_of_a_held_credit_changes_nothing(self, confirmed, owner_client):
        member, redemption = confirmed
        _hold_at_checkout(member, CREDIT)

        _cancel_in_admin(owner_client, redemption)

        redemption.refresh_from_db()
        assert redemption.status == LoyaltyRedemption.STATUS_CONFIRMED
        self._assert_nothing_changed(member, redemption)

    def test_cancel_goes_through_once_the_hold_is_released(self, confirmed, engine, owner):
        member, redemption = confirmed
        session, _hold = _hold_at_checkout(member, CREDIT)
        assert engine.cancel_redemption(redemption, cancelled_by=owner)[0] is False

        WalletTenderService.void_holds(session)
        cancelled, message = engine.cancel_redemption(redemption, cancelled_by=owner)

        assert cancelled is True, message
        redemption.refresh_from_db()
        assert redemption.status == LoyaltyRedemption.STATUS_CANCELLED
        _assert_revoked(member, redemption)

    def test_a_hold_the_rest_of_the_balance_covers_does_not_block_the_reversal(
        self, confirmed, engine, owner
    ):
        member, redemption = confirmed
        WalletService.credit(
            member.customer, Decimal("50.00"), _currency(member), "manual", "Goodwill"
        )
        _hold_at_checkout(member, Decimal("50.00"))

        cancelled, message = engine.cancel_redemption(redemption, cancelled_by=owner)

        assert cancelled is True, message
        assert _wallet(member).available_balance.amount == Decimal("50.00")
