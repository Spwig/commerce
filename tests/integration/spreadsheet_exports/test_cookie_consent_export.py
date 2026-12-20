"""What a visitor's browser sends with a cookie choice exports as text from the consent log."""

import json

import pytest
from django.core.cache import cache
from django.test import Client
from django.urls import reverse

from core.models import CookieConsentLog
from tests.factories import UserFactory

from .sheet_checks import (
    SEMICOLON_VALUE,
    TRIGGER_PREFIXES,
    assert_neutralised,
    assert_no_live_formula,
    assert_semicolon_locale_safe,
    hostile,
)

pytestmark = pytest.mark.django_db


def _record_consent(user_agent, ip, customer=None):
    """A visitor (signed in as ``customer`` when given) saves a cookie choice from the banner."""
    visitor = Client(REMOTE_ADDR=ip, HTTP_USER_AGENT=user_agent)
    if customer is not None:
        visitor.force_login(customer, backend="django.contrib.auth.backends.ModelBackend")
    response = visitor.post(
        reverse("cookie_consent"),
        data=json.dumps({"analytics": True, "marketing": False}),
        content_type="application/json",
    )
    assert response.status_code == 200


@pytest.fixture
def consent_logs():
    """Per trigger: a signed-in customer whose browser and email both start a formula."""
    cache.clear()
    agents = []
    for i, prefix in enumerate(TRIGGER_PREFIXES):
        agent = hostile(f"agent{i}", prefix)
        customer = UserFactory(email=f"{prefix}cmd{i}@example.com")
        _record_consent(agent, f"198.51.100.{i + 1}", customer)
        agents.append((agent, customer.email))
    _record_consent(SEMICOLON_VALUE, "198.51.100.200")
    assert CookieConsentLog.objects.count() == len(TRIGGER_PREFIXES) + 1
    return agents


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _export(client):
    return client.post(
        reverse("admin:core_cookieconsentlog_changelist"),
        {
            "action": "export_consent_csv",
            "_selected_action": list(CookieConsentLog.objects.values_list("pk", flat=True)),
        },
    )


def test_consent_export_writes_browser_details_and_emails_as_text(staff_client, consent_logs):
    response = _export(staff_client)

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    assert_no_live_formula(response)
    for agent, email in consent_logs:
        assert_neutralised(response, agent, email)


def test_consent_export_keeps_a_semicolon_user_agent_in_one_cell(staff_client, consent_logs):
    response = _export(staff_client)

    assert_semicolon_locale_safe(response)
    # The consent choices are written bare, as the spreadsheet's TRUE/FALSE.
    assert response.content.decode("utf-8").splitlines()[1].endswith(",True,False,False")
