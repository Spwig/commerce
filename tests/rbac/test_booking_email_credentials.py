"""Every booking email carries a link to the booking's calendar file, so it counts as credentials.

The link opens the booking's details by its id, without signing in. An email with such a
link is one only the owner may change the template of, whose links are never counted and
whose text staff other than the owner don't see.
"""

import pytest

from catalog.services.booking_service import BookingLifecycleService
from email_system.confidential import (
    CREDENTIAL_TEMPLATE_TYPES,
    is_confidential_type,
    may_count_clicks,
)

BOOKING_EMAILS = [
    "booking_confirmation",
    "booking_reminder",
    "booking_rescheduled",
    "booking_pending_confirmation",
    "booking_cancelled",
    "booking_completed",
    "booking_no_show",
    "admin_new_booking",
    "admin_booking_cancelled",
]


@pytest.mark.parametrize("template_type", BOOKING_EMAILS)
def test_a_booking_email_counts_as_credentials(template_type):
    assert template_type in CREDENTIAL_TEMPLATE_TYPES
    assert not may_count_clicks(template_type)
    assert is_confidential_type(template_type)


def test_every_email_a_booking_status_sends_counts_as_credentials():
    sent = set(BookingLifecycleService.STATUS_EMAIL_MAP.values())

    assert sent <= CREDENTIAL_TEMPLATE_TYPES
