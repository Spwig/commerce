"""The jobs that run in the background by themselves."""

import subprocess
import sys
from datetime import timedelta
from unittest import mock

import pytest
from django.conf import settings
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from core.models import TrustedDevice
from core.tasks import cleanup_expired_trusted_devices
from geoip.models import PageView, VisitorLocation
from geoip.tasks import _delete_in_batches, cleanup_old_visitors
from tests.factories import UserFactory

pytestmark = [pytest.mark.integration]


# Scheduled, but the worker has never known it, so the statistics are only sent when a store
# starts. Before it is registered, it must stop waiting for up to an hour inside the worker:
# emails and payments would wait with it.
NOT_REGISTERED_YET = {"core.telemetry.tasks.send_daily_telemetry"}


# What ``celery -A core worker`` does before it takes tasks
START_WORKER = """
from celery.app.utils import find_app
app = find_app("core")
app.loader.init_worker()
print(*app.tasks, sep="\\n")
"""


def test_every_scheduled_task_exists():
    """
    The worker refuses a task it does not know, and nothing else says so.

    It is asked in a process of its own, because other tests import tasks that it doesn't.
    """
    worker = subprocess.run(
        [sys.executable, "-c", START_WORKER],
        cwd=settings.BASE_DIR,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert worker.returncode == 0, worker.stderr
    scheduled = {entry["task"] for entry in settings.CELERY_BEAT_SCHEDULE.values()}
    assert scheduled - set(worker.stdout.splitlines()) <= NOT_REGISTERED_YET


@pytest.mark.django_db
def test_old_visitors_are_deleted_in_batches():
    visitors = VisitorLocation.objects.bulk_create(
        VisitorLocation(ip_address=f"10.0.0.{n}", session_key=f"visitor-{n}", is_bot=n % 2 == 0)
        for n in range(7)
    )
    recent = visitors[0]
    page = PageView.objects.create(
        visitor=visitors[1], session_key="visitor-1", url="/", url_path="/"
    )
    old = timezone.now() - timedelta(days=200)
    VisitorLocation.objects.exclude(pk=recent.pk).update(last_seen=old)

    with mock.patch("geoip.tasks._delete_in_batches.__defaults__", (2,)):
        assert cleanup_old_visitors() == 6

    assert list(VisitorLocation.objects.all()) == [recent]
    page.refresh_from_db()
    assert page.visitor is None  # the page views stay for the statistics


@pytest.mark.django_db
def test_visitors_are_not_sorted_by_their_last_visit_for_every_batch():
    """That would read and sort all that are left, each time."""
    VisitorLocation.objects.bulk_create(
        VisitorLocation(ip_address=f"10.0.0.{n}", session_key=f"visitor-{n}") for n in range(5)
    )
    with CaptureQueriesContext(connection) as queries:
        assert _delete_in_batches(VisitorLocation.objects.all(), size=2) == 5
    batches = [query["sql"] for query in queries if "LIMIT 2" in query["sql"]]
    assert len(batches) >= 3
    assert not any("last_seen" in sql.partition("ORDER BY")[2] for sql in batches)


@pytest.mark.django_db
def test_expired_trusted_devices_are_counted_and_deleted():
    """It deleted them and then ended with an error."""
    user = UserFactory()
    now = timezone.now()
    for name, expires in (("old", now - timedelta(days=40)), ("valid", now + timedelta(days=5))):
        TrustedDevice.objects.create(
            user=user, device_token_hash=name, device_name=name, expires_at=expires
        )

    result = cleanup_expired_trusted_devices()

    assert (result["status"], result["total_deleted"]) == ("success", 1)
    assert TrustedDevice.objects.get().device_name == "valid"
