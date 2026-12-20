"""
Backups and restores, with the real PostgreSQL tools and a real database swap.

The promise under test: a restore that fails for any reason leaves the store exactly
as it was.
"""

import errno
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import psycopg2
import pytest
from asgiref.sync import async_to_sync
from botocore.exceptions import ClientError
from celery import Signature, current_app
from celery.exceptions import Ignore
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.db import OperationalError, connection, router
from django.db.backends.base.base import BaseDatabaseWrapper
from django.urls import reverse
from django.utils import timezone
from django_celery_beat.models import IntervalSchedule, PeriodicTask
from djmoney.money import Money

from catalog.models import GiftCard, Product
from catalog.tasks import issue_gift_cards_for_order
from core.celery_utils import acts_by_itself, automation_is_paused
from core.db_router import BackgroundTaskRouter
from core.middleware.maintenance import STORE_PAUSED_KEY
from core.models import SiteSettings
from management import tasks
from management.models import (
    BackupRemoteUpload,
    BackupSchedule,
    DeploymentBackup,
    RemoteStorageDestination,
    SystemRestore,
    SystemStatus,
    SystemUpgrade,
)
from management.services import backup_service
from management.services.backup_service import (
    BackupError,
    create_archive,
    only_one,
    restore_archive,
)
from orders.models import Order, Refund
from subscriptions.event_processor import SubscriptionEventProcessor
from subscriptions.events import SubscriptionEvent, SubscriptionEventType
from subscriptions.manager import SubscriptionManager
from subscriptions.models import CustomerSubscription
from subscriptions.tasks import (
    process_due_subscriptions,
    process_dunning_retries,
    process_grace_period_expirations,
)
from tests.factories import (
    BillingCycleLogFactory,
    CustomerSubscriptionFactory,
    MediaAssetFactory,
    OrderFactory,
    OrderItemFactory,
    PaymentTokenFactory,
    PlanPricingTierFactory,
    ProductFactory,
)

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.integration,
    pytest.mark.skipif(shutil.which("pg_dump") is None, reason="needs the PostgreSQL 16 tools"),
]


def _allow_second_database(monkeypatch):
    """Django's tests only allow databases that are in the settings."""
    guard = BaseDatabaseWrapper.ensure_connection

    def ensure_connection(self):
        if self.alias == "restoring" and self.connection is None:
            with self.wrap_database_errors:
                self.connect()
        else:
            guard(self)

    monkeypatch.setattr(BaseDatabaseWrapper, "ensure_connection", ensure_connection)


@pytest.fixture(autouse=True)
def store(settings, tmp_path, site_settings, admin_user, monkeypatch):
    """A store with an owner, one product and one image."""
    settings.BACKUP_DIR = tmp_path / "backups"
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.BACKUP_PASSPHRASE = ""
    (settings.MEDIA_ROOT / "library").mkdir(parents=True)
    (settings.MEDIA_ROOT / "library" / "rose.jpg").write_bytes(b"rose")
    ProductFactory(name="Rose oil", slug="rose-oil")
    monkeypatch.setattr(backup_service, "SETTLE_SECONDS", 0)
    monkeypatch.setattr(backup_service, "_wait_for_jobs", lambda: None)
    monkeypatch.setattr(backup_service, "_in_container", lambda: False)
    _allow_second_database(monkeypatch)
    yield
    monkeypatch.undo()
    for name in _other_databases():
        backup_service._drop_quietly(name)


@pytest.fixture
def owner(client, admin_user):
    client.force_login(admin_user)
    return client


def _body(response):
    async def read():
        return b"".join([piece async for piece in response.streaming_content])

    return async_to_sync(read)()


def _restore(*args, **kwargs):
    with only_one():
        return restore_archive(*args, **kwargs)


def _names():
    return set(Product.objects.values_list("name", flat=True))


def _other_databases():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT datname FROM pg_database WHERE datname LIKE %s",
            [connection.settings_dict["NAME"] + "\\_re%"],
        )
        return [row[0] for row in cursor.fetchall()]


def _change_store():
    Product.objects.update(name="Changed")


def _maintenance():
    return SiteSettings.objects.get(pk=1).maintenance_mode


def _assert_untouched(settings):
    assert _names() == {"Changed"}
    assert _other_databases() == []
    assert _maintenance() is False
    assert list(settings.BACKUP_DIR.glob("work_*")) == []


def _rebuild(path, *, change=None, extra=()):
    """Copy an archive, changing files by name and adding entries before the last one."""
    target = path.with_name("rebuilt.tar.gz")
    with tarfile.open(path) as old, tarfile.open(target, "w:gz") as new:
        entries = [(e, old.extractfile(e).read() if e.isfile() else b"") for e in old]
        end = entries.pop()[0]
        entries += extra
        entries.append((end, json.dumps({"entries": len(entries)}).encode()))
        for entry, data in entries:
            data = (change or {}).get(Path(entry.name).name, lambda d: d)(data)
            entry.size = len(data)
            new.addfile(entry, io.BytesIO(data))
    return target


# --- the archive


def test_archive_is_private_complete_and_leaves_nothing_behind(settings):
    result = create_archive("full")
    assert result["path"].parent == settings.BACKUP_DIR
    assert result["path"].stat().st_mode & 0o077 == 0
    assert settings.BACKUP_DIR.stat().st_mode & 0o077 == 0
    assert [p.name for p in settings.BACKUP_DIR.iterdir()] == [result["path"].name]
    with tarfile.open(result["path"]) as tar:
        names = [name.split("/", 1)[1] for name in tar.getnames()]
    assert names[:3] == ["manifest.json", "database.dump", "media/library/rose.jpg"]


def test_only_encrypted_archives_have_the_keys_a_new_server_needs(settings, tmp_path):
    settings.SECRET_KEY, settings.EMAIL_ENCRYPTION_KEY = "one", "two"
    settings.SHIPPING_ENCRYPTION_KEY = None
    settings.BACKUP_PASSPHRASE = "correct horse"

    def keys(path):
        with tarfile.open(path) as tar:
            found = [e for e in tar if "/config/" in e.name]
            return tar.extractfile(found[0]).read().decode() if found else None

    assert keys(create_archive("full")["path"]) is None
    encrypted = create_archive("full", encrypt=True)
    assert "config" in encrypted["manifest"]["components"]
    backup_service._decrypt(encrypted["path"], tmp_path / "open.tar.gz")
    assert keys(tmp_path / "open.tar.gz") == "SPWIG_SECRET_KEY=one\nEMAIL_ENCRYPTION_KEY=two\n"
    with pytest.raises(BackupError, match="must be encrypted"):
        create_archive("config")


def test_two_names_for_one_file_are_both_restored(settings):
    folder = settings.MEDIA_ROOT / "library"
    (folder / "same.jpg").hardlink_to(folder / "rose.jpg")
    archive = create_archive("media")["path"]
    shutil.rmtree(folder)
    _restore(archive)
    assert {p.name: p.read_bytes() for p in folder.iterdir()} == {
        "rose.jpg": b"rose",
        "same.jpg": b"rose",
    }


def test_files_deleted_during_a_backup_are_left_out(settings, monkeypatch):
    """Another job can move or delete a file at any moment."""
    gone = settings.MEDIA_ROOT / "library" / "gone.jpg"
    gone.write_bytes(b"gone")
    real = os.walk

    def walk(root):
        for found in real(root):
            gone.unlink(missing_ok=True)  # after the folder was listed
            yield found

    monkeypatch.setattr(backup_service.os, "walk", walk)
    with tarfile.open(create_archive("media")["path"]) as tar:
        names = [Path(name).name for name in tar.getnames()]
    assert names == ["manifest.json", "rose.jpg", "end.json"]


def test_missing_media_folder_is_an_error(settings):
    MediaAssetFactory()
    shutil.rmtree(settings.MEDIA_ROOT)
    with pytest.raises(BackupError, match="can't find any"):
        create_archive("full")
    assert create_archive("db")["size"] > 0


def test_media_in_remote_storage_is_an_error_not_a_backup_without_images(settings):
    archive = create_archive("full")["path"]
    settings.STORAGES = {
        **settings.STORAGES,
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
    }
    with pytest.raises(BackupError, match="remote storage such as S3"):
        create_archive("full")
    assert create_archive("db")["size"] > 0
    _change_store()
    with pytest.raises(BackupError, match="remote storage such as S3"):
        _restore(archive)
    assert _names() == {"Changed"}
    _restore(archive, media=False)
    assert _names() == {"Rose oil"}


@pytest.mark.parametrize("missing", ["backups", "media files"])
def test_folder_that_goes_with_the_container_is_refused(settings, monkeypatch, missing):
    archive = create_archive("full")["path"]
    lasting = settings.MEDIA_ROOT if missing == "backups" else settings.BACKUP_DIR
    monkeypatch.setattr(backup_service, "_in_container", lambda: True)
    monkeypatch.setattr(
        backup_service.os.path, "ismount", lambda path: Path(path) in (Path("/"), lasting)
    )
    with pytest.raises(BackupError, match=f"no volume for {missing}"):
        create_archive("full")
    if missing == "media files":
        with pytest.raises(BackupError, match="no volume for media files"):
            _restore(archive)


def test_full_disk_is_refused_before_starting(monkeypatch, settings):
    usage = shutil.disk_usage(settings.MEDIA_ROOT)._replace(free=1000)
    monkeypatch.setattr(backup_service.shutil, "disk_usage", lambda path: usage)
    with pytest.raises(BackupError, match="Not enough free disk space"):
        create_archive("full")
    assert list(settings.BACKUP_DIR.iterdir()) == []


def test_disk_filling_up_halfway_leaves_nothing_behind(monkeypatch, settings):
    def full(self, *args, **kwargs):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(tarfile.TarFile, "add", full)
    with pytest.raises(OSError, match="No space left"):
        create_archive("full")
    assert list(settings.BACKUP_DIR.iterdir()) == []


# --- a good restore


def test_restore_brings_back_data_and_media(settings):
    archive = create_archive("full")["path"]
    _change_store()
    ProductFactory(name="Added later")
    image = settings.MEDIA_ROOT / "library" / "rose.jpg"
    image.write_bytes(b"replaced")
    (settings.MEDIA_ROOT / "library" / "later.jpg").write_bytes(b"later")

    _restore(archive)

    assert _names() == {"Rose oil"}
    assert image.read_bytes() == b"rose"
    assert (settings.MEDIA_ROOT / "library" / "later.jpg").exists()
    replaced = _other_databases()
    assert len(replaced) == 1 and "_replaced_" in replaced[0]
    backup_service.drop_replaced_databases(timezone.now() + timedelta(days=6))
    assert _other_databases() == replaced
    backup_service.drop_replaced_databases(timezone.now() + timedelta(days=8))
    assert _other_databases() == []
    ProductFactory(name="Still works")  # sequences are right


def test_restore_migrates_a_backup_from_an_older_version(monkeypatch):
    """The backup is made with one migration missing, like an older version's."""

    def has_constraint():
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT count(*) FROM pg_constraint WHERE conname = 'wallet_txn_amount_positive'"
            )
            return cursor.fetchone()[0] == 1

    call_command("migrate", "wallet", "0002", verbosity=0)
    try:
        assert not has_constraint()
        archive = create_archive("db")["path"]
    finally:
        call_command("migrate", "wallet", verbosity=0)
    _change_store()
    monkeypatch.setattr(backup_service, "__version__", "99.0.0")
    assert _restore(archive)["restart"] is True
    assert _names() == {"Rose oil"}
    assert has_constraint()


def test_encrypted_backup_needs_the_passphrase(settings):
    with pytest.raises(BackupError, match="BACKUP_PASSPHRASE"):
        create_archive("db", encrypt=True)
    settings.BACKUP_PASSPHRASE = "correct horse"
    archive = create_archive("db", encrypt=True)["path"]
    assert archive.name.endswith(".tar.gz.gpg")
    _change_store()

    settings.BACKUP_PASSPHRASE = "wrong"
    with pytest.raises(BackupError, match="gpg failed"):
        _restore(archive)
    _assert_untouched(settings)

    settings.BACKUP_PASSPHRASE = "correct horse"
    _restore(archive)
    assert _names() == {"Rose oil"}


def test_encryption_works_in_a_folder_with_a_long_name(settings, tmp_path):
    """gpg keeps a socket in its folder, and the path of a socket has to be short."""
    settings.BACKUP_PASSPHRASE = "correct horse"
    settings.BACKUP_DIR = tmp_path / ("long" * 30)
    archive = create_archive("db", encrypt=True)["path"]
    _change_store()
    _restore(archive)
    assert _names() == {"Rose oil"}


def test_file_that_was_never_encrypted_is_refused(settings, tmp_path):
    """gpg --decrypt takes such a file without an error. Anyone could have made it."""
    settings.BACKUP_PASSPHRASE = "correct horse"
    forged = settings.BACKUP_DIR / "forged.tar.gz.gpg"
    plain = create_archive("db")["path"]
    command = ["gpg", "--homedir", tempfile.mkdtemp(), "--batch", "--store", "-o", forged, plain]
    subprocess.run(command, check=True, capture_output=True)
    _change_store()
    with pytest.raises(BackupError, match="not encrypted with this store's passphrase"):
        _restore(forged)
    _assert_untouched(settings)


# --- what the restored store must not do again


def _in_worker(task, *args):
    """Run a job the way a background worker does."""
    task.push_request(
        id="job", args=args, kwargs={}, called_directly=False, is_eager=False, retries=0
    )
    try:
        return task(*args)
    finally:
        task.pop_request()


def test_subscriptions_charged_since_the_backup_are_not_charged_again(owner, admin_user):
    charged = CustomerSubscriptionFactory(due=True)
    cancelled = CustomerSubscriptionFactory()
    archive = create_archive("db")["path"]
    _in_worker(process_due_subscriptions)
    charged.refresh_from_db()
    assert (charged.billing_cycle_count, charged.last_billing_status) == (1, "successful")
    cancelled.status = "canceled"
    cancelled.save()
    CustomerSubscriptionFactory()

    _restore(archive)
    owner.force_login(admin_user)  # a restore signs everyone out

    # Paused until the owner resumes it ...
    due = CustomerSubscriptionFactory(due=True)
    with pytest.raises(Ignore):
        _in_worker(process_due_subscriptions)
    due.refresh_from_db()
    assert due.billing_cycle_count == 0
    # ... who is told what to look at ...
    for page in ("admin:management_restore", "admin:management_system_dashboard"):
        text = owner.get(reverse(page)).content.decode()
        assert "Automatic jobs are paused" in text
        assert "1 subscriptions were charged after" in text
        assert str(cancelled.subscription_id) in text
        assert "1 subscriptions were started after" in text
    # ... and then only what is really due is charged.
    page = owner.get(reverse("admin:management_resume_automation"))
    assert str(cancelled.subscription_id) in page.content.decode()
    with pytest.raises(Ignore):  # looking at the page resumes nothing
        _in_worker(process_due_subscriptions)
    owner.post(reverse("admin:management_resume_automation"))
    _in_worker(process_due_subscriptions)
    paid_on = charged.last_billing_date
    for subscription in (due, charged):
        subscription.refresh_from_db()
        assert subscription.billing_cycle_count == 1
    # A second charge would have left a log and a new date.
    assert due.billing_logs.count() == 1
    assert charged.billing_logs.count() == 1  # the one from before the restore
    assert charged.last_billing_date == paid_on
    text = owner.get(reverse("admin:management_restore")).content.decode()
    assert "Automatic jobs are paused" not in text


@pytest.mark.parametrize("grace_is_over", [False, True])
def test_payment_recovered_since_the_backup_is_not_collected_again(
    owner, admin_user, grace_is_over
):
    """A failed payment that the customer has made good must not be retried or punished."""
    subscription = CustomerSubscriptionFactory(
        status="past_due", grace_period_end_date=timezone.now() + timedelta(days=5)
    )
    # Refused by the provider (a failure with no known refusal is left for staff)
    failed = BillingCycleLogFactory(
        subscription=subscription, cycle_number=1, status="failed", error_code="card_declined"
    )
    type(failed).objects.update(billing_date=timezone.now() - timedelta(days=3))
    archive = create_archive("db")["path"]
    _in_worker(process_dunning_retries)
    subscription.refresh_from_db()
    paid_on = subscription.last_billing_date
    assert (subscription.status, subscription.grace_period_end_date) == ("active", None)

    _restore(archive)
    if grace_is_over:  # the owner resumes the jobs a week later
        CustomerSubscription.objects.filter(grace_period_end_date__isnull=False).update(
            grace_period_end_date=timezone.now() - timedelta(days=2)
        )
    owner.force_login(admin_user)
    owner.post(reverse("admin:management_resume_automation"))
    for job in (
        process_dunning_retries,
        process_grace_period_expirations,
        process_due_subscriptions,
    ):
        _in_worker(job)

    subscription.refresh_from_db()
    assert (subscription.status, subscription.last_billing_date) == ("active", paid_on)
    assert list(subscription.billing_logs.values_list("status", flat=True)) == ["successful"]


def _charge(subscription):
    SubscriptionManager(subscription.payment_provider_account).process_billing_cycle(subscription)


def _cancel(subscription, how="immediate"):
    status = "canceled" if how == "immediate" else "active"
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        status=status, cancellation_type=how, canceled_at=timezone.now()
    )


def _pause(subscription):
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        status="paused",
        paused_at=timezone.now(),
        pause_reason="holiday",
        auto_resume_date=timezone.now() + timedelta(days=30),
    )


SINCE_THE_BACKUP = {
    "cancelled now": (_cancel, "stay cancelled"),
    "cancelled at period end": (lambda s: _cancel(s, "end_of_period"), "stay cancelled"),
    "paused": (_pause, "stay paused"),
    "charged, then cancelled": (lambda s: (_charge(s), _cancel(s)), "stay cancelled"),
    "charged, then paused": (lambda s: (_charge(s), _pause(s)), "stay paused"),
}


@pytest.mark.parametrize("what", SINCE_THE_BACKUP)
def test_customers_who_stopped_since_the_backup_are_not_charged(owner, admin_user, what):
    change, told = SINCE_THE_BACKUP[what]
    subscription = CustomerSubscriptionFactory(due="charged" in what)
    archive = create_archive("db")["path"]
    change(subscription)
    subscription.refresh_from_db()
    state = {
        f.attname: getattr(subscription, f.attname) for f in subscription._meta.concrete_fields
    }
    logs = subscription.billing_logs.count()

    _restore(archive)

    subscription.refresh_from_db()
    for name, value in state.items():
        assert getattr(subscription, name) == value, name
    owner.force_login(admin_user)
    text = owner.get(reverse("admin:management_resume_automation")).content.decode()
    assert told in text
    assert f"{subscription.user.email} ({subscription.subscription_id})" in text
    owner.post(reverse("admin:management_resume_automation"))
    # The day the next payment would have been due
    CustomerSubscription.objects.update(next_billing_date=timezone.now() - timedelta(hours=1))
    for job in (process_due_subscriptions, process_dunning_retries):
        _in_worker(job)
    assert subscription.billing_logs.count() == logs


def test_every_stopped_subscription_is_named_however_many(owner, admin_user):
    subscriptions = [CustomerSubscriptionFactory() for _ in range(60)]
    archive = create_archive("db")["path"]
    CustomerSubscription.objects.update(status="canceled", cancellation_type="immediate")
    _restore(archive)
    note = SystemStatus.get_instance().automation_note
    assert all(str(subscription.subscription_id) in note for subscription in subscriptions)


def test_paused_subscription_that_was_resumed_since_stays_resumed():
    subscription = CustomerSubscriptionFactory()
    _pause(subscription)
    archive = create_archive("db")["path"]
    CustomerSubscription.objects.update(
        status="active", paused_at=None, pause_reason="", auto_resume_date=None
    )
    _restore(archive)
    subscription.refresh_from_db()
    assert (subscription.status, subscription.paused_at) == ("active", None)
    assert subscription.auto_resume_date is None


def test_ending_subscription_that_was_paid_since_runs_to_its_end():
    """Overdue in the backup and set to end with its period, then the customer paid."""
    subscription = CustomerSubscriptionFactory(
        status="past_due",
        cancellation_type="end_of_period",
        grace_period_end_date=timezone.now() + timedelta(days=5),
    )
    archive = create_archive("db")["path"]
    paid_until = timezone.now() + timedelta(days=30)
    CustomerSubscription.objects.update(
        status="active",
        grace_period_end_date=None,
        last_billing_date=timezone.now(),
        current_period_end=paid_until,
    )
    _restore(archive)
    _in_worker_after_resume(process_grace_period_expirations)
    subscription.refresh_from_db()
    assert (subscription.status, subscription.current_period_end) == ("active", paid_until)


def _in_worker_after_resume(job):
    backup_service.resume_automation()
    _in_worker(job)


def test_subscription_deleted_since_the_backup_is_not_charged():
    subscription = CustomerSubscriptionFactory()
    backup = _backup(backup_type="db")
    CustomerSubscription.objects.all().delete()
    restore = SystemRestore.objects.create(source_backup=backup)
    assert tasks.run_restore.apply(args=[restore.pk]).get()["success"]
    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert str(subscription.subscription_id) in SystemStatus.get_instance().automation_note


def _run_restore(backup):
    restore = SystemRestore.objects.create(source_backup=backup)
    return restore, tasks.run_restore.apply(args=[restore.pk]).get()


@pytest.mark.parametrize("files_fail", [False, True])
def test_undoing_a_restore_keeps_subscriptions_started_in_between(monkeypatch, files_fail):
    """They are not in the older backup the store runs on, but nobody deleted them."""
    old = _backup(backup_type="full")
    started_since = CustomerSubscriptionFactory()

    def broken(*args):
        raise OSError("disk error")

    with pytest.MonkeyPatch.context() as patch:
        if files_fail:
            patch.setattr(backup_service, "_put_files_back", broken)
        restore, result = _run_restore(old)
    assert result["success"] is not files_fail
    assert not CustomerSubscription.objects.exists()

    restore.refresh_from_db()
    _, result = _run_restore(restore.pre_restore_backup)
    assert result["success"], result
    started_since.refresh_from_db()
    assert started_since.status == "active"


def test_second_and_newer_backup_on_a_new_server_wins():
    """The store then runs on the first one, whose subscriptions are older."""
    cancelled, paused, paid, overdue = (CustomerSubscriptionFactory() for _ in range(4))
    first = create_archive("db")["path"]
    cancelled.status, cancelled.cancellation_type = "canceled", "immediate"
    paused.status, paused.paused_at = "paused", timezone.now()
    paid.last_billing_date, paid.billing_cycle_count = timezone.now(), 1
    overdue.status = "past_due"
    for subscription in (cancelled, paused, paid, overdue):
        subscription.save()
    BillingCycleLogFactory(subscription=paid, cycle_number=1, status="successful")
    second = create_archive("db")["path"]
    CustomerSubscription.objects.all().delete()  # a new server knows none of them

    for archive in (first, second):
        call_command("restore_backup", str(archive), "--yes", stdout=io.StringIO())

    for subscription in (cancelled, paused, paid, overdue):
        expected = (subscription.status, subscription.billing_cycle_count)
        subscription.refresh_from_db()
        assert (subscription.status, subscription.billing_cycle_count) == expected
    assert paid.billing_logs.count() == 1


@pytest.mark.parametrize("what", ["scheduled", "withdrawn"])
def test_plan_change_between_two_backups_is_kept_on_a_new_server(what):
    """Otherwise the customer is charged the wrong price at the next renewal."""
    new_tier = PlanPricingTierFactory()
    # A plan change needs a plan that the product is sold with
    product = ProductFactory(is_subscription_enabled=True, subscription_plans=[new_tier.plan])
    subscription = CustomerSubscriptionFactory(product=product)
    manager = SubscriptionManager(subscription.payment_provider_account)

    def schedule():
        manager.change_plan(subscription, new_tier.plan, new_tier, mode="at_renewal")

    if what == "withdrawn":
        schedule()
    first = create_archive("db")["path"]
    schedule() if what == "scheduled" else subscription.cancel_scheduled_plan_change()
    second = create_archive("db")["path"]
    CustomerSubscription.objects.all().delete()
    for archive in (first, second):
        call_command("restore_backup", str(archive), "--yes", stdout=io.StringIO())
    subscription.refresh_from_db()
    assert subscription.has_scheduled_plan_change() is (what == "scheduled")


def test_customer_deleted_since_the_backup_does_not_stop_the_restore(monkeypatch):
    """With PgBouncer, a router sends lookups without a database to the live one."""
    monkeypatch.setattr(router, "routers", [BackgroundTaskRouter()])
    subscription = CustomerSubscriptionFactory()
    backup = _backup(backup_type="db")
    CustomerSubscription.objects.all().delete()
    subscription.user.delete()
    _, result = _run_restore(backup)
    assert result["success"], result
    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert subscription.user.email in SystemStatus.get_instance().automation_note


def test_owner_is_told_about_cards_and_plans_the_backup_does_not_know():
    new_card, new_plan = CustomerSubscriptionFactory(), CustomerSubscriptionFactory()
    old_plan, old_tier = new_plan.plan_id, new_plan.pricing_tier_id
    archive = create_archive("db")["path"]
    new_card.payment_token = PaymentTokenFactory(
        user=new_card.user, provider_account=new_card.payment_provider_account
    )
    new_card.save()
    new_plan.pricing_tier = PlanPricingTierFactory(plan=new_plan.plan)
    new_plan.save()
    _restore(archive)
    card, plan = SystemStatus.get_instance().automation_note.splitlines()
    assert "The old card will be charged" in card and str(new_card.subscription_id) in card
    assert "old plan and price again" in plan and str(new_plan.subscription_id) in plan
    new_plan.refresh_from_db()
    assert (new_plan.plan_id, new_plan.pricing_tier_id) == (old_plan, old_tier)


def test_change_reported_by_the_payment_provider_counts_as_a_change():
    """A restore keeps the copy that was changed last, so the date has to move."""
    subscription = CustomerSubscriptionFactory(provider_subscription_id="sub_1")
    before = timezone.now() - timedelta(days=1)
    CustomerSubscription.objects.update(updated_at=before)
    event = SubscriptionEvent(
        event_type=SubscriptionEventType.CANCELED,
        event_id="evt_1",
        source="webhook",
        provider_subscription_id="sub_1",
    )
    SubscriptionEventProcessor.process_event(event)
    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert subscription.updated_at > before


def test_new_server_keeps_the_subscriptions_from_the_backup():
    """Its own database is empty, which says nothing about them."""
    subscription = CustomerSubscriptionFactory()
    archive = create_archive("db")["path"]
    CustomerSubscription.objects.all().delete()
    out = io.StringIO()
    call_command("restore_backup", str(archive), "--yes", stdout=out)
    subscription.refresh_from_db()
    assert subscription.status == "active"
    assert "deleted after the backup was made are active again" in out.getvalue()


def test_new_records_never_get_the_number_of_one_from_before_the_restore():
    """Jobs, payment providers and links still use the old numbers."""
    archive = create_archive("db")["path"]
    after_backup = [OrderFactory().pk, OrderFactory().pk]
    backups = DeploymentBackup.objects.create(name="x", status="failed").pk
    _restore(archive)
    assert not Order.objects.filter(pk__in=after_backup).exists()
    assert OrderFactory().pk > max(after_backup)
    assert DeploymentBackup.objects.create(name="y", status="failed").pk > backups


@pytest.mark.parametrize(
    ("payment_status", "issued"), [("unpaid", 0), ("paid", 1), ("partially_refunded", 1)]
)
def test_gift_cards_are_only_issued_for_paid_orders(payment_status, issued):
    """A job left from before a restore can name an order that nobody has paid."""
    order = OrderFactory(payment_status=payment_status)
    price = Money("50.00", "USD")
    OrderItemFactory(
        order=order,
        product=ProductFactory(product_type="gift_card", price=price),
        unit_price=price,
        total_price=price,
        gift_card_data={"recipient_email": "friend@test.spwig.com"},
    )
    GiftCard.objects.all().delete()
    issue_gift_cards_for_order(order.pk)
    assert GiftCard.objects.count() == issued


def test_negative_refund_does_not_add_gift_cards():
    order = OrderFactory(payment_status="partially_refunded")
    price = Money("50.00", "USD")
    item = OrderItemFactory(
        order=order,
        product=ProductFactory(product_type="gift_card", price=price),
        unit_price=price,
        total_price=price,
        gift_card_data={"recipient_email": "friend@test.spwig.com"},
    )
    Refund.objects.create(
        order=order,
        refund_type="partial",
        reason="other",
        status="completed",
        total_amount=price,
        items_json=[{"order_item_id": item.pk, "quantity": -3}],
    )
    issue_gift_cards_for_order(order.pk)
    assert GiftCard.objects.count() == 1


def test_no_gift_card_for_a_line_that_was_refunded():
    order = OrderFactory(payment_status="partially_refunded")
    price = Money("50.00", "USD")
    kept, refunded = (
        OrderItemFactory(
            order=order,
            product=ProductFactory(product_type="gift_card", price=price),
            unit_price=price,
            total_price=price,
            gift_card_data={"recipient_email": "friend@test.spwig.com"},
        )
        for _ in range(2)
    )
    Refund.objects.create(
        order=order,
        refund_type="partial",
        reason="other",
        status="completed",
        total_amount=price,
        items_json=[{"order_item_id": refunded.pk, "quantity": 1, "amount": "50.00"}],
    )
    issue_gift_cards_for_order(order.pk)
    assert list(GiftCard.objects.values_list("order_item", flat=True)) == [kept.pk]


def test_owner_sees_the_pause_on_every_admin_page(owner, client):
    home = reverse("admin:index")
    assert "Automatic jobs are paused" not in owner.get(home, follow=True).content.decode()
    SystemStatus.objects.update_or_create(pk=1, defaults={"automation_paused_at": timezone.now()})
    assert "Automatic jobs are paused" in owner.get(home, follow=True).content.decode()


def test_automatic_jobs_can_be_resumed_from_the_command_line():
    SystemStatus.objects.update_or_create(
        pk=1, defaults={"automation_paused_at": timezone.now(), "automation_note": "look here"}
    )
    out = io.StringIO()
    call_command("resume_automation", stdout=out)
    assert "look here" in out.getvalue() and automation_is_paused()
    call_command("resume_automation", "--yes", stdout=out)
    assert not automation_is_paused()


def test_payouts_are_refused_with_a_message_while_paused(rf, admin_user):
    from django.contrib import admin

    from affiliate.models import Payout

    SystemStatus.objects.update_or_create(pk=1, defaults={"automation_paused_at": timezone.now()})
    said = []
    model_admin = admin.site._registry[Payout]
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(model_admin, "message_user", lambda r, text, **kw: said.append(str(text)))
        model_admin.process_with_provider(rf.post("/"), Payout.objects.all())
    assert said == ["Payouts are paused since a backup was restored. Resume automatic jobs first."]


def test_jobs_scheduled_by_hand_are_paused_too():
    name = "blog.tasks.send_weekly_digest"
    assert not acts_by_itself(name)
    every_week, _ = IntervalSchedule.objects.get_or_create(every=7, period="days")
    PeriodicTask.objects.create(name="Digest", task=name, interval=every_week)
    assert acts_by_itself(name)


def test_store_stays_closed_until_the_files_are_back(monkeypatch, client):
    archive = create_archive("full")["path"]
    seen = []
    monkeypatch.setattr(
        backup_service,
        "_put_files_back",
        lambda *a: seen.append(client.get("/api/catalog/products/").status_code),
    )
    _restore(archive)
    assert seen == [503]
    assert client.get("/api/catalog/products/").status_code == 200


def test_status_job_does_not_resume_automatic_jobs():
    SystemStatus.objects.update_or_create(pk=1, defaults={"automation_paused_at": timezone.now()})
    stale = SystemStatus.get_instance()
    SystemStatus.objects.update(automation_note="look here")
    stale.automation_paused_at = None
    tasks.collect_system_status()
    status = SystemStatus.get_instance()
    assert status.automation_paused_at and status.automation_note == "look here"


def test_jobs_that_act_by_themselves_are_paused_and_others_are_not():
    for name in (
        "subscriptions.process_due_subscriptions",
        "subscriptions.retry_billing_cycle",  # started by another job, not scheduled
        "email_marketing.process_scheduled_campaigns",
        "email_system.drain_pending_outbox",
        "catalog.send_scheduled_gift_card_emails",
        "catalog.reconcile_gift_card_issuance",
        "loyalty.trigger_birthday_campaigns",
        "membership.expire_memberships",
        "payout_providers.process_payout",
        "affiliate.send_affiliate_monthly_reports",
        "hosted.retry_billing",
    ):
        assert acts_by_itself(name), name
    for name in (
        "management.run_scheduled_backup",
        "catalog.release_expired_stock_reservations",
        "domain_ssl.tasks.check_certificate_renewal",
        "exchange_rates.tasks.update_exchange_rates",
        "email_system.send_outbox_email",  # for something a customer just did
        "email_marketing.send_subscription_confirmation",
        "payout_providers.handle_webhook_event",
        "payout_providers.sync_pending_payout_statuses",  # only asks the provider
    ):
        assert not acts_by_itself(name), name


# --- restores that must change nothing


def test_long_database_names_are_refused(monkeypatch):
    """PostgreSQL would cut the second database's name, maybe to the live one's."""
    archive = create_archive("db")["path"]
    monkeypatch.setitem(connection.settings_dict, "NAME", "x" * 40)
    for action in (lambda: create_archive("db"), lambda: _restore(archive), backup_service.recover):
        with pytest.raises(BackupError, match="longer than 39"):
            action()


def test_changed_file_is_refused(settings):
    result = create_archive("db")
    _change_store()
    changed = _rebuild(result["path"])
    with pytest.raises(BackupError, match="has changed since"):
        _restore(changed, checksum=result["manifest"]["sha256"])
    _assert_untouched(settings)


@pytest.mark.parametrize(
    "change",
    [
        {"database.dump": lambda data: data[: len(data) // 2]},
        {"database.dump": lambda data: b"not a dump"},
        {"manifest.json": lambda data: b"{}"},
        {
            "manifest.json": lambda data: json.dumps(
                {**json.loads(data), "version": "99.0"}
            ).encode()
        },
    ],
    ids=["cut-off dump", "not a dump", "no version", "newer version"],
)
def test_bad_contents_change_nothing(settings, change):
    archive = _rebuild(create_archive("db")["path"], change=change)
    _change_store()
    with pytest.raises(BackupError):
        _restore(archive)
    _assert_untouched(settings)


def test_damaged_archive_changes_nothing(settings):
    archive = create_archive("full")["path"]
    _change_store()
    good = archive.read_bytes()
    one_bit = bytearray(good)
    one_bit[len(good) // 2] ^= 1
    for bad in (good[:-2000], bytes(one_bit)):
        archive.write_bytes(bad)
        with pytest.raises(BackupError, match="damaged"):
            _restore(archive)
        _assert_untouched(settings)


def test_archive_with_missing_files_is_refused(settings):
    original = create_archive("media")["path"]
    target = original.with_name("short.tar.gz")
    with tarfile.open(original) as old, tarfile.open(target, "w:gz") as new:
        for entry in old:
            if not entry.name.endswith("rose.jpg"):
                new.addfile(entry, old.extractfile(entry))
    with pytest.raises(BackupError, match="some of it is missing"):
        _restore(target)


def test_files_outside_the_media_folder_are_refused(settings, tmp_path):
    original = create_archive("full")["path"]
    _change_store()
    for name in ("x/media/../../../outside", "/x/media/outside"):
        archive = _rebuild(original, extra=[(tarfile.TarInfo(name), b"bad")])
        with pytest.raises(BackupError):
            _restore(archive)
    _assert_untouched(settings)
    assert not (tmp_path / "outside").exists()


def test_links_in_an_archive_are_ignored_and_links_on_disk_are_not_followed(settings, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    link = tarfile.TarInfo("x/media/evil")
    link.type, link.linkname = tarfile.SYMTYPE, str(outside)
    archive = _rebuild(
        create_archive("media")["path"],
        extra=[(link, b""), (tarfile.TarInfo("x/media/evil/file"), b"bad")],
    )
    _restore(archive)
    assert list(outside.iterdir()) == []

    shutil.rmtree(settings.MEDIA_ROOT / "evil")
    (settings.MEDIA_ROOT / "evil").symlink_to(outside)
    with pytest.raises(BackupError, match="outside the media folder"):
        _restore(archive)
    assert list(outside.iterdir()) == []


def test_backup_without_an_owner_is_refused(settings, admin_user):
    admin_user.is_superuser = False
    admin_user.save()
    archive = create_archive("db")["path"]
    _change_store()
    with pytest.raises(BackupError, match="no active store owner"):
        _restore(archive)
    _assert_untouched(settings)


def test_swap_works_while_something_keeps_reconnecting():
    """Like the connection pooler, which never leaves the database alone."""
    archive = create_archive("db")["path"]
    _change_store()
    stop = threading.Event()
    db = connection.settings_dict

    def reconnect():
        while not stop.is_set():
            try:
                other = psycopg2.connect(
                    host=db["HOST"],
                    port=db["PORT"],
                    user=db["USER"],
                    password=db["PASSWORD"],
                    dbname=db["NAME"],
                )
                while not stop.wait(0.05):
                    other.cursor().execute("SELECT 1")
                other.close()
            except psycopg2.Error:
                stop.wait(0.3)  # how often PgBouncer looks at its connections

    threads = [threading.Thread(target=reconnect) for _ in range(5)]
    for thread in threads:
        thread.start()
    try:
        _restore(archive)
    finally:
        stop.set()
        for thread in threads:
            thread.join()
    assert _names() == {"Rose oil"}


def test_failed_swap_changes_nothing(settings, monkeypatch):
    archive = create_archive("db")["path"]
    _change_store()
    real = backup_service._sql

    def fail_second_rename(database, *statements):
        return real(
            database, *(s.replace('_restoring" RENAME', '_missing" RENAME') for s in statements)
        )

    monkeypatch.setattr(backup_service, "_sql", fail_second_rename)
    with pytest.raises(BackupError, match="psql failed.*_missing"):
        _restore(archive)
    monkeypatch.setattr(backup_service, "_sql", real)
    _assert_untouched(settings)


def test_paused_store_answers_without_the_database(client, monkeypatch):
    """The database can be unreachable for a while when the restored one takes over."""
    cache.set(STORE_PAUSED_KEY, True, 30)

    def unreachable(*args, **kwargs):
        raise OperationalError("unreachable")

    monkeypatch.setattr("django.db.backends.base.base.BaseDatabaseWrapper.cursor", unreachable)
    client.cookies["sessionid"] = "someone"
    try:
        for response in (client.get("/api/catalog/products/"), client.post("/api/cart/add/")):
            assert response.status_code == 503
            assert response["Retry-After"] == "60"
    finally:
        cache.delete(STORE_PAUSED_KEY)


def test_restore_stops_if_the_store_does_not_stay_paused(settings, monkeypatch):
    archive = create_archive("db")["path"]
    _change_store()
    real = backup_service._load_second_database
    monkeypatch.setattr(
        backup_service,
        "_load_second_database",
        lambda *a: (real(*a), cache.delete(STORE_PAUSED_KEY)),
    )
    with pytest.raises(BackupError, match="did not stay closed"):
        _restore(archive)
    _assert_untouched(settings)


def test_store_stays_paused_through_a_cache_error(monkeypatch):
    calls = []

    class FlakyCache:
        delete, get = cache.delete, cache.get

        def set(self, *args):
            calls.append(args)
            if len(calls) == 2:
                raise ConnectionError("Redis restarted")
            cache.set(*args)

    monkeypatch.setattr(backup_service, "cache", FlakyCache())
    monkeypatch.setattr(backup_service, "PAUSE_SECONDS", 1)
    with backup_service._store_closed() as store:
        time.sleep(1.5)
        store.check()
    assert len(calls) > 3
    assert cache.get(STORE_PAUSED_KEY) is None


def test_restore_stops_if_the_lock_was_lost(settings, monkeypatch):
    archive = create_archive("db")["path"]
    _change_store()
    real = backup_service._load_second_database
    monkeypatch.setattr(
        backup_service,
        "_load_second_database",
        lambda *a: (real(*a), backup_service._lock.close()),
    )
    with pytest.raises(BackupError, match="Lost the connection"):
        _restore(archive)
    _assert_untouched(settings)


def test_space_is_checked_again_after_the_safety_backup(settings, monkeypatch):
    archive = create_archive("db")["path"]
    _change_store()
    usage = shutil.disk_usage(settings.MEDIA_ROOT)._replace(free=1000)

    def fill_the_disk(database, media):
        monkeypatch.setattr(backup_service.shutil, "disk_usage", lambda path: usage)

    with pytest.raises(BackupError, match="Not enough free disk space"):
        _restore(archive, before_changes=fill_the_disk)
    _assert_untouched(settings)


def test_background_jobs_wait_while_the_store_is_paused(monkeypatch):
    ran, queued = [], []

    @current_app.task(name="tests.charge_a_card")
    def task(amount):
        ran.append(amount)

    monkeypatch.setattr(Signature, "apply_async", lambda self: queued.append(self))
    worker = {"id": "job-1", "called_directly": False, "is_eager": False, "retries": 2}

    def run():
        task.push_request(args=[5], kwargs={}, **worker)
        try:
            task(5)
        finally:
            task.pop_request()

    cache.set(STORE_PAUSED_KEY, True, 30)
    try:
        with pytest.raises(Ignore):
            run()
    finally:
        cache.delete(STORE_PAUSED_KEY)
    assert ran == []
    (again,) = queued
    assert (again.task, tuple(again.args)) == ("tests.charge_a_card", (5,))
    assert (again.options["countdown"], again.options["retries"]) == (60, 2)
    run()
    assert ran == [5]


def test_job_is_not_lost_if_the_database_is_away_for_a_moment(monkeypatch):
    queued = []
    monkeypatch.setattr(Signature, "apply_async", lambda self: queued.append(self.options))

    def away():
        raise OperationalError("the database system is starting up")

    monkeypatch.setattr("core.celery_utils.automation_is_paused", away)
    with pytest.raises(Ignore):
        _in_worker(process_due_subscriptions)
    assert [options["countdown"] for options in queued] == [60]


def test_background_worker_finds_the_object_storage():
    """Published compose files give the worker only the root login from .env."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("MINIO_")}
    env |= {"PGBOUNCER_HOST": "pgbouncer", "MINIO_ROOT_USER": "me", "MINIO_ROOT_PASSWORD": "pw"}
    code = (
        "from django.conf import settings as s;"
        "print('>>', s.MINIO_ENDPOINT, s.MINIO_ACCESS_KEY, s.MINIO_SECRET_KEY)"
    )
    run = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True)
    assert ">> minio:9000 me pw" in run.stdout, run.stderr


# --- the background jobs


def _backup(**fields):
    backup = DeploymentBackup.objects.create(name="b", **{"backup_type": "full", **fields})
    assert tasks.run_full_backup.apply(args=[backup.pk, backup.backup_type]).get()["success"]
    backup.refresh_from_db()
    return backup


def test_restore_job_closes_the_store_and_keeps_newer_backups(settings, monkeypatch, client):
    backup = _backup()
    _change_store()
    newer = _backup()
    restore = SystemRestore.objects.create(source_backup=backup)
    seen = []
    real = backup_service._load_second_database

    def look_around(*args):
        seen.append(_maintenance())
        seen.append(client.get("/api/catalog/products/").status_code)
        seen.append(client.post("/webhooks/anything/").status_code)
        seen.append(client.get("/health/live/").status_code)
        return real(*args)

    monkeypatch.setattr(backup_service, "_load_second_database", look_around)

    result = tasks.run_restore.apply(args=[restore.pk]).get()

    assert result["success"], result
    assert seen == [True, 503, 503, 200]
    assert client.get("/api/catalog/products/").status_code == 200
    assert _maintenance() is False
    assert _names() == {"Rose oil"}
    restore.refresh_from_db()
    assert (restore.status, restore.progress_percent) == ("completed", 100)
    safety = restore.pre_restore_backup
    assert safety.status == "completed" and Path(safety.local_path).is_file()
    assert {newer.pk, backup.pk, safety.pk} == set(
        DeploymentBackup.objects.values_list("pk", flat=True)
    )
    # The safety backup can undo the restore. It was made halfway through the restore,
    # but that one must still count as completed.
    undo = SystemRestore.objects.create(source_backup=safety)
    assert tasks.run_restore.apply(args=[undo.pk]).get()["success"]
    assert _names() == {"Changed"}
    assert _maintenance() is False
    restore.refresh_from_db()
    assert restore.status == "completed"


@pytest.mark.parametrize("owner_closed_it", [False, True])
def test_stopped_right_after_the_swap(monkeypatch, owner, owner_closed_it):
    """The restored data is live, the newer backups are listed and the owner is told."""
    backup = _backup(backup_type="db")
    _change_store()
    newer = _backup(backup_type="db")
    SiteSettings.objects.update(maintenance_mode=owner_closed_it)
    restore = SystemRestore.objects.create(source_backup=backup)
    closed_after_swap = []

    def stop():
        connection.close()
        closed_after_swap.append(_maintenance())
        raise OperationalError("no connection")

    monkeypatch.setattr(backup_service, "_wait_for_database", stop)
    result = tasks.run_restore.apply(args=[restore.pk]).get()

    assert result["error"].startswith("The database was restored, but a later step failed")
    assert closed_after_swap == [owner_closed_it]
    assert _maintenance() is owner_closed_it
    assert _names() == {"Rose oil"}
    assert DeploymentBackup.objects.filter(pk=newer.pk).exists()
    for page in ("admin:management_restore", "admin:management_system_dashboard"):
        assert "The database was restored, but" in owner.get(reverse(page)).content.decode()


def test_owner_sees_how_the_last_restore_ended(owner):
    backup = _backup(backup_type="db")
    restore = SystemRestore.objects.create(
        source_backup=backup,
        status="completed",
        completed_at=timezone.now(),
        current_step="Restore completed. Restart the store to finish.",
    )
    url = reverse("admin:management_restore")
    assert "Restart the store to finish." in owner.get(url).content.decode()
    SystemRestore.objects.filter(pk=restore.pk).update(
        created_at=timezone.now() - timedelta(days=8)
    )
    assert "Restart the store to finish." not in owner.get(url).content.decode()


def test_maintenance_mode_the_owner_turned_on_is_left_alone():
    SiteSettings.objects.update(maintenance_mode=True)
    DeploymentBackup.objects.create(name="b", status="running")
    tasks.recover_backups()
    assert _maintenance() is True


def test_store_that_was_closed_stays_closed():
    backup = _backup(backup_type="db")
    SiteSettings.objects.update(maintenance_mode=True)
    restore = SystemRestore.objects.create(source_backup=backup)
    assert tasks.run_restore.apply(args=[restore.pk]).get()["success"]
    assert _maintenance() is True


def test_restore_job_stops_if_the_safety_backup_fails(settings, monkeypatch):
    backup = _backup(backup_type="db")
    _change_store()
    restore = SystemRestore.objects.create(source_backup=backup)

    def no_space(*args, **kwargs):
        raise BackupError("no space")

    monkeypatch.setattr(backup_service, "create_archive", no_space)
    assert tasks.run_restore.apply(args=[restore.pk]).get() == {
        "success": False,
        "error": "no space",
    }
    restore.refresh_from_db()
    assert (restore.status, restore.error_message) == ("failed", "no space")
    assert restore.pre_restore_backup.status == "failed"
    _assert_untouched(settings)


@pytest.mark.parametrize("status", ["pending", "completed"])
def test_restore_job_that_comes_late_or_twice_does_nothing(settings, status):
    backup = _backup(backup_type="db")
    _change_store()
    restore = SystemRestore.objects.create(source_backup=backup, status=status)
    SystemRestore.objects.filter(pk=restore.pk).update(
        created_at=timezone.now() - timedelta(days=3)
    )
    assert tasks.run_restore.apply(args=[restore.pk]).get()["success"] is False
    _assert_untouched(settings)
    restore.refresh_from_db()
    assert restore.status == ("failed" if status == "pending" else "completed")


def test_restore_that_no_worker_started_is_given_up():
    restore = SystemRestore.objects.create(source_backup=_backup(backup_type="db"))
    tasks.recover_backups()
    restore.refresh_from_db()
    assert restore.status == "pending"
    SystemRestore.objects.update(created_at=timezone.now() - timedelta(minutes=11))
    tasks.recover_backups()
    restore.refresh_from_db()
    assert restore.status == "failed"


def test_upgrade_and_restore_cannot_overlap(monkeypatch):
    upgrade = SystemUpgrade.objects.create(from_version="1", to_version="2")
    with only_one():
        result = tasks.run_upgrade.apply(args=[upgrade.pk, "2"]).get()
    assert "still running" in result["error"]
    upgrade.refresh_from_db()
    assert upgrade.status == "failed"

    def during_upgrade(*args):
        with pytest.raises(BackupError, match="still running"), only_one():
            pass
        return "done"

    monkeypatch.setattr(tasks, "_run_upgrade", during_upgrade)
    assert tasks.run_upgrade.apply(args=[upgrade.pk, "2"]).get() == "done"


def test_only_one_backup_at_a_time():
    backup = DeploymentBackup.objects.create(name="b", backup_type="db")
    with only_one():
        result = tasks.run_full_backup.apply(args=[backup.pk, "db"]).get()
    assert "still running" in result["error"]
    backup.refresh_from_db()
    assert backup.status == "failed"


def test_scheduled_backup_runs_and_moves_on(settings):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    schedule = BackupSchedule.objects.create(pk=1, is_enabled=True, backup_type="db")
    assert tasks.run_scheduled_backup()["success"]
    schedule.refresh_from_db()
    assert schedule.next_run > timezone.now()
    assert tasks.run_scheduled_backup()["message"] == "Backup not yet due"


def test_cleanup_keeps_the_newest_copy_of_the_database(settings):
    old = _backup(backup_type="db")
    newest = _backup(backup_type="db")
    media = _backup(backup_type="media")
    for days, backup in ((90, old), (60, newest), (50, media)):
        DeploymentBackup.objects.filter(pk=backup.pk).update(
            created_at=timezone.now() - timedelta(days=days)
        )
    assert tasks.cleanup_old_backups()["success"]
    assert list(DeploymentBackup.objects.values_list("pk", flat=True)) == [newest.pk]
    assert Path(newest.local_path).is_file()


def test_lock_lasts_until_the_files_are_restored(monkeypatch):
    archive = create_archive("full")["path"]
    tried = []

    def try_another(*args):
        with pytest.raises(BackupError, match="still running"), only_one():
            pass
        tried.append(True)

    monkeypatch.setattr(backup_service, "_put_files_back", try_another)
    _restore(archive)
    assert tried == [True]


def test_killed_restore_is_cleaned_up(settings):
    """The state a kill leaves behind, as seen on a real store."""
    backup = _backup(backup_type="db")
    restore = SystemRestore.objects.create(source_backup=backup, status="restoring_db")
    running = DeploymentBackup.objects.create(name="b", status="running")
    waiting = DeploymentBackup.objects.create(name="b", status="pending")
    backup_service._closed_marker().touch()
    SiteSettings.objects.update(maintenance_mode=True)
    tasks.collect_system_status()  # it rewrites the reason for maintenance mode
    backup_service._sql(
        "postgres", f'CREATE DATABASE "{connection.settings_dict["NAME"]}_restoring"'
    )
    (settings.BACKUP_DIR / "work_abc").mkdir()
    (settings.BACKUP_DIR / "x.tar.gz.partial").touch()

    with only_one():  # it is still running, so leave it alone
        tasks.recover_backups()
        assert _maintenance() is True

    tasks.recover_backups()
    for record, status in ((restore, "failed"), (running, "failed"), (waiting, "pending")):
        record.refresh_from_db()
        assert record.status == status
    assert _maintenance() is False
    assert _other_databases() == []
    assert [p.name for p in settings.BACKUP_DIR.iterdir()] == [Path(backup.local_path).name]
    assert not backup_service.was_interrupted()


# --- remote storage


@pytest.fixture
def remote(monkeypatch, tmp_path):
    """Remote storage with one folder. Returns a function that uploads a backup to it."""
    folder = tmp_path / "remote"
    folder.mkdir()
    destination = RemoteStorageDestination.objects.create(name="S3", provider_type="s3")

    class Provider:
        def download_file(self, remote_path, local_path):
            shutil.copy(folder / remote_path, local_path)
            return True

    monkeypatch.setattr(
        "management.storage_providers.registry.StorageProviderRegistry.create_from_destination",
        lambda destination: Provider(),
    )

    def upload(backup):
        name = Path(backup.local_path).name
        shutil.copy(backup.local_path, folder / name)
        BackupRemoteUpload.objects.create(
            backup=backup, destination=destination, status="completed", remote_path=name
        )
        return folder / name

    return upload


@pytest.mark.parametrize("local", ["missing", "damaged"])
def test_restore_from_remote_storage(remote, settings, local):
    backup = _backup(backup_type="db")
    remote(backup)
    path = Path(backup.local_path)
    path.unlink() if local == "missing" else path.write_bytes(b"half a file")
    _change_store()
    restore = SystemRestore.objects.create(source_backup=backup)
    result = tasks.run_restore.apply(args=[restore.pk]).get()
    assert result["success"], result
    assert _names() == {"Rose oil"}
    assert path.stat().st_mode & 0o077 == 0


def test_changed_copy_in_remote_storage_is_refused(remote, settings):
    backup = _backup(backup_type="db")
    copy = remote(backup)
    Path(backup.local_path).unlink()
    _rebuild(copy).replace(copy)
    _change_store()
    restore = SystemRestore.objects.create(source_backup=backup)
    result = tasks.run_restore.apply(args=[restore.pk]).get()
    assert "has changed since" in result["error"]
    _assert_untouched(settings)
    assert not Path(backup.local_path).exists()


def test_remote_copy_without_a_known_checksum_is_refused(remote, settings):
    """Nothing proves that it is the file this store made."""
    backup = _backup(backup_type="db")
    remote(backup)
    Path(backup.local_path).unlink()
    DeploymentBackup.objects.update(manifest={})
    _change_store()
    restore = SystemRestore.objects.create(source_backup=backup)
    assert tasks.run_restore.apply(args=[restore.pk]).get()["success"] is False
    _assert_untouched(settings)


def test_new_server_keeps_the_list_of_remote_backups(remote):
    """A new server has no list of its own, only the one in the restored database."""
    in_remote, gone = _backup(backup_type="db"), _backup(backup_type="db")
    remote(in_remote)
    archive = create_archive("db")["path"]
    for backup in (in_remote, gone):
        Path(backup.local_path).unlink()
    DeploymentBackup.objects.all().delete()
    _restore(archive)
    assert list(DeploymentBackup.objects.values_list("pk", flat=True)) == [in_remote.pk]


# --- downloadable products


def test_downloadable_products_are_saved_and_restored(monkeypatch):
    class Item:
        def __init__(self, key, data):
            self.key, self.data, self.size = key, data, len(data)

        def get(self):
            if self.key.endswith("deleted.pdf"):
                raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
            return {
                "ContentLength": self.size,
                "LastModified": timezone.now(),
                "Body": io.BytesIO(self.data),
            }

    class Bucket:
        files = {
            "digital-assets/2026/12/book.pdf": b"a book",
            "digital-assets/2026/12/deleted.pdf": b"deleted while the backup runs",
        }

        @property
        def objects(self):
            return self

        def all(self):
            return [Item(key, data) for key, data in self.files.items()]

        def upload_fileobj(self, file, key):
            assert file.seekable()  # the real one needs this
            self.files[key] = file.read()

    bucket = Bucket()
    monkeypatch.setattr("core.storage.MinIODigitalAssetsStorage.bucket", bucket)
    monkeypatch.setattr("catalog.models.DigitalAsset.objects.exists", lambda: True)
    archive = create_archive("full")["path"]
    bucket.files.clear()
    _restore(archive)
    assert bucket.files == {"digital-assets/2026/12/book.pdf": b"a book"}


# --- the admin screens and the command


def test_owner_can_start_a_restore_with_the_options_they_ticked(owner, monkeypatch):
    backup = _backup()
    started = []

    def apply_async(args, expires):
        started.extend(args)
        assert expires == 600
        return SimpleNamespace(id="t")

    monkeypatch.setattr(tasks.run_restore, "apply_async", apply_async)
    page = owner.get(reverse("admin:management_restore_confirm", args=[backup.pk]))
    url = reverse("admin:management_restore_execute", args=[backup.pk])
    assert f'action="{url}"' in page.content.decode()
    owner.post(url, {"confirm": "no"})
    assert started == []
    owner.post(url, {"confirm": "RESTORE", "skip_database": "1"})
    restore = SystemRestore.objects.get()
    assert started == [restore.pk]
    assert (restore.skip_database, restore.skip_media) == (True, False)
    # Not a second one while that one waits.
    owner.post(url, {"confirm": "RESTORE"})
    assert started == [restore.pk]


def test_owner_can_download_a_backup(owner, client):
    backup = _backup(backup_type="db")
    url = reverse("admin:management_full_backup_download", args=[backup.pk])
    assert url in owner.get(reverse("admin:management_restore")).content.decode()
    response = owner.get(url)
    assert response["Content-Length"] == str(Path(backup.local_path).stat().st_size)
    # An async stream: a plain one would be read into memory first by the ASGI server.
    assert response.is_async
    assert _body(response) == Path(backup.local_path).read_bytes()


def test_encryption_is_refused_without_a_passphrase(owner):
    response = owner.post(
        reverse("admin:management_create_full_backup"),
        {"backup_type": "db", "encrypt": "on"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert "BACKUP_PASSPHRASE" in response.json()["error"]
    assert not DeploymentBackup.objects.exists()


def test_command_restores_a_file_this_store_has_no_record_of():
    archive = create_archive("full")["path"]
    _change_store()
    call_command("restore_backup", str(archive), "--yes", stdout=io.StringIO())
    assert _names() == {"Rose oil"}
    with pytest.raises(CommandError, match="does not exist"):
        call_command("restore_backup", "/nowhere.tar.gz", "--yes")


# --- files kept outside the media folder


def _entries(path, tmp_path=None):
    if path.suffix == ".gpg":
        opened = tmp_path / "open.tar.gz"
        backup_service._decrypt(path, opened)
        path = opened
    with tarfile.open(path) as tar:
        return [name.split("/", 1)[1] for name in tar.getnames()]


def test_private_uploads_are_backed_up_and_put_back_readable_by_the_app_only(settings, tmp_path):
    settings.PRIVATE_UPLOADS_DIR = tmp_path / "private"
    package = settings.PRIVATE_UPLOADS_DIR / "developer-submissions/2026/12/abc.zip"
    package.parent.mkdir(parents=True)
    package.write_bytes(b"PK\x03\x04package")
    archive = create_archive("full")["path"]
    assert "private_uploads/developer-submissions/2026/12/abc.zip" in _entries(archive)
    package.unlink()

    _restore(archive)

    assert package.read_bytes() == b"PK\x03\x04package"
    assert package.stat().st_mode & 0o777 == 0o600
    assert not (settings.MEDIA_ROOT / "developer-submissions").exists()


def test_signing_keys_are_only_in_encrypted_backups_and_come_back_private(settings, tmp_path):
    keys = Path(settings.COMPONENT_SIGNING_DIR)
    keys.mkdir(parents=True)
    (keys / "private_key.pem").write_bytes(b"-----BEGIN PRIVATE KEY-----\nkept\n")
    (keys / "public_key.pem").write_bytes(b"-----BEGIN PUBLIC KEY-----\nkept\n")
    settings.BACKUP_PASSPHRASE = "correct horse"

    plain = create_archive("full")["path"]
    assert not [name for name in _entries(plain) if name.startswith("signing/")]
    encrypted = create_archive("full", encrypt=True)["path"]
    assert {"signing/private_key.pem", "signing/public_key.pem"} <= set(
        _entries(encrypted, tmp_path)
    )

    for name in ("private_key.pem", "public_key.pem"):
        (keys / name).unlink()
    _restore(encrypted)

    restored = keys / "private_key.pem"
    assert restored.read_bytes().endswith(b"kept\n")
    assert restored.stat().st_mode & 0o777 == 0o600
    assert (keys / "public_key.pem").stat().st_mode & 0o777 == 0o600


# --- the component signing keys, round trip


def _signed_component(name="hero_banner"):
    """An approved component signed with the store's key (made on first signing)."""
    from django.core.files.base import ContentFile

    import design.component_signer as signing
    from design.models import ComponentStore

    signing._signer_instance = None
    component = ComponentStore.objects.create(
        component_type=name,
        display_name="Hero",
        version="1.0.0",
        author="Spwig",
        description="",
        review_status="approved",
        render_mode="server",
    )
    component.package_file.save(f"{name}.zip", ContentFile(b"package bytes"), save=True)
    ok, message = component.sign_package()
    assert ok, message
    component.save()
    return component


def _verifies(component):
    import design.component_signer as signing

    signing._signer_instance = None  # as a fresh process would
    component.refresh_from_db()
    return component.verify_integrity()[0]


def _new_key_pair():
    """What a store has after losing its keys and signing again: a different pair."""
    import design.component_signer as signing

    signing._signer_instance = None
    signing.ComponentSigner(create_keys=True).generate_keypair()
    signing._signer_instance = None


def _archive_bytes(path, tmp_path):
    """Every member's bytes, from an archive (decrypted first if need be)."""
    if path.suffix == ".gpg":
        opened = tmp_path / "opened.tar.gz"
        backup_service._decrypt(path, opened)
        path = opened
    with tarfile.open(path) as tar:
        return b"".join(tar.extractfile(e).read() for e in tar if e.isfile())


def test_an_encrypted_backup_brings_back_the_keys_its_signatures_were_made_with(settings, tmp_path):
    keys = Path(settings.COMPONENT_SIGNING_DIR)
    settings.BACKUP_PASSPHRASE = "correct horse battery staple"
    component = _signed_component()
    original_private = (keys / "private_key.pem").read_bytes()
    original_public = (keys / "public_key.pem").read_bytes()
    encrypted = create_archive("full", encrypt=True)["path"]
    assert b"PRIVATE KEY" not in encrypted.read_bytes()  # only ever encrypted
    assert original_private in _archive_bytes(encrypted, tmp_path)
    _new_key_pair()  # the server lost its keys, and signing made new ones
    newer_private = (keys / "private_key.pem").read_bytes()
    assert not _verifies(component)

    _restore(encrypted)

    assert (keys / "private_key.pem").read_bytes() == original_private
    assert (keys / "public_key.pem").read_bytes() == original_public
    assert (keys / "private_key.pem").stat().st_mode & 0o777 == 0o600
    [kept] = list(keys.glob("private_key.pem.replaced-*"))
    assert kept.read_bytes() == newer_private  # never thrown away
    assert re.fullmatch(r"private_key\.pem\.replaced-\d{14}", kept.name)
    assert _verifies(component)


def test_a_plain_backup_holds_no_key_and_its_restore_leaves_the_keys_alone(settings, tmp_path):
    keys = Path(settings.COMPONENT_SIGNING_DIR)
    _signed_component()
    plain = create_archive("full")["path"]
    assert b"PRIVATE KEY" not in _archive_bytes(plain, tmp_path)
    _new_key_pair()
    current = {p.name: p.read_bytes() for p in keys.iterdir() if p.is_file()}

    _restore(plain)

    assert {p.name: p.read_bytes() for p in keys.iterdir() if p.is_file()} == current
    assert not list(keys.glob("*.replaced-*"))


def test_restoring_the_same_keys_keeps_no_extra_copy(settings, tmp_path):
    keys = Path(settings.COMPONENT_SIGNING_DIR)
    settings.BACKUP_PASSPHRASE = "correct horse battery staple"
    component = _signed_component()
    encrypted = create_archive("full", encrypt=True)["path"]

    _restore(encrypted)

    assert not list(keys.glob("*.replaced-*"))
    assert _verifies(component)


def test_a_restore_that_changes_the_signing_keys_asks_for_a_restart(settings, tmp_path):
    """Running processes keep the key they loaded: a different pair needs a restart."""
    import design.component_signer as signing

    settings.BACKUP_PASSPHRASE = "correct horse battery staple"
    component = _signed_component()
    encrypted = create_archive("full", encrypt=True)["path"]

    assert _restore(encrypted)["restart"] is False  # the same keys, the same version

    _new_key_pair()
    cached = signing.get_component_signer()  # this process loaded the newer key

    assert _restore(encrypted)["restart"] is True
    assert signing.get_component_signer() is not cached  # this process reloads it
    assert _verifies(component)
