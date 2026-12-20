"""A provider that reports a payout paid after it had failed or been cancelled, and held payouts.

Failing or cancelling a payout gave its commissions back, and a later payout may
have taken them. Completing the first payout then would leave the affiliate paid
twice for the same commissions, so it is not completed: it is held for staff to
check, with every payout that took its commissions, and takes back the ones no
other payout took, so nothing can ask for them meanwhile. A held payout is not
sent, and what a provider reports about it is noted without changing it: only
staff complete, fail or cancel a held payout.
"""

from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command
from django.urls import reverse

from affiliate.models import Commission, Payout
from affiliate.services.payouts import (
    available_for_payout,
    hold_payout_for_review,
    request_payout,
)
from payout_providers import tasks
from tests.affiliate.providers import PAYPAL_SEND, batch, paypal_api, send
from tests.affiliate.support import (
    add_commission,
    admin_messages,
    ask_for_payout,
    assert_affiliate_invariants,
    browser,
    ids,
    run_admin_action,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def earned(affiliate, program):
    return [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
    ]


@pytest.fixture
def provider(monkeypatch):
    """PayPal, whose report on each batch the test sets in ``provider.status``."""
    status = {}

    def answer(method, path, body, params):
        if (method, path) == PAYPAL_SEND:
            batch_id = f"B{len(status) + 1}PAYPAL"
            status[batch_id] = "PENDING"
            return 201, batch(batch_id)
        batch_id = path.rsplit("/", 1)[-1]
        # A batch of one payout: its item says what happened to the money
        return 200, batch(batch_id, status[batch_id], item_status=status[batch_id])

    api = paypal_api(monkeypatch, answer)
    api.status = status
    return api


def _sync(payout):
    tasks.sync_payout_status.apply(args=[payout.pk]).get()
    payout.refresh_from_db()


@pytest.fixture
def failed_then_asked_again(affiliate, earned, provider, paypal_account):
    """The first payout was sent, reported failed, and its commissions asked for again."""
    first = request_payout(affiliate, method="paypal")
    send(first, paypal_account)
    provider.status[first.provider_reference] = "DENIED"
    _sync(first)
    assert (first.status, first.commissions.count()) == ("failed", 0)
    assert first.released_commission_ids == sorted(ids(earned))

    again = ask_for_payout(affiliate.user)
    assert again.status_code == 201
    second = Payout.objects.get(pk=again.json()["id"])
    assert ids(second.commissions.all()) == ids(earned)
    return first, second


def test_a_failed_payout_reported_paid_later_is_held_with_the_payout_that_took_its_commissions(
    affiliate, earned, provider, failed_then_asked_again
):
    first, second = failed_then_asked_again

    provider.status[first.provider_reference] = "SUCCESS"
    _sync(first)

    second.refresh_from_db()
    assert (first.status, first.held_for_review) == ("failed", True)
    assert (second.status, second.held_for_review) == ("pending", True)
    assert "reports this payout paid" in first.internal_notes
    assert f"payout #{first.pk} gave back" in second.internal_notes
    # Not paid twice over: the commissions are still only the second payout's, unpaid
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}
    assert ids(second.commissions.all()) == ids(earned)


def test_a_payout_held_with_a_late_paid_one_is_not_sent(
    affiliate, earned, provider, failed_then_asked_again, paypal_account
):
    first, second = failed_then_asked_again
    provider.status[first.provider_reference] = "SUCCESS"
    _sync(first)
    sends_before = len(provider.sent(*PAYPAL_SEND))

    result = send(second, paypal_account)

    assert result["success"] is False
    assert len(provider.sent(*PAYPAL_SEND)) == sends_before
    assert (second.status, second.held_for_review) == ("pending", True)


def test_a_cancelled_payout_reported_paid_later_holds_a_payout_already_sent(
    owner, affiliate, earned, provider, paypal_account
):
    first = request_payout(affiliate, method="paypal")
    run_admin_action(browser(owner), "payout", "cancel_payouts", [first])
    second = request_payout(affiliate, method="paypal")
    send(second, paypal_account)
    assert second.status == "processing"

    # What a provider's message that the first payout was paid does
    assert first.mark_as_completed(provider_reference="LATE1") is False

    first.refresh_from_db()
    second.refresh_from_db()
    assert (first.status, first.held_for_review) == ("cancelled", True)
    assert (second.status, second.held_for_review) == ("processing", True)
    assert first.commissions.count() == 0
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}


def test_a_late_paid_report_repeated_changes_nothing_more(
    affiliate, earned, provider, failed_then_asked_again
):
    first, second = failed_then_asked_again
    provider.status[first.provider_reference] = "SUCCESS"
    _sync(first)

    _sync(first)

    second.refresh_from_db()
    assert (first.status, first.held_for_review) == ("failed", True)
    assert (second.status, second.held_for_review) == ("pending", True)
    assert ids(second.commissions.all()) == ids(earned)
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}


@pytest.fixture
def paid_after_failing(affiliate, earned, provider, paypal_account):
    """A payout sent, reported failed, then reported paid; nothing asked for its commissions meanwhile."""
    first = request_payout(affiliate, method="paypal")
    send(first, paypal_account)
    provider.status[first.provider_reference] = "DENIED"
    _sync(first)
    assert available_for_payout(affiliate) == Decimal("50.00")
    provider.status[first.provider_reference] = "SUCCESS"
    _sync(first)
    return first


def test_a_payout_reported_paid_after_failing_takes_its_commissions_back(
    affiliate, earned, paid_after_failing
):
    first = paid_after_failing

    assert (first.status, first.held_for_review) == ("failed", True)
    assert ids(first.commissions.all()) == ids(earned)
    # Not paid until staff say so
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_money_a_payout_was_reported_paid_late_cannot_be_asked_for_again(
    owner, affiliate, earned, provider, paid_after_failing
):
    sends_before = len(provider.sent(*PAYPAL_SEND))

    asked = ask_for_payout(affiliate.user)
    call_command("generate_payouts", "--min-amount", "1", stdout=StringIO())
    rejected = run_admin_action(browser(owner), "commission", "reject_commissions", earned)

    assert asked.status_code == 400
    assert Payout.objects.count() == 1
    assert len(provider.sent(*PAYPAL_SEND)) == sends_before
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}
    assert any("left as they are" in message for message in admin_messages(rejected))


def test_a_payout_reported_paid_late_takes_back_only_what_no_other_payout_took(
    affiliate, earned, provider, paypal_account
):
    first = request_payout(affiliate, method="paypal")
    send(first, paypal_account)
    provider.status[first.provider_reference] = "DENIED"
    _sync(first)
    second = request_payout(affiliate, method="paypal", amount=Decimal("30.00"))
    assert ids(second.commissions.all()) == {earned[0].pk}

    provider.status[first.provider_reference] = "SUCCESS"
    _sync(first)

    second.refresh_from_db()
    assert ids(first.commissions.all()) == {earned[1].pk}
    assert ids(second.commissions.all()) == {earned[0].pk}
    assert (first.held_for_review, second.held_for_review) == (True, True)
    assert available_for_payout(affiliate) == Decimal("0.00")


# ---------------------------------------------------------------------------
# Provider reports about a held payout
# ---------------------------------------------------------------------------


@pytest.fixture
def held(affiliate, earned, provider, paypal_account):
    """A payout the provider has under a reference, held for staff to check."""
    payout = request_payout(affiliate, method="paypal")
    send(payout, paypal_account)
    assert hold_payout_for_review(payout, "Staff asked to check it") is True
    payout.refresh_from_db()
    return payout


@pytest.mark.parametrize("report", ["SUCCESS", "DENIED", "CANCELED", "RETURNED"])
def test_what_a_provider_reports_about_a_held_payout_is_noted_and_changes_nothing(
    affiliate, earned, provider, held, report
):
    provider.status[held.provider_reference] = report

    _sync(held)

    assert (held.status, held.held_for_review) == ("processing", True)
    assert ids(held.commissions.all()) == ids(earned)
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}
    assert "While held for review" in held.internal_notes
    assert held.provider_response["batch_header"]["batch_status"] == report
    assert available_for_payout(affiliate) == Decimal("0.00")


@pytest.mark.parametrize("method", ["mark_as_completed", "mark_as_failed", "cancel"])
def test_only_staff_complete_fail_or_cancel_a_held_payout(affiliate, earned, held, method):
    assert getattr(held, method)() is False

    held.refresh_from_db()
    assert (held.status, held.held_for_review) == ("processing", True)
    assert ids(held.commissions.all()) == ids(earned)

    assert getattr(held, method)(by_staff=True) is True

    held.refresh_from_db()
    assert held.held_for_review is False
    assert held.status != "processing"
    assert_affiliate_invariants(affiliate)


def test_staff_complete_a_held_payout_after_checking_with_the_provider(
    owner, affiliate, earned, provider, held
):
    provider.status[held.provider_reference] = "SUCCESS"
    _sync(held)

    run_admin_action(browser(owner), "payout", "mark_as_completed", [held])

    held.refresh_from_db()
    assert (held.status, held.held_for_review) == ("completed", False)
    assert set(held.commissions.values_list("status", flat=True)) == {"paid"}
    assert_affiliate_invariants(affiliate)


def test_staff_complete_a_payout_reported_paid_late_and_its_commissions_are_paid(
    owner, affiliate, earned, paid_after_failing
):
    first = paid_after_failing

    run_admin_action(browser(owner), "payout", "mark_as_completed", [first])

    first.refresh_from_db()
    assert (first.status, first.held_for_review) == ("completed", False)
    assert set(first.commissions.values_list("status", flat=True)) == {"paid"}
    assert available_for_payout(affiliate) == Decimal("0.00")
    assert_affiliate_invariants(affiliate)


def test_staff_who_find_a_late_paid_report_wrong_fail_the_payout_and_free_its_commissions(
    owner, affiliate, earned, paid_after_failing
):
    first = paid_after_failing

    run_admin_action(browser(owner), "payout", "mark_as_failed", [first])

    first.refresh_from_db()
    assert (first.status, first.held_for_review) == ("failed", False)
    assert first.commissions.count() == 0
    assert available_for_payout(affiliate) == Decimal("50.00")
    assert_affiliate_invariants(affiliate)


def test_staff_see_the_payouts_held_for_them_to_check(
    owner, affiliate, earned, provider, failed_then_asked_again
):
    first, second = failed_then_asked_again
    provider.status[first.provider_reference] = "SUCCESS"
    _sync(first)
    client = browser(owner)

    page = client.get(reverse("admin:affiliate_payout_changelist"))
    listed = client.get(
        reverse("affiliate:filter_payouts"),
        {"status": "needs_check"},
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    ).json()

    assert page.context["needs_check_count"] == 2
    assert "Needs checking with provider" in page.content.decode()
    assert listed["count"] == 2
    assert f"#{first.pk}" in listed["html"] and f"#{second.pk}" in listed["html"]


def test_cancelling_a_payout_that_took_a_late_paid_ones_commissions_gives_them_back_to_it(
    owner, affiliate, earned, provider, failed_then_asked_again
):
    first, second = failed_then_asked_again
    provider.status[first.provider_reference] = "SUCCESS"
    _sync(first)

    run_admin_action(browser(owner), "payout", "cancel_payouts", [second])

    first.refresh_from_db()
    second.refresh_from_db()
    assert (second.status, second.held_for_review) == ("cancelled", False)
    assert second.commissions.count() == 0
    # Not to the balance: the first payout, reported paid, may have paid them
    assert ids(first.commissions.all()) == ids(earned)
    assert f"came back to it from payout #{second.pk}" in first.internal_notes
    assert available_for_payout(affiliate) == Decimal("0.00")
    assert ask_for_payout(affiliate.user).status_code == 400
