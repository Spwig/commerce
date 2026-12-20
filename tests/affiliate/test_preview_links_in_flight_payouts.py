"""The payout preview counts what create_payout will, in-flight legacy payouts included."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from affiliate.models import Payout
from affiliate.services.payouts import PayoutRequestError, create_payout, preview_payout
from tests.affiliate.support import add_commission, ids

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _in_flight_legacy_payout(affiliate, amount):
    return Payout.objects.create(
        affiliate=affiliate,
        amount=Decimal(amount),
        method="paypal",
        status="processing",
        created_at=timezone.now() - timedelta(days=20),
    )


def test_the_preview_does_not_offer_commissions_an_in_flight_legacy_payout_is_paying(
    affiliate, program
):
    paying = add_commission(affiliate, program, "25.00", days_ago=30)
    spare = add_commission(affiliate, program, "40.00", days_ago=5)
    old = _in_flight_legacy_payout(affiliate, "25.00")

    chosen, total = preview_payout(affiliate)

    assert ids(chosen) == {spare.pk}
    assert total == Decimal("40.00")
    # Creates nothing: the old payout still lists nothing
    assert ids(old.commissions.all()) == set()
    assert paying.pk not in ids(chosen)


def test_the_preview_refuses_as_create_payout_does_when_the_old_payout_took_everything(
    affiliate, program
):
    add_commission(affiliate, program, "25.00", days_ago=30)
    _in_flight_legacy_payout(affiliate, "25.00")

    with pytest.raises(PayoutRequestError):
        preview_payout(affiliate)
    with pytest.raises(PayoutRequestError):
        create_payout(affiliate, method="paypal")
