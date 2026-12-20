"""Text from the other platform's data exports as text from the migration report and log."""

import pytest
from django.test import Client
from django.urls import reverse

from migration.models import MigrationJob, MigrationLog, MigrationStep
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


@pytest.fixture
def staff():
    return UserFactory(staff=True)


@pytest.fixture
def staff_client(staff):
    client = Client()
    client.force_login(staff)
    return client


@pytest.fixture
def job(staff):
    return MigrationJob.objects.create(
        created_by=staff,
        platform="woocommerce",
        method="api",
        status="failed",
        products_total=12,
        products_imported=9,
        products_skipped=1,
        products_failed=2,
    )


@pytest.fixture
def logs(job):
    """Per trigger: an error quoting imported data, with it in every free-text column."""
    return [
        MigrationLog.objects.create(
            job=job,
            level="error",
            message=hostile(f"message{i}", prefix),
            source_type=f"{prefix}type{i}",
            source_id=f"{prefix}1+{i}",
            action=f"{prefix}act{i}",
        )
        for i, prefix in enumerate(TRIGGER_PREFIXES)
    ]


def test_migration_report_writes_every_imported_error_as_text(staff_client, job, logs):
    response = staff_client.get(reverse("admin:migration_download_report", args=[job.pk]))

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    assert_no_live_formula(response)
    assert_neutralised(response, *[log.message for log in logs])


def test_migration_report_counts_stay_numbers(staff_client, job):
    MigrationStep.objects.create(
        job=job, step_type="products", items_total=12, items_imported=9, items_failed=2
    )

    response = staff_client.get(reverse("admin:migration_download_report", args=[job.pk]))

    rows = {row[0]: row[1:] for row in csv_rows(response) if row}
    assert rows["Total Items"] == ["12"]
    assert rows["Failed"] == ["2"]
    text = response.content.decode("utf-8")
    assert '"Total Items",12' in text
    assert ",12,9,0,2," in text  # the step row: total, imported, skipped, failed


def test_migration_log_export_writes_every_imported_column_as_text(staff_client, job, logs):
    response = staff_client.get(reverse("admin:migration_download_logs", args=[job.pk]))

    assert response.status_code == 200
    assert_no_live_formula(response)
    for log in logs:
        assert_neutralised(response, log.message, log.source_type, log.source_id, log.action)


def test_migration_exports_keep_a_semicolon_message_in_one_cell(staff_client, job):
    MigrationLog.objects.create(job=job, level="error", message=SEMICOLON_VALUE)

    report = staff_client.get(reverse("admin:migration_download_report", args=[job.pk]))
    log_export = staff_client.get(reverse("admin:migration_download_logs", args=[job.pk]))

    assert_semicolon_locale_safe(report)
    assert_semicolon_locale_safe(log_export)
