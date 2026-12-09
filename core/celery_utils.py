"""
Celery utilities for database connection pool routing.

Provides a task base class that routes Celery tasks to the low-priority
'background' PgBouncer pool, ensuring background operations don't starve
customer-facing database connections.
"""

import logging

from celery import Task
from celery.exceptions import Ignore
from django.conf import settings
from django.core.cache import cache
from django.db import DatabaseError, InterfaceError, connections

logger = logging.getLogger(__name__)


# Jobs that only tidy up, measure or refresh, or that answer something a person or a
# payment provider has just done. They go on after a restore.
HARMLESS_JOBS = (
    "management.",
    "core.",
    "component_updates.",
    "geoip.",
    "domain_ssl.",
    "exchange_rates.",
    "migration.",
    "translations.",
    "customers.",
    "accounts.cleanup",
    "pos_app.cleanup",
    "catalog.release_expired",
    "catalog.expire_gift_card_holds",
    "catalog.move_public_digital_assets",
    "email_marketing.refresh_segments",
    "email_marketing.send_subscription_confirmation",
    "loyalty.refresh",
    "loyalty.calculate",
    "referrals.cleanup",
    "referrals.update",
    "payout_providers.handle_webhook_event",
    "payout_providers.sync",
)
# Jobs of these apps act for the store even when another job starts them, like a retry.
ACTING_APPS = ("subscriptions.", "payout_providers.", "email_marketing.", "membership.", "hosted.")


def acts_by_itself(name):
    """True for a job that can charge, pay or message someone without being asked.

    Every scheduled job counts as one unless it is listed above, so that a new one is
    paused after a restore rather than forgotten.
    """
    if name.startswith(HARMLESS_JOBS):
        return False
    scheduled = {entry["task"] for entry in settings.CELERY_BEAT_SCHEDULE.values()}
    return name in scheduled or name.startswith(ACTING_APPS) or _is_scheduled_by_hand(name)


def _is_scheduled_by_hand(name):
    """An owner can also schedule a job in the database, like the blog's digests."""
    from django_celery_beat.models import PeriodicTask

    return PeriodicTask.objects.filter(task=name, enabled=True).exists()


def automation_is_paused():
    from management.models import SystemStatus

    return SystemStatus.objects.filter(automation_paused_at__isnull=False).exists()


class StoreTask(Task):
    """
    The base class of every background job.

    While a backup is being restored, a job is put back in the queue for a minute: what
    it writes would be lost with the database that is being replaced, including records
    of cards it charged.

    After a restore, jobs that act by themselves are skipped until the owner resumes
    them. The restored store has forgotten what was charged and sent since the backup,
    and would do it all again.
    """

    abstract = True

    def __call__(self, *args, **kwargs):
        from core.middleware.maintenance import STORE_PAUSED_KEY

        in_worker = not self.request.called_directly and not self.request.is_eager
        # The management jobs do the restoring.
        if in_worker and not self.name.startswith("management.") and cache.get(STORE_PAUSED_KEY):
            self._try_again_later(args, kwargs)
        if in_worker and not self.name.startswith(HARMLESS_JOBS):
            try:
                skip = automation_is_paused() and acts_by_itself(self.name)
            except (DatabaseError, InterfaceError):
                # Outside the job's own retries, so it would be lost.
                logger.exception("Could not check if %s may run, trying again later", self.name)
                connections.close_all()
                self._try_again_later(args, kwargs)
            if skip:
                logger.warning("Skipped %s: automatic jobs are paused after a restore", self.name)
                raise Ignore()
        return super().__call__(*args, **kwargs)

    def _try_again_later(self, args, kwargs):
        """Put this job back in the queue for a minute, without using up its retries."""
        request = self.request
        self.signature_from_request(
            request, args, kwargs, countdown=60, retries=request.retries
        ).apply_async()
        raise Ignore()


class BackgroundDBTask(StoreTask):
    """
    Celery task base class that routes DB queries to the 'background' pool.

    Usage in task definitions:
        @shared_task(base=BackgroundDBTask, name='...')
        def my_background_task():
            # All DB queries in this task use the low-priority pool
            ...

    Only activates when PgBouncer is configured (PGBOUNCER_HOST is set).
    In development mode (no PgBouncer), falls through to the default database.
    """

    def __call__(self, *args, **kwargs):
        if "background" in settings.DATABASES:
            from core.db_router import clear_db_alias, set_db_alias

            set_db_alias("background")
            try:
                return super().__call__(*args, **kwargs)
            finally:
                clear_db_alias()
        else:
            return super().__call__(*args, **kwargs)
