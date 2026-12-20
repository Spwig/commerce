"""Two database connections working on one affiliate's money at the same moment.

Requesting a payout, approving or rejecting a commission, and sending a payout
all take the affiliate's row lock first. Whichever comes second waits, then
sees what the first did: a commission is never rejected while a payout holds it,
and a payout is never sent twice.

Each test makes the first connection hold the lock a moment, so the second
really does arrive while it is held.
"""

import threading
import time
from decimal import Decimal

import pytest
from django.db import connection

from affiliate.models import Commission, Payout
from affiliate.services import payouts
from affiliate.services.payouts import (
    PayoutRequestError,
    approve_commission,
    reject_commission,
    request_payout,
)
from payout_providers import tasks
from tests.affiliate.providers import PAYPAL_SEND, batch, paypal_api
from tests.affiliate.support import add_commission, assert_affiliate_invariants, ids

pytestmark = [
    pytest.mark.django_db(transaction=True),  # for the other connection to see
    pytest.mark.usefixtures("no_background_work"),
]

HOLD_SECONDS = 0.5


@pytest.fixture
def first_holds_the_lock(monkeypatch):
    """Make the thread named "first" keep the affiliate's lock a moment; returns an event set while it does."""
    holding = threading.Event()
    lock = payouts._lock_affiliate

    def lock_and_linger(affiliate_id):
        locked = lock(affiliate_id)
        if threading.current_thread().name == "first" and not holding.is_set():
            holding.set()
            time.sleep(HOLD_SECONDS)
        return locked

    monkeypatch.setattr(payouts, "_lock_affiliate", lock_and_linger)
    return holding


def _first_then_second(first, second, holding):
    """Run ``first``, and ``second`` once ``first`` holds the lock, each on its own connection."""
    results, errors = {}, []

    def run(name, function):
        try:
            if name == "second":
                assert holding.wait(timeout=30)
            results[name] = function()
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    threads = [
        threading.Thread(target=run, args=(name, function), name=name)
        for name, function in (("first", first), ("second", second))
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == []
    return results["first"], results["second"]


def _ask(affiliate):
    def ask():
        try:
            return request_payout(affiliate, method="paypal")
        except PayoutRequestError:
            return None

    return ask


# ---------------------------------------------------------------------------
# Approving or rejecting while a payout is requested
# ---------------------------------------------------------------------------


def test_a_commission_approved_while_a_payout_is_requested_waits_for_the_next_payout(
    affiliate, program, first_holds_the_lock
):
    paid_now = add_commission(affiliate, program, "30.00", days_ago=10)
    waiting = add_commission(affiliate, program, "20.00", days_ago=5, status="pending")

    payout, approved = _first_then_second(
        _ask(affiliate), lambda: approve_commission(waiting.pk), first_holds_the_lock
    )

    assert approved is True
    assert ids(payout.commissions.all()) == {paid_now.pk}
    assert Commission.objects.get(pk=waiting.pk).status == "approved"
    assert payouts.available_for_payout(affiliate) == Decimal("20.00")
    assert_affiliate_invariants(affiliate)


def test_a_payout_requested_while_a_commission_is_approved_includes_it(
    affiliate, program, first_holds_the_lock
):
    add_commission(affiliate, program, "30.00", days_ago=10)
    waiting = add_commission(affiliate, program, "20.00", days_ago=5, status="pending")

    approved, payout = _first_then_second(
        lambda: approve_commission(waiting.pk), _ask(affiliate), first_holds_the_lock
    )

    assert approved is True
    assert payout.amount == Decimal("50.00")
    assert waiting.pk in ids(payout.commissions.all())
    assert_affiliate_invariants(affiliate)


def test_a_commission_rejected_while_a_payout_takes_it_stays_with_the_payout(
    affiliate, program, first_holds_the_lock
):
    commission = add_commission(affiliate, program, "30.00", days_ago=10)

    payout, rejected = _first_then_second(
        _ask(affiliate), lambda: reject_commission(commission.pk), first_holds_the_lock
    )

    assert rejected is False
    assert ids(payout.commissions.all()) == {commission.pk}
    assert Commission.objects.get(pk=commission.pk).status == "approved"
    assert_affiliate_invariants(affiliate)


def test_a_payout_requested_while_its_only_commission_is_rejected_is_refused(
    affiliate, program, first_holds_the_lock
):
    commission = add_commission(affiliate, program, "30.00", days_ago=10)

    rejected, payout = _first_then_second(
        lambda: reject_commission(commission.pk), _ask(affiliate), first_holds_the_lock
    )

    assert (rejected, payout) == (True, None)
    assert not Payout.objects.exists()
    assert Commission.objects.get(pk=commission.pk).status == "rejected"
    assert_affiliate_invariants(affiliate)


def test_two_payouts_requested_at_once_never_share_a_commission(
    affiliate, program, first_holds_the_lock
):
    add_commission(affiliate, program, "30.00", days_ago=10)
    add_commission(affiliate, program, "20.00", days_ago=5)

    first, second = _first_then_second(_ask(affiliate), _ask(affiliate), first_holds_the_lock)

    assert first.amount == Decimal("50.00")
    assert second is None
    assert Payout.objects.count() == 1
    assert_affiliate_invariants(affiliate)


# ---------------------------------------------------------------------------
# Two workers sending the same payout
# ---------------------------------------------------------------------------


@pytest.fixture
def payout(affiliate, program):
    add_commission(affiliate, program, "30.00", days_ago=10)
    add_commission(affiliate, program, "20.00", days_ago=5)
    return request_payout(affiliate, method="paypal")


def _send_task(payout, account):
    return lambda: tasks.process_payout.apply(args=[payout.pk, account.pk]).get()


def test_two_workers_sending_the_same_payout_at_once_send_it_once(
    monkeypatch, affiliate, payout, paypal_account, first_holds_the_lock
):
    api = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))

    first, second = _first_then_second(
        _send_task(payout, paypal_account),
        _send_task(payout, paypal_account),
        first_holds_the_lock,
    )

    assert len(api.sent(*PAYPAL_SEND)) == 1
    assert (first["success"], second["success"]) == (True, False)
    payout.refresh_from_db()
    assert (payout.status, payout.provider_reference) == ("processing", "B1PAYPAL")
    assert_affiliate_invariants(affiliate)


def test_a_worker_arriving_while_the_payout_is_with_the_provider_does_not_send_it_again(
    monkeypatch, affiliate, payout, paypal_account
):
    sending = threading.Event()

    def answer(method, path, body, params):
        sending.set()
        time.sleep(HOLD_SECONDS)  # waiting for PayPal to answer
        return 201, batch("B1PAYPAL")

    api = paypal_api(monkeypatch, answer)

    first, second = _first_then_second(
        _send_task(payout, paypal_account), _send_task(payout, paypal_account), sending
    )

    assert len(api.sent(*PAYPAL_SEND)) == 1
    assert (first["success"], second["success"]) == (True, False)
    payout.refresh_from_db()
    assert payout.status == "processing"
