"""An affiliate asks for a payout of the approved commissions they have earned.

A payout pays for whole commissions, oldest first, up to the amount asked for,
and is for what they come to. A commission belongs to one payout at a time; once
that payout is completed the commission is paid and cannot be asked for again.
"""

from decimal import Decimal

import pytest
from django.urls import reverse

from affiliate.models import Commission, Payout
from affiliate.services.payouts import available_for_payout
from tests.affiliate.support import (
    add_commission,
    ask_for_payout,
    assert_affiliate_invariants,
    browser,
    ids,
    paid_out,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def earned(affiliate, program):
    """60.00 earned in three approved commissions, inserted out of age order.

    Oldest first they are 30.00, 20.00, 10.00.
    """
    newest = add_commission(affiliate, program, "10.00", days_ago=10)
    oldest = add_commission(affiliate, program, "30.00", days_ago=30)
    middle = add_commission(affiliate, program, "20.00", days_ago=20)
    return oldest, middle, newest


def test_a_payout_is_for_whole_commissions_oldest_first_up_to_the_amount_asked_for(
    affiliate, earned
):
    oldest, middle, newest = earned

    response = ask_for_payout(affiliate.user, "45.00")

    assert response.status_code == 201, response.content
    body = response.json()
    # 30.00 fits, 20.00 would make 50.00, 10.00 still fits: 40.00.
    assert (Decimal(body["amount"]), Decimal(body["requested_amount"])) == (
        Decimal("40.00"),
        Decimal("45.00"),
    )
    assert body["commission_count"] == 2
    payout = Payout.objects.get()
    assert (payout.amount, payout.status, payout.affiliate) == (
        Decimal("40.00"),
        "pending",
        affiliate,
    )
    assert ids(payout.commissions.all()) == {oldest.pk, newest.pk}
    # Paid only when the payout is completed
    assert set(payout.commissions.values_list("status", flat=True)) == {"approved"}
    assert available_for_payout(affiliate) == Decimal("20.00")
    assert_affiliate_invariants(affiliate)


def test_of_equal_commissions_the_oldest_are_paid_first(affiliate, program):
    recent = add_commission(affiliate, program, "25.00", days_ago=5)
    oldest = add_commission(affiliate, program, "25.00", days_ago=15)
    older = add_commission(affiliate, program, "25.00", days_ago=10)

    response = ask_for_payout(affiliate.user, "50.00")

    assert response.status_code == 201, response.content
    assert ids(Payout.objects.get().commissions.all()) == {oldest.pk, older.pk}
    assert recent.pk not in ids(Payout.objects.get().commissions.all())


def test_leaving_the_amount_out_asks_for_every_approved_commission(affiliate, program, earned):
    add_commission(affiliate, program, "99.00", days_ago=40, status="pending")
    add_commission(affiliate, program, "99.00", days_ago=40, status="rejected")

    response = ask_for_payout(affiliate.user)

    assert response.status_code == 201, response.content
    assert Decimal(response.json()["amount"]) == Decimal("60.00")
    assert response.json()["requested_amount"] is None
    assert ids(Payout.objects.get().commissions.all()) == ids(earned)


@pytest.mark.parametrize("amount", ["0", "0.00", "-10.00"])
def test_a_request_for_nothing_or_less_is_refused(affiliate, earned, amount):
    response = ask_for_payout(affiliate.user, amount)

    assert response.status_code == 400
    assert "amount" in response.json()
    assert not Payout.objects.exists()


def test_a_request_no_whole_commission_fits_in_is_refused(affiliate, earned):
    response = ask_for_payout(affiliate.user, "5.00")

    assert response.status_code == 400
    assert "No whole commission fits" in str(response.json())
    assert not Payout.objects.exists()


def test_a_request_below_the_minimum_payout_is_refused(affiliate, program, earned):
    program.minimum_payout = Decimal("50.00")
    program.save()

    # 30.00 + 10.00 fit within 45.00: below the minimum of 50.00
    refused = ask_for_payout(affiliate.user, "45.00")

    assert refused.status_code == 400
    assert "50.00" in str(refused.json())
    assert not Payout.objects.exists()

    accepted = ask_for_payout(affiliate.user)
    assert accepted.status_code == 201, accepted.content
    assert Payout.objects.get().amount == Decimal("60.00")


def test_commissions_in_a_payout_not_yet_paid_cannot_be_asked_for_again(affiliate, earned):
    assert ask_for_payout(affiliate.user).status_code == 201

    again = ask_for_payout(affiliate.user)
    again_with_amount = ask_for_payout(affiliate.user, "60.00")

    assert [again.status_code, again_with_amount.status_code] == [400, 400]
    assert Payout.objects.count() == 1
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_partial_requests_never_add_up_to_more_than_was_earned(affiliate, program):
    add_commission(affiliate, program, "60.00", days_ago=20)
    add_commission(affiliate, program, "20.00", days_ago=10)

    first = ask_for_payout(affiliate.user, "60.00")
    # Only 20.00 is left unclaimed, whatever is asked for
    second = ask_for_payout(affiliate.user, "80.00")
    third = ask_for_payout(affiliate.user, "10.00")

    assert [first.status_code, second.status_code, third.status_code] == [201, 201, 400]
    assert Decimal(first.json()["amount"]) == Decimal("60.00")
    assert Decimal(second.json()["amount"]) == Decimal("20.00")
    assert Decimal(second.json()["requested_amount"]) == Decimal("80.00")
    assert sum(Payout.objects.values_list("amount", flat=True)) == Decimal("80.00")
    assert_affiliate_invariants(affiliate)


def test_completing_a_payout_pays_its_commissions_and_they_cannot_be_asked_for_again(
    affiliate, earned
):
    ask_for_payout(affiliate.user)
    payout = Payout.objects.get()

    assert payout.mark_as_completed(reference="BANK-1") is True

    payout.refresh_from_db()
    assert (payout.status, payout.reference) == ("completed", "BANK-1")
    paid = Commission.objects.filter(pk__in=ids(earned))
    assert set(paid.values_list("status", flat=True)) == {"paid"}
    assert all(c.paid_at is not None for c in paid)
    assert available_for_payout(affiliate) == Decimal("0.00")

    again = ask_for_payout(affiliate.user, "60.00")
    assert again.status_code == 400
    assert Payout.objects.count() == 1
    assert paid_out(affiliate) == Decimal("60.00")
    assert_affiliate_invariants(affiliate)


def test_completing_a_payout_twice_changes_nothing_the_second_time(affiliate, earned):
    ask_for_payout(affiliate.user)
    payout = Payout.objects.get()
    payout.mark_as_completed()
    completed_at = Payout.objects.get().completed_at

    assert payout.mark_as_completed() is False
    assert Payout.objects.get().completed_at == completed_at


def test_a_completed_payout_cannot_be_failed_or_cancelled_to_free_its_commissions(
    affiliate, earned
):
    ask_for_payout(affiliate.user)
    payout = Payout.objects.get()
    payout.mark_as_completed()

    assert payout.mark_as_failed(notes="Too late") is False
    assert payout.cancel(notes="Too late") is False

    payout.refresh_from_db()
    assert payout.status == "completed"
    assert ids(payout.commissions.all()) == ids(earned)
    assert set(payout.commissions.values_list("status", flat=True)) == {"paid"}
    assert ask_for_payout(affiliate.user).status_code == 400


def test_the_payment_invariants_hold_as_payouts_complete_fail_and_are_asked_for_again(
    affiliate, program, earned
):
    oldest, middle, newest = earned

    ask_for_payout(affiliate.user, "30.00")
    first = Payout.objects.get()
    assert_affiliate_invariants(affiliate)

    first.mark_as_completed()
    assert_affiliate_invariants(affiliate)

    ask_for_payout(affiliate.user)
    second = Payout.objects.exclude(pk=first.pk).get()
    assert ids(second.commissions.all()) == {middle.pk, newest.pk}
    assert_affiliate_invariants(affiliate)

    second.mark_as_failed(notes="Account closed")
    assert available_for_payout(affiliate) == Decimal("30.00")
    assert_affiliate_invariants(affiliate)

    later = add_commission(affiliate, program, "5.00", days_ago=1)
    ask_for_payout(affiliate.user)
    third = Payout.objects.exclude(pk__in=[first.pk, second.pk]).get()
    assert ids(third.commissions.all()) == {middle.pk, newest.pk, later.pk}
    third.mark_as_completed()

    assert paid_out(affiliate) == Decimal("65.00")
    assert available_for_payout(affiliate) == Decimal("0.00")
    assert_affiliate_invariants(affiliate)


def test_the_portal_offers_only_what_can_still_be_asked_for(affiliate, earned):
    ask_for_payout(affiliate.user, "45.00")

    page = browser(affiliate.user).get(reverse("affiliate:payouts"))

    assert page.status_code == 200
    assert page.context["available_balance"] == Decimal("20.00")
    assert page.context["pending_payouts"] == Decimal("40.00")

    Payout.objects.get().mark_as_completed()
    page = browser(affiliate.user).get(reverse("affiliate:payouts"))

    assert page.context["available_balance"] == Decimal("20.00")
    assert page.context["total_paid"] == Decimal("40.00")
