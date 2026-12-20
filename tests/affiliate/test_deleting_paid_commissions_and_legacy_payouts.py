"""A program or commission that records money paid is never deleted, and what counts as a legacy payout.

A paid commission, or one linked to a payout, is the record of what a payout
paid: deleting it would break total_earned == outstanding + paid. Only a payout
from before 1.9.2 (no listed commissions, none given back, never sent under a
request id) is matched to commissions by amount.
"""

import pytest
from django.urls import reverse

from affiliate.models import Commission, Program
from affiliate.services.payouts import is_legacy_payout, request_payout
from tests.affiliate.support import add_commission, api_client, browser

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def test_a_program_with_a_commission_linked_to_a_payout_cannot_be_deleted(
    marketing_manager, affiliate, program
):
    add_commission(affiliate, program, "10.00", days_ago=40)
    request_payout(affiliate, method="paypal")

    response = api_client(marketing_manager).delete(
        reverse("affiliate_api:program-detail", args=[program.pk])
    )

    assert response.status_code == 409
    assert Program.objects.filter(pk=program.pk).exists()
    assert Commission.objects.filter(program=program).count() == 1


def test_a_program_whose_commissions_are_all_unpaid_can_be_deleted(
    marketing_manager, affiliate, program
):
    add_commission(affiliate, program, "10.00", days_ago=40)

    response = api_client(marketing_manager).delete(
        reverse("affiliate_api:program-detail", args=[program.pk])
    )

    assert response.status_code == 204


def test_the_admin_will_not_delete_a_paid_commission(owner, affiliate, program):
    paid = add_commission(affiliate, program, "10.00", days_ago=40, status="paid")

    response = browser(owner).post(
        reverse("admin:affiliate_commission_delete", args=[paid.pk]), {"post": "yes"}
    )

    assert response.status_code == 403
    assert Commission.objects.filter(pk=paid.pk).exists()


def test_a_payout_sent_under_a_request_id_is_not_a_legacy_payout(affiliate, program):
    from affiliate.models import Payout

    add_commission(affiliate, program, "10.00", days_ago=40)
    payout = request_payout(affiliate, method="paypal")
    payout.commissions.clear()
    assert is_legacy_payout(payout)

    Payout.objects.filter(pk=payout.pk).update(provider_request_id="SPWIG-PAYOUT-1-ab")
    payout.refresh_from_db()
    assert not is_legacy_payout(payout)

    Payout.objects.filter(pk=payout.pk).update(provider_request_id="", released_commission_ids=[7])
    payout.refresh_from_db()
    assert not is_legacy_payout(payout)
