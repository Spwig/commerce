"""The hourly status sync asks about every eligible payout in turn.

It asks the provider about at most 100 payouts of each kind an hour. The ones
asked about longest ago (or never) go first, so with more than 100 failed or
cancelled payouts that were sent, each is asked about within a few hours, not
the same newest hundred every time.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from affiliate.models import Payout
from payout_providers.tasks import sync_pending_payout_statuses

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


@pytest.fixture
def ended_but_sent(affiliate):
    """150 payouts sent to PayPal and then failed, within the last 45 days."""
    sent_at = timezone.now() - timedelta(days=3)
    return Payout.objects.bulk_create(
        Payout(
            affiliate=affiliate,
            amount=Decimal("10.00"),
            method="paypal",
            status="failed",
            provider_reference=f"BATCH-{n}",
            provider_request_id=f"SPWIG-PAYOUT-{n}-abc",
            processed_at=sent_at,
        )
        for n in range(150)
    )


def _queued(no_background_work):
    return [call.args[0][0] for call in no_background_work.call_args_list]


def test_every_payout_is_asked_about_in_turn(ended_but_sent, no_background_work):
    everyone = {payout.pk for payout in ended_but_sent}

    no_background_work.reset_mock()
    assert sync_pending_payout_statuses()["queued"] == 100
    first = set(_queued(no_background_work))

    no_background_work.reset_mock()
    sync_pending_payout_statuses()
    second = _queued(no_background_work)

    # The 50 not asked about yet come first, then the longest ago of the rest
    assert len(second) == 100
    assert set(second[:50]) == everyone - first
    assert first | set(second) == everyone
    assert not Payout.objects.filter(pk__in=everyone, last_status_checked_at=None).exists()
