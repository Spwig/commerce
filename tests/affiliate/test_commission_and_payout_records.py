"""Staff keep commissions and payouts true to what was paid.

A commission's amount never changes, and its status changes only through the
approve and reject actions (for commissions no payout covers) and through
payouts. A payout can be deleted only once cancelled or failed: before that it
holds its commissions or records money sent.
"""

from decimal import Decimal

import pytest
from django.urls import reverse

from affiliate.models import Commission, Payout
from affiliate.services.payouts import request_payout
from tests.affiliate.support import (
    add_commission,
    admin_messages,
    api_client,
    assert_affiliate_invariants,
    browser,
    form_data,
    ids,
    payouts_url,
    run_admin_action,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def earned(affiliate, program):
    return [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
    ]


# ---------------------------------------------------------------------------
# Commissions
# ---------------------------------------------------------------------------


def test_staff_cannot_change_a_commissions_amount_or_status(owner, affiliate, earned):
    client = browser(owner)
    commission = earned[0]
    url = reverse("admin:affiliate_commission_change", args=[commission.pk])
    data = form_data(client.get(url))

    saved = client.post(url, {**data, "amount": "999.00", "status": "paid", "notes": "Checked"})

    assert saved.status_code == 302
    commission.refresh_from_db()
    assert (commission.amount, commission.status, commission.notes) == (
        Decimal("30.00"),
        "approved",
        "Checked",
    )


def test_staff_cannot_mark_commissions_paid_without_a_payout(owner, affiliate, earned):
    client = browser(owner)

    page = client.get(reverse("admin:affiliate_commission_changelist"))
    response = run_admin_action(client, "commission", "mark_as_paid", earned)

    assert 'value="mark_as_paid"' not in page.content.decode()
    assert response.status_code == 200
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}


def test_a_commission_added_in_the_admin_starts_pending_or_approved(owner, affiliate, program):
    page = browser(owner).get(reverse("admin:affiliate_commission_add"))

    choices = [value for value, _label in page.context["adminform"].form.fields["status"].choices]
    assert set(choices) - {""} == {"pending", "approved"}


def test_rejecting_leaves_commissions_a_payout_holds_alone(owner, affiliate, earned):
    held = request_payout(affiliate, method="paypal", amount=Decimal("30.00"))

    response = run_admin_action(browser(owner), "commission", "reject_commissions", earned)

    statuses = dict(Commission.objects.values_list("pk", "status"))
    assert statuses == {earned[0].pk: "approved", earned[1].pk: "rejected"}
    assert ids(held.commissions.all()) == {earned[0].pk}
    assert any("left as they are" in message for message in admin_messages(response))
    assert_affiliate_invariants(affiliate)


def test_approving_leaves_commissions_a_payout_holds_alone(owner, affiliate, program, earned):
    pending = add_commission(affiliate, program, "5.00", days_ago=5, status="pending")
    payout = request_payout(affiliate, method="paypal")
    # A commission somehow pending again while its payout waits
    Commission.objects.filter(pk=earned[0].pk).update(status="pending")

    run_admin_action(browser(owner), "commission", "approve_commissions", [earned[0], pending])

    statuses = dict(Commission.objects.values_list("pk", "status"))
    assert (statuses[earned[0].pk], statuses[pending.pk]) == ("pending", "approved")
    assert earned[0].pk in ids(payout.commissions.all())


def test_commissions_cannot_be_edited_or_added_on_the_affiliates_page(owner, affiliate, earned):
    page = browser(owner).get(reverse("admin:affiliate_affiliate_change", args=[affiliate.pk]))

    html = page.content.decode()
    assert page.status_code == 200
    assert 'name="commissions-0-amount"' not in html
    assert 'name="commissions-0-status"' not in html


# ---------------------------------------------------------------------------
# Deleting payouts
# ---------------------------------------------------------------------------


@pytest.fixture
def payouts(affiliate, earned):
    """A pending payout of the 30.00, and a cancelled one that gave the 20.00 back."""
    pending = request_payout(affiliate, method="paypal", amount=Decimal("30.00"))
    cancelled = request_payout(affiliate, method="paypal")
    cancelled.cancel(notes="Not now")
    return pending, cancelled


@pytest.mark.parametrize("status", ["pending", "processing", "completed"])
def test_a_payout_not_cancelled_or_failed_cannot_be_deleted_through_the_api(
    marketing_manager, affiliate, payouts, status
):
    pending, cancelled = payouts
    Payout.objects.filter(pk=pending.pk).update(status=status)

    refused = api_client(marketing_manager).delete(payouts_url(pending))
    deleted = api_client(marketing_manager).delete(payouts_url(cancelled))

    assert (refused.status_code, deleted.status_code) == (409, 204)
    assert list(Payout.objects.values_list("pk", flat=True)) == [pending.pk]


def test_the_admin_deletes_selected_payouts_only_if_all_are_cancelled_or_failed(
    owner, affiliate, payouts
):
    pending, cancelled = payouts
    client = browser(owner)
    url = reverse("admin:affiliate_payout_changelist")

    refused = client.post(
        url,
        {
            "action": "delete_selected",
            "_selected_action": [pending.pk, cancelled.pk],
            "post": "yes",
        },
        follow=True,
    )

    assert Payout.objects.count() == 2
    assert any("Nothing was deleted" in message for message in admin_messages(refused))

    client.post(
        url, {"action": "delete_selected", "_selected_action": [cancelled.pk], "post": "yes"}
    )
    assert list(Payout.objects.values_list("pk", flat=True)) == [pending.pk]


def test_the_admin_delete_page_of_a_waiting_payout_is_refused(owner, affiliate, payouts):
    pending, cancelled = payouts
    client = browser(owner)

    refused = client.post(
        reverse("admin:affiliate_payout_delete", args=[pending.pk]), {"post": "yes"}
    )
    deleted = client.post(
        reverse("admin:affiliate_payout_delete", args=[cancelled.pk]), {"post": "yes"}
    )

    assert refused.status_code == 403
    assert deleted.status_code == 302
    assert list(Payout.objects.values_list("pk", flat=True)) == [pending.pk]
    assert_affiliate_invariants(affiliate)


def test_a_payout_held_for_review_cannot_be_deleted_until_staff_resolve_it(
    owner, marketing_manager, affiliate, earned
):
    payout = request_payout(affiliate, method="paypal")
    payout.mark_as_failed(notes="The bank returned it")
    # The provider then reports it paid after all
    assert payout.mark_as_completed(provider_reference="LATE1") is False
    payout.refresh_from_db()
    assert (payout.status, payout.held_for_review) == ("failed", True)
    client = browser(owner)
    changelist = reverse("admin:affiliate_payout_changelist")

    api = api_client(marketing_manager).delete(payouts_url(payout))
    page = client.post(reverse("admin:affiliate_payout_delete", args=[payout.pk]), {"post": "yes"})
    selected = client.post(
        changelist,
        {"action": "delete_selected", "_selected_action": [payout.pk], "post": "yes"},
        follow=True,
    )

    assert (api.status_code, page.status_code) == (409, 403)
    assert any("Nothing was deleted" in message for message in admin_messages(selected))
    assert Payout.objects.filter(pk=payout.pk).exists()
    assert ids(payout.commissions.all()) == ids(earned)

    # Staff decide it was not paid: failed for good, and then it can go
    run_admin_action(client, "payout", "mark_as_failed", [payout])
    assert api_client(marketing_manager).delete(payouts_url(payout)).status_code == 204


# ---------------------------------------------------------------------------
# Adding a payout below the minimum
# ---------------------------------------------------------------------------


def test_staff_are_told_when_a_payout_they_add_is_below_the_minimum(
    owner, affiliate, program, earned
):
    program.minimum_payout = Decimal("50.00")
    program.save()

    response = browser(owner).post(
        reverse("admin:affiliate_payout_add"),
        {"affiliate": affiliate.pk, "method": "paypal", "max_amount": "30.00", "notes": ""},
        follow=True,
    )

    assert Payout.objects.get().amount == Decimal("30.00")
    assert any("below the minimum payout of 50.00" in m for m in admin_messages(response))
