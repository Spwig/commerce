"""Member names, usernames, emails and tier names export as text from the loyalty exports."""

import pytest
from django.test import Client
from django.urls import reverse

from loyalty.models import (
    LoyaltyBalance,
    LoyaltyCampaign,
    LoyaltyCampaignExecution,
    LoyaltyMember,
    LoyaltyTier,
)
from tests.factories import UserFactory

from .sheet_checks import (
    SEMICOLON_VALUE,
    TRIGGER_PREFIXES,
    assert_neutralised,
    assert_no_live_formula,
    assert_semicolon_locale_safe,
    csv_rows,
    hostile,
)

pytestmark = pytest.mark.django_db


def _member(i, prefix, *, named=True):
    customer = UserFactory(
        username=f"{prefix.strip()}member{i}-{int(named)}",
        email=f"{prefix}cmd{i}-{int(named)}@example.com",
        first_name=hostile(f"first{i}", prefix) if named else "",
        last_name=hostile(f"last{i}", prefix) if named else "",
    )
    tier = LoyaltyTier.objects.create(
        name=hostile(f"tier{i}", prefix), slug=f"tier-{i}-{int(named)}", rank=100 + i * 2 + named
    )
    member, _ = LoyaltyMember.objects.get_or_create(customer=customer)
    member.current_tier = tier
    member.save(update_fields=["current_tier"])
    return member


def _member_text(member):
    """The member-export columns a customer or an import controls."""
    customer = member.customer
    return [
        customer.get_full_name() or customer.username,
        customer.email,
        member.current_tier.name,
    ]


@pytest.fixture
def members():
    """Per trigger: one member with a name, and one known only by username."""
    return [
        _member(i, prefix, named=named)
        for i, prefix in enumerate(TRIGGER_PREFIXES)
        for named in (True, False)
    ]


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _member_export(client, members):
    return client.post(
        reverse("admin:loyalty_loyaltymember_changelist"),
        {"action": "export_to_csv", "_selected_action": [m.pk for m in members]},
    )


def _campaign_with_executions(members):
    campaign = LoyaltyCampaign.objects.create(
        name="Welcome", slug="welcome-export", actions=[{"type": "award_points", "points": 1}]
    )
    for member in members:
        LoyaltyCampaignExecution.objects.create(
            campaign=campaign, member=member, trigger_context={}, points_awarded=25
        )
    return campaign


# --------------------------------------------------------------------------- member export


def test_member_export_writes_names_usernames_emails_and_tiers_as_text(staff_client, members):
    response = _member_export(staff_client, members)

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    assert_no_live_formula(response)
    for member in members:
        assert_neutralised(response, *_member_text(member))


def test_member_export_keeps_a_semicolon_name_in_one_cell(staff_client):
    member, _ = LoyaltyMember.objects.get_or_create(
        customer=UserFactory(first_name=SEMICOLON_VALUE, last_name="")
    )

    response = _member_export(staff_client, [member])

    assert_semicolon_locale_safe(response)


def test_member_export_points_stay_numbers_including_a_negative_balance(staff_client):
    member, _ = LoyaltyMember.objects.get_or_create(customer=UserFactory())
    LoyaltyBalance.objects.update_or_create(
        member=member,
        defaults={
            "available_points": -15,
            "pending_points": 10,
            "lifetime_earned": 120,
            "lifetime_redeemed": 135,
            "lifetime_expired": 0,
        },
    )

    response = _member_export(staff_client, [member])

    header, row = csv_rows(response)
    columns = dict(zip(header, row, strict=True))
    assert columns["Available Points"] == "-15"
    assert ",-15,10,120,135,0," in response.content.decode("utf-8")


# --------------------------------------------------------------------------- campaign report


def test_campaign_report_writes_member_emails_as_text(staff_client, members):
    campaign = _campaign_with_executions(members)

    response = staff_client.get(reverse("loyalty:export_campaign_report", args=[campaign.pk]))

    assert response.status_code == 200
    assert_no_live_formula(response)
    assert_neutralised(response, *[member.customer.email for member in members])


def test_campaign_report_keeps_a_semicolon_email_in_one_cell_and_points_numeric(staff_client):
    member, _ = LoyaltyMember.objects.get_or_create(
        customer=UserFactory(email=SEMICOLON_VALUE + "@example.com")
    )
    campaign = _campaign_with_executions([member])

    response = staff_client.get(reverse("loyalty:export_campaign_report", args=[campaign.pk]))

    assert_semicolon_locale_safe(response, SEMICOLON_VALUE + "@example.com")
    header, row = csv_rows(response)
    assert dict(zip(header, row, strict=True))["Points Awarded"] == "25"
    assert ",25,0,1,0" in response.content.decode("utf-8")
