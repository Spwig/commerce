"""
Loyalty Program Celery Tasks

Background tasks for campaign execution, journey processing, and scheduled campaigns.
"""

import logging
from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from core.celery_utils import BackgroundDBTask

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    name="loyalty.trigger_campaign",
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
)
def trigger_campaign(self, execution_id: int, context: dict | None = None):
    """
    Execute a specific campaign execution for its member.

    Args:
        execution_id: LoyaltyCampaignExecution ID to process
        context: Optional execution context dict (unused; kept for compatibility)

    Returns:
        dict: Execution result
    """
    from loyalty.models import LoyaltyCampaign, LoyaltyCampaignExecution
    from loyalty.services.campaign_orchestrator import CampaignOrchestrator

    # Atomically claim this exact execution by primary key. Selecting by
    # campaign/member could pick the wrong pending row when several are queued
    # for the same member; keying on the execution ID and locking the row makes
    # sure each execution is processed once and only once.
    with transaction.atomic():
        execution = (
            LoyaltyCampaignExecution.objects.select_for_update()
            .select_related(
                "campaign",
                "member",
                "member__customer",
                "member__balance",
                "member__current_tier",
            )
            .filter(id=execution_id)
            .first()
        )

        if execution is None:
            logger.error(f"No execution found with id {execution_id}")
            return {"success": False, "error": "No execution found"}

        # Only pending executions may be claimed. First attempts start pending,
        # and retries are explicitly reset to pending before being requeued, so a
        # row already marked processing has been claimed by another worker, while
        # completed/failed/cancelled rows have already been handled. Treating a
        # processing row as claimable would let a duplicate delivery re-run the
        # campaign actions (awarding points/rewards twice).
        if execution.status != LoyaltyCampaignExecution.STATUS_PENDING:
            logger.info(f"Execution {execution_id} is {execution.status}; nothing to process")
            return {
                "success": False,
                "error": "Execution not claimable",
                "execution_id": execution_id,
            }

        execution.status = LoyaltyCampaignExecution.STATUS_PROCESSING
        execution.save(update_fields=["status"])

    try:
        orchestrator = CampaignOrchestrator()
        result = orchestrator.process_campaign_actions(execution)

        logger.info(f"Campaign {execution.campaign_id} executed for member {execution.member_id}")
        return {"success": True, "execution_id": execution.id, "result": result}

    except Exception as e:
        logger.error(f"Campaign execution failed: {str(e)}", exc_info=True)

        # If retries remain, keep the execution pending so the next attempt can
        # reclaim it by ID; only record a final failure once retries run out.
        if self.request.retries < self.max_retries:
            execution.status = LoyaltyCampaignExecution.STATUS_PENDING
            execution.retry_count = self.request.retries + 1
            execution.save(update_fields=["status", "retry_count"])
            raise self.retry(exc=e, countdown=60 * (2**self.request.retries))

        execution.mark_failed(str(e))
        execution.retry_count = self.request.retries
        execution.save(update_fields=["retry_count"])

        # Update campaign statistics on final failure with an atomic increment so
        # concurrent executions of the same campaign cannot lose failure counts.
        LoyaltyCampaign.objects.filter(pk=execution.campaign_id).update(
            total_failed=F("total_failed") + 1
        )

        return {"success": False, "error": str(e), "execution_id": execution.id}


@shared_task(
    bind=True, name="loyalty.process_campaign_action", max_retries=3, default_retry_delay=30
)
def process_campaign_action(self, execution_id: int, action_data: dict):
    """
    Process a single campaign action.

    Args:
        execution_id: LoyaltyCampaignExecution ID
        action_data: Action configuration dict

    Returns:
        dict: Action result
    """
    from loyalty.models import LoyaltyCampaignExecution
    from loyalty.services.campaign_action_executor import CampaignActionExecutor

    try:
        execution = LoyaltyCampaignExecution.objects.select_related("member", "campaign").get(
            id=execution_id
        )
    except LoyaltyCampaignExecution.DoesNotExist:
        logger.error(f"Execution {execution_id} not found")
        return {"success": False, "error": "Execution not found"}

    try:
        executor = CampaignActionExecutor()
        result = executor.execute_action(
            action=action_data, member=execution.member, context=execution.trigger_context
        )

        logger.info(f"Action {action_data['type']} completed for execution {execution_id}")
        return result

    except Exception as e:
        logger.error(f"Action processing failed: {str(e)}", exc_info=True)

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=30 * (2**self.request.retries))

        return {"success": False, "error": str(e)}


@shared_task(name="loyalty.process_scheduled_campaigns", ignore_result=True)
def process_scheduled_campaigns():
    """
    Process scheduled campaigns that are due to run.

    This task runs every minute via Celery Beat.

    Returns:
        dict: Processing summary
    """
    from loyalty.models import LoyaltyCampaign
    from loyalty.services.campaign_orchestrator import CampaignOrchestrator

    now = timezone.now()

    # Find scheduled campaigns that are active and due
    campaigns = (
        LoyaltyCampaign.objects.filter(
            campaign_type=LoyaltyCampaign.TYPE_SCHEDULED,
            is_active=True,
            status=LoyaltyCampaign.STATUS_ACTIVE,
        )
        .filter(Q(start_date__isnull=True) | Q(start_date__lte=now))
        .filter(Q(end_date__isnull=True) | Q(end_date__gte=now))
    )

    processed = 0
    skipped = 0

    for campaign in campaigns:
        # Check if campaign should run now based on schedule
        if not _should_run_scheduled_campaign(campaign, now):
            skipped += 1
            continue

        # Get target members
        members = _get_campaign_target_members(campaign)

        # Trigger campaign for each member
        orchestrator = CampaignOrchestrator()
        for member in members:
            try:
                orchestrator.execute_campaign(
                    campaign=campaign,
                    member=member,
                    context={"scheduled": True, "scheduled_at": now.isoformat()},
                )
                processed += 1
            except Exception as e:
                logger.error(
                    f"Failed to trigger scheduled campaign {campaign.id} for member {member.id}: {str(e)}"
                )

    logger.info(f"Processed {processed} scheduled campaigns, skipped {skipped}")
    return {"processed": processed, "skipped": skipped}


@shared_task(name="loyalty.process_campaign_journey_steps", ignore_result=True)
def process_campaign_journey_steps():
    """
    Process pending journey steps that are due.

    This task runs every 5 minutes via Celery Beat.

    Returns:
        dict: Processing summary
    """
    from loyalty.models import LoyaltyCampaignExecution
    from loyalty.services.campaign_orchestrator import CampaignOrchestrator

    now = timezone.now()

    # Atomically claim a batch of due journey steps so overlapping periodic runs
    # never process the same execution twice. Locking the rows with
    # skip_locked=True lets a second worker pass over rows already claimed, and
    # clearing next_step_at removes the claimed rows from the due set until the
    # journey processor re-arms it when scheduling the next step.
    with transaction.atomic():
        executions = list(
            LoyaltyCampaignExecution.objects.select_for_update(skip_locked=True)
            .filter(
                status=LoyaltyCampaignExecution.STATUS_PROCESSING,
                next_step_at__lte=now,
                next_step_at__isnull=False,
            )
            .select_related("campaign", "member")[:100]  # Process 100 at a time
        )

        if not executions:
            logger.debug("No pending journey steps to process")
            return None

        LoyaltyCampaignExecution.objects.filter(pk__in=[e.pk for e in executions]).update(
            next_step_at=None
        )

    processed = 0
    failed = 0

    orchestrator = CampaignOrchestrator()

    for execution in executions:
        try:
            result = orchestrator.process_journey_step(execution.id, execution.current_step)
            if result.get("success"):
                processed += 1
            else:
                failed += 1
                logger.warning(
                    f"Journey step failed for execution {execution.id}: {result.get('error')}"
                )
                _rearm_journey_step(execution)
        except Exception as e:
            logger.error(f"Failed to process journey step for execution {execution.id}: {str(e)}")
            failed += 1
            _rearm_journey_step(execution)

    logger.info(f"Processed {processed} journey steps, failed {failed}")
    return {"processed": processed, "failed": failed}


def _rearm_journey_step(execution) -> None:
    """Restore a claimed journey step's due time after a failed processing attempt.

    Claiming a step clears ``next_step_at`` so overlapping runs skip it; if the
    step did not complete, re-arm it to its original due time so a later run
    retries it instead of dropping it permanently.
    """
    from loyalty.models import LoyaltyCampaignExecution

    LoyaltyCampaignExecution.objects.filter(pk=execution.pk, next_step_at__isnull=True).update(
        next_step_at=execution.next_step_at
    )


@shared_task(name="loyalty.trigger_birthday_campaigns", ignore_result=True)
def trigger_birthday_campaigns():
    """
    Trigger birthday campaigns for members with birthdays today.

    This task runs daily at 9 AM via Celery Beat.

    Returns:
        dict: Processing summary
    """
    from django.db.models import Q

    from loyalty.models import LoyaltyCampaign, LoyaltyMember
    from loyalty.services.campaign_orchestrator import CampaignOrchestrator

    today = timezone.now().date()

    # Find birthday campaigns
    campaigns = LoyaltyCampaign.objects.filter(
        trigger_event=LoyaltyCampaign.EVENT_BIRTHDAY,
        is_active=True,
        status=LoyaltyCampaign.STATUS_ACTIVE,
    )

    if not campaigns.exists():
        return {"processed": 0, "message": "No birthday campaigns configured"}

    # Find members with birthdays today
    members = LoyaltyMember.objects.filter(
        Q(customer__date_of_birth__month=today.month) & Q(customer__date_of_birth__day=today.day),
        is_active=True,
    ).select_related("customer", "balance", "current_tier")

    processed = 0
    orchestrator = CampaignOrchestrator()

    for member in members:
        context = {"birthday": True, "birthday_date": today.isoformat()}

        result = orchestrator.trigger_event(
            event=LoyaltyCampaign.EVENT_BIRTHDAY, member=member, context=context
        )

        processed += result.get("triggered", 0)

    logger.info(f"Triggered birthday campaigns for {processed} members")
    return {"processed": processed, "members_with_birthdays": members.count()}


@shared_task(name="loyalty.trigger_expiring_points_campaigns", ignore_result=True)
def trigger_expiring_points_campaigns():
    """
    Trigger campaigns for members with points expiring soon.

    This task runs daily at 10 AM via Celery Beat.

    Returns:
        dict: Processing summary
    """
    from loyalty.models import LoyaltyCampaign, LoyaltyTransaction
    from loyalty.services.campaign_orchestrator import CampaignOrchestrator
    from loyalty.services.points_expiry import unspent_points_to_remind

    # Find campaigns for expiring points
    campaigns = LoyaltyCampaign.objects.filter(
        trigger_event=LoyaltyCampaign.EVENT_POINTS_EXPIRING,
        is_active=True,
        status=LoyaltyCampaign.STATUS_ACTIVE,
    )

    if not campaigns.exists():
        return {"processed": 0, "message": "No expiring points campaigns configured"}

    # Find transactions with points expiring in 30, 15, or 7 days
    processed = 0
    orchestrator = CampaignOrchestrator()

    for days in [30, 15, 7]:
        expiration_date = timezone.now() + timedelta(days=days)

        transactions = LoyaltyTransaction.objects.filter(
            expires_at__date=expiration_date.date(),
            transaction_type=LoyaltyTransaction.TYPE_EARN,
            points__gt=0,
            status=LoyaltyTransaction.STATUS_AVAILABLE,
        ).select_related("member", "member__customer", "member__balance")

        for txn in transactions:
            # Only the unspent part of a lot that will expire by itself is worth a reminder.
            expiring = unspent_points_to_remind(txn)
            if expiring <= 0:
                continue
            context = {
                "expiring_points": expiring,
                "expiration_date": txn.expires_at.isoformat(),
                "days_until_expiration": days,
            }

            result = orchestrator.trigger_event(
                event=LoyaltyCampaign.EVENT_POINTS_EXPIRING,
                member=txn.member,
                context=context,
            )

            processed += result.get("triggered", 0)

    logger.info(f"Triggered expiring points campaigns for {processed} members")
    return {"processed": processed}


@shared_task(name="loyalty.expire_due_points", base=BackgroundDBTask, ignore_result=True)
def expire_due_points():
    """
    Expire the unspent part of points whose expiry date has passed.

    Runs daily via Celery Beat. Points whose expiry date fell on or before the
    upgrade are left for the merchant (``manage.py expiry_backlog``).

    Returns:
        dict: Summary of lots and points expired
    """
    from loyalty.services.points_expiry import expire_due_loyalty_points

    summary = expire_due_loyalty_points()
    logger.info(
        f"Points expiry complete: {summary['expired_lots']} lots, "
        f"{summary['points_expired']} points expired, {summary['failed']} failed"
    )
    return summary


# Helper functions


def _should_run_scheduled_campaign(campaign, now) -> bool:
    """
    Check if a scheduled campaign should run now.

    Args:
        campaign: LoyaltyCampaign instance
        now: Current datetime

    Returns:
        bool: True if campaign should run
    """
    schedule_type = campaign.schedule_type
    schedule_config = campaign.schedule_config or {}

    if schedule_type == "daily":
        # Run if hour matches
        target_hour = schedule_config.get("hour", 9)
        target_minute = schedule_config.get("minute", 0)
        return now.hour == target_hour and now.minute == target_minute

    elif schedule_type == "weekly":
        # Run if day_of_week and hour match
        target_day = schedule_config.get("day_of_week", 0)  # Monday (weekday(): 0=Monday)
        target_hour = schedule_config.get("hour", 9)
        target_minute = schedule_config.get("minute", 0)
        return (
            now.weekday() == target_day and now.hour == target_hour and now.minute == target_minute
        )

    elif schedule_type == "monthly":
        # Run if day_of_month and hour match
        target_day = schedule_config.get("day_of_month", 1)
        target_hour = schedule_config.get("hour", 9)
        target_minute = schedule_config.get("minute", 0)
        return now.day == target_day and now.hour == target_hour and now.minute == target_minute

    return False


def _get_campaign_target_members(campaign):
    """
    Get members targeted by a campaign.

    Args:
        campaign: LoyaltyCampaign instance

    Returns:
        QuerySet: LoyaltyMember queryset
    """
    from loyalty.models import LoyaltyMember

    queryset = LoyaltyMember.objects.filter(is_active=True)

    # Apply targeting filters
    if not campaign.target_all_members:
        if campaign.target_segment:
            # Dynamic segment evaluation
            from loyalty.services.segment_evaluator import SegmentEvaluator

            evaluator = SegmentEvaluator()
            # get_segment_members returns a list; wrap it back into a queryset so
            # the tier filter and select_related below keep working.
            members = evaluator.get_segment_members(campaign.target_segment)
            queryset = LoyaltyMember.objects.filter(pk__in=[m.pk for m in members])

        if campaign.target_tiers.exists():
            queryset = queryset.filter(current_tier__in=campaign.target_tiers.all())

    return queryset.select_related("customer", "balance", "current_tier")


@shared_task(name="loyalty.refresh_segment_memberships", base=BackgroundDBTask, ignore_result=True)
def refresh_segment_memberships():
    """
    Refresh all dynamic segment memberships.

    Evaluates segment rules and updates member assignments.
    Runs hourly via Celery Beat.

    Returns:
        dict: Summary of segments processed and membership changes
    """
    from loyalty.services.segment_evaluator import SegmentEvaluator

    logger.info("Starting segment membership refresh")

    try:
        evaluator = SegmentEvaluator()
        result = evaluator.refresh_all_segments()

        logger.info(
            f"Segment refresh complete: {result['segments_processed']} segments, "
            f"+{result['total_added']} members, -{result['total_removed']} members"
        )

        return result

    except Exception as e:
        logger.error(f"Error refreshing segment memberships: {e}", exc_info=True)
        raise


@shared_task(name="loyalty.refresh_single_segment")
def refresh_single_segment(segment_id: int):
    """
    Refresh memberships for a single segment.

    Args:
        segment_id: ID of segment to refresh

    Returns:
        dict: Summary of membership changes
    """
    from loyalty.models import LoyaltySegment
    from loyalty.services.segment_evaluator import SegmentEvaluator

    try:
        segment = LoyaltySegment.objects.get(id=segment_id)
        evaluator = SegmentEvaluator()
        result = evaluator.refresh_segment_memberships(segment)

        logger.info(
            f"Refreshed segment {segment.name}: "
            f"+{result['added']}, -{result['removed']}, total={result['total']}"
        )

        return result

    except LoyaltySegment.DoesNotExist:
        logger.error(f"Segment {segment_id} not found")
        raise
    except Exception as e:
        logger.error(f"Error refreshing segment {segment_id}: {e}", exc_info=True)
        raise


@shared_task(
    name="loyalty.calculate_campaign_statistics", base=BackgroundDBTask, ignore_result=True
)
def calculate_campaign_statistics():
    """
    Calculate and update campaign statistics.

    Updates completion rates, conversion rates, and other metrics for campaigns.
    Runs daily at 2 AM via Celery Beat.

    Returns:
        dict: Summary of campaigns processed
    """
    from loyalty.models import LoyaltyCampaign, LoyaltyCampaignExecution

    logger.info("Starting campaign statistics calculation")

    try:
        campaigns = LoyaltyCampaign.objects.filter(is_active=True)
        processed = 0

        for campaign in campaigns:
            # Calculate execution statistics
            executions = LoyaltyCampaignExecution.objects.filter(campaign=campaign)

            total_executions = executions.count()
            if total_executions == 0:
                continue

            completed = executions.filter(status=LoyaltyCampaignExecution.STATUS_COMPLETED).count()

            failed = executions.filter(status=LoyaltyCampaignExecution.STATUS_FAILED).count()

            # Update campaign stats using the real cached-statistics fields.
            # Completion rate is derived on demand rather than persisted, since
            # there is no model field backing it.
            campaign.total_triggered = total_executions
            campaign.total_completed = completed
            campaign.total_failed = failed

            campaign.save(
                update_fields=[
                    "total_triggered",
                    "total_completed",
                    "total_failed",
                ]
            )

            processed += 1

        logger.info(f"Updated statistics for {processed} campaigns")

        return {"processed": processed, "message": f"Updated statistics for {processed} campaigns"}

    except Exception as e:
        logger.error(f"Error calculating campaign statistics: {e}", exc_info=True)
        raise
