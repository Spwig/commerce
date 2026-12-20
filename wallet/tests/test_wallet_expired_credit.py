"""Taking back an expired credit: only what is left of it, and only once.

A wallet is one pooled balance, so "what is left of this credit" follows one
rule: spending uses the oldest credit first. When a credit expires, the wallet
gives back only the part the customer has not spent — never more than the
credit, never below zero, never twice — and the ledger still reconciles.
"""

from datetime import timedelta
from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone
from djmoney.money import Money

from tests.factories import CartFactory, UserFactory
from wallet.models import CustomerWallet, WalletTransaction
from wallet.services import CreditHeldAtCheckout, WalletService

pytestmark = [pytest.mark.django_db, pytest.mark.wallet]


@pytest.fixture
def customer():
    user = UserFactory()
    WalletService.get_or_create_wallet(user)
    return user


def _currency(user):
    return str(CustomerWallet.objects.get(customer=user).available_balance.currency)


def _balance(user):
    return CustomerWallet.objects.get(customer=user).available_balance.amount


def _credit(user, amount, source="referral", reference_id="r-1"):
    return WalletService.credit(
        user, Decimal(amount), _currency(user), source, "Credit", reference_id=reference_id
    )


def _spend(user, amount):
    return WalletService.debit(user, Decimal(amount), _currency(user), "order", "Order")


class TestOnlyTheUnspentPartIsTakenBack:
    def test_unspent_credit_is_taken_back_in_full(self, customer):
        credit = _credit(customer, "10.00")

        take_back = WalletService.take_back_expired_credit(credit, reason="Expired")

        assert take_back.amount.amount == Decimal("10.00")
        assert take_back.transaction_type == WalletTransaction.TYPE_REVERSAL
        assert _balance(customer) == Decimal("0.00")

    def test_only_the_unspent_part_of_an_expired_credit_is_taken_back(self, customer):
        credit = _credit(customer, "10.00")
        _spend(customer, "6.00")

        take_back = WalletService.take_back_expired_credit(credit, reason="Expired")

        assert take_back.amount.amount == Decimal("4.00")
        assert _balance(customer) == Decimal("0.00")

    def test_a_fully_spent_credit_takes_nothing_back(self, customer):
        credit = _credit(customer, "10.00")
        _spend(customer, "10.00")

        assert WalletService.take_back_expired_credit(credit, reason="Expired") is None
        assert _balance(customer) == Decimal("0.00")

    def test_credit_added_later_is_not_taken_by_an_older_credits_expiry(self, customer):
        older = _credit(customer, "10.00", reference_id="old")
        _spend(customer, "10.00")
        _credit(customer, "20.00", source="manual", reference_id="")

        assert WalletService.take_back_expired_credit(older, reason="Expired") is None
        assert _balance(customer) == Decimal("20.00")

    def test_spending_uses_the_oldest_credit_first(self, customer):
        older = _credit(customer, "10.00", reference_id="old")
        _credit(customer, "10.00", reference_id="new")
        _spend(customer, "5.00")

        take_back = WalletService.take_back_expired_credit(older, reason="Expired")

        assert take_back.amount.amount == Decimal("5.00")
        assert _balance(customer) == Decimal("10.00")

    def test_a_refund_added_later_is_not_taken_back(self, customer):
        credit = _credit(customer, "10.00")
        _spend(customer, "10.00")
        WalletService.record_refund_transaction(
            customer, Decimal("8.00"), _currency(customer), "Order refund"
        )

        assert WalletService.take_back_expired_credit(credit, reason="Expired") is None
        assert _balance(customer) == Decimal("8.00")

    def test_a_staff_increase_added_later_is_not_taken_back(self, customer):
        staff = UserFactory(is_staff=True)
        credit = _credit(customer, "10.00")
        _spend(customer, "10.00")
        WalletService.adjust_balance(
            customer,
            Decimal("5.00"),
            WalletService.ADJUST_INCREASE,
            _currency(customer),
            "Goodwill",
            created_by=staff,
        )

        assert WalletService.take_back_expired_credit(credit, reason="Expired") is None
        assert _balance(customer) == Decimal("5.00")


class TestTakenBackOnlyOnce:
    def test_taking_back_twice_takes_nothing_the_second_time(self, customer):
        credit = _credit(customer, "10.00")
        _credit(customer, "30.00", source="manual", reference_id="")
        _spend(customer, "4.00")

        first = WalletService.take_back_expired_credit(credit, reason="Expired")
        second = WalletService.take_back_expired_credit(
            WalletTransaction.objects.get(pk=credit.pk), reason="Expired"
        )

        assert first.amount.amount == Decimal("6.00")
        assert second is None
        assert _balance(customer) == Decimal("30.00")

    def test_a_taken_back_credit_cannot_then_be_reversed_in_full(self, customer):
        credit = _credit(customer, "10.00")
        _credit(customer, "50.00", source="manual", reference_id="")
        _spend(customer, "4.00")
        WalletService.take_back_expired_credit(credit, reason="Expired")

        with pytest.raises(ValueError, match="taken back"):
            WalletService.reverse_transaction(
                WalletTransaction.objects.get(pk=credit.pk), reason="Revoke"
            )
        assert _balance(customer) == Decimal("50.00")

    def test_a_reversed_credit_has_nothing_left_to_take_back(self, customer):
        credit = _credit(customer, "10.00")
        WalletService.reverse_transaction(credit, reason="Revoked")

        assert WalletService.take_back_expired_credit(credit, reason="Expired") is None

    def test_the_credit_points_at_its_take_back_and_stays_completed(self, customer):
        credit = _credit(customer, "10.00")
        _spend(customer, "3.00")

        take_back = WalletService.take_back_expired_credit(credit, reason="Expired")

        credit.refresh_from_db()
        assert credit.reversed_by_id == take_back.pk
        assert credit.status == WalletTransaction.STATUS_COMPLETED
        assert take_back.source == credit.source
        assert take_back.reference_id == credit.reference_id


class TestHeldCreditAndReconciliation:
    def test_credit_held_at_checkout_is_not_taken_back(self, customer):
        from cart.models import CheckoutSession
        from wallet.tender_service import WalletTenderService

        currency = _currency(customer)
        credit = _credit(customer, "10.00")
        session = CheckoutSession.objects.create(
            cart=CartFactory(user=customer), expires_at=timezone.now() + timedelta(hours=1)
        )
        session.total_amount = Money(Decimal("80.00"), currency)
        session.save(update_fields=["total_amount"])
        WalletTenderService.authorize_for_session(
            session, customer, amount=Money(Decimal("10.00"), currency)
        )

        with pytest.raises(CreditHeldAtCheckout):
            WalletService.take_back_expired_credit(credit, reason="Expired")

        credit.refresh_from_db()
        assert credit.reversed_by_id is None
        assert _balance(customer) == Decimal("10.00")

    def test_wallet_reconciles_after_a_partial_take_back(self, customer):
        credit = _credit(customer, "10.00")
        _credit(customer, "7.00", source="manual", reference_id="")
        _spend(customer, "2.00")
        WalletService.take_back_expired_credit(credit, reason="Expired")

        out = StringIO()
        call_command("reconcile_wallet_balances", stdout=out, stderr=StringIO())

        assert "0 drifted" in out.getvalue()
        assert _balance(customer) == Decimal("7.00")
