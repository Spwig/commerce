"""The payouts list's "Needs checking with provider" filter.

The list's filters call affiliate_admin:filter_payouts. Choosing "Needs checking
with provider" (status=needs_check) lists only payouts held for review.
"""

from decimal import Decimal

import pytest
from django.urls import reverse

from affiliate.models import Payout
from affiliate.services.payouts import request_payout
from tests.affiliate.support import add_commission, browser

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def payouts(affiliate, program):
    add_commission(affiliate, program, "10.00", days_ago=9)
    add_commission(affiliate, program, "20.00", days_ago=8)
    held = request_payout(affiliate, method="paypal", amount=Decimal("10.00"))
    Payout.objects.filter(pk=held.pk).update(
        status="processing", provider_request_id="K-1", held_for_review=True
    )
    sending = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=sending.pk).update(
        status="processing", provider_request_id="K-2", provider_reference="B-2"
    )
    return held, sending


def _filter(client, **params):
    response = client.get(
        reverse("affiliate_admin:filter_payouts"),
        params,
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert response.status_code == 200
    return response.json()


def test_the_needs_checking_filter_lists_only_held_payouts(owner, payouts):
    held, sending = payouts

    body = _filter(browser(owner), status="needs_check")

    assert body["count"] == 1
    assert f"#{held.pk}" in body["html"] and f"#{sending.pk}" not in body["html"]


def test_the_status_filter_still_lists_by_status(owner, payouts):
    assert _filter(browser(owner), status="processing")["count"] == 2
