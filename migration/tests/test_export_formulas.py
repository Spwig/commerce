"""Data imported from another platform never runs as a formula in migration exports."""

import csv
import io

import pytest
from django.test import Client
from django.urls import reverse

from migration.models import MigrationJob, MigrationLog
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

# A product name from the old store, quoted in the error message.
FORMULA_MESSAGE = '=HYPERLINK("http://attacker.invalid","Product failed")'


@pytest.fixture
def staff_client_and_job():
    staff = UserFactory(staff=True)
    job = MigrationJob.objects.create(
        created_by=staff, platform="woocommerce", method="api", status="failed"
    )
    MigrationLog.objects.create(
        job=job, level="error", message=FORMULA_MESSAGE, source_type="product", source_id="-1+1"
    )
    client = Client()
    client.force_login(staff)
    return client, job


def _cells(response):
    rows = csv.reader(io.StringIO(response.content.decode("utf-8")))
    return {cell for row in rows for cell in row}


def test_migration_report_neutralises_imported_values(staff_client_and_job):
    client, job = staff_client_and_job

    response = client.get(reverse("admin:migration_download_report", args=[job.pk]))

    cells = _cells(response)
    assert "'" + FORMULA_MESSAGE in cells
    assert FORMULA_MESSAGE not in cells


def test_migration_log_export_neutralises_imported_values(staff_client_and_job):
    client, job = staff_client_and_job

    response = client.get(reverse("admin:migration_download_logs", args=[job.pk]))

    cells = _cells(response)
    assert {"'" + FORMULA_MESSAGE, "'-1+1"} <= cells
