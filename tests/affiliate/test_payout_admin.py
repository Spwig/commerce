"""What staff can do to a payout, in the API and in the admin.

A payout's affiliate, amount, commissions and status are not edited directly:
its status changes through the payout actions, which pay its commissions or
give them back. Staff cannot fail or cancel a payout a payout provider may still
pay, and a payout made in the admin is for unclaimed approved commissions, like
one an affiliate asks for.
"""

from decimal import Decimal
from io import StringIO
from unittest.mock import patch

import pytest
from django.core.management import call_command
from django.urls import reverse

from affiliate.models import Commission, Payout
from affiliate.services.payouts import available_for_payout, request_payout
from payout_providers.models import PayoutProviderAccount
from tests.affiliate.support import (
    add_commission,
    admin_messages,
    api_client,
    assert_affiliate_invariants,
    browser,
    form_data,
    ids,
    make_affiliate,
    payouts_url,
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
    """A pending payout the affiliate asked for, of all three commissions."""
    return request_payout(affiliate, method="paypal")


@pytest.fixture
def someone_else(program):
    return make_affiliate("someone-else", program)


@pytest.fixture
def paypal_account():
    account = PayoutProviderAccount(
        name="PayPal", provider_type="paypal", is_active=True, is_default=True
    )
    account.credentials = {"client_id": "id", "client_secret": "secret"}
    account.save()
    return account


def _unchanged(payout, affiliate, earned):
    payout.refresh_from_db()
    assert (payout.status, payout.amount, payout.affiliate) == (
        "pending",
        Decimal("60.00"),
        affiliate,
    )
    assert ids(payout.commissions.all()) == ids(earned)
    assert set(Commission.objects.values_list("status", flat=True)) == {"approved"}


# ---------------------------------------------------------------------------
# Editing a payout
# ---------------------------------------------------------------------------


def test_staff_cannot_change_a_payouts_status_amount_or_affiliate_through_the_api(
    marketing_manager, affiliate, someone_else, earned, payout
):
    client = api_client(marketing_manager)
    changes = {"status": "completed", "amount": "999.00", "affiliate": someone_else.pk}

    patched = client.patch(payouts_url(payout), {**changes, "reference": "TX-1"}, format="json")
    put = client.put(
        payouts_url(payout),
        {**changes, "method": "bank_transfer", "reference": "TX-2", "notes": "Paid by hand"},
        format="json",
    )

    assert [patched.status_code, put.status_code] == [200, 200]
    _unchanged(payout, affiliate, earned)
    # What staff may change was saved
    assert (payout.reference, payout.method, payout.notes) == (
        "TX-2",
        "bank_transfer",
        "Paid by hand",
    )


@pytest.mark.parametrize("who", ["owner", "marketing_manager"])
def test_staff_cannot_change_a_payouts_status_amount_affiliate_or_commissions_in_the_admin(
    request, affiliate, someone_else, earned, payout, who
):
    client = browser(request.getfixturevalue(who))
    url = reverse("admin:affiliate_payout_change", args=[payout.pk])
    page = client.get(url)
    assert page.status_code == 200
    other = add_commission(someone_else, earned[0].program, "500.00", days_ago=1)

    data = form_data(page)
    data.update(
        {
            "status": "completed",
            "amount": "999.00",
            "affiliate": str(someone_else.pk),
            "commissions": [str(other.pk)],
            "internal_notes": "Rewritten",
            "reference": "BANK-7",
        }
    )
    saved = client.post(url, data)

    assert saved.status_code == 302, saved.context and saved.context["adminform"].form.errors
    _unchanged(payout, affiliate, earned)
    assert payout.reference == "BANK-7"
    assert "Rewritten" not in payout.internal_notes
    assert other.payouts.count() == 0


def test_the_payout_admin_page_opens_for_a_payout_that_lists_no_commissions(owner, affiliate):
    older = Payout.objects.create(affiliate=affiliate, amount=Decimal("45.00"), method="paypal")

    page = browser(owner).get(reverse("admin:affiliate_payout_change", args=[older.pk]))

    assert page.status_code == 200
    assert "45.00" in page.content.decode()


# ---------------------------------------------------------------------------
# Completing a payout in the admin
# ---------------------------------------------------------------------------


def test_completing_a_payout_in_the_admin_pays_its_commissions(owner, affiliate, earned, payout):
    response = run_admin_action(browser(owner), "payout", "mark_as_completed", [payout])

    payout.refresh_from_db()
    assert payout.status == "completed"
    assert set(payout.commissions.values_list("status", flat=True)) == {"paid"}
    assert any("Successfully completed 1 payout(s)" in m for m in admin_messages(response))
    assert_affiliate_invariants(affiliate)


def test_completing_a_payout_after_a_refund_stops_at_the_amount_still_owed(
    owner, affiliate, earned, payout
):
    refund_order(earned[1].order)
    client = browser(owner)

    stopped = run_admin_action(client, "payout", "mark_as_completed", [payout])

    payout.refresh_from_db()
    assert (payout.status, payout.amount) == ("pending", Decimal("40.00"))
    assert ids(payout.commissions.all()) == {earned[0].pk, earned[2].pk}
    messages = admin_messages(stopped)
    assert len(messages) == 1
    assert "60.00" in messages[0] and "40.00" in messages[0]
    assert "changed to 40.00" in payout.internal_notes
    assert not Commission.objects.filter(status="paid").exists()

    # Once staff have paid the new amount
    run_admin_action(client, "payout", "mark_as_completed", [payout])

    payout.refresh_from_db()
    assert (payout.status, payout.amount) == ("completed", Decimal("40.00"))
    statuses = dict(Commission.objects.values_list("pk", "status"))
    assert statuses == {earned[0].pk: "paid", earned[1].pk: "rejected", earned[2].pk: "paid"}
    assert_affiliate_invariants(affiliate)


def test_completing_a_payout_whose_orders_were_all_refunded_cancels_it(
    owner, affiliate, earned, payout
):
    for commission in earned:
        refund_order(commission.order)

    response = run_admin_action(browser(owner), "payout", "mark_as_completed", [payout])

    payout.refresh_from_db()
    assert payout.status == "cancelled"
    assert payout.commissions.count() == 0
    assert set(Commission.objects.values_list("status", flat=True)) == {"rejected"}
    messages = admin_messages(response)
    assert len(messages) == 1 and "was cancelled" in messages[0]


def test_completing_a_generated_payout_after_a_refund_stops_at_the_amount_still_owed(
    owner, affiliate, earned
):
    call_command("generate_payouts", "--min-amount", "1", stdout=StringIO())
    payout = Payout.objects.get()
    refund_order(earned[0].order)

    run_admin_action(browser(owner), "payout", "mark_as_completed", [payout])

    payout.refresh_from_db()
    assert (payout.status, payout.amount) == ("pending", Decimal("30.00"))
    assert Commission.objects.get(pk=earned[0].pk).status == "rejected"
    assert earned[0].pk not in ids(payout.commissions.all())


# ---------------------------------------------------------------------------
# Failing or cancelling a payout the provider may still pay
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("action", ["mark_as_failed", "cancel_payouts"])
def test_staff_cannot_fail_or_cancel_a_payout_the_provider_has(
    owner, affiliate, earned, payout, paypal_account, action
):
    Payout.objects.filter(pk=payout.pk).update(
        status="processing",
        provider_account=paypal_account,
        provider_reference="BATCH-7",
        provider_request_id="SPWIG-PAYOUT-7-abc",
    )

    response = run_admin_action(browser(owner), "payout", action, [payout])

    payout.refresh_from_db()
    assert payout.status == "processing"
    assert ids(payout.commissions.all()) == ids(earned)
    assert available_for_payout(affiliate) == Decimal("0.00")
    messages = admin_messages(response)
    # Only the refusal: no "0 payouts" count under it
    assert len(messages) == 1
    assert messages[0].startswith(f"Payout #{payout.pk} was not changed")
    assert "BATCH-7" in messages[0]


@pytest.mark.parametrize("action", ["mark_as_failed", "cancel_payouts"])
def test_staff_cannot_fail_or_cancel_a_payout_being_sent_again(
    owner, affiliate, earned, payout, action
):
    # Put back to pending between tries, after it may have reached the provider
    Payout.objects.filter(pk=payout.pk).update(provider_request_id="SPWIG-PAYOUT-7-abc")

    response = run_admin_action(browser(owner), "payout", action, [payout])

    payout.refresh_from_db()
    assert payout.status == "pending"
    assert ids(payout.commissions.all()) == ids(earned)
    messages = admin_messages(response)
    assert len(messages) == 1 and "was not changed" in messages[0]


@pytest.mark.parametrize("action", ["mark_as_failed", "cancel_payouts"])
def test_staff_cannot_fail_or_cancel_a_payout_while_it_is_being_sent(
    owner, affiliate, earned, payout, action
):
    # Claimed and given its reference, but no answer from the provider yet
    Payout.objects.filter(pk=payout.pk).update(
        status="processing", provider_request_id="SPWIG-PAYOUT-7-abc"
    )

    run_admin_action(browser(owner), "payout", action, [payout])

    payout.refresh_from_db()
    assert payout.status == "processing"
    assert ids(payout.commissions.all()) == ids(earned)


@pytest.mark.parametrize(
    ("action", "status"), [("mark_as_failed", "failed"), ("cancel_payouts", "cancelled")]
)
def test_staff_can_fail_or_cancel_a_held_payout_the_provider_gave_no_reference_for(
    owner, affiliate, earned, payout, action, status
):
    # Held for review: the provider never confirmed it, and staff have checked
    Payout.objects.filter(pk=payout.pk).update(
        status="processing", provider_request_id="SPWIG-PAYOUT-7-abc", held_for_review=True
    )

    run_admin_action(browser(owner), "payout", action, [payout])

    payout.refresh_from_db()
    assert payout.status == status
    assert payout.commissions.count() == 0
    assert available_for_payout(affiliate) == Decimal("60.00")


@pytest.mark.parametrize("where", ["api", "admin"])
def test_staff_cannot_delete_a_payout_the_provider_may_still_pay(
    owner, marketing_manager, affiliate, earned, payout, paypal_account, where
):
    Payout.objects.filter(pk=payout.pk).update(
        status="processing",
        provider_account=paypal_account,
        provider_reference="BATCH-7",
        provider_request_id="SPWIG-PAYOUT-7-abc",
    )

    if where == "api":
        api_client(marketing_manager).delete(payouts_url(payout))
    else:
        browser(owner).post(
            reverse("admin:affiliate_payout_delete", args=[payout.pk]), {"post": "yes"}
        )

    assert Payout.objects.filter(pk=payout.pk).exists()
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_checking_status_with_the_provider_queues_a_status_sync(
    owner, affiliate, program, earned, payout, paypal_account
):
    Payout.objects.filter(pk=payout.pk).update(
        status="processing", provider_account=paypal_account, provider_reference="BATCH-7"
    )
    add_commission(affiliate, program, "5.00", days_ago=1)
    not_sent = request_payout(affiliate, method="paypal")

    from payout_providers.tasks import sync_payout_status

    with patch.object(sync_payout_status, "delay") as delay:
        response = run_admin_action(
            browser(owner), "payout", "check_status_with_provider", [payout, not_sent]
        )

    delay.assert_called_once_with(payout.pk)
    assert any("Asked the payout provider about 1 payout(s)" in m for m in admin_messages(response))
    payout.refresh_from_db()
    assert payout.status == "processing"


# ---------------------------------------------------------------------------
# Adding a payout in the admin
# ---------------------------------------------------------------------------


def _add_payout(client, affiliate, **data):
    return client.post(
        reverse("admin:affiliate_payout_add"),
        {"affiliate": affiliate.pk, "method": "paypal", "notes": "", **data},
    )


def test_a_payout_added_in_the_admin_is_for_unclaimed_approved_commissions(
    owner, affiliate, earned
):
    already_claimed = request_payout(affiliate, method="paypal", amount=Decimal("30.00"))
    client = browser(owner)

    # The amount and commissions are not the admin's to set
    first = _add_payout(
        client, affiliate, max_amount="25.00", amount="999.00", commissions=[earned[0].pk]
    )
    second = _add_payout(client, affiliate)

    assert [first.status_code, second.status_code] == [302, 302]
    added = list(Payout.objects.exclude(pk=already_claimed.pk).order_by("pk"))
    assert [(p.amount, p.status) for p in added] == [
        (Decimal("20.00"), "pending"),
        (Decimal("10.00"), "pending"),
    ]
    assert [ids(p.commissions.all()) for p in added] == [{earned[1].pk}, {earned[2].pk}]
    assert f"Created in the admin by {owner.username}" in added[0].internal_notes
    assert_affiliate_invariants(affiliate)


def test_the_admin_refuses_to_add_a_payout_when_nothing_is_left_to_pay(owner, affiliate, payout):
    response = _add_payout(browser(owner), affiliate)

    assert response.status_code == 200
    errors = response.context["adminform"].form.errors
    assert "nothing available" in str(errors)
    assert Payout.objects.count() == 1


def test_adding_a_payout_from_a_commission_starts_with_its_affiliate(owner, affiliate, earned):
    page = browser(owner).get(
        reverse("admin:affiliate_payout_add") + f"?commissions={earned[1].pk}"
    )

    assert page.status_code == 200
    form = page.context["adminform"].form
    assert form.initial.get("affiliate") == affiliate.pk
    assert "amount" not in form.fields and "commissions" not in form.fields
