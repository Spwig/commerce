"""Logged requests never run as formulas in the management log export."""

import csv
import io

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from management.models import LogEntry
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

FORMULA = '=HYPERLINK("http://attacker.invalid","Open")'


def _cells(text):
    return {cell for row in csv.reader(io.StringIO(text)) for cell in row}


def test_log_export_neutralises_logged_request_text():
    LogEntry.objects.create(
        container_name="shop", level="INFO", message=FORMULA, timestamp=timezone.now()
    )
    client = Client()
    client.force_login(UserFactory(staff=True))

    response = client.get(
        reverse("admin:management_logentry_export_api"), {"format": "csv", "source": "db"}
    )

    cells = _cells(response.content.decode("utf-8"))
    assert "'" + FORMULA in cells
    assert FORMULA not in cells
