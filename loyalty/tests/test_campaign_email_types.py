"""A loyalty campaign sends loyalty and marketing emails, never one that carries credentials.

A campaign sends to every member it reaches, with values it fills in itself. Sent from a
campaign, a password reset or an invitation would look like the store's own and carry
whatever link the campaign put in. The campaign refuses such a type in its actions and in
its journey steps, however nested, and the sender refuses it too, for campaigns saved
before the rule.
"""

from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from email_system.models import ScheduledEmail
from loyalty.models import LoyaltyBalance, LoyaltyCampaign, LoyaltyMember
from loyalty.services.campaign_action_executor import CampaignActionExecutor

pytestmark = [pytest.mark.django_db]

REFUSED = [
    "password_reset",
    "staff_invitation",
    "order_confirmation",
    "gift_card_delivery",
    "pos_receipt",
    "newsletter_signup_confirm",
    "booking_confirmation",
    "an_email_nobody_made",
    "",
]
ALLOWED = ["loyalty_points_expiring", "loyalty_birthday_bonus", "newsletter"]


def _campaign(**fields):
    return LoyaltyCampaign(name="Spring", slug="spring", **fields)


def _send(template):
    return {"type": "send_email", "template": template}


# ---------------------------------------------------------------------------
# Saving a campaign
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("template", REFUSED)
def test_a_campaign_action_cannot_send_a_credential_or_unknown_email(template):
    campaign = _campaign(actions=[{"type": "award_points", "points": 10}, _send(template)])

    with pytest.raises(ValidationError) as refused:
        campaign.clean()

    assert "actions" in refused.value.message_dict


@pytest.mark.parametrize(
    "steps",
    [
        [{"step": 1, "actions": [_send("password_reset")]}],
        [
            {"step": 1, "actions": [_send("loyalty_points_expiring")]},
            {
                "step": 2,
                "branches": {"yes": {"actions": [_send("staff_invitation")]}, "no": []},
            },
        ],
        [{"step": 1, "conditions": {"then": [[{"actions": [_send("order_confirmation")]}]]}}],
    ],
    ids=["a step", "a branch", "deeply nested"],
)
def test_a_journey_step_cannot_send_a_credential_email_however_nested(steps):
    campaign = _campaign(is_journey=True, journey_steps=steps)

    with pytest.raises(ValidationError) as refused:
        campaign.clean()

    assert "journey_steps" in refused.value.message_dict


@pytest.mark.parametrize("template", ALLOWED)
def test_a_campaign_may_send_loyalty_and_marketing_emails(template):
    campaign = _campaign(
        actions=[_send(template)],
        is_journey=True,
        journey_steps=[{"step": 1, "actions": [_send(template)]}],
    )

    campaign.clean()


def test_full_clean_refuses_it_too():
    """As the admin form does."""
    # The admin sets created_by when it saves
    _campaign(actions=[_send("newsletter")]).full_clean(exclude=["created_by"])

    with pytest.raises(ValidationError) as refused:
        _campaign(actions=[_send("password_reset")]).full_clean(exclude=["created_by"])

    assert list(refused.value.message_dict) == ["actions"]


# ---------------------------------------------------------------------------
# Sending, for campaigns saved before the rule
# ---------------------------------------------------------------------------


@pytest.fixture
def member(db):
    user = get_user_model().objects.create_user(
        "member", "member@customer.test.invalid", "not-a-real-password", first_name="Mia"
    )
    member = LoyaltyMember.objects.get(customer=user)
    LoyaltyBalance.objects.get_or_create(member=member, defaults={"available_points": 120})
    return member


@pytest.fixture
def sent(monkeypatch):
    """Records emails instead of sending them."""
    emails = []

    def send_template_email(**kwargs):
        emails.append(kwargs["template_type"])
        return SimpleNamespace(id="outbox-id")

    monkeypatch.setattr(
        "email_system.services.email_sender.EmailSendingService.send_template_email",
        send_template_email,
    )
    return emails


@pytest.mark.parametrize("template", [t for t in REFUSED if t])
def test_the_sender_refuses_a_credential_or_unknown_email(member, sent, template):
    result = CampaignActionExecutor().execute_action(_send(template), member, {})

    assert result["success"] is False
    assert sent == []


def test_the_sender_does_not_schedule_a_credential_email_either(member, sent):
    action = {**_send("password_reset"), "delay_hours": 2}

    result = CampaignActionExecutor().execute_action(action, member, {})

    assert result["success"] is False
    assert not ScheduledEmail.objects.exists()


@pytest.mark.parametrize("template", ALLOWED)
def test_the_sender_sends_loyalty_and_marketing_emails(member, sent, template):
    result = CampaignActionExecutor().execute_action(_send(template), member, {})

    assert result["success"] is True
    assert sent == [template]


def test_a_campaign_saved_before_the_rule_sends_nothing_it_may_not(member, sent):
    """Written to the database directly, as one saved before the rule would be."""
    campaign = LoyaltyCampaign.objects.create(
        name="Old", slug="old", actions=[_send("password_reset"), _send("newsletter")]
    )

    for action in campaign.actions:
        CampaignActionExecutor().execute_action(action, member, {})

    assert sent == ["newsletter"]
