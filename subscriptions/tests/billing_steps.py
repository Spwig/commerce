"""
The steps billing takes, for tests: the renewal, a retry, a dunning attempt and the
confirmation of a charge left without an outcome.

Each runs the real task or manager method, as the scheduler would. Retries and
confirmations that a task schedules are not run (there is no worker): a test runs them
with ``retry`` and ``confirm``.
"""

from contextlib import ExitStack, contextmanager
from datetime import timedelta
from unittest import mock

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from subscriptions.manager import SubscriptionManager
from subscriptions.models import BillingCycleLog, CustomerSubscription
from subscriptions.tasks import (
    DUNNING_RETRY_INTERVAL_HOURS,
    confirm_unsettled_charge,
    process_dunning_retries,
    retry_billing_cycle,
)
from subscriptions.tests.test_scheduled_plan_change_at_renewal import (  # noqa: F401
    PREMIUM_PRICE,
    STANDARD_PRICE,
    Plans,
)


def manager_for(subscription):
    return SubscriptionManager(subscription.payment_provider_account)


@contextmanager
def no_worker(*tasks):
    """What a step schedules of ``tasks`` is not run (there is no worker). A task a test
    already watches (patched) is left to it, so the test sees what was scheduled."""
    with ExitStack() as stack:
        for task in tasks:
            if not isinstance(task.apply_async, mock.Mock):
                stack.enter_context(mock.patch.object(task, "apply_async"))
        yield


def renew(subscription):
    """The engine bills the subscription's due cycle. Returns its billing log, or None."""
    with no_worker(confirm_unsettled_charge):
        return manager_for(subscription).process_billing_cycle(subscription)


def failed_renewal(subscription, gateway, outcome="declined"):
    """The due cycle is charged and the charge fails as ``outcome``; returns its log."""
    gateway.answer(outcome)
    log = renew(subscription)
    assert log is not None and log.status == "failed", log
    subscription.refresh_from_db()
    return log


def unanswered_renewal(subscription, gateway, outcome="unknown"):
    """The due cycle is charged and the charge gets no outcome (``outcome``: no answer,
    pending, a provider error): no failure, its log is left processing, to be confirmed.
    Returns the log."""
    gateway.answer(outcome)
    log = renew(subscription)
    assert log is not None and log.status == "processing", log
    subscription.refresh_from_db()
    return log


def retry(log):
    """The retry task charges a failed cycle again (as scheduled one hour on)."""
    with mock.patch.object(retry_billing_cycle, "apply_async"), no_worker(confirm_unsettled_charge):
        result = retry_billing_cycle(log.pk)
    log.refresh_from_db()
    return result


def confirm(log, round_number=0):
    """The confirmation asks the provider again how a charge with no outcome ended (as
    scheduled, 15 minutes on); a refusal it finds carries on as one at the time."""
    with no_worker(confirm_unsettled_charge, retry_billing_cycle):
        result = confirm_unsettled_charge(str(log.pk), round_number)
    log.refresh_from_db()
    return result


def older_by(log, hours):
    """Move a billing log's times back by ``hours``, as if that much time had passed:
    when it was billed and last changed, and when its last attempt's key was sent."""
    log.refresh_from_db()
    delta = timedelta(hours=hours)
    breakdown = dict(log.billing_breakdown or {})
    last = breakdown.get("last_attempt") or {}
    if last.get("at"):
        breakdown["last_attempt"] = {**last, "at": (parse_datetime(last["at"]) - delta).isoformat()}
    BillingCycleLog.objects.filter(pk=log.pk).update(
        billing_date=log.billing_date - delta,
        updated_at=log.updated_at - delta,
        billing_breakdown=breakdown,
    )
    log.refresh_from_db()


def dunning(subscription, log):
    """Dunning charges a failed cycle in the grace period, two days after its last try."""
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        status="past_due", grace_period_end_date=timezone.now() + timedelta(days=5)
    )
    older_by(log, DUNNING_RETRY_INTERVAL_HOURS + 1)
    with no_worker(confirm_unsettled_charge):
        result = process_dunning_retries()
    log.refresh_from_db()
    subscription.refresh_from_db()
    return result
