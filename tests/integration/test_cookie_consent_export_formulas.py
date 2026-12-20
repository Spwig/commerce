"""A visitor's browser details never run as a formula in the cookie consent export."""

import csv
import io

import pytest
from django.test import Client
from django.urls import reverse

from core.models import CookieConsentLog
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

FORMULA_AGENT = "=cmd|' /C calc'!A0"


def test_consent_export_neutralises_the_visitor_user_agent():
    log = CookieConsentLog.objects.create(
        action="accept_all", consent_data={"analytics": True}, user_agent=FORMULA_AGENT
    )
    client = Client()
    client.force_login(UserFactory(staff=True))

    response = client.post(
        reverse("admin:core_cookieconsentlog_changelist"),
        {"action": "export_consent_csv", "_selected_action": [log.pk]},
    )

    row = list(csv.reader(io.StringIO(response.content.decode("utf-8"))))[1]
    assert row[3] == "'" + FORMULA_AGENT
