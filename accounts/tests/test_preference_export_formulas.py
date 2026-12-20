"""Values customers control never run as formulas in communication-preference exports."""

import csv
import io

import pytest
from django.test import Client
from django.urls import reverse

from accounts.models import CommunicationPreference
from accounts.services.preference_export_service import PreferenceExportService
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

# "=" and "+" are allowed at the start of an email address.
FORMULA_EMAIL = "=1+1+cmd@example.com"
FORMULA_AGENT = "-2+3+cmd|' /C calc'!A0"


def _cells(text):
    return {cell for row in csv.reader(io.StringIO(text)) for cell in row}


def test_preferences_export_action_neutralises_customer_email():
    customer = UserFactory(email=FORMULA_EMAIL)
    preferences, _ = CommunicationPreference.objects.get_or_create(user=customer)
    client = Client()
    client.force_login(UserFactory(staff=True))

    response = client.post(
        reverse("admin:accounts_communicationpreference_changelist"),
        {
            "action": "export_preferences_csv",
            "_selected_action": [preferences.pk],
        },
    )

    cells = _cells(response.content.decode("utf-8"))
    assert "'" + FORMULA_EMAIL in cells
    assert FORMULA_EMAIL not in cells


def test_customer_preference_download_neutralises_recorded_user_agent():
    customer = UserFactory(first_name="@SUM(A1)", last_name="")
    CommunicationPreference.objects.update_or_create(
        user=customer, defaults={"consent_user_agent": FORMULA_AGENT}
    )

    response = PreferenceExportService.export_to_file(customer, format="csv")

    cells = _cells(response.content.decode("utf-8"))
    assert {"'" + FORMULA_AGENT, "'@SUM(A1)"} <= cells
