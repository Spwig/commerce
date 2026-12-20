"""The migration wizard's error details are escaped."""

import uuid

import pytest
from django.template.loader import render_to_string

PAYLOAD = "</textarea><script>alert(1)</script>"


pytestmark = pytest.mark.django_db


def test_migration_error_context_is_escaped():
    from types import SimpleNamespace

    log = SimpleNamespace(created_at=None, message="m", context=PAYLOAD)
    job = SimpleNamespace(pk=uuid.uuid4(), id=uuid.uuid4(), status="failed")
    html = render_to_string(
        "admin/migration/wizard/step6_complete.html",
        {"job": job, "error_logs": [log], "steps": [], "grouped_links": []},
    )
    assert PAYLOAD not in html
    assert "&lt;/textarea&gt;&lt;script&gt;" in html
