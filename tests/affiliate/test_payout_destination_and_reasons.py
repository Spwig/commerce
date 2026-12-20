"""Where a payout goes, telling the affiliate when that changes, and the reason they see when it fails.

A payout records where it was first sent: partly hidden for staff, and a
fingerprint of all the payment details. If the affiliate's details change before
a retry, the payout is held rather than sent somewhere else, since the first
send may already have paid the old details. A change to the details is emailed
to the affiliate at their sign-in address, which the change did not touch.

When a payout fails or is cancelled, the affiliate sees one of a few fixed
reasons; what the provider or an error said is for staff only.
"""

from decimal import Decimal
from unittest.mock import patch

import pytest
import requests
from django.urls import reverse

from affiliate.models import Payout
from affiliate.services.payouts import available_for_payout, request_payout
from payout_providers import tasks
from tests.affiliate.providers import (
    AIRWALLEX_SEND,
    PAYPAL_SEND,
    airwallex_api,
    batch,
    paypal_api,
    send,
)
from tests.affiliate.support import (
    add_commission,
    api_client,
    ids,
    make_affiliate,
    payouts_url,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]

QUEUE_EMAIL = "email_system.services.email_sender.EmailSendingService.queue_email"


@pytest.fixture
def earned(affiliate, program):
    return [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
    ]


@pytest.fixture
def payout(affiliate, earned):
    return request_payout(affiliate, method="paypal")


@pytest.fixture
def bank_affiliate(program):
    affiliate = make_affiliate(
        "bank-partner",
        program,
        payment_method="bank_transfer",
        bank_account_holder="Pat Partner",
        bank_account_number="31926819",
        bank_country="GB",
    )
    add_commission(affiliate, program, "25.00", days_ago=5)
    return affiliate


# ---------------------------------------------------------------------------
# Where it was first sent
# ---------------------------------------------------------------------------


def test_a_payout_records_where_it_was_first_sent_partly_hidden(
    monkeypatch, affiliate, payout, paypal_account
):
    assert affiliate.payment_email == "partner-payments@customer.test.invalid"
    paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))

    send(payout, paypal_account)

    assert payout.destination == "PayPal p***@customer.test.invalid"
    assert len(payout.destination_fingerprint) == 64
    assert "partner-payments" not in payout.destination


def test_a_bank_transfer_records_the_last_digits_of_the_account_and_its_country(
    monkeypatch, bank_affiliate, airwallex_account
):
    payout = request_payout(bank_affiliate, method="bank_transfer")

    def answer(method, path, body, params):
        if (method, path) == ("GET", "/transfers"):
            return 200, {"items": []}
        if (method, path) == ("POST", "/beneficiaries/create"):
            return 201, {"id": "BEN-1"}
        return 201, {"id": "T1", "status": "NEW"}

    airwallex_api(monkeypatch, answer)

    send(payout, airwallex_account)

    assert payout.destination == "Bank account ****6819 (GB)"


def test_a_payout_whose_paypal_address_changed_before_a_retry_is_held_not_sent_there(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    def answer(method, path, body, params):
        # While the answer to the first send is lost, the address is changed
        affiliate.payment_email = "someone-else@customer.test.invalid"
        affiliate.save()
        raise requests.Timeout("read timed out")

    api = paypal_api(monkeypatch, answer)

    result = send(payout, paypal_account)

    [sent] = api.sent(*PAYPAL_SEND)
    assert sent.body["items"][0]["receiver"] == "partner-payments@customer.test.invalid"
    assert result["held"] is True
    assert (payout.status, payout.held_for_review) == ("processing", True)
    assert "changed after it was first sent (to PayPal p***@customer.test.invalid)" in (
        payout.internal_notes
    )
    assert payout.destination == "PayPal p***@customer.test.invalid"
    assert ids(payout.commissions.all()) == ids(earned)
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_a_bank_transfer_whose_account_changed_before_a_retry_is_held_not_sent_there(
    monkeypatch, bank_affiliate, airwallex_account
):
    payout = request_payout(bank_affiliate, method="bank_transfer")

    def answer(method, path, body, params):
        if (method, path) == ("GET", "/transfers"):
            return 200, {"items": []}
        if (method, path) == ("POST", "/beneficiaries/create"):
            return 201, {"id": "BEN-1"}
        bank_affiliate.bank_account_number = "99990000"
        bank_affiliate.save()
        raise requests.ConnectionError("connection reset")

    api = airwallex_api(monkeypatch, answer)

    send(payout, airwallex_account)

    assert len(api.sent(*AIRWALLEX_SEND)) == 1
    assert (payout.status, payout.held_for_review) == ("processing", True)
    assert "(to Bank account ****6819 (GB))" in payout.internal_notes


# ---------------------------------------------------------------------------
# Telling the affiliate
# ---------------------------------------------------------------------------


def test_an_affiliate_is_told_at_their_sign_in_address_when_their_payout_address_changes(
    affiliate, django_capture_on_commit_callbacks
):
    with patch(QUEUE_EMAIL) as queue, django_capture_on_commit_callbacks(execute=True):
        response = api_client(affiliate.user).patch(
            reverse("affiliate_api:affiliate-detail", args=[affiliate.pk]),
            {"payment_email": "new-payments@customer.test.invalid"},
            format="json",
        )

    assert response.status_code == 200
    queue.assert_called_once()
    sent = queue.call_args.kwargs
    assert sent["to_email"] == affiliate.user.email
    assert sent["to_email"] != "new-payments@customer.test.invalid"
    assert "payment email" in sent["text_body"]
    assert "contact the store" in sent["text_body"]


@pytest.mark.parametrize(
    ("changes", "told"),
    [
        pytest.param({"payment_method": "bank_transfer"}, True, id="method"),
        pytest.param({"bank_account_number": "12345678"}, True, id="bank-account"),
        pytest.param({"bank_country": "DE"}, True, id="bank-country"),
        pytest.param({"company_name": "Partner Ltd"}, False, id="not-a-payment-detail"),
        pytest.param({}, False, id="nothing-changed"),
    ],
)
def test_an_affiliate_is_told_only_when_a_payment_detail_changes(
    affiliate, django_capture_on_commit_callbacks, changes, told
):
    for field, value in changes.items():
        setattr(affiliate, field, value)

    with patch(QUEUE_EMAIL) as queue, django_capture_on_commit_callbacks(execute=True):
        affiliate.save()

    assert queue.called is told


def test_a_payment_detail_left_out_of_a_partial_save_is_not_reported(
    affiliate, django_capture_on_commit_callbacks
):
    affiliate.payment_email = "unsaved@customer.test.invalid"
    affiliate.company_name = "Partner Ltd"

    with patch(QUEUE_EMAIL) as queue, django_capture_on_commit_callbacks(execute=True):
        affiliate.save(update_fields=["company_name"])

    assert not queue.called


def test_a_new_affiliate_is_not_told_their_details_changed(
    program, django_capture_on_commit_callbacks
):
    with patch(QUEUE_EMAIL) as queue, django_capture_on_commit_callbacks(execute=True):
        make_affiliate("newcomer", program)

    assert not queue.called


def test_a_change_is_saved_even_when_the_email_cannot_be_sent(
    affiliate, django_capture_on_commit_callbacks
):
    affiliate.payment_email = "new-payments@customer.test.invalid"

    with (
        patch(QUEUE_EMAIL, side_effect=RuntimeError("no email account")),
        django_capture_on_commit_callbacks(execute=True),
    ):
        affiliate.save()

    affiliate.refresh_from_db()
    assert affiliate.payment_email == "new-payments@customer.test.invalid"


# ---------------------------------------------------------------------------
# The reason the affiliate sees
# ---------------------------------------------------------------------------


def _seen_by_the_affiliate(affiliate, payout):
    return api_client(affiliate.user).get(payouts_url(payout)).content.decode()


def test_a_provider_refusal_shows_the_affiliate_a_fixed_reason(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    paypal_api(
        monkeypatch,
        lambda *call: (422, {"name": "VALIDATION_ERROR", "message": "Receiver is unregistered"}),
    )

    send(payout, paypal_account)

    assert payout.status == "failed"
    assert payout.notes == "The payment provider did not accept this payout."
    assert "Receiver is unregistered" in payout.internal_notes
    seen = _seen_by_the_affiliate(affiliate, payout)
    assert "The payment provider did not accept this payout." in seen
    assert "Receiver is unregistered" not in seen


def test_an_error_before_sending_shows_the_affiliate_a_fixed_reason(
    monkeypatch, affiliate, earned, payout
):
    def broken(affiliate):
        raise RuntimeError("could not decrypt the credentials of account 7")

    monkeypatch.setattr(tasks, "_get_provider_for_affiliate", broken)

    send(payout)

    assert payout.status == "failed"
    assert payout.notes == "This payout could not be sent to the payment provider."
    assert "could not decrypt" in payout.internal_notes
    assert "could not decrypt" not in _seen_by_the_affiliate(affiliate, payout)


@pytest.mark.parametrize(
    ("batch_status", "status", "reason"),
    [
        ("DENIED", "failed", "The payment provider could not pay this payout."),
        ("CANCELED", "cancelled", "The payment provider cancelled or returned this payout."),
    ],
)
def test_a_provider_report_shows_the_affiliate_a_fixed_reason(
    monkeypatch, affiliate, earned, payout, paypal_account, batch_status, status, reason
):
    def answer(method, path, body, params):
        if (method, path) == PAYPAL_SEND:
            return 201, batch("B1PAYPAL")
        return 200, batch("B1PAYPAL", batch_status)

    paypal_api(monkeypatch, answer)
    send(payout, paypal_account)

    tasks.sync_payout_status.apply(args=[payout.pk]).get()

    payout.refresh_from_db()
    assert (payout.status, payout.notes) == (status, reason)
    assert batch_status in payout.internal_notes
    assert batch_status not in _seen_by_the_affiliate(affiliate, payout)
    assert Payout.objects.get(pk=payout.pk).commissions.count() == 0
