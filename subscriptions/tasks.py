"""
Celery Tasks for Subscription Billing
Handles recurring billing for fallback providers.
"""

import json
import logging
from datetime import timedelta
from decimal import Decimal

from celery import shared_task
from django.db.models import Q
from django.utils import timezone

logger = logging.getLogger(__name__)

# What an automatic cancellation writes: only these, never a stale copy of the row
_CANCEL_FIELDS = [
    "status",
    "canceled_at",
    "cancellation_reason",
    "grace_period_end_date",
    "updated_at",
]


def _json_safe(result):
    """
    Make a provider charge result safe for the ``provider_response`` JSONField.

    Providers return Decimal / date objects in the raw result; a JSONField save
    raises TypeError on those. ``process_billing_cycle`` sanitises the same way —
    keep it identical so a retry (or the sweep) can never crash on a value the
    initial cycle would have stored fine, silently losing a recovered payment.
    """
    return json.loads(json.dumps(result, default=str))


def _restart_lost_confirmations():
    """Charges with no outcome whose confirmation never ran (scheduling it failed, a lost
    task, a worker that died between recording the attempt and sending it): asked again
    under the same key while the provider keeps it, else left for staff. Without this
    such a subscription stays active and unbilled for ever."""
    from django.utils.dateparse import parse_datetime

    from .manager import SubscriptionManager
    from .models import BillingCycleLog

    now = timezone.now()
    cutoff = now - SubscriptionManager.UNSETTLED_AFTER
    stale = (
        BillingCycleLog.objects.filter(
            status__in=["processing", "retrying"],
            updated_at__lt=cutoff,
            subscription__provider_mode="fallback",
        )
        .exclude(billing_breakdown__has_key="left_for_staff")
        .select_related("subscription__payment_provider_account")
    )
    for log in stale:
        due = (log.billing_breakdown or {}).get("confirmation_due_at")
        due_at = parse_datetime(due) if due else None
        if due_at is not None and due_at > cutoff:
            continue  # its confirmation is on its way
        try:
            SubscriptionManager(
                log.subscription.payment_provider_account
            ).restart_lost_confirmation(log)
        except Exception:
            logger.exception(f"Could not restart the confirmation of billing log {log.pk}")


def _next_cycle_being_confirmed():
    """Match subscriptions whose next cycle's charge has no outcome yet (processing, or a
    retry in flight) and isn't left for staff, in a filter: ending one now could end a
    subscription that turns out paid."""
    from django.db.models import Exists, OuterRef, Q

    from .models import BillingCycleLog

    in_flight = BillingCycleLog.objects.filter(
        subscription=OuterRef("pk"),
        cycle_number=OuterRef("billing_cycle_count") + 1,
        status__in=["processing", "retrying"],
    ).exclude(billing_breakdown__has_key="left_for_staff")
    return Q(Exists(in_flight))


def _emit_fallback_event(subscription, event_type, **kwargs):
    """
    Emit a synthetic SubscriptionEvent for fallback billing engine state changes.
    This provides a unified audit trail and signal emission across both provider modes.
    """
    from .event_processor import SubscriptionEventProcessor
    from .events import SubscriptionEvent

    try:
        event = SubscriptionEvent(
            event_type=event_type,
            event_id=SubscriptionEvent.generate_fallback_event_id(
                str(subscription.subscription_id), event_type.value
            ),
            source="fallback",
            provider_subscription_id=subscription.provider_subscription_id or "",
            data={
                "internal_subscription_id": str(subscription.subscription_id),
                **kwargs.pop("extra_data", {}),
            },
            **kwargs,
        )
        SubscriptionEventProcessor.process_event(event)
    except Exception as e:
        logger.warning(
            f"Failed to emit fallback event {event_type.value} "
            f"for subscription {subscription.subscription_id}: {e}"
        )


@shared_task(name="subscriptions.process_due_subscriptions", ignore_result=True)
def process_due_subscriptions():
    """
    Process all subscriptions that are due for billing.
    Runs every hour via Celery Beat.

    Only processes subscriptions using fallback providers (provider_mode='fallback').
    Native subscriptions are handled by the provider (Stripe, PayPal, etc).
    """
    from .events import SubscriptionEventType
    from .manager import SubscriptionManager
    from .models import CustomerSubscription

    now = timezone.now()

    # Find subscriptions due for billing
    # Exclude subscriptions in grace period — they are managed by dunning tasks
    due_subscriptions = (
        CustomerSubscription.objects.filter(
            provider_mode="fallback",  # Only fallback subscriptions
            status__in=["active", "trial", "past_due"],
            next_billing_date__lte=now,
            cancellation_type="none",
        )
        .exclude(
            grace_period_end_date__isnull=False,
        )
        .select_related("plan", "payment_provider_account", "payment_token")
    )

    total = due_subscriptions.count()
    logger.info(f"Found {total} subscriptions due for billing")

    success_count = 0
    failed_count = 0

    for subscription in due_subscriptions:
        try:
            # Get subscription manager for this gateway
            manager = SubscriptionManager(subscription.payment_provider_account)

            # Process billing cycle
            billing_log = manager.process_billing_cycle(subscription)

            # None means the subscription was no longer due (already billed by
            # another worker) and nothing was charged — skip it.
            if billing_log is None:
                continue

            if billing_log.status == "successful":
                success_count += 1
                _emit_fallback_event(
                    subscription,
                    SubscriptionEventType.PAYMENT_SUCCEEDED,
                    amount=billing_log.total_amount.amount if billing_log.total_amount else None,
                    currency=str(billing_log.total_amount.currency)
                    if billing_log.total_amount
                    else "",
                )
            elif billing_log.status == "failed":
                failed_count += 1
                _emit_fallback_event(
                    subscription,
                    SubscriptionEventType.PAYMENT_FAILED,
                    error_message=billing_log.error_message or "",
                    error_code=billing_log.error_code or "",
                )

                # Schedule retry if eligible
                if billing_log.can_retry():
                    retry_billing_cycle.apply_async(
                        args=[billing_log.id],
                        countdown=3600,  # Retry in 1 hour
                    )
            else:
                # No outcome yet (processing): the money may have been taken, so nothing
                # is announced. Its confirmation is scheduled (confirm_unsettled_charge);
                # staff see it under "Payment not confirmed" meanwhile.
                logger.warning(
                    f"Cycle {billing_log.cycle_number} of subscription "
                    f"{subscription.subscription_id} is {billing_log.status}; not announced"
                )

        except Exception as e:
            logger.exception(
                f"Error processing subscription {subscription.subscription_id}: {str(e)}"
            )
            failed_count += 1

    logger.info(
        f"Billing complete: {success_count} successful, {failed_count} failed out of {total}"
    )
    _restart_lost_confirmations()

    return {
        "total": total,
        "successful": success_count,
        "failed": failed_count,
    }


@shared_task(name="subscriptions.retry_billing_cycle")
def retry_billing_cycle(billing_log_id: int):
    """
    Retry a failed billing cycle.

    Args:
        billing_log_id: BillingCycleLog ID to retry
    """
    from .events import SubscriptionEventType
    from .manager import SubscriptionManager
    from .models import BillingCycleLog

    try:
        billing_log = BillingCycleLog.objects.select_related(
            "subscription__payment_provider_account",
            "subscription__payment_token",
            "subscription__plan",
        ).get(id=billing_log_id)

        if not billing_log.can_retry():
            logger.warning(f"Billing log {billing_log_id} cannot be retried")
            return {"status": "not_eligible"}

        subscription = billing_log.subscription

        # Get subscription manager
        manager = SubscriptionManager(subscription.payment_provider_account)

        # Re-priced if due, then marked in flight (retrying), under the subscription's
        # lock: see SubscriptionManager.begin_recovery_attempt
        started = manager.begin_recovery_attempt(subscription, billing_log, retry=True)
        if "skip" in started:
            if started["skip"] == "held":
                return {"status": "held_for_review"}
            return {
                "status": "left_for_staff"
                if started["skip"] in ("too_late", "card_changed", "unpriced")
                else "skipped"
            }
        key, attempt, sent = started["key"], started["number"], started["sent"]

        logger.info(
            f"Retrying billing for subscription {subscription.subscription_id} "
            f"(attempt {billing_log.retry_count}/{billing_log.max_retries})"
        )

        # Re-priced to nothing (a proration credit covers it): settled without a charge,
        # as the engine settles such a cycle; some providers refuse a zero charge
        waived = started["waive"]  # priced at nothing (never an unpriced placeholder)
        charge_result = {"status": "succeeded"} if waived else None

        # Attempt charge: exactly what begin_recovery_attempt says (the same as before,
        # when the attempt is repeated)
        try:
            charge_result = charge_result or manager.provider.charge_payment_token(
                token_id=sent["token"],
                amount=Decimal(sent["amount"]),
                currency=sent["currency"],
                description=f"Subscription billing (retry) - {subscription.plan.name}",
                metadata={
                    "subscription_id": str(subscription.subscription_id),
                    "cycle_number": billing_log.cycle_number,
                    "retry": billing_log.retry_count,
                    # A retry after a lost response reuses the attempt's key, so the
                    # provider dedups it and never charges the cycle twice; after a
                    # recorded refusal it is a new attempt with its own key, or the
                    # provider would only replay the stored decline.
                    "idempotency_key": key,
                    # Provider customer id — needed by customer-scoped off-session
                    # charges (Revolut).
                    "customer_id": sent["customer"],
                },
            )
        except Exception as error:
            # It may have been sent: no outcome, so it is confirmed under its key
            logger.exception(f"Charging the retry of billing log {billing_log_id} raised")
            manager.leave_unconfirmed(
                billing_log, key, attempt, {"error_detail": str(error)[:500]}, None, sent
            )
            return {"status": "unconfirmed", "retry_count": billing_log.retry_count}

        if charge_result["status"] == "succeeded":
            # Paid: settled as the engine settles a cycle (log, discounts, plan,
            # proration credit, next period), in one transaction
            settled = manager.settle_paid_cycle(
                subscription,
                billing_log,
                charge_result=None if waived else charge_result,
                attempt=None if waived else (key, attempt),
                notes={"charge_waived": True} if waived else None,
            )
            if settled is None:
                logger.warning(
                    f"Cycle {billing_log.cycle_number} of subscription "
                    f"{subscription.subscription_id} was already settled"
                )
                return {"status": "already_settled"}
            if settled["switched"]:
                manager._emit_renewal_plan_change(subscription, *settled["switched"])

            _emit_fallback_event(
                subscription,
                SubscriptionEventType.PAYMENT_SUCCEEDED,
                amount=billing_log.total_amount.amount if billing_log.total_amount else None,
                currency=str(billing_log.total_amount.currency) if billing_log.total_amount else "",
                extra_data={"retry_count": billing_log.retry_count},
            )

            logger.info(
                f"Successfully retried billing for subscription {subscription.subscription_id}"
            )

            return {"status": "successful", "retry_count": billing_log.retry_count}

        elif not manager.charge_failed_definitively(charge_result):
            # No outcome (no answer, pending, a provider error): not a failure. Left
            # processing and confirmed under the same key (confirm_unsettled_charge),
            # which carries on retrying if it turns out refused.
            manager.leave_unconfirmed(
                billing_log, key, attempt, charge_result, _json_safe(charge_result), sent
            )
            return {"status": "unconfirmed", "retry_count": billing_log.retry_count}

        else:
            # Refused again
            billing_log.status = "failed"
            manager.note_failure(billing_log, charge_result)  # plain reason for customers
            billing_log.provider_response = _json_safe(charge_result)
            manager.record_charge_attempt(billing_log, key, attempt, "declined", sent)
            billing_log.save()

            _after_failed_retry(subscription, billing_log)

            return {
                "status": "failed",
                "retry_count": billing_log.retry_count,
                "will_retry": billing_log.can_retry(),
            }

    except Exception as e:
        logger.exception(f"Error retrying billing log {billing_log_id}: {str(e)}")
        return {"status": "error", "error": str(e)}


def _after_failed_retry(subscription, billing_log):
    """What follows a refused retry: the next retry, or once they are used up, the grace
    period (or cancellation, for a plan without one)."""
    from .events import SubscriptionEventType

    if billing_log.can_retry():
        # Schedule another retry with exponential backoff
        retry_hours = 2**billing_log.retry_count  # 2, 4, 8 hours
        retry_billing_cycle.apply_async(args=[billing_log.id], countdown=retry_hours * 3600)

        billing_log.next_retry_date = timezone.now() + timedelta(hours=retry_hours)
        billing_log.save(update_fields=["next_retry_date", "updated_at"])

        logger.info(
            f"Scheduled next retry for subscription {subscription.subscription_id} "
            f"in {retry_hours} hours"
        )
        return

    # Max retries reached — enter grace period or cancel
    grace_days = subscription.plan.grace_period_days

    if grace_days > 0 and not subscription.grace_period_end_date:
        # Enter grace period — customer keeps access
        subscription.grace_period_end_date = timezone.now() + timedelta(days=grace_days)
        subscription.save(update_fields=["grace_period_end_date", "updated_at"])

        logger.info(
            f"Subscription {subscription.subscription_id} entering "
            f"{grace_days}-day grace period "
            f"(ends {subscription.grace_period_end_date})"
        )
    else:
        # No grace period (grace_period_days=0) — cancel immediately
        subscription.status = "canceled"
        subscription.canceled_at = timezone.now()
        subscription.cancellation_reason = (
            f"Automatic cancellation: Payment failed after {billing_log.max_retries} retries"
        )
        subscription.grace_period_end_date = None
        # Only these fields: never write back a stale copy of the rest
        subscription.save(update_fields=_CANCEL_FIELDS)

        _emit_fallback_event(
            subscription,
            SubscriptionEventType.CANCELED,
            extra_data={
                "reason": "max_retries_exhausted",
                "retry_count": billing_log.retry_count,
            },
        )


def _after_confirmed_refusal(subscription, billing_log):
    """A charge left unconfirmed turned out refused: what a refusal at the time leads to.

    The customer is told (PAYMENT_FAILED), as for a refused renewal or dunning attempt;
    a refused retry is not announced, as at the time. Then recovery carries on: dunning
    in the grace period, else the next retry, else the grace period or cancellation.
    """
    from .events import SubscriptionEventType

    subscription.refresh_from_db()
    billing_log.refresh_from_db()
    if subscription.status != "past_due":
        return  # canceled or paused meanwhile: nothing to recover
    in_grace = subscription.grace_period_end_date is not None
    if in_grace or billing_log.retry_count == 0:
        _emit_fallback_event(
            subscription,
            SubscriptionEventType.PAYMENT_FAILED,
            error_message=billing_log.error_message or "",
            error_code=billing_log.error_code or "",
        )
    if in_grace:
        return  # dunning charges it again, on its own interval
    if billing_log.retry_count == 0:
        # The renewal itself: its first retry an hour on, as for a refusal at the time
        if billing_log.can_retry():
            retry_billing_cycle.apply_async(args=[billing_log.id], countdown=3600)
        return
    _after_failed_retry(subscription, billing_log)


# When to ask again about a charge with no outcome yet: 15 minutes after it, then 30, 60,
# 120 and 240 later, about 8 hours in all. Each round runs while the provider still keeps
# the idempotency key (SubscriptionManager.repeat_limit: 20 hours, or less for a provider
# that keeps keys for less), so asking again can never become a second charge: a round
# that would fall past it runs just before, and once no time is left the charge is left
# to staff ("Payment not confirmed").
CONFIRM_BACKOFF_MINUTES = (30, 60, 120, 240)


@shared_task(name="subscriptions.confirm_unsettled_charge", ignore_result=True)
def confirm_unsettled_charge(billing_log_id, round_number=0):
    """Ask again, under the same key, how a charge left unconfirmed ended, and settle it."""
    from .events import SubscriptionEventType
    from .manager import SubscriptionManager
    from .models import BillingCycleLog

    try:
        billing_log = BillingCycleLog.objects.select_related(
            "subscription__payment_provider_account", "subscription__payment_token"
        ).get(pk=billing_log_id)
    except BillingCycleLog.DoesNotExist:
        return {"status": "not_found"}

    subscription = billing_log.subscription
    note = (subscription.metadata or {}).get("reactivation_unconfirmed") or {}
    reactivation = note.get("billing_log_id") == str(billing_log.pk)
    previous_canceled_at = subscription.canceled_at
    try:
        manager = SubscriptionManager(subscription.payment_provider_account)
        outcome = manager.confirm_unsettled_cycle(subscription, billing_log)
    except Exception:
        # A transient error (the provider, the database): still unknown. The next round
        # asks again, under the same key; after the last one it is left for staff.
        logger.exception(
            f"Confirming billing log {billing_log_id} failed (round {round_number}); "
            f"trying again later"
        )
        outcome = "unknown"

    if outcome in ("too_late", "already_settled"):
        # Left for staff (never asked again under the key), or nothing to do: settled
        # elsewhere, which announced it. No event either way.
        return {"status": outcome}
    if outcome == "succeeded":
        # What the customer gets for a paid cycle (and a reactivation)
        _emit_fallback_event(
            subscription,
            SubscriptionEventType.PAYMENT_SUCCEEDED,
            amount=billing_log.total_amount.amount if billing_log.total_amount else None,
            currency=str(billing_log.total_amount.currency) if billing_log.total_amount else "",
        )
        if reactivation:
            _emit_fallback_event(
                subscription,
                SubscriptionEventType.REACTIVATED,
                extra_data={
                    "previous_cancellation_date": (
                        previous_canceled_at.isoformat() if previous_canceled_at else ""
                    ),
                },
            )
    elif outcome == "declined":
        if not reactivation:
            # A renewal (or a retry or dunning attempt) refused: told, and recovered
            try:
                _after_confirmed_refusal(subscription, billing_log)
            except Exception:
                logger.exception(f"Could not carry on recovering billing log {billing_log_id}")
    elif outcome == "unknown":
        countdown = None
        if round_number < len(CONFIRM_BACKOFF_MINUTES):
            # Never later than the provider keeps the key (a round past it would be sent
            # as a new charge): sooner, or none, for a provider with a short window
            wanted = CONFIRM_BACKOFF_MINUTES[round_number] * 60
            try:
                billing_log.refresh_from_db()
                countdown = SubscriptionManager(
                    subscription.payment_provider_account
                ).confirmation_countdown(billing_log, wanted)
            except Exception:
                # Asked on the backoff: a round past the key's window still sends nothing
                # (confirm_unsettled_cycle checks too_late_to_repeat first)
                logger.exception(f"Could not time the next confirmation of {billing_log_id}")
                countdown = wanted
        if countdown is not None:
            try:
                confirm_unsettled_charge.apply_async(
                    args=[billing_log_id, round_number + 1], countdown=countdown
                )
                SubscriptionManager.note_confirmation_due(billing_log, countdown)
            except Exception:
                # The hourly sweep finds it and asks again (restart_lost_confirmation)
                logger.exception(f"Could not schedule the next confirmation of {billing_log_id}")
        else:
            logger.critical(
                f"Billing log {billing_log_id}: the charge's outcome is still unknown after "
                f"the last confirmation the provider's key allows; left for staff"
            )
            try:
                SubscriptionManager(subscription.payment_provider_account).leave_for_staff(
                    subscription, billing_log, "unconfirmed"
                )
            except Exception:
                logger.exception(f"Could not set a review deadline for {billing_log_id}")
    return {"status": outcome}


@shared_task(name="subscriptions.confirm_proration_charge", ignore_result=True)
def confirm_proration_charge(subscription_id, round_number=0):
    """Ask again, under the same key, how an upgrade charge left with no outcome ended,
    and make the change if it was paid (SubscriptionManager.confirm_proration_attempt)."""
    from .manager import SubscriptionManager
    from .models import CustomerSubscription

    try:
        subscription = CustomerSubscription.objects.select_related(
            "payment_provider_account", "payment_token"
        ).get(pk=subscription_id)
    except CustomerSubscription.DoesNotExist:
        return {"status": "not_found"}
    manager = None
    try:
        manager = SubscriptionManager(subscription.payment_provider_account)
        outcome = manager.confirm_proration_attempt(subscription)
    except Exception:
        logger.exception(f"Confirming the upgrade charge of {subscription_id} failed")
        outcome = "unknown"

    if outcome == "unknown" and manager is not None:
        countdown = None
        if round_number < len(CONFIRM_BACKOFF_MINUTES):
            subscription.refresh_from_db()
            countdown = manager.proration_confirmation_countdown(
                subscription, CONFIRM_BACKOFF_MINUTES[round_number] * 60
            )
        if countdown is not None:
            manager._schedule_proration_confirmation(subscription, countdown, round_number + 1)
        else:
            logger.critical(
                f"Upgrade charge of {subscription_id}: still no outcome after the last "
                f"confirmation the provider's key allows; left for staff"
            )
            manager.leave_proration_for_staff(subscription, "unconfirmed")
    return {"status": outcome}


@shared_task(name="subscriptions.process_trial_expirations", ignore_result=True)
def process_trial_expirations():
    """
    Process subscriptions with expiring trials.
    Converts trial subscriptions to active when trial period ends.
    Runs daily via Celery Beat.
    """
    from .events import SubscriptionEventType
    from .models import CustomerSubscription

    now = timezone.now()

    # Find trials that have ended
    expired_trials = CustomerSubscription.objects.filter(
        status="trial",
        trial_end_date__lte=now,
        cancellation_type="none",
    ).select_related("plan", "payment_provider_account")

    count = expired_trials.count()
    logger.info(f"Found {count} expired trials to process")

    converted_count = 0
    failed_count = 0

    for subscription in expired_trials:
        try:
            # For native subscriptions, provider handles this automatically
            # For fallback, we need to process first billing
            if subscription.provider_mode == "fallback":
                from .manager import SubscriptionManager

                manager = SubscriptionManager(subscription.payment_provider_account)
                billing_log = manager.process_billing_cycle(subscription)

                # None means it was no longer due (already billed elsewhere).
                if billing_log is None:
                    continue

                if billing_log.status == "successful":
                    converted_count += 1
                    _emit_fallback_event(
                        subscription,
                        SubscriptionEventType.ACTIVATED,
                    )
                elif billing_log.status == "failed":
                    failed_count += 1

                    # Schedule retry
                    if billing_log.can_retry():
                        retry_billing_cycle.apply_async(args=[billing_log.id], countdown=3600)
                # else: not settled (processing): nothing to announce or retry
            else:
                # Native subscription - just update status
                subscription.status = "active"
                subscription.save(update_fields=["status", "updated_at"])
                converted_count += 1
                _emit_fallback_event(
                    subscription,
                    SubscriptionEventType.ACTIVATED,
                )

        except Exception as e:
            logger.exception(
                f"Error processing trial expiration for {subscription.subscription_id}: {str(e)}"
            )
            failed_count += 1

    logger.info(f"Trial expiration complete: {converted_count} converted, {failed_count} failed")

    return {
        "total": count,
        "converted": converted_count,
        "failed": failed_count,
    }


@shared_task(name="subscriptions.process_subscription_expirations", ignore_result=True)
def process_subscription_expirations():
    """
    Process subscriptions scheduled to expire or cancel.
    Runs daily via Celery Beat.
    """
    from .events import SubscriptionEventType
    from .models import CustomerSubscription

    now = timezone.now()

    # Find subscriptions set to cancel at period end that have reached their end date. One
    # whose renewal charge is still being confirmed waits: paid, it has a new period.
    expiring_subscriptions = CustomerSubscription.objects.filter(
        status__in=["active", "trial"],
        cancellation_type="end_of_period",
        current_period_end__lte=now,
    ).exclude(_next_cycle_being_confirmed())

    count = expiring_subscriptions.count()
    logger.info(f"Found {count} subscriptions to expire")

    for subscription in expiring_subscriptions:
        try:
            subscription.status = "expired"
            subscription.canceled_at = now
            if not subscription.cancellation_reason:
                subscription.cancellation_reason = "Canceled at period end"
            subscription.save(
                update_fields=["status", "canceled_at", "cancellation_reason", "updated_at"]
            )

            _emit_fallback_event(subscription, SubscriptionEventType.EXPIRED)

            logger.info(f"Expired subscription {subscription.subscription_id}")

        except Exception as e:
            logger.exception(
                f"Error expiring subscription {subscription.subscription_id}: {str(e)}"
            )

    return {"total": count}


@shared_task(name="subscriptions.process_auto_resume", ignore_result=True)
def process_auto_resume():
    """
    Process subscriptions scheduled for automatic resume.
    Runs daily via Celery Beat.
    """
    from .events import SubscriptionEventType
    from .manager import SubscriptionManager
    from .models import CustomerSubscription

    now = timezone.now()

    # Find paused subscriptions with auto-resume date
    resume_subscriptions = CustomerSubscription.objects.filter(
        status="paused",
        auto_resume_date__lte=now,
    ).select_related("payment_provider_account")

    count = resume_subscriptions.count()
    logger.info(f"Found {count} subscriptions to auto-resume")

    success_count = 0
    failed_count = 0

    for subscription in resume_subscriptions:
        try:
            manager = SubscriptionManager(subscription.payment_provider_account)
            manager.resume_subscription(subscription)

            _emit_fallback_event(subscription, SubscriptionEventType.RESUMED)

            success_count += 1
            logger.info(f"Auto-resumed subscription {subscription.subscription_id}")

        except Exception as e:
            logger.exception(
                f"Error auto-resuming subscription {subscription.subscription_id}: {str(e)}"
            )
            failed_count += 1

    logger.info(f"Auto-resume complete: {success_count} successful, {failed_count} failed")

    return {
        "total": count,
        "successful": success_count,
        "failed": failed_count,
    }


@shared_task(name="subscriptions.cleanup_old_billing_logs", ignore_result=True)
def cleanup_old_billing_logs(days_to_keep: int = 365):
    """
    Clean up old billing logs to prevent database bloat.
    Keeps logs for specified number of days (default: 365).
    Runs weekly via Celery Beat.

    Args:
        days_to_keep: Number of days of logs to retain
    """
    from .models import BillingCycleLog

    cutoff_date = timezone.now() - timedelta(days=days_to_keep)

    # Delete old logs (keep only successful ones for audit)
    deleted_count = BillingCycleLog.objects.filter(
        billing_date__lt=cutoff_date,
        status__in=["failed", "retrying"],  # Don't delete successful logs
    ).delete()[0]

    logger.info(f"Cleaned up {deleted_count} old billing logs older than {days_to_keep} days")

    return {"deleted_count": deleted_count}


@shared_task(name="subscriptions.retry_skipped_webhook_events", ignore_result=True)
def retry_skipped_webhook_events():
    """
    Retry subscription webhook events that were skipped because
    the subscription wasn't found yet (race condition handling).
    Runs every 5 minutes via Celery Beat.
    """
    from .event_processor import SubscriptionEventProcessor

    processed = SubscriptionEventProcessor.retry_skipped_events(max_retries=5)
    return {"processed": processed}


# ============================================================================
# Proactive Notification Tasks (P2)
# ============================================================================


def _emit_reminder_event(subscription, event_type):
    """
    Emit a reminder event with a date-based deterministic event ID.
    The idempotency check in SubscriptionEventProcessor prevents duplicate
    emails when the task runs daily.
    """
    from .event_processor import SubscriptionEventProcessor
    from .events import SubscriptionEvent

    today = timezone.now().strftime("%Y-%m-%d")
    event_id = f"reminder_{subscription.subscription_id}_{event_type.value}_{today}"

    try:
        event = SubscriptionEvent(
            event_type=event_type,
            event_id=event_id,
            source="fallback",
            provider_subscription_id=subscription.provider_subscription_id or "",
            data={
                "internal_subscription_id": str(subscription.subscription_id),
                "reminder_date": today,
            },
        )
        SubscriptionEventProcessor.process_event(event)
    except Exception as e:
        logger.warning(
            f"Failed to emit reminder event {event_type.value} "
            f"for subscription {subscription.subscription_id}: {e}"
        )


@shared_task(name="subscriptions.send_trial_ending_reminders", ignore_result=True)
def send_trial_ending_reminders():
    """
    Send reminder emails to customers whose trial period ends within 3 days.
    Runs daily at 9 AM via Celery Beat.

    Uses date-based event IDs for idempotency — running this task multiple
    times on the same day won't send duplicate emails.
    """
    from .events import SubscriptionEventType
    from .models import CustomerSubscription

    now = timezone.now()
    three_days = now + timedelta(days=3)

    trials_ending = CustomerSubscription.objects.filter(
        status="trial",
        trial_end_date__range=(now, three_days),
        cancellation_type="none",
    ).select_related("plan", "pricing_tier", "payment_token", "user")

    count = trials_ending.count()
    logger.info(f"Found {count} trials ending within 3 days")

    sent = 0
    for subscription in trials_ending:
        _emit_reminder_event(subscription, SubscriptionEventType.TRIAL_ENDING)
        sent += 1

    logger.info(f"Processed {sent} trial ending reminders")
    return {"total": count, "processed": sent}


@shared_task(name="subscriptions.send_renewal_reminders", ignore_result=True)
def send_renewal_reminders():
    """
    Send reminder emails to customers whose subscription renews within 3 days.
    Runs daily at 9:15 AM via Celery Beat.

    Uses date-based event IDs for idempotency.
    """
    from .events import SubscriptionEventType
    from .models import CustomerSubscription

    now = timezone.now()
    three_days = now + timedelta(days=3)

    renewals_upcoming = CustomerSubscription.objects.filter(
        status="active",
        next_billing_date__range=(now, three_days),
        cancellation_type="none",
    ).select_related("plan", "pricing_tier", "payment_token", "user")

    count = renewals_upcoming.count()
    logger.info(f"Found {count} subscriptions renewing within 3 days")

    sent = 0
    for subscription in renewals_upcoming:
        _emit_reminder_event(subscription, SubscriptionEventType.RENEWAL_UPCOMING)
        sent += 1

    logger.info(f"Processed {sent} renewal reminders")
    return {"total": count, "processed": sent}


@shared_task(name="subscriptions.send_payment_method_expiry_warnings", ignore_result=True)
def send_payment_method_expiry_warnings():
    """
    Send warning emails to customers whose payment method expires within 30 days.
    Runs daily at 9:30 AM via Celery Beat.

    Deduplicates by checking EmailOutbox for recent sends of the same template
    to the same user (within the last 7 days).
    """
    from .email_notifications import send_payment_method_expiry_email
    from .models import CustomerSubscription

    now = timezone.now()

    # Calculate which month/year combos expire within 30 days
    current_month = now.month
    current_year = now.year
    future = now + timedelta(days=30)
    future_month = future.month
    future_year = future.year

    # Build expiry filter: card expires between current month and 30 days ahead
    expiry_filter = Q(
        payment_token__card_exp_year=current_year,
        payment_token__card_exp_month__gte=current_month,
        payment_token__card_exp_month__lte=(future_month if future_year == current_year else 12),
    )
    if future_year > current_year:
        # Cross-year boundary (e.g. December → January)
        expiry_filter |= Q(
            payment_token__card_exp_year=future_year,
            payment_token__card_exp_month__lte=future_month,
        )

    # Find active subscriptions with card payment tokens expiring soon
    expiring_subs = (
        CustomerSubscription.objects.filter(
            status__in=["active", "trial"],
            cancellation_type="none",
            payment_token__payment_method_type="card",
            payment_token__is_active=True,
        )
        .filter(expiry_filter)
        .select_related("plan", "pricing_tier", "payment_token", "user")
        .distinct()
    )

    count = expiring_subs.count()
    logger.info(f"Found {count} subscriptions with expiring payment methods")

    # Check for recent sends to avoid spamming
    sent = 0
    skipped = 0

    from datetime import date

    for subscription in expiring_subs:
        # Verify the card is actually expiring (double-check)
        if (
            not subscription.payment_token.card_exp_month
            or not subscription.payment_token.card_exp_year
        ):
            continue

        token = subscription.payment_token
        try:
            # Card expires at end of its expiration month
            if token.card_exp_month == 12:
                exp_end = date(token.card_exp_year + 1, 1, 1)
            else:
                exp_end = date(token.card_exp_year, token.card_exp_month + 1, 1)
        except (ValueError, OverflowError):
            continue

        if exp_end <= now.date() or exp_end > (now + timedelta(days=30)).date():
            continue

        # Check if we already sent this email recently (within 7 days)
        try:
            from email_system.models import EmailOutbox

            recent_send = EmailOutbox.objects.filter(
                to_email=subscription.user.email,
                template_type="subscription_payment_method_expiring",
                created_at__gte=now - timedelta(days=7),
                status__in=["queued", "sending", "sent"],
            ).exists()

            if recent_send:
                skipped += 1
                continue
        except Exception:
            pass  # If check fails, send anyway

        send_payment_method_expiry_email(subscription)
        sent += 1

    logger.info(
        f"Payment method expiry warnings: {sent} sent, {skipped} skipped (already notified)"
    )
    return {"total": count, "sent": sent, "skipped": skipped}


# ============================================================================
# Dunning & Grace Period Tasks (P3)
# ============================================================================

DUNNING_RETRY_INTERVAL_HOURS = 48  # Retry charge every 2 days during grace period


@shared_task(name="subscriptions.process_dunning_retries", ignore_result=True)
def process_dunning_retries():
    """
    Retry billing for subscriptions in grace period.
    Runs every 6 hours via Celery Beat.

    During the grace period, we attempt to charge every ~2 days.
    Charges directly via the provider (not through manager.process_billing_cycle)
    to avoid BillingCycleLog unique_together constraint violations. Each attempt
    after a refusal has its own idempotency key (SubscriptionManager.next_charge_key).
    On success, updates the existing failed billing log to 'successful'.
    """
    from .events import SubscriptionEventType
    from .manager import SubscriptionManager
    from .models import CustomerSubscription

    now = timezone.now()

    # Find subscriptions in active grace period (fallback mode only)
    grace_subscriptions = CustomerSubscription.objects.filter(
        provider_mode="fallback",
        status="past_due",
        grace_period_end_date__isnull=False,
        grace_period_end_date__gt=now,
    ).select_related("plan", "payment_provider_account", "payment_token", "pricing_tier")

    total = grace_subscriptions.count()
    logger.info(f"Found {total} subscriptions in grace period for dunning retry")

    success_count = 0
    skipped_count = 0
    failed_count = 0

    for subscription in grace_subscriptions:
        try:
            # Get the latest failed billing log for this subscription
            last_log = (
                subscription.billing_logs.filter(status="failed").order_by("-billing_date").first()
            )

            if not last_log:
                skipped_count += 1
                continue

            # Check if enough time has passed since last billing attempt
            if last_log.billing_date:
                hours_since_last = (now - last_log.billing_date).total_seconds() / 3600
                if hours_since_last < DUNNING_RETRY_INTERVAL_HOURS:
                    skipped_count += 1
                    continue

            # Direct charge via provider (avoids creating a new BillingCycleLog)
            manager = SubscriptionManager(subscription.payment_provider_account)
            # As a retry: re-priced if due, the key rule (a new attempt after a refusal,
            # the same one while the outcome is unknown, never once its key may be gone),
            # and marked in flight under the subscription's lock, so the scheduled change
            # it is priced for can't be cancelled while it is charged
            started = manager.begin_recovery_attempt(subscription, last_log)
            if "skip" in started:
                skipped_count += 1
                continue
            key, attempt, sent = started["key"], started["number"], started["sent"]
            # Re-priced to nothing: settled without a charge (see retry_billing_cycle)
            waived = started["waive"]  # priced at nothing (never an unpriced placeholder)
            charge_result = {"status": "succeeded"} if waived else None
            try:
                charge_result = charge_result or manager.provider.charge_payment_token(
                    token_id=sent["token"],
                    amount=Decimal(sent["amount"]),
                    currency=sent["currency"],
                    description=(
                        f"Subscription billing (dunning retry) - {subscription.plan.name}"
                    ),
                    metadata={
                        "subscription_id": str(subscription.subscription_id),
                        "cycle_number": last_log.cycle_number,
                        "dunning_retry": True,
                        "idempotency_key": key,
                        "customer_id": sent["customer"],
                    },
                )
                answered = True
            except Exception as error:
                # It may have been sent: no outcome, so it is confirmed under its key
                logger.exception(
                    f"Charging the dunning retry of {subscription.subscription_id} raised"
                )
                charge_result = {"status": "failed", "error_detail": str(error)[:500]}
                answered = False

            if charge_result["status"] == "succeeded":
                # Payment recovered: settled as the engine settles a cycle (log,
                # discounts, plan, proration credit, grace period, next period)
                settled = manager.settle_paid_cycle(
                    subscription,
                    last_log,
                    charge_result=None if waived else charge_result,
                    attempt=None if waived else (key, attempt),
                    billing_date=now,
                    notes={"charge_waived": True} if waived else None,
                )
                if settled is None:
                    skipped_count += 1
                    continue
                if settled["switched"]:
                    manager._emit_renewal_plan_change(subscription, *settled["switched"])

                success_count += 1
                _emit_fallback_event(
                    subscription,
                    SubscriptionEventType.PAYMENT_SUCCEEDED,
                    amount=last_log.total_amount.amount,
                    currency=str(last_log.total_amount.currency),
                    extra_data={"recovered_from_grace_period": True},
                )
                logger.info(
                    f"Payment recovered for subscription "
                    f"{subscription.subscription_id} during grace period"
                )
            elif not manager.charge_failed_definitively(charge_result):
                # No outcome (no answer, pending, a provider error): not a failure, and
                # not announced. Left processing and confirmed under the same key; a
                # refusal found then is announced (confirm_unsettled_charge). Dated now,
                # so dunning's interval counts from this attempt.
                last_log.billing_date = now
                manager.leave_unconfirmed(
                    last_log,
                    key,
                    attempt,
                    charge_result,
                    _json_safe(charge_result) if answered else None,
                    sent,
                )
                skipped_count += 1
            else:
                # Still failing — update billing log date so we respect interval
                last_log.status = "failed"  # no longer in flight
                last_log.billing_date = now
                manager.note_failure(last_log, charge_result)  # plain reason for customers
                last_log.provider_response = _json_safe(charge_result)
                manager.record_charge_attempt(last_log, key, attempt, "declined", sent)
                last_log.save(
                    update_fields=[
                        "status",
                        "billing_date",
                        "error_message",
                        "error_code",
                        "provider_response",
                        "billing_breakdown",
                    ]
                )

                failed_count += 1
                _emit_fallback_event(
                    subscription,
                    SubscriptionEventType.PAYMENT_FAILED,
                    error_message=last_log.error_message or "",
                    error_code=last_log.error_code or "",
                )

        except Exception as e:
            logger.exception(
                f"Error processing dunning retry for {subscription.subscription_id}: {e}"
            )
            failed_count += 1

    logger.info(
        f"Dunning retries complete: {success_count} recovered, "
        f"{failed_count} failed, {skipped_count} skipped (too soon)"
    )
    return {
        "total": total,
        "recovered": success_count,
        "failed": failed_count,
        "skipped": skipped_count,
    }


@shared_task(name="subscriptions.process_grace_period_expirations", ignore_result=True)
def process_grace_period_expirations():
    """
    Cancel subscriptions whose grace period has expired.
    Runs daily at 1:15 AM via Celery Beat.
    """
    from .events import SubscriptionEventType
    from .models import CustomerSubscription

    now = timezone.now()

    # One whose charge is still being confirmed (or a retry is in flight) waits: paid, it
    # is not canceled. One left for staff ends at its review deadline.
    expired_grace = (
        CustomerSubscription.objects.filter(
            status="past_due",
            grace_period_end_date__isnull=False,
            grace_period_end_date__lte=now,
        )
        .exclude(_next_cycle_being_confirmed())
        .select_related("plan", "user")
    )

    count = expired_grace.count()
    logger.info(f"Found {count} subscriptions with expired grace period")

    canceled_count = 0

    for subscription in expired_grace:
        try:
            grace_days = subscription.plan.grace_period_days
            subscription.status = "canceled"
            subscription.canceled_at = now
            subscription.cancellation_reason = (
                f"Automatic cancellation: Payment not recovered during "
                f"{grace_days}-day grace period"
            )
            subscription.grace_period_end_date = None
            subscription.save(update_fields=_CANCEL_FIELDS)

            _emit_fallback_event(
                subscription,
                SubscriptionEventType.CANCELED,
                extra_data={
                    "reason": "grace_period_expired",
                    "grace_period_days": grace_days,
                },
            )

            canceled_count += 1
            logger.info(
                f"Canceled subscription {subscription.subscription_id} (grace period expired)"
            )

        except Exception as e:
            logger.exception(
                f"Error canceling subscription "
                f"{subscription.subscription_id} after grace period: {e}"
            )

    return {"total": count, "canceled": canceled_count}


@shared_task(name="subscriptions.send_dunning_final_notices", ignore_result=True)
def send_dunning_final_notices():
    """
    Send dunning final notice emails to customers whose grace period
    expires within 2 days.
    Runs daily at 9:45 AM via Celery Beat.

    Uses EmailOutbox deduplication to prevent duplicate sends.
    """
    from .email_notifications import send_dunning_final_notice_email
    from .models import CustomerSubscription

    now = timezone.now()
    two_days = now + timedelta(days=2)

    # Find subscriptions with grace period ending within 2 days
    expiring_soon = CustomerSubscription.objects.filter(
        status="past_due",
        grace_period_end_date__isnull=False,
        grace_period_end_date__range=(now, two_days),
    ).select_related("plan", "pricing_tier", "payment_token", "user")

    count = expiring_soon.count()
    logger.info(f"Found {count} subscriptions for dunning final notice")

    sent = 0
    skipped = 0

    for subscription in expiring_soon:
        # Check for recent sends to avoid duplicates
        try:
            from email_system.models import EmailOutbox

            recent_send = EmailOutbox.objects.filter(
                to_email=subscription.user.email,
                template_type="subscription_dunning_final_notice",
                created_at__gte=now - timedelta(days=7),
                status__in=["queued", "sending", "sent"],
            ).exists()

            if recent_send:
                skipped += 1
                continue
        except Exception:
            pass  # If check fails, send anyway

        send_dunning_final_notice_email(subscription)
        sent += 1

    logger.info(f"Dunning final notices: {sent} sent, {skipped} skipped (already notified)")
    return {"total": count, "sent": sent, "skipped": skipped}


# ============================================================================
# Plan Change Tasks (P4)
# ============================================================================


@shared_task(name="subscriptions.process_scheduled_plan_changes", ignore_result=True)
def process_scheduled_plan_changes():
    """
    Drop plan changes of native (provider-billed) subscriptions scheduled before 1.9.2.
    Runs daily at 12:15 AM via Celery Beat.

    Applied here, such a change would only change the plan in Spwig: the provider bills
    by its own plan. Since 1.9.2 they can't be scheduled; those left are dropped, with a
    note on the subscription (SubscriptionManager.drop_legacy_scheduled_change).
    Subscriptions the platform bills (fallback) switch plan in process_billing_cycle, at
    the renewal charge itself.
    """
    from .manager import SubscriptionManager
    from .models import CustomerSubscription

    now = timezone.now()

    # Find subscriptions with pending plan changes that have reached period end
    pending_changes = (
        CustomerSubscription.objects.filter(
            provider_mode="native",
            status__in=["active", "trial"],
            current_period_end__lte=now,
            cancellation_type="none",
        )
        .exclude(
            scheduled_plan_change={},
        )
        .select_related(
            "plan",
            "pricing_tier",
            "payment_provider_account",
            "payment_token",
            "product",
            "variant",
            "user",
        )
    )

    total = pending_changes.count()
    logger.info(f"Found {total} subscriptions with scheduled plan changes to apply")

    applied_count = 0
    failed_count = 0

    for subscription in pending_changes:
        try:
            manager = SubscriptionManager(subscription.payment_provider_account)
            if manager.drop_legacy_scheduled_change(subscription):
                applied_count += 1
            else:
                failed_count += 1
        except Exception as e:
            logger.exception(
                f"Error applying scheduled plan change for {subscription.subscription_id}: {e}"
            )
            failed_count += 1

    logger.info(
        f"Scheduled plan changes complete: {applied_count} dropped, "
        f"{failed_count} failed out of {total}"
    )
    return {
        "total": total,
        "applied": applied_count,
        "failed": failed_count,
    }
