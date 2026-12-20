"""A wallet transaction can be reversed once, even from a stale copy.

``reverse_transaction`` decided "already reversed?" from the copy the caller
held. A caller that loaded the transaction before someone else reversed it (a
second admin tab, a retried task) could reverse it again and take the money off
the wallet twice. The decision now comes from the database, under the wallet
lock.
"""

from decimal import Decimal

import pytest

from tests.factories import UserFactory
from wallet.models import CustomerWallet, WalletTransaction
from wallet.services import WalletService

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


def _reversals(user):
    return WalletTransaction.objects.filter(
        wallet__customer=user, transaction_type=WalletTransaction.TYPE_REVERSAL
    )


class TestReversalHappensOnce:
    def test_second_reversal_from_a_stale_copy_is_refused(self, customer):
        currency = _currency(customer)
        # Enough unrelated credit that a second reversal would not be stopped by
        # the balance going negative: only the "already reversed" check can stop it.
        WalletService.credit(customer, Decimal("50.00"), currency, "manual", "Goodwill")
        credit = WalletService.credit(customer, Decimal("10.00"), currency, "manual", "Promo")
        stale = WalletTransaction.objects.get(pk=credit.pk)

        WalletService.reverse_transaction(credit, reason="Issued by mistake")
        assert stale.status == WalletTransaction.STATUS_COMPLETED  # the stale copy's view

        with pytest.raises(ValueError, match="already reversed"):
            WalletService.reverse_transaction(stale, reason="Second tab")

        assert _reversals(customer).count() == 1
        assert _balance(customer) == Decimal("50.00")

    def test_second_reversal_from_a_fresh_copy_is_refused(self, customer):
        currency = _currency(customer)
        WalletService.credit(customer, Decimal("50.00"), currency, "manual", "Goodwill")
        credit = WalletService.credit(customer, Decimal("10.00"), currency, "manual", "Promo")

        WalletService.reverse_transaction(credit, reason="Issued by mistake")

        with pytest.raises(ValueError, match="already reversed"):
            WalletService.reverse_transaction(credit, reason="Again")

        assert _reversals(customer).count() == 1
        assert _balance(customer) == Decimal("50.00")

    def test_reversal_records_who_reversed_it(self, customer):
        staff = UserFactory(is_staff=True)
        credit = WalletService.credit(
            customer, Decimal("10.00"), _currency(customer), "manual", "Promo"
        )

        reversal = WalletService.reverse_transaction(credit, reason="Mistake", created_by=staff)

        assert reversal.created_by_id == staff.pk
        credit.refresh_from_db()
        assert credit.reversed_by_id == reversal.pk
