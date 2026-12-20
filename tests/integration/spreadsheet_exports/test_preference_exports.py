"""Communication-preference exports write what customers and their browsers sent as text.

Covers the admin "Export preferences as CSV" action, a customer's own CSV download
(PreferenceExportService.export_to_file) and the export_preferences command.
"""

import io

import pytest
from django.core.management import call_command
from django.test import Client
from django.urls import reverse

from accounts.models import CommunicationPreference, PreferenceChangeLog
from accounts.services.preference_export_service import PreferenceExportService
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


def _customer_with_preferences(i, prefix):
    customer = UserFactory(
        username=f"{prefix.strip()}pref{i}",
        email=f"{prefix}cmd{i}@example.com",
        first_name=hostile(f"first{i}", prefix),
        last_name=hostile(f"last{i}", prefix),
    )
    preferences, _ = CommunicationPreference.objects.update_or_create(
        user=customer,
        defaults={
            "consent_user_agent": hostile(f"agent{i}", prefix),
            "consent_source": f"{prefix}src{i}",
            "language_code": f"{prefix}l{i}",
        },
    )
    PreferenceChangeLog.objects.create(
        user=customer,
        preference=preferences,
        action=f"{prefix}action{i}",
        old_value={"note": hostile(f"old{i}", prefix)},
        new_value={"note": hostile(f"new{i}", prefix)},
        notes=hostile(f"notes{i}", prefix),
    )
    return preferences


def _download_text(preferences):
    """What a customer's own preference download holds that they or their browser sent."""
    customer = preferences.user
    log = preferences.change_logs.get()
    return [
        customer.email,
        customer.username,
        customer.get_full_name(),
        preferences.consent_user_agent,
        preferences.consent_source,
        preferences.language_code,
        log.action,
        log.old_value["note"],
        log.new_value["note"],
        log.notes,
    ]


@pytest.fixture
def preferences():
    """One customer per formula trigger, with it in every value they or their browser sent."""
    return [_customer_with_preferences(i, prefix) for i, prefix in enumerate(TRIGGER_PREFIXES)]


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _admin_export(client, preferences):
    return client.post(
        reverse("admin:accounts_communicationpreference_changelist"),
        {"action": "export_preferences_csv", "_selected_action": [p.pk for p in preferences]},
    )


# --------------------------------------------------------------------------- admin action


def test_admin_preference_export_writes_email_source_and_language_as_text(
    staff_client, preferences
):
    response = _admin_export(staff_client, preferences)

    assert response.status_code == 200
    assert_no_live_formula(response)
    for pref in preferences:
        assert_neutralised(response, pref.user.email, pref.consent_source, pref.language_code)


def test_admin_preference_export_keeps_a_semicolon_email_in_one_cell(staff_client):
    customer = UserFactory(email=SEMICOLON_VALUE + "@example.com")
    pref, _ = CommunicationPreference.objects.get_or_create(user=customer)

    response = _admin_export(staff_client, [pref])

    assert_semicolon_locale_safe(response, SEMICOLON_VALUE + "@example.com")
    # The yes/no columns are written bare, so the spreadsheet reads TRUE/FALSE.
    email_enabled = "True" if pref.email_enabled else "False"
    assert csv_rows(response)[1][1] == email_enabled
    assert f'"{SEMICOLON_VALUE}@example.com",{email_enabled},' in response.content.decode()


# --------------------------------------------------------------------------- own download


@pytest.mark.parametrize("index", range(len(TRIGGER_PREFIXES)))
def test_customer_preference_download_writes_everything_they_sent_as_text(preferences, index):
    pref = preferences[index]

    response = PreferenceExportService.export_to_file(pref.user, format="csv")

    assert response["Content-Type"] == "text/csv"
    assert_no_live_formula(response)
    assert_neutralised(response, *_download_text(pref))


def test_customer_preference_download_keeps_a_semicolon_user_agent_in_one_cell():
    customer = UserFactory()
    CommunicationPreference.objects.update_or_create(
        user=customer, defaults={"consent_user_agent": SEMICOLON_VALUE}
    )

    response = PreferenceExportService.export_to_file(customer, format="csv")

    assert_semicolon_locale_safe(response)


# --------------------------------------------------------------------------- command


@pytest.mark.parametrize("index", range(len(TRIGGER_PREFIXES)))
def test_export_preferences_command_writes_everything_customers_sent_as_text(
    preferences, index, tmp_path
):
    pref = preferences[index]

    call_command(
        "export_preferences",
        user=pref.user.email,
        output_dir=str(tmp_path),
        format="csv",
        stdout=io.StringIO(),
    )

    (written,) = tmp_path.glob("*.csv")
    body = written.read_bytes()
    assert_no_live_formula(body)
    assert_neutralised(body, *_download_text(pref))


def test_export_preferences_command_keeps_a_semicolon_name_in_one_cell(tmp_path):
    customer = UserFactory(first_name=SEMICOLON_VALUE, last_name="")
    CommunicationPreference.objects.get_or_create(user=customer)

    call_command(
        "export_preferences",
        user=customer.email,
        output_dir=str(tmp_path),
        format="csv",
        stdout=io.StringIO(),
    )

    (written,) = tmp_path.glob("*.csv")
    assert_semicolon_locale_safe(written.read_bytes())
