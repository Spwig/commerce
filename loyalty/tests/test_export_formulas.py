"""Names and email addresses members typed never run as formulas in loyalty exports."""

import csv
import io

import pytest
from django.test import Client
from django.urls import reverse

from loyalty.models import LoyaltyCampaign, LoyaltyCampaignExecution, LoyaltyMember
from tests.factories import UserFactory

# "=" and "+" are allowed at the start of an email address.
FORMULA_EMAIL = "=1+1+cmd@example.com"
FORMULA_NAME = "@SUM(1+1)*cmd|' /C calc'!A0"


@pytest.fixture
def member(db):
    customer = UserFactory(email=FORMULA_EMAIL, first_name=FORMULA_NAME, last_name="")
    member, _ = LoyaltyMember.objects.get_or_create(customer=customer)
    return member


@pytest.fixture
def staff_client(db):
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _cells(response):
    rows = csv.reader(io.StringIO(response.content.decode("utf-8")))
    return {cell for row in rows for cell in row}


def test_campaign_report_neutralises_member_email(staff_client, member):
    campaign = LoyaltyCampaign.objects.create(
        name="Welcome", slug="welcome-formula", actions=[{"type": "award_points", "points": 1}]
    )
    LoyaltyCampaignExecution.objects.create(campaign=campaign, member=member, trigger_context={})

    response = staff_client.get(reverse("loyalty:export_campaign_report", args=[campaign.pk]))

    cells = _cells(response)
    assert "'" + FORMULA_EMAIL in cells
    assert FORMULA_EMAIL not in cells


def test_member_export_action_neutralises_member_name_and_email(staff_client, member):
    response = staff_client.post(
        reverse("admin:loyalty_loyaltymember_changelist"),
        {"action": "export_to_csv", "_selected_action": [member.pk]},
    )

    cells = _cells(response)
    assert {"'" + FORMULA_EMAIL, "'" + FORMULA_NAME} <= cells
