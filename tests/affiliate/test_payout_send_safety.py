"""A payout that may already be with the provider is never changed, failed or released.

Once a payout has been sent, any attempt may have reached the provider, which
pays the amount it was sent for. So a payout sent before goes out again exactly
as it was, under the same reference; nothing that goes wrong afterwards fails it
(giving its commissions back) - it is retried and then held for staff; and a
provider's failure is believed only from a provider that promises its failures
are definite. A payout cancelled while it is being sent is not sent, and is not
brought back by a retry.
"""

from decimal import Decimal

import pytest
import requests

from affiliate.models import Commission, Payout
from affiliate.services.payouts import available_for_payout, request_payout
from payout_providers import tasks
from payout_providers.providers.base import PayoutResult, PayoutStatus
from payout_providers.providers.paypal import PayPalPayoutProvider
from tests.affiliate.providers import (
    AIRWALLEX_SEND,
    BUILT_IN,
    PAYPAL_SEND,
    airwallex_api,
    batch,
    paypal_api,
    send,
    use_provider_classes,
)
from tests.affiliate.support import (
    add_commission,
    assert_affiliate_invariants,
    browser,
    ids,
    make_affiliate,
    refund_order,
    run_admin_action,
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
    return request_payout(affiliate, method="paypal")


def _sent_ids(api):
    return [call.body["sender_batch_header"]["sender_batch_id"] for call in api.sent(*PAYPAL_SEND)]


def _held_with_commissions(payout, earned):
    assert (payout.status, payout.held_for_review) == ("processing", True)
    assert "did not confirm this payout" in payout.internal_notes
    assert ids(payout.commissions.all()) == ids(earned)
    assert available_for_payout(payout.affiliate) == Decimal("0.00")


# ---------------------------------------------------------------------------
# Sent again unchanged
# ---------------------------------------------------------------------------


def test_a_payout_sent_before_goes_out_again_unchanged_after_a_refund(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    def answer(method, path, body, params):
        if len(api.sent(*PAYPAL_SEND)) == 1:
            # While the first answer is lost, an order is refunded
            refund_order(earned[1].order)
            raise requests.ConnectionError("connection reset")
        return 201, batch("B1PAYPAL")

    api = paypal_api(monkeypatch, answer)

    send(payout, paypal_account)

    amounts = [call.body["items"][0]["amount"]["value"] for call in api.sent(*PAYPAL_SEND)]
    assert amounts == ["60.00", "60.00"]
    assert len(set(_sent_ids(api))) == 1
    assert (payout.status, payout.amount) == ("processing", Decimal("60.00"))
    # The refunded commission stays with the payout the provider may pay
    assert ids(payout.commissions.all()) == ids(earned)
    assert Commission.objects.get(pk=earned[1].pk).status == "rejected"
    assert "dropped" not in payout.internal_notes
    assert_affiliate_invariants(affiliate, conserved=False)


def test_reconciling_never_raises_a_payouts_amount(affiliate, earned):
    from affiliate.services.payouts import reconcile_payout

    # A payout for less than the commissions linked to it
    payout = Payout.objects.create(affiliate=affiliate, amount=Decimal("45.00"), method="paypal")
    payout.commissions.set(earned)

    assert reconcile_payout(payout, source="Before sending") == Decimal("40.00")

    payout.refresh_from_db()
    # 30.00 and 10.00 fit within 45.00, oldest first; the 20.00 goes back
    assert ids(payout.commissions.all()) == {earned[0].pk, earned[2].pk}
    assert payout.amount == Decimal("40.00")
    assert "given back" in payout.internal_notes
    assert available_for_payout(affiliate) == Decimal("20.00")
    assert_affiliate_invariants(affiliate)


def test_a_payout_none_of_whose_commissions_fit_its_amount_is_not_sent(
    monkeypatch, affiliate, earned, paypal_account
):
    payout = Payout.objects.create(affiliate=affiliate, amount=Decimal("5.00"), method="paypal")
    payout.commissions.set([earned[0]])
    api = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))

    result = send(payout, paypal_account)

    assert result["success"] is False
    assert api.calls == []
    assert (payout.status, payout.amount) == ("pending", Decimal("5.00"))
    assert "none fits within that amount" in payout.internal_notes


# ---------------------------------------------------------------------------
# After a first send, nothing fails the payout
# ---------------------------------------------------------------------------


def test_a_sign_in_failure_after_a_first_send_holds_the_payout_instead_of_failing_it(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    sign_ins = []

    def sign_in():
        sign_ins.append(1)
        if len(sign_ins) == 1:
            return 200, {"access_token": "token", "expires_in": 3600}
        return 401, {"error": "invalid_client"}

    def answer(method, path, body, params):
        raise requests.Timeout("read timed out")

    api = paypal_api(monkeypatch, answer, sign_in=sign_in)

    result = send(payout, paypal_account)

    assert len(api.sent(*PAYPAL_SEND)) == 1
    assert len(sign_ins) == tasks.process_payout.max_retries + 1
    assert result["held"] is True
    _held_with_commissions(payout, earned)
    assert payout.notes == ""


def test_a_sign_in_failure_before_anything_was_sent_fails_the_payout(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    api = paypal_api(
        monkeypatch, lambda *call: (201, batch("B1PAYPAL")), sign_in=(401, {"error": "invalid"})
    )

    send(payout, paypal_account)

    assert api.calls == []
    assert payout.status == "failed"
    assert payout.commissions.count() == 0
    assert available_for_payout(affiliate) == Decimal("60.00")
    assert_affiliate_invariants(affiliate)


def test_a_provider_account_switched_off_after_a_first_send_holds_the_payout(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    def answer(method, path, body, params):
        # Staff switch the account off while the first answer is lost
        type(paypal_account).objects.filter(pk=paypal_account.pk).update(is_active=False)
        raise requests.ConnectionError("connection reset")

    api = paypal_api(monkeypatch, answer)

    send(payout, paypal_account)

    assert len(api.sent(*PAYPAL_SEND)) == 1
    _held_with_commissions(payout, earned)


# ---------------------------------------------------------------------------
# Whose failures are believed
# ---------------------------------------------------------------------------


class RefusingComponent(PayPalPayoutProvider):
    """An installed provider component that reports a failure, without promising it is definite."""

    REPORTS_DEFINITE_FAILURES = False

    def create_payout(self, request):
        return PayoutResult(success=False, status=PayoutStatus.FAILED, message="Gateway timeout")


def test_a_failure_from_a_provider_that_may_have_taken_the_payout_holds_it(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    use_provider_classes(monkeypatch, {**BUILT_IN, "paypal": RefusingComponent})

    result = send(payout, paypal_account)

    assert result["held"] is True
    _held_with_commissions(payout, earned)
    assert "Gateway timeout" in payout.internal_notes


def test_a_refusal_from_a_provider_whose_failures_are_definite_fails_the_payout(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    assert PayPalPayoutProvider.REPORTS_DEFINITE_FAILURES is True
    paypal_api(monkeypatch, lambda *call: (422, {"message": "Receiver is unregistered"}))

    send(payout, paypal_account)

    assert (payout.status, payout.held_for_review) == ("failed", False)
    assert payout.commissions.count() == 0


# ---------------------------------------------------------------------------
# Airwallex: only its own transfer
# ---------------------------------------------------------------------------


@pytest.fixture
def bank_payout(program):
    affiliate = make_affiliate(
        "bank-partner",
        program,
        payment_method="bank_transfer",
        bank_account_holder="Pat Partner",
        bank_account_number="31926819",
        bank_country="GB",
    )
    add_commission(affiliate, program, "25.00", days_ago=5)
    return request_payout(affiliate, method="bank_transfer")


@pytest.mark.parametrize(
    "listed",
    [
        pytest.param([{"id": "OTHER-1", "status": "SENT"}], id="no-request-id"),
        pytest.param(
            [{"id": "OTHER-2", "request_id": "SPWIG-PAYOUT-1-other", "status": "SENT"}],
            id="another-request-id",
        ),
    ],
)
def test_airwallex_never_takes_another_transfer_for_this_payout(
    monkeypatch, bank_payout, airwallex_account, listed
):
    def answer(method, path, body, params):
        if (method, path) == ("GET", "/transfers"):
            return 200, {"items": listed}
        if (method, path) == ("POST", "/beneficiaries/create"):
            return 201, {"id": "BEN-1"}
        if (method, path) == AIRWALLEX_SEND:
            return 201, {"id": "OWN-1", "status": "NEW"}
        raise AssertionError(f"unexpected call {method} {path}")

    api = airwallex_api(monkeypatch, answer)

    send(bank_payout, airwallex_account)

    assert len(api.sent(*AIRWALLEX_SEND)) == 1
    assert (bank_payout.status, bank_payout.provider_reference) == ("processing", "OWN-1")


# ---------------------------------------------------------------------------
# Several at once
# ---------------------------------------------------------------------------


def test_sending_several_payouts_queues_each_to_be_sent_on_its_own(
    monkeypatch, affiliate, program, earned, paypal_account, no_background_work
):
    other = make_affiliate("other-partner", program)
    add_commission(other, program, "15.00", days_ago=3)
    payouts = [request_payout(affiliate, method="paypal"), request_payout(other, method="paypal")]
    api = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))
    no_background_work.reset_mock()

    tasks.process_batch_payouts.apply(args=[[p.pk for p in payouts], paypal_account.pk]).get()

    # Nothing sent by the batch itself: one send task per payout
    assert api.calls == []
    queued = [call.args[0] for call in no_background_work.call_args_list]
    assert [tuple(args) for args in queued] == [(p.pk, paypal_account.pk) for p in payouts]
    assert {p.status for p in Payout.objects.filter(pk__in=[p.pk for p in payouts])} == {"pending"}


# ---------------------------------------------------------------------------
# Cancelled while being sent
# ---------------------------------------------------------------------------


def test_a_payout_staff_cancel_while_it_is_being_sent_is_not_sent(
    monkeypatch, owner, affiliate, earned, payout, paypal_account
):
    api = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))
    choose = tasks._get_provider_for_affiliate

    def staff_cancel_meanwhile(affiliate):
        # Claimed, but not yet given its reference: staff may still cancel it
        response = run_admin_action(browser(owner), "payout", "cancel_payouts", [payout])
        assert response.status_code == 200
        return choose(affiliate)

    monkeypatch.setattr(tasks, "_get_provider_for_affiliate", staff_cancel_meanwhile)

    result = send(payout)

    assert result["success"] is False
    assert api.calls == []
    assert (payout.status, payout.provider_request_id) == ("cancelled", "")
    assert payout.commissions.count() == 0
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}
    assert available_for_payout(affiliate) == Decimal("60.00")
    assert_affiliate_invariants(affiliate)


def test_a_payout_cancelled_while_its_answer_is_lost_is_not_sent_again_or_revived(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    def answer(method, path, body, params):
        # The provider reports it cancelled while the answer to sending it is lost
        Payout.objects.get(pk=payout.pk).cancel(notes="Cancelled by the provider")
        raise requests.ConnectionError("connection reset")

    api = paypal_api(monkeypatch, answer)

    send(payout, paypal_account)

    assert len(api.sent(*PAYPAL_SEND)) == 1
    assert payout.status == "cancelled"
    assert payout.commissions.count() == 0
    assert available_for_payout(affiliate) == Decimal("60.00")
    assert_affiliate_invariants(affiliate)
