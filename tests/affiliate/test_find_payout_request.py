"""Looking up a payout that was sent but never confirmed passes the request it would be sent as.

The stranded-payout sweep and "Check status with payout provider" call
find_payout(reference, request=...), so a provider can also check that what it
finds has the payout's amount, currency and account. A provider whose
find_payout takes only the reference is still called, with the reference alone.
"""

from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.utils import timezone

from affiliate.models import Payout
from affiliate.services.payouts import request_payout
from payout_providers import tasks
from payout_providers.models import PayoutProviderAccount
from payout_providers.providers.airwallex import AirwallexPayoutProvider
from payout_providers.providers.base import PayoutResult, PayoutStatus
from tests.affiliate.support import add_commission

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]

REFERENCE = "SPWIG-PAYOUT-9-abcdef123456"


@pytest.fixture
def account():
    account = PayoutProviderAccount(name="Airwallex", provider_type="airwallex", is_active=True)
    account.credentials = {"client_id": "id", "api_key": "key"}
    account.save()
    return account


@pytest.fixture
def stranded(affiliate, program, account):
    """25.00, sent through ``account`` under REFERENCE an hour ago, never confirmed."""
    affiliate.payment_method = "bank_transfer"
    affiliate.bank_account_holder = "Pat Partner"
    affiliate.bank_account_number = "31926819"
    affiliate.bank_country = "GB"
    affiliate.save()
    add_commission(affiliate, program, "25.00", days_ago=5)
    payout = request_payout(affiliate, method="bank_transfer")
    Payout.objects.filter(pk=payout.pk).update(
        status="processing",
        provider_account=account,
        provider_request_id=REFERENCE,
        processed_at=timezone.now() - timedelta(hours=1),
    )
    payout.refresh_from_db()
    return payout


def _check(payout, provider_class):
    with patch("payout_providers.loader.get_provider_class", lambda t, c=None: provider_class):
        tasks.sync_payout_status.apply(args=[payout.pk]).get()
    payout.refresh_from_db()


def _found(reference="TRANSFER-1"):
    return PayoutResult(success=True, provider_reference=reference, status=PayoutStatus.PROCESSING)


def test_the_provider_is_given_the_request_the_payout_would_be_sent_as(stranded):
    seen = []

    class TakesRequest(AirwallexPayoutProvider):
        def find_payout(self, reference, request=None):
            seen.append((reference, request))
            return _found()

    _check(stranded, TakesRequest)

    [(reference, request)] = seen
    assert reference == REFERENCE == request.reference
    assert (request.amount, request.currency) == (Decimal("25.00"), stranded.currency)
    assert request.recipient.bank_account_number == "31926819"
    assert request.metadata["sent_before"] is True
    assert stranded.provider_reference == "TRANSFER-1"


def test_a_provider_taking_only_the_reference_still_works(stranded):
    seen = []

    class ReferenceOnly(AirwallexPayoutProvider):
        def find_payout(self, reference):
            seen.append(reference)
            return _found("TRANSFER-2")

    _check(stranded, ReferenceOnly)

    assert seen == [REFERENCE]
    assert stranded.provider_reference == "TRANSFER-2"


@pytest.mark.parametrize(
    ("amount", "currency", "matches"),
    [(25.0, None, True), (99.0, None, False), (25.0, "EUR", False)],
)
def test_airwallex_takes_a_transfer_as_the_payouts_only_if_amount_and_currency_match(
    stranded, amount, currency, matches
):
    currency = currency or stranded.currency

    def answer(self, method, endpoint, data=None, params=None):
        transfer = {
            "id": "T7",
            "request_id": REFERENCE,
            "status": "SENT",
            "transfer_amount": amount,
            "transfer_currency": currency,
        }
        return {"status_code": 200, "data": {"items": [transfer]}}

    with patch.object(AirwallexPayoutProvider, "_make_request", answer):
        _check(stranded, AirwallexPayoutProvider)

    if matches:
        assert (stranded.provider_reference, stranded.held_for_review) == ("T7", False)
    else:
        assert (stranded.provider_reference, stranded.held_for_review) == ("", True)
        assert "not 25.00" in stranded.internal_notes
