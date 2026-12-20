"""Names and phone numbers customers type never run as formulas in customer exports."""

import csv
import io

import pytest
from django.test import Client
from django.urls import reverse

from accounts.models import CustomerProfile
from tests.factories import UserFactory

FORMULA_NAME = '=HYPERLINK("http://attacker.invalid","Open")'
FORMULA_PHONE = "+cmd|' /C calc'!A0"


@pytest.fixture
def malicious_profile(db):
    user = UserFactory(first_name=FORMULA_NAME, last_name="", username="-shopper")
    profile, _ = CustomerProfile.objects.get_or_create(user=user)
    profile.phone = FORMULA_PHONE
    profile.save(update_fields=["phone"])
    return profile


@pytest.fixture
def staff_client(db):
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _cells(response):
    rows = csv.reader(io.StringIO(response.content.decode("utf-8")))
    return {cell for row in rows for cell in row}


def test_bulk_customer_export_neutralises_customer_typed_formulas(staff_client, malicious_profile):
    response = staff_client.get(reverse("customers:export"))

    cells = _cells(response)
    assert {"'" + FORMULA_NAME, "'" + FORMULA_PHONE, "'-shopper"} <= cells
    assert FORMULA_NAME not in cells


def test_admin_customer_export_action_neutralises_customer_typed_formulas(
    staff_client, malicious_profile
):
    response = staff_client.post(
        reverse("admin:accounts_customerprofile_changelist"),
        {"action": "export_customer_data", "_selected_action": [malicious_profile.pk]},
    )

    cells = _cells(response)
    assert {"'" + FORMULA_NAME, "'" + FORMULA_PHONE, "'-shopper"} <= cells
    assert FORMULA_PHONE not in cells


def test_single_customer_export_neutralises_customer_typed_formulas(
    staff_client, malicious_profile
):
    url = reverse("customers:customer_profile_actions", args=[malicious_profile.pk])

    response = staff_client.get(url, {"action": "export"})

    cells = _cells(response)
    assert {"'" + FORMULA_NAME, "'" + FORMULA_PHONE} <= cells
