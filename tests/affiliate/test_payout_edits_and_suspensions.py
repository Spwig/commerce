"""Payouts are kept, staff edits never undo a send, and a suspended affiliate is not paid.

Payouts record money sent or on its way, so an affiliate who has any cannot be
deleted. A staff edit to a payout's method, reference or notes saves only those
fields, so it never writes back the status or provider details a send set while
the edit was being made. A payout to an affiliate who is not active is held for
staff, still pending, and nothing is sent.
"""

from decimal import Decimal

import pytest
from django.contrib.admin.options import ModelAdmin
from django.urls import reverse

from affiliate.models import Affiliate, Payout
from affiliate.serializers import PayoutDetailSerializer
from affiliate.services.payouts import available_for_payout, request_payout
from payout_providers import tasks
from tests.affiliate.providers import batch, paypal_api, send
from tests.affiliate.support import (
    add_commission,
    api_client,
    browser,
    form_data,
    ids,
    make_affiliate,
    payouts_url,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def earned(affiliate, program):
    return [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
    ]


@pytest.fixture
def payout(affiliate, earned):
    return request_payout(affiliate, method="paypal")


def _affiliate_url(affiliate):
    return reverse("affiliate_api:affiliate-detail", args=[affiliate.pk])


# ---------------------------------------------------------------------------
# Payouts are kept
# ---------------------------------------------------------------------------


def test_an_affiliate_with_payouts_cannot_be_deleted_through_the_api(
    marketing_manager, affiliate, payout
):
    response = api_client(marketing_manager).delete(_affiliate_url(affiliate))

    assert response.status_code == 409
    assert Affiliate.objects.filter(pk=affiliate.pk).exists()
    assert Payout.objects.filter(pk=payout.pk).exists()


def test_an_affiliate_without_payouts_can_still_be_deleted(marketing_manager, program):
    newcomer = make_affiliate("newcomer", program)

    response = api_client(marketing_manager).delete(_affiliate_url(newcomer))

    assert response.status_code == 204
    assert not Affiliate.objects.filter(pk=newcomer.pk).exists()


def test_the_admin_will_not_delete_an_affiliate_with_payouts(owner, affiliate, payout):
    response = browser(owner).post(
        reverse("admin:affiliate_affiliate_delete", args=[affiliate.pk]), {"post": "yes"}
    )

    assert response.status_code == 200  # the page listing what protects it
    assert response.context["protected"]
    assert Affiliate.objects.filter(pk=affiliate.pk).exists()
    assert Payout.objects.filter(pk=payout.pk).exists()


# ---------------------------------------------------------------------------
# Staff edits never undo a send
# ---------------------------------------------------------------------------


def _send_lands(payout, paypal_account):
    """What a send that lands at that moment writes on the payout."""
    Payout.objects.filter(pk=payout.pk).update(
        status="processing",
        provider_account=paypal_account,
        provider_request_id=f"SPWIG-PAYOUT-{payout.pk}-a1b2c3",
        provider_reference="B1PAYPAL",
    )


def _sent_state(payout):
    payout.refresh_from_db()
    return (
        payout.status,
        payout.provider_request_id,
        payout.provider_reference,
        payout.provider_account_id,
    )


def test_a_staff_edit_in_the_admin_never_writes_back_what_a_send_changed_meanwhile(
    monkeypatch, owner, affiliate, earned, payout, paypal_account
):
    client = browser(owner)
    url = reverse("admin:affiliate_payout_change", args=[payout.pk])
    data = form_data(client.get(url))
    save_form = ModelAdmin.save_form

    def send_lands_while_saving(self, request, form, change):
        obj = save_form(self, request, form, change)
        _send_lands(payout, paypal_account)
        return obj

    monkeypatch.setattr(ModelAdmin, "save_form", send_lands_while_saving)

    saved = client.post(url, {**data, "reference": "BANK-REF-1", "notes": "Paid on Friday"})

    assert saved.status_code == 302
    assert _sent_state(payout) == (
        "processing",
        f"SPWIG-PAYOUT-{payout.pk}-a1b2c3",
        "B1PAYPAL",
        paypal_account.pk,
    )
    assert (payout.reference, payout.notes) == ("BANK-REF-1", "Paid on Friday")
    assert ids(payout.commissions.all()) == ids(earned)


@pytest.mark.parametrize("verb", ["patch", "put"])
def test_a_staff_edit_through_the_api_never_writes_back_what_a_send_changed_meanwhile(
    monkeypatch, marketing_manager, affiliate, earned, payout, paypal_account, verb
):
    validate = PayoutDetailSerializer.validate

    def send_lands_while_checking(self, attrs):
        _send_lands(payout, paypal_account)
        return validate(self, attrs)

    monkeypatch.setattr(PayoutDetailSerializer, "validate", send_lands_while_checking)
    data = {"reference": "BANK-REF-2"}
    if verb == "put":
        data.update(method="paypal", notes="")

    response = getattr(api_client(marketing_manager), verb)(
        payouts_url(payout), data, format="json"
    )

    assert response.status_code == 200
    assert _sent_state(payout)[:3] == (
        "processing",
        f"SPWIG-PAYOUT-{payout.pk}-a1b2c3",
        "B1PAYPAL",
    )
    assert payout.reference == "BANK-REF-2"


# ---------------------------------------------------------------------------
# Suspended affiliates
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("status", ["suspended", "rejected", "pending"])
def test_a_payout_to_an_affiliate_who_is_not_active_is_held_and_not_sent(
    monkeypatch, affiliate, earned, payout, paypal_account, status
):
    Affiliate.objects.filter(pk=affiliate.pk).update(status=status)
    api = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))

    result = send(payout, paypal_account)

    assert result["held"] is True
    assert api.calls == []
    assert (payout.status, payout.held_for_review, payout.provider_request_id) == (
        "pending",
        True,
        "",
    )
    assert f"the affiliate is {status}" in payout.internal_notes
    assert ids(payout.commissions.all()) == ids(earned)
    assert available_for_payout(affiliate) == Decimal("0.00")


def test_a_held_payout_to_a_suspended_affiliate_stays_unsent_when_sent_again(
    monkeypatch, affiliate, earned, payout, paypal_account
):
    Affiliate.objects.filter(pk=affiliate.pk).update(status="suspended")
    api = paypal_api(monkeypatch, lambda *call: (201, batch("B1PAYPAL")))
    send(payout, paypal_account)
    Affiliate.objects.filter(pk=affiliate.pk).update(status="active")

    result = tasks.process_payout.apply(args=[payout.pk, paypal_account.pk]).get()

    # Reactivating the affiliate does not release the hold: staff decide
    assert result["success"] is False
    assert api.calls == []
    payout.refresh_from_db()
    assert (payout.status, payout.held_for_review) == ("pending", True)
