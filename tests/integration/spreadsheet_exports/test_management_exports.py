"""Logged request text exports as text from the management log export."""

from unittest.mock import patch

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from management.models import LogEntry
from management.services.docker_log_service import DockerLogService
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


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _log_export(client, **params):
    return client.get(reverse("admin:management_logentry_export_api"), {"format": "csv", **params})


def _hostile_log_lines():
    """Per trigger: a log line whose every column could carry request text."""
    return [
        {
            "timestamp": f"{prefix}2026-12-11",
            "container": f"{prefix}shop{i}",
            "level": f"{prefix}lvl{i}",
            "message": hostile(f"message{i}", prefix),
            "source": f"{prefix}src{i}",
        }
        for i, prefix in enumerate(TRIGGER_PREFIXES)
    ]


# --------------------------------------------------------------------------- log export


def test_stored_log_export_writes_every_column_as_text(staff_client):
    lines = _hostile_log_lines()
    for line in lines:
        LogEntry.objects.create(
            container_name=line["container"],
            level=line["level"],
            message=line["message"],
            source=line["source"],
            timestamp=timezone.now(),
        )

    response = _log_export(staff_client, source="db")

    assert response.status_code == 200
    assert_no_live_formula(response)
    for line in lines:
        assert_neutralised(response, line["container"], line["level"], line["message"])
        assert_neutralised(response, line["source"])


def test_live_log_export_writes_every_column_as_text(staff_client):
    lines = _hostile_log_lines()

    with patch.object(DockerLogService, "get_recent_logs", return_value=lines):
        response = _log_export(staff_client, source="redis")

    assert response.status_code == 200
    assert_no_live_formula(response)
    for line in lines:
        assert_neutralised(response, *line.values())


def test_log_export_keeps_a_semicolon_message_in_one_cell(staff_client):
    LogEntry.objects.create(
        container_name="shop", level="INFO", message=SEMICOLON_VALUE, timestamp=timezone.now()
    )

    response = _log_export(staff_client, source="db")

    assert_semicolon_locale_safe(response)
