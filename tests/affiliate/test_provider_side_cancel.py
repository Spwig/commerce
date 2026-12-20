"""Asking the provider to cancel a payout never cancels other payouts.

Before 1.9.2, payouts sent together went in one PayPal batch and share its
batch id as provider_reference. PayPal cancels every unclaimed item of a batch
it is asked to cancel, so a payout in a shared batch is not cancelled there:
staff are told to cancel only its own item. A payout alone in its batch is.
"""

from decimal import Decimal
from unittest.mock import patch

import pytest

from affiliate.models import Payout
from affiliate.services.payouts import request_payout
from payout_providers.models import PayoutProviderAccount
from payout_providers.providers.base import PayoutResult, PayoutStatus
from payout_providers.providers.paypal import PayPalPayoutProvider
from payout_providers.tasks import try_provider_cancel
from tests.affiliate.support import add_commission, make_affiliate

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def paypal_account():
    account = PayoutProviderAccount(name="PayPal", provider_type="paypal", is_active=True)
    account.credentials = {"client_id": "id", "client_secret": "secret"}
    account.save()
    return account


def _sent(payout, account, batch):
    Payout.objects.filter(pk=payout.pk).update(
        status="processing", provider_account=account, provider_reference=batch
    )
    payout.refresh_from_db()
    return payout


@pytest.fixture
def two_in_one_batch(affiliate, program, paypal_account):
    other = make_affiliate("other-partner", program)
    add_commission(affiliate, program, "20.00", days_ago=5)
    add_commission(other, program, "15.00", days_ago=5)
    mine = _sent(request_payout(affiliate, method="paypal"), paypal_account, "LEGACY-BATCH")
    theirs = _sent(request_payout(other, method="paypal"), paypal_account, "LEGACY-BATCH")
    return mine, theirs


def test_a_payout_in_a_batch_shared_with_others_is_not_cancelled_at_the_provider(
    two_in_one_batch,
):
    mine, theirs = two_in_one_batch

    with patch.object(PayPalPayoutProvider, "cancel_payout") as cancel:
        answer = try_provider_cancel(mine)

    cancel.assert_not_called()
    assert answer.startswith("not asked")
    assert "cancel only its own item" in mine.internal_notes.lower()
    theirs.refresh_from_db()
    assert theirs.status == "processing"


def test_a_payout_alone_in_its_batch_is_cancelled_at_the_provider(
    affiliate, program, paypal_account
):
    add_commission(affiliate, program, "20.00", days_ago=5)
    payout = _sent(request_payout(affiliate, method="paypal"), paypal_account, "OWN-BATCH")
    answer_from_paypal = PayoutResult(
        success=True, status=PayoutStatus.CANCELLED, message="Cancelled 1 of 1 items"
    )

    with patch.object(
        PayPalPayoutProvider, "cancel_payout", return_value=answer_from_paypal
    ) as cancel:
        answer = try_provider_cancel(payout)

    cancel.assert_called_once_with("OWN-BATCH")
    assert answer.startswith("cancelled")
    assert payout.amount == Decimal("20.00")
