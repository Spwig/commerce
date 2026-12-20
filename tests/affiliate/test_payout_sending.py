"""Sending a payout through PayPal or Airwallex, and sending it again.

A payout is sent under one reference, made the first time it is sent and kept,
so the provider can recognise it when it comes again: a retry after an answer
was lost must never pay the affiliate twice. Only a definite refusal fails a
payout (giving its commissions back); when the outcome is unknown it is sent
again under the same reference, and when the tries run out it stays with the
provider for staff to check.

The providers' HTTP APIs are answered by a stand-in that records every call.
Celery runs the task in-process: its retries run straight away, one after the
other.
"""

from decimal import Decimal

import pytest
import requests

from affiliate.models import Commission, Payout
from affiliate.services.payouts import available_for_payout, request_payout
from payout_providers import tasks
from payout_providers.providers.paypal import sender_batch_id_for
from tests.affiliate.providers import (
    PAYPAL_SEND,
    airwallex_api,
    batch,
    duplicate_batch,
    paypal_api,
    send,
)
from tests.affiliate.support import (
    add_commission,
    assert_affiliate_invariants,
    ids,
    make_affiliate,
    refund_order,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def earned(affiliate, program):
    """60.00 in three approved commissions: 30.00, 20.00 and 10.00, oldest first."""
    return [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
        add_commission(affiliate, program, "10.00", days_ago=10),
    ]


@pytest.fixture
def payout(affiliate, earned):
    """A pending payout of all three commissions, to the affiliate's PayPal account."""
    return request_payout(affiliate, method="paypal")


@pytest.fixture
def bank_affiliate(program):
    affiliate = make_affiliate(
        "bank-partner",
        program,
        payment_method="bank_transfer",
        bank_account_holder="Pat Partner",
        bank_account_number="31926819",
        bank_routing_code="601613",
        bank_country="GB",
    )
    add_commission(affiliate, program, "25.00", days_ago=5)
    return affiliate


@pytest.fixture
def bank_payout(bank_affiliate):
    return request_payout(bank_affiliate, method="bank_transfer")


def _still_claimed(payout, earned):
    assert ids(payout.commissions.all()) == ids(earned)
    assert set(Commission.objects.filter(pk__in=ids(earned)).values_list("status", flat=True)) == {
        "approved"
    }
    assert available_for_payout(payout.affiliate) == Decimal("0.00")


# ---------------------------------------------------------------------------
# Whom the payout goes to
# ---------------------------------------------------------------------------


def test_a_paypal_payout_goes_to_the_affiliates_payment_email(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    api = paypal_api(monkeypatch, lambda *call: (201, batch("BATCH-1")))

    result = send(payout)  # the affiliate's PayPal account is the default one

    assert result["success"] is True
    [sent] = api.sent(*PAYPAL_SEND)
    [item] = sent.body["items"]
    assert item["receiver"] == affiliate.payment_email != affiliate.user.email
    assert item["amount"] == {"value": "60.00", "currency": "USD"}
    assert sent.body["sender_batch_header"]["sender_batch_id"] == sender_batch_id_for(
        payout.provider_request_id
    )
    assert (payout.status, payout.provider_reference, payout.provider_account) == (
        "processing",
        "BATCH-1",
        paypal_account,
    )
    # Paid when PayPal says so, not before
    _still_claimed(payout, earned)


def test_a_bank_transfer_goes_to_the_affiliates_bank_account_in_its_country(
    monkeypatch, bank_affiliate, bank_payout, airwallex_account
):
    def answer(method, path, body, params):
        if (method, path) == ("GET", "/transfers"):
            return 200, {"items": []}
        if (method, path) == ("POST", "/beneficiaries/create"):
            return 201, {"id": "BEN-1"}
        if (method, path) == ("POST", "/transfers/create"):
            return 201, {"id": "TRANSFER-1", "status": "NEW"}
        raise AssertionError(f"unexpected call {method} {path}")

    api = airwallex_api(monkeypatch, answer)

    result = send(bank_payout, airwallex_account)

    assert result["success"] is True
    [beneficiary] = api.sent("POST", "/beneficiaries/create")
    details = beneficiary.body["beneficiary"]["bank_details"]
    assert (
        details["bank_country_code"],
        details["account_name"],
        details["account_number"],
        details["account_routing_value1"],
    ) == ("GB", "Pat Partner", "31926819", "601613")
    [transfer] = api.sent("POST", "/transfers/create")
    assert transfer.body["request_id"] == bank_payout.provider_request_id
    assert (transfer.body["transfer_amount"], transfer.body["beneficiary_id"]) == (25.0, "BEN-1")
    assert (bank_payout.status, bank_payout.provider_reference) == ("processing", "TRANSFER-1")


# ---------------------------------------------------------------------------
# One reference per payout
# ---------------------------------------------------------------------------


def test_a_payout_is_sent_again_under_the_same_reference_after_a_lost_answer(
    monkeypatch, earned, payout, paypal_account
):
    attempts = []

    def answer(method, path, body, params):
        attempts.append(body["sender_batch_header"]["sender_batch_id"])
        if len(attempts) == 1:
            raise requests.ConnectionError("connection reset")
        return 201, batch("BATCH-2")

    paypal_api(monkeypatch, answer)

    send(payout, paypal_account)

    assert len(attempts) == 2
    assert attempts[0] == attempts[1] == sender_batch_id_for(payout.provider_request_id)
    assert payout.provider_request_id.startswith(f"SPWIG-PAYOUT-{payout.pk}-")
    assert (payout.status, payout.provider_reference) == ("processing", "BATCH-2")
    _still_claimed(payout, earned)


def test_each_payout_has_a_reference_of_its_own_and_keeps_it(
    monkeypatch, affiliate, program, earned, paypal_account
):
    first = request_payout(affiliate, method="paypal", amount=Decimal("30.00"))
    second = request_payout(affiliate, method="paypal")
    paypal_api(monkeypatch, lambda *call: (201, batch("BATCH-1")))

    send(first, paypal_account)
    send(second, paypal_account)
    kept = first.provider_request_id
    # Sending it again, as a retry would, after it went back to pending
    Payout.objects.filter(pk=first.pk).update(status="pending")
    send(first, paypal_account)

    assert first.provider_request_id == kept
    assert len({first.provider_request_id, second.provider_request_id}) == 2
    assert all(p.provider_request_id.startswith(f"SPWIG-PAYOUT-{p.pk}-") for p in (first, second))


def _send_together(payouts, account, no_background_work):
    """Send payouts together, as the admin does, then run the task queued for each."""
    no_background_work.reset_mock()
    tasks.process_batch_payouts.apply(args=[[p.pk for p in payouts], account.pk]).get()
    queued = [tuple(call.args[0]) for call in no_background_work.call_args_list]
    assert queued == [(p.pk, account.pk) for p in payouts]
    for payout in payouts:
        send(payout, account)


def test_payouts_sent_together_each_go_as_a_paypal_batch_of_their_own(
    monkeypatch, affiliate, program, earned, paypal_account, no_background_work
):
    other = make_affiliate("other-partner", program)
    add_commission(other, program, "15.00", days_ago=3)
    payouts = [request_payout(affiliate, method="paypal"), request_payout(other, method="paypal")]

    def answer(method, path, body, params):
        reference = body["sender_batch_header"]["sender_batch_id"]
        return 201, batch(f"BATCH-{reference[-6:]}")

    api = paypal_api(monkeypatch, answer)

    _send_together(payouts, paypal_account, no_background_work)

    sent = api.sent(*PAYPAL_SEND)
    assert [len(call.body["items"]) for call in sent] == [1, 1]
    receivers = {
        call.body["sender_batch_header"]["sender_batch_id"]: call.body["items"][0]["receiver"]
        for call in sent
    }
    assert receivers == {
        sender_batch_id_for(payouts[0].provider_request_id): affiliate.payment_email,
        sender_batch_id_for(payouts[1].provider_request_id): other.payment_email,
    }
    for payout in payouts:
        assert payout.status == "processing"
        assert payout.provider_reference == (
            f"BATCH-{sender_batch_id_for(payout.provider_request_id)[-6:]}"
        )


def test_payouts_sent_together_and_sent_again_are_each_paid_once(
    monkeypatch, affiliate, program, earned, paypal_account, no_background_work
):
    other = make_affiliate("other-partner", program)
    add_commission(other, program, "15.00", days_ago=3)
    payouts = [request_payout(affiliate, method="paypal"), request_payout(other, method="paypal")]
    # PayPal's own record: one batch per sender_batch_id it has taken
    batches = {}

    def answer(method, path, body, params):
        if (method, path) == PAYPAL_SEND:
            reference = body["sender_batch_header"]["sender_batch_id"]
            if reference in batches:
                return 400, duplicate_batch(batches[reference])
            batches[reference] = f"B{len(batches) + 1}PAYPAL"
            if len(batches) == 2 and len(api.sent(*PAYPAL_SEND)) == 2:
                # PayPal took the second payout, but the answer never arrived:
                # that payout is sent again.
                raise requests.Timeout("read timed out")
            return 201, batch(batches[reference])
        batch_id = path.rsplit("/", 1)[-1]
        return 200, batch(batch_id, "PROCESSING")

    api = paypal_api(monkeypatch, answer)

    _send_together(payouts, paypal_account, no_background_work)

    assert len(api.sent(*PAYPAL_SEND)) == 3
    assert set(batches) == {sender_batch_id_for(p.provider_request_id) for p in payouts}
    for payout in payouts:
        assert payout.status == "processing"
        assert payout.provider_reference == batches[sender_batch_id_for(payout.provider_request_id)]
    assert ids(payouts[0].commissions.all()) == ids(earned)


# ---------------------------------------------------------------------------
# A provider that has the payout already
# ---------------------------------------------------------------------------


def test_paypal_refusing_a_batch_it_already_has_reports_that_batch_instead(
    monkeypatch, earned, payout, paypal_account
):
    def answer(method, path, body, params):
        if (method, path) == PAYPAL_SEND:
            if len(api.sent(*PAYPAL_SEND)) == 1:
                # PayPal took it, but the answer never arrived
                raise requests.Timeout("read timed out")
            return 400, duplicate_batch("7XPKR3M2L4BQN")
        if (method, path) == ("GET", "/v1/payments/payouts/7XPKR3M2L4BQN"):
            return 200, batch("7XPKR3M2L4BQN", "PROCESSING")
        raise AssertionError(f"unexpected call {method} {path}")

    api = paypal_api(monkeypatch, answer)

    result = send(payout, paypal_account)

    sends = api.sent(*PAYPAL_SEND)
    assert len(sends) == 2
    assert {call.body["sender_batch_header"]["sender_batch_id"] for call in sends} == {
        sender_batch_id_for(payout.provider_request_id)
    }
    assert len(api.sent("GET", "/v1/payments/payouts/7XPKR3M2L4BQN")) == 1
    assert result["success"] is True
    assert (payout.status, payout.provider_reference) == ("processing", "7XPKR3M2L4BQN")
    _still_claimed(payout, earned)


def test_paypal_refusing_a_batch_it_already_has_without_saying_which_holds_the_payout(
    monkeypatch, earned, payout, paypal_account
):
    paypal_api(monkeypatch, lambda *call: (400, duplicate_batch()))

    send(payout, paypal_account)

    assert (payout.status, payout.provider_reference) == ("processing", "")
    assert "did not confirm this payout" in payout.internal_notes
    assert payout.provider_request_id in payout.internal_notes
    _still_claimed(payout, earned)


def test_airwallex_reports_a_transfer_it_already_has_instead_of_making_another(
    monkeypatch, bank_payout, airwallex_account
):
    def answer(method, path, body, params):
        if (method, path) == ("GET", "/transfers"):
            reference = params["request_id"]
            return 200, {"items": [{"id": "TRANSFER-7", "request_id": reference, "status": "SENT"}]}
        raise AssertionError(f"unexpected call {method} {path}")

    api = airwallex_api(monkeypatch, answer)

    send(bank_payout, airwallex_account)

    [lookup] = api.sent("GET", "/transfers")
    assert lookup.params == {"request_id": bank_payout.provider_request_id}
    assert not api.sent("POST", "/transfers/create")
    assert not api.sent("POST", "/beneficiaries/create")
    assert (bank_payout.status, bank_payout.provider_reference) == ("processing", "TRANSFER-7")


def test_airwallex_is_asked_for_the_transfer_after_a_lost_answer_and_not_sent_it_twice(
    monkeypatch, bank_payout, airwallex_account
):
    created = {}

    def answer(method, path, body, params):
        if (method, path) == ("GET", "/transfers"):
            items = [created] if created else []
            return 200, {"items": items}
        if (method, path) == ("POST", "/beneficiaries/create"):
            return 201, {"id": "BEN-1"}
        if (method, path) == ("POST", "/transfers/create"):
            created.update(id="TRANSFER-8", request_id=body["request_id"], status="NEW")
            raise requests.ConnectionError("connection reset")
        raise AssertionError(f"unexpected call {method} {path}")

    api = airwallex_api(monkeypatch, answer)

    send(bank_payout, airwallex_account)

    assert len(api.sent("POST", "/transfers/create")) == 1
    assert {call.params["request_id"] for call in api.sent("GET", "/transfers")} == {
        bank_payout.provider_request_id
    }
    assert (bank_payout.status, bank_payout.provider_reference) == ("processing", "TRANSFER-8")


def test_airwallex_refusing_a_duplicate_request_id_reports_the_transfer_it_has(
    monkeypatch, bank_payout, airwallex_account
):
    lookups = []

    def answer(method, path, body, params):
        if (method, path) == ("GET", "/transfers"):
            lookups.append(params["request_id"])
            if len(lookups) == 1:
                return 200, {"items": []}
            return 200, {
                "items": [{"id": "TRANSFER-3", "request_id": lookups[-1], "status": "NEW"}]
            }
        if (method, path) == ("POST", "/beneficiaries/create"):
            return 201, {"id": "BEN-1"}
        if (method, path) == ("POST", "/transfers/create"):
            return 400, {"code": "request_id_duplicate", "message": "Duplicate request id"}
        raise AssertionError(f"unexpected call {method} {path}")

    airwallex_api(monkeypatch, answer)

    send(bank_payout, airwallex_account)

    assert (bank_payout.status, bank_payout.provider_reference) == ("processing", "TRANSFER-3")
    assert lookups == [bank_payout.provider_request_id] * 2


# ---------------------------------------------------------------------------
# Unknown outcomes and refusals
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", [500, 502, 503])
def test_a_paypal_server_error_sends_the_payout_again_under_the_same_reference(
    monkeypatch, earned, payout, paypal_account, status
):
    def answer(method, path, body, params):
        if len(api.sent(*PAYPAL_SEND)) == 1:
            return status, {"name": "INTERNAL_SERVICE_ERROR", "message": "Try later"}
        return 201, batch("BATCH-5")

    api = paypal_api(monkeypatch, answer)

    send(payout, paypal_account)

    sends = api.sent(*PAYPAL_SEND)
    assert len(sends) == 2
    assert {call.body["sender_batch_header"]["sender_batch_id"] for call in sends} == {
        sender_batch_id_for(payout.provider_request_id)
    }
    assert (payout.status, payout.provider_reference) == ("processing", "BATCH-5")
    _still_claimed(payout, earned)


def test_an_airwallex_server_error_sends_the_payout_again_under_the_same_reference(
    monkeypatch, bank_payout, airwallex_account
):
    def answer(method, path, body, params):
        if (method, path) == ("GET", "/transfers"):
            return 200, {"items": []}
        if (method, path) == ("POST", "/beneficiaries/create"):
            return 201, {"id": "BEN-1"}
        if len(api.sent("POST", "/transfers/create")) == 1:
            return 503, {"message": "Service unavailable"}
        return 201, {"id": "TRANSFER-4", "status": "NEW"}

    api = airwallex_api(monkeypatch, answer)

    send(bank_payout, airwallex_account)

    creates = api.sent("POST", "/transfers/create")
    assert [call.body["request_id"] for call in creates] == [bank_payout.provider_request_id] * 2
    assert (bank_payout.status, bank_payout.provider_reference) == ("processing", "TRANSFER-4")


def test_a_definite_refusal_fails_the_payout_and_gives_its_commissions_back(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    api = paypal_api(
        monkeypatch,
        lambda *call: (422, {"name": "VALIDATION_ERROR", "message": "Receiver is unregistered"}),
    )

    result = send(payout, paypal_account)

    assert result["success"] is False
    assert len(api.sent(*PAYPAL_SEND)) == 1  # not sent again
    # The affiliate sees a fixed reason; what PayPal said is for staff
    assert (payout.status, payout.notes) == (
        "failed",
        "The payment provider did not accept this payout.",
    )
    assert "Receiver is unregistered" in payout.internal_notes
    assert payout.commissions.count() == 0
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}
    assert available_for_payout(affiliate) == Decimal("60.00")
    assert_affiliate_invariants(affiliate)


def test_a_payout_sent_but_never_confirmed_stays_with_the_provider_when_the_tries_run_out(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    def answer(method, path, body, params):
        raise requests.Timeout("read timed out")

    api = paypal_api(monkeypatch, answer)

    result = send(payout, paypal_account)

    sends = api.sent(*PAYPAL_SEND)
    assert len(sends) == tasks.process_payout.max_retries + 1
    assert {call.body["sender_batch_header"]["sender_batch_id"] for call in sends} == {
        sender_batch_id_for(payout.provider_request_id)
    }
    assert result["held"] is True
    assert payout.status == "processing"
    assert "did not confirm this payout" in payout.internal_notes
    assert payout.provider_request_id in payout.internal_notes
    # The affiliate sees nothing of it
    assert "did not confirm" not in payout.notes
    _still_claimed(payout, earned)


def test_a_payout_that_never_reached_the_provider_fails_when_the_tries_run_out(
    monkeypatch, affiliate, earned, payout
):
    def no_provider(affiliate):
        raise RuntimeError("provider settings could not be read")

    monkeypatch.setattr(tasks, "_get_provider_for_affiliate", no_provider)

    send(payout)

    assert (payout.status, payout.provider_request_id) == ("failed", "")
    assert payout.commissions.count() == 0
    assert available_for_payout(affiliate) == Decimal("60.00")


def test_a_payout_that_is_not_pending_is_never_sent(monkeypatch, payout, paypal_account):
    api = paypal_api(monkeypatch, lambda *call: (201, batch("BATCH-1")))
    payout.mark_as_failed(notes="Bank refused")

    result = send(payout, paypal_account)

    assert result["success"] is False
    assert api.calls == []
    assert payout.status == "failed"


# ---------------------------------------------------------------------------
# Refunds between the request and sending
# ---------------------------------------------------------------------------


def test_a_refund_before_sending_lowers_the_payout_to_the_commissions_still_owed(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    refund_order(earned[1].order)
    api = paypal_api(monkeypatch, lambda *call: (201, batch("BATCH-1")))

    send(payout, paypal_account)

    [sent] = api.sent(*PAYPAL_SEND)
    assert sent.body["items"][0]["amount"]["value"] == "40.00"
    assert (payout.status, payout.amount) == ("processing", Decimal("40.00"))
    assert ids(payout.commissions.all()) == {earned[0].pk, earned[2].pk}
    assert "changed to 40.00" in payout.internal_notes
    assert_affiliate_invariants(affiliate)


def test_a_payout_whose_orders_were_all_refunded_is_cancelled_and_not_sent(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    for commission in earned:
        refund_order(commission.order)
    api = paypal_api(monkeypatch, lambda *call: (201, batch("BATCH-1")))

    result = send(payout, paypal_account)

    assert result["success"] is False
    assert api.calls == []
    assert payout.status == "cancelled"
    assert payout.commissions.count() == 0
    assert "Nothing is left to pay" in payout.notes


def test_a_payout_from_before_commissions_were_linked_is_linked_before_it_is_sent(
    monkeypatch, affiliate, earned, paypal_account
):
    older = Payout.objects.create(affiliate=affiliate, amount=Decimal("45.00"), method="paypal")
    api = paypal_api(monkeypatch, lambda *call: (201, batch("BATCH-1")))

    send(older, paypal_account)

    # 30.00 and 10.00 are the whole commissions within 45.00, oldest first
    [sent] = api.sent(*PAYPAL_SEND)
    assert sent.body["items"][0]["amount"]["value"] == "40.00"
    assert ids(older.commissions.all()) == {earned[0].pk, earned[2].pk}
    assert older.amount == Decimal("40.00")
    assert_affiliate_invariants(affiliate)
