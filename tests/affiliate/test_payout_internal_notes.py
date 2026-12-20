"""What happens to a payout is recorded for staff only.

The payout service writes what was asked for, which commissions were linked or
given back and what is left for review in the payout's internal notes. The
affiliate sees the payout's notes, which say only why a payout failed or was
cancelled: in the API and in the emails sent to them.
"""

from decimal import Decimal
from unittest.mock import patch

import pytest

from affiliate.models import Payout
from affiliate.services.payouts import request_payout
from tests.affiliate.support import (
    add_commission,
    api_client,
    ask_for_payout,
    browser,
    payouts_url,
    run_admin_action,
)

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]

# Lines the payout service writes on a payout's internal notes
INTERNAL_LINES = ("Requested:", "went back to the affiliate's balance", "commissions #")


@pytest.fixture
def earned(affiliate, program):
    return [
        add_commission(affiliate, program, "30.00", days_ago=30),
        add_commission(affiliate, program, "20.00", days_ago=20),
    ]


def _assert_no_internal_notes(text):
    assert "internal_notes" not in text
    for line in INTERNAL_LINES:
        assert line not in text, f"{line!r} reached the affiliate"


def test_internal_notes_are_in_no_payout_api_response(affiliate, earned, marketing_manager):
    created = ask_for_payout(affiliate.user, "30.00")
    assert created.status_code == 201
    payout = Payout.objects.get()
    payout.mark_as_failed(notes="The bank returned it")
    payout.refresh_from_db()
    assert "Requested: 30.00" in payout.internal_notes
    assert "went back to the affiliate's balance" in payout.internal_notes

    responses = [created]
    for user in (affiliate.user, marketing_manager):
        client = api_client(user)
        responses += [client.get(payouts_url()), client.get(payouts_url(payout))]
    responses.append(
        api_client(marketing_manager).patch(payouts_url(payout), {"reference": "R"}, format="json")
    )

    assert [r.status_code for r in responses] == [201, 200, 200, 200, 200, 200]
    for response in responses:
        _assert_no_internal_notes(response.content.decode())
    # The reason the affiliate is given is there
    detail = api_client(affiliate.user).get(payouts_url(payout)).json()
    assert detail["notes"] == "The bank returned it"


def test_internal_notes_cannot_be_written_through_the_api(affiliate, earned, marketing_manager):
    payout = request_payout(affiliate, method="paypal")
    before = payout.internal_notes

    api_client(marketing_manager).patch(
        payouts_url(payout), {"internal_notes": "Changed", "notes": "Hello"}, format="json"
    )

    payout.refresh_from_db()
    assert (payout.internal_notes, payout.notes) == (before, "Hello")


@pytest.mark.parametrize(
    ("action", "template", "reason_key", "reason"),
    [
        (
            "mark_as_failed",
            "affiliate_payout_failed",
            "failure_reason",
            "Marked as failed by admin",
        ),
        (
            "cancel_payouts",
            "affiliate_payout_cancelled",
            "cancellation_reason",
            "Cancelled by admin",
        ),
    ],
)
def test_the_email_to_the_affiliate_gives_only_the_reason(
    owner, affiliate, earned, action, template, reason_key, reason
):
    payout = request_payout(affiliate, method="paypal")
    Payout.objects.filter(pk=payout.pk).update(notes="Thanks for a great quarter")

    with patch(
        "email_system.services.email_sender.EmailSendingService.send_template_email"
    ) as send:
        run_admin_action(browser(owner), "payout", action, [payout])

    [email] = [c for c in send.call_args_list if c.kwargs["template_type"] == template]
    context = email.kwargs["context"]
    assert context[reason_key] == reason
    _assert_no_internal_notes(repr(context))
    assert "Thanks for a great quarter" not in repr(context)

    payout.refresh_from_db()
    assert payout.notes == reason
    # What it replaced, and what went back, are kept for staff
    assert "Note before: Thanks for a great quarter" in payout.internal_notes
    assert "went back to the affiliate's balance" in payout.internal_notes


def test_failing_a_payout_again_keeps_the_history_for_staff(affiliate, earned):
    payout = request_payout(affiliate, method="paypal", amount=Decimal("30.00"))
    payout.mark_as_failed(notes="First reason")
    payout.mark_as_failed(notes="Second reason")

    payout.refresh_from_db()
    assert payout.notes == "Second reason"
    assert "Requested: 30.00" in payout.internal_notes
    assert "Note before: First reason" in payout.internal_notes
