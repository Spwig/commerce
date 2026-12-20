"""The unmatched part reported when linking counts the commissions already linked."""

from decimal import Decimal

import pytest

from affiliate.models import Payout
from affiliate.services.payouts import link_commissions_payout_paid
from tests.affiliate.support import add_commission

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def test_the_unmatched_part_is_worked_out_from_all_the_commissions_the_payout_covers(
    affiliate, program
):
    already = add_commission(affiliate, program, "25.00", days_ago=40, status="paid")
    add_commission(affiliate, program, "25.00", days_ago=35)
    payout = Payout.objects.create(
        affiliate=affiliate, amount=Decimal("60.00"), method="paypal", status="completed"
    )
    payout.commissions.add(already)

    link_commissions_payout_paid(payout, by="staff")

    payout.refresh_from_db()
    assert "10.00 of this payout is not matched" in payout.internal_notes
    assert "35.00 of this payout is not matched" not in payout.internal_notes
