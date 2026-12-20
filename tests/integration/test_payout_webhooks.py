"""Messages about payouts count only if the provider really sent them."""

import hashlib
import hmac
import json
import time
from decimal import Decimal
from unittest.mock import patch

import pytest

from affiliate.models import Affiliate, Commission, Payout, Program
from payout_providers.models import PayoutProviderAccount, PayoutWebhookLog
from payout_providers.providers.paypal import PayPalPayoutProvider
from payout_providers.tasks import handle_webhook_event
from tests.factories import OrderFactory, UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

BATCH = "BATCH-1"
PAYPAL_HEADERS = {
    "PayPal-Transmission-Id": "t-1",
    "PayPal-Transmission-Time": "2026-12-08T09:00:00Z",
    "PayPal-Transmission-Sig": "signature",
    "PayPal-Cert-Url": "https://api.paypal.com/cert",
    "PayPal-Auth-Algo": "SHA256withRSA",
}


@pytest.fixture(autouse=True)
def run_tasks_at_once():
    with patch.object(handle_webhook_event, "delay", side_effect=handle_webhook_event):
        yield


@pytest.fixture
def payout():
    """A payout that is on its way, with one commission."""
    affiliate = Affiliate.objects.create(user=UserFactory(), status="active")
    program = Program.objects.create(
        name="Program", slug="program", merchant=UserFactory(), commission_value=Decimal("10")
    )
    commission = Commission.objects.create(
        affiliate=affiliate,
        program=program,
        order=OrderFactory(),
        amount=Decimal("10"),
        status="approved",
    )
    payout = Payout.objects.create(
        affiliate=affiliate,
        amount=Decimal("10"),
        method="paypal",
        status="processing",
        provider_reference=BATCH,
    )
    payout.commissions.add(commission)
    return payout


def _account(provider_type, **credentials):
    account = PayoutProviderAccount(name="Account", provider_type=provider_type, is_active=True)
    account.credentials = credentials
    account.save()
    return account


def _status(payout):
    payout.refresh_from_db()
    return payout.status, payout.commissions.get().status


def _send_paypal(client, status="SUCCESS"):
    event = {
        "id": "WH-1",
        "event_type": f"PAYMENT.PAYOUTSBATCH.{status}",
        "resource": {"batch_header": {"payout_batch_id": BATCH, "batch_status": status}},
    }
    answer = client.post(
        "/webhooks/payouts/paypal/", event, content_type="application/json", headers=PAYPAL_HEADERS
    )
    assert answer.status_code == 200
    return event


@pytest.mark.parametrize("status", ["SUCCESS", "DENIED"])
@pytest.mark.parametrize("has_account", [True, False])
def test_paypal_event_that_cannot_be_checked_is_ignored(client, payout, has_account, status):
    """Without a webhook ID, or without an account, anyone could complete or fail a payout."""
    if has_account:
        _account("paypal", client_id="id", client_secret="secret")
    _send_paypal(client, status)
    assert _status(payout) == ("processing", "approved")
    assert PayoutWebhookLog.objects.get().signature_valid is False


@pytest.mark.parametrize(
    ("answer", "expected"),
    [("SUCCESS", ("completed", "paid")), ("FAILURE", ("processing", "approved"))],
)
def test_paypal_decides_whether_an_event_is_genuine(client, payout, answer, expected):
    _account("paypal", client_id="id", client_secret="secret", webhook_id="WEBHOOK")
    reply = {"status_code": 200, "data": {"verification_status": answer}}
    # A batch event does not say whether the money arrived: the batch is looked
    # up, and its item decides.
    batch = {
        "status_code": 200,
        "data": {
            "batch_header": {"payout_batch_id": BATCH, "batch_status": "SUCCESS"},
            "items": [{"transaction_status": "SUCCESS"}],
        },
    }

    def ask(method, endpoint, data=None, params=None):
        return batch if method == "GET" else reply

    with patch.object(PayPalPayoutProvider, "_make_request", side_effect=ask) as ask_paypal:
        event = _send_paypal(client)
    assert ask_paypal.call_args_list[0].kwargs["data"] == {
        "auth_algo": "SHA256withRSA",
        "cert_url": "https://api.paypal.com/cert",
        "transmission_id": "t-1",
        "transmission_sig": "signature",
        "transmission_time": "2026-12-08T09:00:00Z",
        "webhook_id": "WEBHOOK",
        "webhook_event": event,
    }
    assert _status(payout) == expected


@pytest.mark.parametrize(
    ("secret", "expected"),
    [("secret", ("completed", "paid")), ("another", ("processing", "approved"))],
)
def test_airwallex_event_needs_the_right_signature(client, payout, secret, expected):
    _account("airwallex", webhook_secret="secret")
    body = json.dumps(
        {"id": "evt-1", "name": "transfer.completed", "data": {"id": BATCH, "status": "COMPLETED"}}
    )
    sent_at = str(int(time.time() * 1000))
    signature = hmac.new(secret.encode(), f"{sent_at}{body}".encode(), hashlib.sha256).hexdigest()
    client.post(
        "/webhooks/payouts/airwallex/",
        body,
        content_type="application/json",
        headers={"X-Timestamp": sent_at, "X-Signature": signature},
    )
    assert _status(payout) == expected


@pytest.mark.parametrize("signature_valid", [None, False])
def test_logged_event_without_a_valid_signature_is_never_applied(payout, signature_valid):
    log = PayoutWebhookLog.objects.create(
        provider_type="paypal",
        event_type="PAYMENT.PAYOUTSBATCH.SUCCESS",
        payload={
            "event_type": "PAYMENT.PAYOUTSBATCH.SUCCESS",
            "resource": {"batch_header": {"payout_batch_id": BATCH, "batch_status": "SUCCESS"}},
        },
        signature_valid=signature_valid,
    )
    assert handle_webhook_event(log.pk)["success"] is False
    assert _status(payout) == ("processing", "approved")
