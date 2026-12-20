"""A loyalty campaign sends only email types the store defines.

A name that merely starts with ``loyalty_`` or looks like a marketing email is not a
template the store has, so a campaign refuses it when saved and the sender refuses it for
campaigns saved before the rule.
"""

from types import SimpleNamespace

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from email_system.models import EmailTemplate
from loyalty.campaign_emails import campaign_email_template_choices, may_send_from_campaign
from loyalty.models import LoyaltyBalance, LoyaltyCampaign, LoyaltyMember
from loyalty.services.campaign_action_executor import CampaignActionExecutor

pytestmark = [pytest.mark.django_db]

MADE_UP = ["loyalty_made_up_offer", "loyalty_", "loyalty_birthday_campaign", "cart_abandoned_7d"]


def _send(template):
    return {"type": "send_email", "template": template}


def _defined():
    return {value for value, _label in EmailTemplate._meta.get_field("template_type").choices}


@pytest.mark.parametrize("template", MADE_UP)
def test_a_made_up_loyalty_or_marketing_name_is_not_a_campaign_email(template):
    assert template not in _defined()
    assert not may_send_from_campaign(template)


def test_every_defined_loyalty_type_is_a_campaign_email():
    loyalty_types = sorted(t for t in _defined() if t.startswith("loyalty_"))

    assert loyalty_types
    assert all(may_send_from_campaign(t) for t in loyalty_types)


def test_the_picker_offers_only_defined_types():
    offered = {value for value, _label in campaign_email_template_choices()}

    assert offered <= _defined()
    assert "loyalty_birthday_bonus" in offered


@pytest.mark.parametrize("template", MADE_UP)
def test_saving_a_campaign_with_a_made_up_email_is_refused(template):
    campaign = LoyaltyCampaign(name="Spring", slug="spring", actions=[_send(template)])

    with pytest.raises(ValidationError) as refused:
        campaign.clean()

    assert list(refused.value.message_dict) == ["actions"]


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
    emails = []

    def send_template_email(**kwargs):
        emails.append(kwargs["template_type"])
        return SimpleNamespace(id="outbox-id")

    monkeypatch.setattr(
        "email_system.services.email_sender.EmailSendingService.send_template_email",
        send_template_email,
    )
    return emails


@pytest.mark.parametrize("template", MADE_UP)
def test_the_sender_refuses_a_made_up_email(member, sent, template):
    result = CampaignActionExecutor().execute_action(_send(template), member, {})

    assert result["success"] is False
    assert sent == []


def test_the_sender_still_sends_a_defined_loyalty_email(member, sent):
    result = CampaignActionExecutor().execute_action(_send("loyalty_birthday_bonus"), member, {})

    assert result["success"] is True
    assert sent == ["loyalty_birthday_bonus"]
