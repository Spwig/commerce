"""A payout that fails or is cancelled gives its commissions back.

They become approved again and can go into a later payout, unless their order
was refunded meanwhile: those are rejected. This holds for payouts an affiliate
asked for and for payouts made by generate_payouts, which marks commissions
paid as it creates the payout.
"""

from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command

from affiliate.models import Commission, Payout
from affiliate.services.payouts import available_for_payout, request_payout
from tests.affiliate.support import (
    add_commission,
    ask_for_payout,
    assert_affiliate_invariants,
    ids,
    refund_order,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _fail(payout):
    return payout.mark_as_failed(notes="The bank returned it")


def _cancel(payout):
    return payout.cancel(notes="Cancelled by the store")


ENDINGS = [
    pytest.param(_fail, "failed", id="failed"),
    pytest.param(_cancel, "cancelled", id="cancelled"),
]


@pytest.fixture
def earned(affiliate, program):
    """60.00 in three approved commissions: 30.00, 20.00 and 10.00, oldest first."""
    return [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
        add_commission(affiliate, program, "10.00", days_ago=10),
    ]


def _generate_payouts():
    out = StringIO()
    call_command("generate_payouts", "--min-amount", "1", stdout=out)
    return out.getvalue()


@pytest.mark.parametrize(("end", "status"), ENDINGS)
def test_a_requested_payout_that_ends_unpaid_gives_its_commissions_back(
    affiliate, earned, end, status
):
    ask_for_payout(affiliate.user)
    payout = Payout.objects.get()

    assert end(payout) is True

    payout.refresh_from_db()
    assert payout.status == status
    assert payout.commissions.count() == 0
    # The payout keeps what it was for, and the record of what went back
    assert payout.amount == Decimal("60.00")
    assert "went back to the affiliate's balance" in payout.internal_notes
    assert all(f"#{c.pk}" in payout.internal_notes for c in earned)
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}
    assert available_for_payout(affiliate) == Decimal("60.00")
    assert_affiliate_invariants(affiliate)

    again = ask_for_payout(affiliate.user)
    assert again.status_code == 201, again.content
    assert ids(Payout.objects.get(pk=again.json()["id"]).commissions.all()) == ids(earned)


@pytest.mark.parametrize(("end", "status"), ENDINGS)
def test_a_generated_payout_that_ends_unpaid_makes_its_commissions_payable_again(
    affiliate, earned, end, status
):
    _generate_payouts()
    payout = Payout.objects.get()
    assert payout.amount == Decimal("60.00")
    assert ids(payout.commissions.all()) == ids(earned)
    assert set(payout.commissions.values_list("status", flat=True)) == {"paid"}

    end(payout)

    payout.refresh_from_db()
    assert (payout.status, payout.commissions.count()) == (status, 0)
    released = Commission.objects.filter(pk__in=ids(earned))
    assert set(released.values_list("status", flat=True)) == {"approved"}
    assert set(released.values_list("paid_at", flat=True)) == {None}
    assert available_for_payout(affiliate) == Decimal("60.00")
    assert_affiliate_invariants(affiliate)


@pytest.mark.parametrize(("end", "status"), ENDINGS)
def test_giving_commissions_back_rejects_those_whose_order_was_refunded(
    affiliate, earned, end, status
):
    _generate_payouts()
    payout = Payout.objects.get()
    refunded = earned[0]
    refund_order(refunded.order)
    # The refund leaves a commission marked paid alone...
    refunded.refresh_from_db()
    assert refunded.status == "paid"

    end(payout)

    # ...and giving it back does not make it payable again
    statuses = dict(Commission.objects.values_list("pk", "status"))
    assert statuses == {
        earned[0].pk: "rejected",
        earned[1].pk: "approved",
        earned[2].pk: "approved",
    }
    payout.refresh_from_db()
    assert "Rejected, as their order was refunded" in payout.internal_notes
    assert available_for_payout(affiliate) == Decimal("30.00")
    assert_affiliate_invariants(affiliate)


@pytest.mark.parametrize(("end", "status"), ENDINGS)
def test_a_commission_refunded_while_its_payout_waits_is_not_given_back_as_payable(
    affiliate, earned, end, status
):
    ask_for_payout(affiliate.user)
    payout = Payout.objects.get()
    refund_order(earned[1].order)

    end(payout)

    statuses = dict(Commission.objects.values_list("pk", "status"))
    assert statuses[earned[1].pk] == "rejected"
    assert available_for_payout(affiliate) == Decimal("40.00")
    assert_affiliate_invariants(affiliate)


def test_generated_payouts_take_only_commissions_no_other_payout_covers(affiliate, program, earned):
    requested = request_payout(affiliate, method="paypal", amount=Decimal("30.00"))
    assert ids(requested.commissions.all()) == {earned[0].pk}

    _generate_payouts()

    generated = Payout.objects.exclude(pk=requested.pk).get()
    assert generated.amount == Decimal("30.00")
    assert ids(generated.commissions.all()) == {earned[1].pk, earned[2].pk}
    assert_affiliate_invariants(affiliate, paid_when_completed=False)

    # Nothing is left for another run
    _generate_payouts()
    assert Payout.objects.count() == 2


def test_generate_payouts_leaves_affiliates_below_the_minimum_alone(affiliate, earned):
    out = StringIO()
    call_command("generate_payouts", "--min-amount", "100", stdout=out)

    assert not Payout.objects.exists()
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}


# ---------------------------------------------------------------------------
# A commission two payouts list
# ---------------------------------------------------------------------------


@pytest.fixture
def shared(affiliate, earned):
    """The 30.00 was paid by a completed payout, and an older admin edit linked it to a waiting one too."""
    paid = request_payout(affiliate, method="paypal", amount=Decimal("30.00"))
    paid.mark_as_completed()
    waiting = request_payout(affiliate, method="paypal")
    waiting.commissions.add(earned[0])
    return paid, waiting


@pytest.mark.parametrize(("end", "status"), ENDINGS)
def test_giving_commissions_back_leaves_one_another_payout_paid_alone(
    affiliate, earned, shared, end, status
):
    paid, waiting = shared

    end(waiting)

    statuses = dict(Commission.objects.values_list("pk", "status"))
    assert statuses == {
        earned[0].pk: "paid",
        earned[1].pk: "approved",
        earned[2].pk: "approved",
    }
    assert ids(paid.commissions.all()) == {earned[0].pk}
    assert available_for_payout(affiliate) == Decimal("30.00")


def test_a_refund_leaves_a_commission_another_payout_paid_marked_paid(affiliate, earned, shared):
    from affiliate.services.payouts import reconcile_payout

    paid, waiting = shared
    refund_order(earned[0].order)

    assert reconcile_payout(waiting, source="Before sending") == Decimal("30.00")

    assert ids(waiting.commissions.all()) == {earned[1].pk, earned[2].pk}
    assert Commission.objects.get(pk=earned[0].pk).status == "paid"
    assert ids(paid.commissions.all()) == {earned[0].pk}


def test_a_waiting_payout_never_pays_again_for_a_commission_another_payout_paid(
    affiliate, earned, shared
):
    from affiliate.services.payouts import reconcile_payout

    paid, waiting = shared
    Payout.objects.filter(pk=waiting.pk).update(amount=Decimal("60.00"))

    amount = reconcile_payout(waiting, source="Before sending")

    assert amount == Decimal("30.00")
    assert earned[0].pk not in ids(waiting.commissions.all())
