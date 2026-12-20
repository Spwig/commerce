"""
Payout Provider Celery Tasks

Background tasks for processing affiliate payouts through external providers
(PayPal Payouts, Airwallex Transfers, etc.)
"""

import logging

from celery import shared_task
from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone
from django.utils.translation import gettext as _

from core.utils import get_default_currency

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    name="payout_providers.process_payout",
    max_retries=3,
    default_retry_delay=300,  # 5 minutes
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=1800,  # 30 minutes
    retry_jitter=True,
)
def process_payout(self, payout_id: int, provider_account_id: int = None):
    """
    Process a single payout through the appropriate provider.

    This task:
    1. Loads the payout and determines the appropriate provider
    2. Creates a PayoutRequest from the payout data
    3. Calls the provider's create_payout method
    4. Updates the payout with the result

    Args:
        payout_id: ID of the Payout to process
        provider_account_id: Optional specific provider account to use

    Returns:
        dict: Processing result with status and details
    """
    from affiliate.models import Affiliate, Payout
    from affiliate.services.payouts import (
        hold_payout_for_review,
        provider_request_id_for,
        reconcile_payout,
    )

    from .loader import get_provider_class
    from .models import PayoutProviderAccount

    logger.info(f"Processing payout {payout_id}")

    try:
        with transaction.atomic():
            # The affiliate first, then the payout: the order the payout service
            # locks them in.
            affiliate_id = Payout.objects.values_list("affiliate_id", flat=True).get(id=payout_id)
            Affiliate.objects.select_for_update(no_key=True).get(id=affiliate_id)
            payout = (
                Payout.objects.select_for_update().select_related("affiliate").get(id=payout_id)
            )

            # Only a pending payout is sent. Holding the row lock while we re-check
            # and claim the payout means a concurrent duplicate delivery or a
            # retry racing the original cannot both pass this guard and call
            # create_payout, which would double-pay the affiliate. A failed or
            # cancelled payout has given its commissions back to the affiliate's
            # balance, so sending it would pay for them twice.
            if payout.status != "pending" or payout.held_for_review:
                logger.warning(f"Payout {payout_id} is {payout.status}, not pending; skipping")
                return {
                    "success": False,
                    "error": f"Payout already {payout.status}",
                    "payout_id": payout_id,
                }

            # Claimed before but with no request id: an attempt from before 1.9.2,
            # under a batch id no provider can look up. It may have been paid, so
            # it is held, still pending, for staff to check with the provider.
            if not payout.provider_request_id and payout.processed_at:
                from affiliate.services.payouts import _append_note

                payout.held_for_review = True
                payout.internal_notes = _append_note(
                    payout.internal_notes,
                    "Held, not sent: an earlier attempt before 1.9.2 may have reached the "
                    "payout provider, under an id that cannot be looked up. Check with the "
                    "provider, then complete or cancel it.",
                )
                payout.save(update_fields=["held_for_review", "internal_notes"])
                logger.warning(f"Payout {payout_id} held: attempted before 1.9.2")
                return {
                    "success": False,
                    "error": "Attempted before 1.9.2",
                    "payout_id": payout_id,
                    "held": True,
                }

            # An affiliate who is not active (suspended, say) is not paid: the
            # payout is held, still pending, for staff to decide.
            if payout.affiliate.status != "active":
                from affiliate.services.payouts import _append_note

                payout.held_for_review = True
                payout.internal_notes = _append_note(
                    payout.internal_notes,
                    f"Held, not sent: the affiliate is {payout.affiliate.status}.",
                )
                payout.save(update_fields=["held_for_review", "internal_notes"])
                logger.warning(f"Payout {payout_id} held: affiliate not active")
                return {
                    "success": False,
                    "error": "Affiliate is not active",
                    "payout_id": payout_id,
                    "held": True,
                }

            # Never pay more than the approved commissions it is for: an order
            # refunded since takes its commission out, and a payout with nothing
            # left is cancelled.
            if reconcile_payout(payout, source="Before sending") is None:
                reason = (
                    "nothing left to pay"
                    if payout.status == "cancelled"
                    else "needs review, see its internal notes"
                )
                logger.warning(f"Payout {payout_id} not sent: {reason}")
                return {
                    "success": False,
                    "error": f"Payout {payout.status}: {reason}",
                    "payout_id": payout_id,
                }

            # Claim the payout before the lock is released so no other worker can
            # pass the guard above for the same payout.
            payout.mark_as_processing()
    except Payout.DoesNotExist:
        logger.error(f"Payout {payout_id} not found")
        return {"success": False, "error": "Payout not found", "payout_id": payout_id}

    affiliate = payout.affiliate

    # A payout with a provider request id was sent on an earlier attempt, whose
    # outcome is unknown. Nothing that goes wrong now proves the provider does
    # not have it.
    sent_before = bool(payout.provider_request_id)

    def give_up(message, provider_response=None):
        """Fail the payout, or, once it may be with the provider, try again and then hold it."""
        if sent_before:
            raise RuntimeError(f"{message} (an earlier attempt may have reached the provider)")
        payout.mark_as_failed(
            notes=_("The payment provider did not accept this payout."),
            provider_response=provider_response,
            detail=message,
        )
        return {"success": False, "error": message, "payout_id": payout_id}

    # Everything below runs after the payout has already been claimed as
    # 'processing'. It must all sit inside this try: an exception during provider
    # lookup, instantiation, or request construction would otherwise escape, and
    # because the task autoretries on any Exception the retry would hit the
    # 'not pending, skipping' guard above and abandon the payout forever
    # (the sync fallback only rescues rows that have a provider_reference, which
    # such a payout never gets). Catching here puts it back to pending, still
    # holding its commissions, so the retry re-enters past the guard and
    # reprocesses; only when the retries run out is it marked failed.
    try:
        # Determine provider account. One sent before goes only through the
        # account it was sent through: only that provider can recognise it, and
        # another would pay it again.
        if sent_before:
            provider_account = payout.provider_account
            if provider_account is None or not provider_account.is_active:
                hold_payout_for_review(
                    payout,
                    "It was sent through a payout provider account that is now removed or "
                    "switched off. Check with that provider before doing anything else.",
                )
                return {
                    "success": False,
                    "payout_id": payout_id,
                    "error": "Provider account of an earlier send is not active",
                    "held": True,
                }
        elif provider_account_id:
            try:
                provider_account = PayoutProviderAccount.objects.get(
                    id=provider_account_id, is_active=True
                )
            except PayoutProviderAccount.DoesNotExist:
                error_msg = f"Provider account {provider_account_id} not found or inactive"
                logger.error(error_msg)
                # The payout was already claimed as 'processing' above; without
                # this it would be stuck there forever.
                return give_up(error_msg)
        else:
            # Auto-select based on affiliate's payment method
            provider_account = _get_provider_for_affiliate(affiliate)

        if not provider_account:
            error_msg = f"No active provider found for payment method: {affiliate.payment_method}"
            logger.error(error_msg)
            return give_up(error_msg)

        # Get provider class and instantiate
        provider_class = get_provider_class(
            provider_account.provider_type, provider_account.component
        )

        if not provider_class:
            error_msg = f"Provider class not found for type: {provider_account.provider_type}"
            logger.error(error_msg)
            return give_up(error_msg)

        # Instantiate provider with credentials
        config = provider_account.credentials
        config.update(provider_account.settings)
        provider = provider_class(config)

        # What is sent: recipient, method and amount. Its reference is set once
        # the payout has one, below.
        payout_request = _payout_request(payout, sent_before=sent_before)
        recipient, payout_method = payout_request.recipient, payout_request.method

        # The reference the provider knows this payout by. Made once and kept,
        # so a retry sends it under the same one and the provider can refuse to
        # pay it twice.
        # Recorded with the provider account under the payout's lock, and only
        # if it is still processing: staff may have cancelled it meanwhile.
        # Where it goes. A retry goes to the same place: if the affiliate's
        # details changed since the first send, it is held for staff instead.
        shown_destination, fingerprint = _destination(payout_method, recipient)
        other_account = other_destination = False
        with transaction.atomic():
            locked = Payout.objects.select_for_update().get(id=payout_id)
            if locked.status != "processing" or locked.held_for_review:
                logger.warning(f"Payout {payout_id} is {locked.status}; not sending it")
                return {
                    "success": False,
                    "error": f"Payout {locked.status}",
                    "payout_id": payout_id,
                }
            # Sent through another account meanwhile: never send it through two
            other_account = bool(
                locked.provider_request_id and locked.provider_account_id != provider_account.id
            )
            other_destination = bool(
                locked.provider_request_id
                and locked.destination_fingerprint
                and locked.destination_fingerprint != fingerprint
            )
            if not other_account and not other_destination:
                provider_request_id_for(locked)
                locked.provider_account = provider_account
                if not locked.destination_fingerprint:
                    locked.destination = shown_destination
                    locked.destination_fingerprint = fingerprint
                locked.save(
                    update_fields=[
                        "provider_request_id",
                        "provider_account",
                        "destination",
                        "destination_fingerprint",
                    ]
                )
        if other_destination:
            hold_payout_for_review(
                payout,
                f"The affiliate's payout details changed after it was first sent "
                f"(to {payout.destination}). It was not sent again.",
            )
            return {
                "success": False,
                "payout_id": payout_id,
                "error": "Payout details changed since the first send",
                "held": True,
            }
        if other_account:
            hold_payout_for_review(
                payout, "It was sent through another payout provider account meanwhile."
            )
            return {
                "success": False,
                "payout_id": payout_id,
                "error": "Sent through another provider account",
                "held": True,
            }
        payout.refresh_from_db()
        payout_request.reference = payout.provider_request_id

        # Call provider
        result = provider.create_payout(payout_request)

        if result.success:
            # Update payout with provider response
            payout.provider_reference = result.provider_reference or ""
            payout.provider_response = result.raw_response or {}

            # If immediately completed (rare), mark complete
            if result.status.value == "completed":
                payout.mark_as_completed(
                    provider_reference=result.provider_reference,
                    provider_response=result.raw_response,
                )
                logger.info(f"Payout {payout_id} completed immediately")
            else:
                # Still processing - save the reference for webhook updates. Only
                # these fields: a webhook may have moved the status on meanwhile.
                payout.save(update_fields=["provider_reference", "provider_response"])
                logger.info(
                    f"Payout {payout_id} submitted, awaiting confirmation. Ref: {result.provider_reference}"
                )
                if not result.provider_reference:
                    hold_payout_for_review(payout, result.message or "No provider reference")

            return {
                "success": True,
                "payout_id": payout_id,
                "provider_reference": result.provider_reference,
                "status": result.status.value,
                "message": result.message,
            }
        else:
            message = result.message or "Provider returned failure"
            logger.error(f"Payout {payout_id} failed: {message}")
            # Only a provider that reports a failure solely when it sent nothing
            # can be taken at its word; for any other, a lost answer may look
            # the same as a refusal, so staff check it.
            if not getattr(provider, "REPORTS_DEFINITE_FAILURES", False):
                hold_payout_for_review(payout, f"The provider reported a failure: {message}")
                return {"success": False, "payout_id": payout_id, "error": message, "held": True}
            # On the first attempt that is a refusal; on a later one (a sign-in
            # failure, say) the earlier attempt may still be paid, so give_up
            # retries and then holds it instead.
            return {
                **give_up(message, provider_response=result.raw_response),
                "raw_response": result.raw_response,
            }

    except Exception as e:
        logger.error(f"Error processing payout {payout_id}: {e}", exc_info=True)

        # Retry if not max retries. Back to pending rather than failed: a failed
        # payout gives its commissions back, and the affiliate could request them
        # again before the retry sends this one.
        if self.request.retries < self.max_retries:
            # One never sent drops its claim time too: a pending payout that has
            # one, but no request id, was attempted before 1.9.2 (see above).
            Payout.objects.filter(id=payout_id, status="processing", provider_request_id="").update(
                status="pending", processed_at=None
            )
            Payout.objects.filter(id=payout_id, status="processing").update(status="pending")
            raise self.retry(exc=e)

        # Out of retries. Once it has been sent, the provider may have it: it is
        # kept for staff to check rather than failed, which would give its
        # commissions back while the provider may still pay it.
        payout.refresh_from_db()
        if payout.provider_request_id:
            hold_payout_for_review(payout, f"Last error: {e}")
            return {"success": False, "payout_id": payout_id, "error": str(e), "held": True}

        # Never sent: mark as failed, which gives the commissions back
        payout.mark_as_failed(
            notes=_("This payout could not be sent to the payment provider."), detail=str(e)
        )

        return {"success": False, "payout_id": payout_id, "error": str(e)}


@shared_task(
    bind=True,
    name="payout_providers.process_batch_payouts",
    max_retries=2,
    default_retry_delay=600,  # 10 minutes
)
def process_batch_payouts(self, payout_ids: list, provider_account_id: int):
    """
    Send several payouts, each through process_payout.

    Every payout is claimed, checked against its commissions, given its
    provider request id and sent under its own lock, with its own retries, and
    a cancelled one is never sent. No provider's batch call is relied on: one
    batch that fails as a whole would fail every payout in it, and a batch sent
    again could pay some of them twice.

    Args:
        payout_ids: List of Payout IDs to process
        provider_account_id: Provider account to send them through

    Returns:
        dict: The process_payout task queued for each payout
    """
    if not payout_ids:
        return {"success": False, "error": "No payout IDs provided"}

    tasks = []
    for payout_id in payout_ids:
        result = process_payout.delay(payout_id, provider_account_id)
        tasks.append({"payout_id": payout_id, "task_id": str(result.id)})
    logger.info(f"Queued {len(tasks)} payout(s) to send one by one")
    return {"success": True, "message": "Queued for individual processing", "tasks": tasks}


@shared_task(
    bind=True,
    name="payout_providers.sync_payout_status",
    max_retries=3,
    default_retry_delay=60,
)
def sync_payout_status(self, payout_id: int):
    """
    Sync payout status from the provider API.

    Use this as a fallback when webhooks fail or to verify final status.

    Args:
        payout_id: ID of the Payout to sync

    Returns:
        dict: Sync result with updated status
    """
    from affiliate.models import Payout

    from .loader import get_provider_class

    logger.info(f"Syncing status for payout {payout_id}")

    try:
        payout = Payout.objects.select_related("provider_account").get(id=payout_id)
    except Payout.DoesNotExist:
        return {"success": False, "error": "Payout not found"}

    if not payout.provider_account:
        return {"success": False, "error": "No provider account associated"}

    if not payout.provider_reference and not payout.provider_request_id:
        return {"success": False, "error": "No provider reference to sync"}

    provider_account = payout.provider_account

    # Get provider
    provider_class = get_provider_class(provider_account.provider_type, provider_account.component)

    if not provider_class:
        return {"success": False, "error": "Provider class not found"}

    config = provider_account.credentials
    config.update(provider_account.settings)
    provider = provider_class(config)

    try:
        if not payout.provider_reference:
            return _find_unconfirmed_payout(payout, provider)

        result = provider.get_payout_status(payout.provider_reference)

        if result.success:
            old_status = payout.status
            new_status = _map_provider_status(result.status)

            _apply_provider_status(
                payout,
                new_status,
                message=result.message or "",
                raw_response=result.raw_response,
            )
            logger.info(f"Payout {payout_id} synced: {old_status} -> {payout.status}")

            return {
                "success": True,
                "payout_id": payout_id,
                "old_status": old_status,
                "new_status": payout.status,
                "provider_status": result.status.value,
            }
        else:
            logger.error(f"Failed to get status for payout {payout_id}: {result.message}")
            return {"success": False, "payout_id": payout_id, "error": result.message}

    except Exception as e:
        logger.error(f"Error syncing payout {payout_id}: {e}", exc_info=True)

        if self.request.retries < self.max_retries:
            raise self.retry(exc=e)

        return {"success": False, "payout_id": payout_id, "error": str(e)}


@shared_task(name="payout_providers.sync_pending_payout_statuses")
def sync_pending_payout_statuses():
    """
    Periodic task to sync statuses for all processing payouts.

    This acts as a fallback for webhook delivery failures.
    Runs every hour via Celery Beat.

    Returns:
        dict: Summary of synced payouts
    """
    from datetime import timedelta

    from affiliate.models import Payout

    logger.info("Starting periodic payout status sync")

    # Find payouts that have been processing for more than 5 minutes
    # (gives webhooks time to arrive first)
    cutoff_time = timezone.now() - timedelta(minutes=5)

    now = timezone.now()

    def least_recently_checked(payouts, limit=100):
        # The ones asked about longest ago (or never) first, so every eligible
        # payout is asked about in turn, not the same newest hundred each hour.
        return list(
            payouts.order_by(F("last_status_checked_at").asc(nulls_first=True), "id").values_list(
                "id", flat=True
            )[:limit]
        )

    # Held payouts are left to staff: asking again would only add notes.
    sent_and_waiting = least_recently_checked(
        Payout.objects.filter(
            status="processing",
            provider_reference__isnull=False,
            processed_at__lt=cutoff_time,
            held_for_review=False,
        ).exclude(provider_reference="")
    )

    # Payouts that were sent and then failed or were cancelled: a provider can
    # still report one paid for a while (PayPal returns unclaimed money after 30
    # days), which holds it for staff. Asked about for 45 days after sending. One
    # never confirmed, with only the reference it was sent under, is looked up by it.
    ended_but_sent = least_recently_checked(
        Payout.objects.filter(
            status__in=("failed", "cancelled"),
            held_for_review=False,
            processed_at__gte=now - timedelta(days=45),
        ).exclude(provider_reference="", provider_request_id="")
    )
    # Sent, but never confirmed, half an hour on: looked up by the reference they
    # were sent under where the provider can, otherwise held for staff.
    unconfirmed = least_recently_checked(
        Payout.objects.filter(
            status="processing",
            provider_reference="",
            held_for_review=False,
            processed_at__lt=now - timedelta(minutes=30),
        ).exclude(provider_request_id="")
    )
    processing_payouts = sent_and_waiting + ended_but_sent + unconfirmed
    Payout.objects.filter(id__in=processing_payouts).update(last_status_checked_at=now)

    synced = 0
    failed = 0

    for payout_id in processing_payouts:
        try:
            sync_payout_status.delay(payout_id)
            synced += 1
        except Exception as e:
            logger.error(f"Failed to queue sync for payout {payout_id}: {e}")
            failed += 1

    logger.info(f"Queued {synced} payouts for status sync, {failed} failed to queue")

    return {"queued": synced, "failed": failed, "total_processing": len(processing_payouts)}


@shared_task(name="payout_providers.handle_webhook_event")
def handle_webhook_event(webhook_log_id: int):
    """
    Process a webhook event from a payout provider.

    This task is called after a webhook is received and logged.
    It handles updating payout statuses based on provider events.

    Args:
        webhook_log_id: ID of the PayoutWebhookLog entry

    Returns:
        dict: Processing result
    """
    from affiliate.models import Payout

    from .loader import get_provider_class
    from .models import PayoutWebhookLog

    logger.info(f"Processing webhook event {webhook_log_id}")

    try:
        webhook_log = PayoutWebhookLog.objects.select_related("provider_account").get(
            id=webhook_log_id
        )
    except PayoutWebhookLog.DoesNotExist:
        return {"success": False, "error": "Webhook log not found"}

    if webhook_log.processed:
        return {"success": True, "message": "Already processed"}

    if not webhook_log.signature_valid:
        logger.warning(f"Webhook event {webhook_log_id} ignored: its signature is not valid")
        return {"success": False, "error": "Signature is not valid"}

    provider_account = webhook_log.provider_account

    # Get provider to parse webhook
    provider_class = get_provider_class(
        webhook_log.provider_type, provider_account.component if provider_account else None
    )

    if not provider_class:
        webhook_log.processing_error = "Provider class not found"
        webhook_log.save()
        return {"success": False, "error": "Provider class not found"}

    # Instantiate provider
    config = provider_account.credentials if provider_account else {}
    if provider_account:
        config.update(provider_account.settings)
    provider = provider_class(config)

    try:
        # Parse webhook event
        event_data = provider.handle_webhook(webhook_log.payload)

        payout_reference = event_data.get("payout_reference")
        provider_status = event_data.get("status")

        if not payout_reference:
            webhook_log.processed = True
            webhook_log.processed_at = timezone.now()
            webhook_log.save()
            return {"success": True, "message": "No payout reference in event"}

        # Resolve the affected payouts. A batch shares one batch reference across
        # every payout, so batch-level events must update all records in the
        # batch; item-level events carry a unique per-item reference and must
        # resolve to exactly one payout (never an arbitrary .first()).
        event_type = event_data.get("event_type", "") or ""
        if "ITEM" in event_type.upper():
            # The reference the payout was sent under (its provider request id,
            # or the reference saved for payouts batched before 1.9.2)
            payouts = list(
                Payout.objects.filter(
                    Q(provider_request_id=payout_reference) | Q(reference=payout_reference)
                )
            )
            batch_reference = event_data.get("batch_reference")
            if not payouts and batch_reference:
                # A batch with a single payout: the item is that payout's
                in_batch = list(Payout.objects.filter(provider_reference=batch_reference)[:2])
                if len(in_batch) == 1:
                    payouts = in_batch
        else:
            payouts = list(Payout.objects.filter(provider_reference=payout_reference))
            request_reference = event_data.get("request_reference")
            if not payouts and request_reference:
                # Sent but never confirmed: it has no provider reference yet, only
                # the reference it was sent under. Record the provider's now.
                payouts = list(
                    Payout.objects.filter(
                        provider_request_id=request_reference, provider_reference=""
                    )
                )
                Payout.objects.filter(pk__in=[p.pk for p in payouts]).update(
                    provider_reference=payout_reference
                )
                for p in payouts:
                    p.provider_reference = payout_reference

        if not payouts:
            webhook_log.payout_reference = payout_reference
            webhook_log.processed = True
            webhook_log.processed_at = timezone.now()
            webhook_log.save()
            logger.warning(f"No payout found for reference: {payout_reference}")
            return {
                "success": True,
                "message": f"No payout found for reference: {payout_reference}",
            }

        # Apply the provider status with the same terminal-state guards used by
        # sync_payout_status, so a late/duplicate cancellation cannot regress an
        # already completed payout. Cancellations route through Payout.cancel(),
        # which reverts the related commissions.
        message = event_data.get("message", "")
        raw_data = event_data.get("raw_data", {})

        updated_ids = []
        for payout in payouts:
            status, status_message = provider_status, message
            if status is None and payout.provider_reference:
                # The event does not say whether the money arrived (a PayPal
                # batch event): ask the provider about the payout itself.
                looked_up = provider.get_payout_status(payout.provider_reference)
                if looked_up.success:
                    status, status_message = looked_up.status, looked_up.message or message
            new_status = _map_provider_status(status)
            if _apply_provider_status(
                payout, new_status, message=status_message, raw_response=raw_data
            ):
                updated_ids.append(payout.id)
            logger.info(f"Payout {payout.id} webhook processed; status={payout.status}")

        # Mark webhook as processed
        webhook_log.payout_reference = payout_reference
        webhook_log.processed = True
        webhook_log.processed_at = timezone.now()
        webhook_log.save()

        return {
            "success": True,
            "payout_ids": [payout.id for payout in payouts],
            "updated_ids": updated_ids,
            "event_type": event_data.get("event_type"),
        }

    except Exception as e:
        logger.error(f"Error processing webhook {webhook_log_id}: {e}", exc_info=True)
        webhook_log.processing_error = str(e)
        webhook_log.save()
        return {"success": False, "error": str(e)}


def _destination(method, recipient):
    """Where a payout goes: shown to staff partly hidden, and a fingerprint of all of it."""
    import hashlib
    import json

    from .providers.base import PayoutMethod

    if method == PayoutMethod.PAYPAL:
        local, _at, domain = (recipient.email or "").partition("@")
        shown = f"PayPal {local[:1]}***@{domain}" if domain else "PayPal (no address)"
    else:
        number = recipient.bank_account_number or ""
        shown = f"Bank account ****{number[-4:]}"
        if recipient.bank_country:
            shown += f" ({recipient.bank_country})"
    details = [
        method.value,
        (recipient.email or "").strip().lower(),
        recipient.bank_account_holder or "",
        recipient.bank_account_number or "",
        recipient.bank_routing_code or "",
        recipient.bank_swift_code or "",
        recipient.bank_country or "",
    ]
    fingerprint = hashlib.sha256(json.dumps(details).encode()).hexdigest()
    return shown, fingerprint


def _payout_request(payout, *, sent_before):
    """The PayoutRequest a payout is sent as, from the affiliate's details as they are now."""
    from .providers.base import PayoutMethod, PayoutRecipient, PayoutRequest

    affiliate = payout.affiliate
    recipient = PayoutRecipient(
        affiliate_id=affiliate.id,
        email=affiliate.payment_email or affiliate.user.email,
        bank_account_holder=affiliate.bank_account_holder,
        bank_account_number=affiliate.bank_account_number,
        bank_routing_code=affiliate.bank_routing_code,
        bank_swift_code=affiliate.bank_swift_code,
        bank_country=affiliate.bank_country,
    )
    method = (
        PayoutMethod.PAYPAL if affiliate.payment_method == "paypal" else PayoutMethod.BANK_TRANSFER
    )
    return PayoutRequest(
        payout_id=payout.id,
        recipient=recipient,
        amount=payout.amount,
        currency=payout.currency or get_default_currency(),
        reference=payout.provider_request_id,
        method=method,
        note=f"Commission payout for {affiliate.company_name or affiliate.user.email}",
        metadata={
            "affiliate_id": affiliate.id,
            "payout_id": payout.id,
            # Whether an earlier attempt may have reached the provider. A
            # provider can then tell a sign-in failure on a first attempt (it
            # certainly sent nothing) from one on a retry (unknown). Treat a
            # missing value as "maybe sent".
            "sent_before": sent_before,
            # First sent with its reference itself as PayPal's batch id: retries
            # keep that id.
            "reference_is_batch_id": payout.legacy_batch_id,
        },
    )


def _call_find_payout(provider, reference, request):
    """provider.find_payout, given the request it would be sent as when it takes one.

    Providers written before find_payout took a request still work: they are
    called with the reference alone.
    """
    import inspect

    try:
        parameters = inspect.signature(provider.find_payout).parameters
    except (TypeError, ValueError):
        parameters = {}
    takes_request = "request" in parameters or any(
        p.kind is inspect.Parameter.VAR_KEYWORD for p in parameters.values()
    )
    if takes_request:
        return provider.find_payout(reference, request=request)
    return provider.find_payout(reference)


def _find_unconfirmed_payout(payout, provider):
    """Settle a payout sent but never confirmed, by looking it up under the reference it was sent under.

    Found: its provider reference is recorded and its status applied, so a late
    success on a payout already failed or cancelled holds it for staff. Certainly
    not with the provider, or the provider cannot tell: held for staff, unless the
    payout already failed or was cancelled, when it is left as it is.
    """
    from affiliate.services.payouts import hold_payout_for_review

    if payout.held_for_review:
        return {"success": False, "payout_id": payout.pk, "error": "Held for review"}
    # The request as it would be sent, so the provider can also check the
    # amount, currency and account of what it finds
    request = _payout_request(payout, sent_before=True)
    found = _call_find_payout(provider, payout.provider_request_id, request)
    if found is None or not found.success:
        reason = (
            "The provider cannot look payouts up by the reference they were sent under."
            if found is None
            else f"The provider has no payout under that reference: {found.message}"
        )
        if payout.status in ("failed", "cancelled"):
            return {"success": False, "payout_id": payout.pk, "error": reason}
        hold_payout_for_review(payout, reason)
        return {"success": False, "payout_id": payout.pk, "error": reason, "held": True}
    type(payout).objects.filter(pk=payout.pk, provider_reference="").update(
        provider_reference=found.provider_reference or ""
    )
    payout.refresh_from_db()
    _apply_provider_status(
        payout,
        _map_provider_status(found.status),
        message=found.message or "",
        raw_response=found.raw_response,
    )
    return {"success": True, "payout_id": payout.pk, "new_status": payout.status}


class CancelAnswer(str):
    """The provider's answer to a cancel; ``money_moving`` when it says the payout is paid or being paid."""

    money_moving = False


def try_provider_cancel(payout):
    """Ask the payout's provider to cancel it, before staff give its commissions back.

    Notes the provider's answer on the payout and returns it, or None when the
    payout was never with a provider or the provider cannot be asked. A provider
    that cannot cancel (the money has gone) is answered as it is: staff decide.
    A payout that went in one provider batch with others (before 1.9.2) is not
    cancelled there, as that would cancel the others too; the answer says so.
    """

    from .loader import get_provider_class
    from .providers.base import PayoutStatus

    account = payout.provider_account
    if account is None or not (payout.provider_reference or payout.provider_request_id):
        return None
    if not payout.provider_reference:
        # Sent but never confirmed: ask the provider whether it has it before
        # staff give the commissions back, as it may have paid it.
        found = _find_before_cancelling(payout, account)
        if found is not None:
            _note_cancel_answer(payout, found)
            return found
        payout.refresh_from_db()
    shared = (
        type(payout)
        .objects.filter(provider_reference=payout.provider_reference)
        .exclude(pk=payout.pk)
        .exists()
    )
    if shared:
        # A batch sent before 1.9.2 holds other payouts, other affiliates'
        # among them: cancelling it would cancel theirs too.
        answer = (
            "not asked: it went in one batch with other payouts, and cancelling the batch "
            "would cancel theirs too. Cancel only its own item in the provider's dashboard"
        )
    else:
        provider_class = get_provider_class(account.provider_type, account.component)
        if not provider_class:
            return None
        config = account.credentials
        config.update(account.settings)
        try:
            result = provider_class(config).cancel_payout(payout.provider_reference)
            answer = CancelAnswer(
                f"{'cancelled' if result.success else 'not cancelled'}: {result.message or ''}"
            )
            # It could not be cancelled because the money has gone or is going:
            # its commissions are not given back
            answer.money_moving = not result.success and result.status in (
                PayoutStatus.COMPLETED,
                PayoutStatus.PROCESSING,
            )
        except Exception as e:
            logger.error(f"Cancelling payout {payout.pk} with its provider failed: {e}")
            answer = f"could not be asked: {e}"
    _note_cancel_answer(payout, answer)
    return answer


def _note_cancel_answer(payout, answer):
    """Note the provider's answer on the payout, under the payout's row lock."""
    from django.db import transaction

    from affiliate.services.payouts import _append_note

    with transaction.atomic():
        locked = type(payout).objects.select_for_update().get(pk=payout.pk)
        locked.internal_notes = _append_note(
            locked.internal_notes,
            f"Asked the payout provider to cancel it before giving its commissions back; "
            f"it was {answer}",
        )
        locked.save(update_fields=["internal_notes"])
    payout.refresh_from_db()


def _find_before_cancelling(payout, account):
    """For a payout with no provider reference yet: the answer to give, or None to go on and cancel.

    Looks it up under the reference it was sent under. Found: its provider
    reference is recorded and the cancel goes on. Not found, or the provider
    cannot tell: the answer says it was not cancelled, and staff decide.
    """
    from .loader import get_provider_class

    provider_class = get_provider_class(account.provider_type, account.component)
    if not provider_class:
        return None
    config = account.credentials
    config.update(account.settings)
    provider = provider_class(config)
    try:
        found = _call_find_payout(
            provider, payout.provider_request_id, _payout_request(payout, sent_before=True)
        )
    except Exception as e:
        logger.error(f"Looking up payout {payout.pk} before cancelling failed: {e}")
        return f"could not be asked: {e}"
    if found is None or not found.success or not found.provider_reference:
        return (
            "not cancelled: the provider could not confirm it has this payout under the "
            "reference it was sent under; check the provider before giving its commissions back"
        )
    type(payout).objects.filter(pk=payout.pk, provider_reference="").update(
        provider_reference=found.provider_reference
    )
    payout.refresh_from_db()
    return None


def _get_provider_for_affiliate(affiliate):
    """
    Get the appropriate provider account for an affiliate based on their payment method.

    Args:
        affiliate: Affiliate model instance

    Returns:
        PayoutProviderAccount or None
    """
    from .models import PayoutProviderAccount

    # Check for preferred provider first
    if affiliate.preferred_payout_provider and affiliate.preferred_payout_provider.is_active:
        return affiliate.preferred_payout_provider

    # Map payment method to provider type
    method_to_provider = {
        "paypal": "paypal",
        "bank_transfer": "airwallex",  # Airwallex for bank transfers
    }

    provider_type = method_to_provider.get(affiliate.payment_method)

    if provider_type:
        # Get default provider of this type
        provider = PayoutProviderAccount.objects.filter(
            provider_type=provider_type, is_active=True, is_default=True
        ).first()

        if provider:
            return provider

        # Fall back to any active provider of this type
        return PayoutProviderAccount.objects.filter(
            provider_type=provider_type, is_active=True
        ).first()

    return None


def _apply_provider_status(payout, new_status, message="", raw_response=None):
    """Apply a provider-reported status to a payout, guarding terminal states.

    Shared by webhook processing and the status-sync fallback so both apply the
    same guards: a payout already in a terminal state (completed/failed/
    cancelled) is never regressed by a late or duplicate event, and
    cancellations route through ``Payout.cancel`` so the related commissions are
    reverted consistently.

    Returns True if the payout status changed.
    """
    from affiliate.services.payouts import hold_after_reversal

    raw_response = raw_response or {}

    # The money reached the affiliate and was taken back, or a completed payout
    # is reported failed or returned: staff decide what is owed.
    if new_status == "reversed" or (
        new_status in ("failed", "cancelled") and payout.status == "completed"
    ):
        return hold_after_reversal(payout, message or new_status, raw_response, report=new_status)

    if new_status == "completed" and payout.status != "completed":
        # A failed or cancelled payout is held for staff instead: see
        # complete_payout.
        return payout.mark_as_completed(
            provider_reference=payout.provider_reference,
            provider_response=raw_response,
        )

    # A payout held for review keeps its hold: the transition notes what the
    # provider said, and staff decide.
    if new_status == "failed" and payout.status not in ("completed", "failed"):
        return payout.mark_as_failed(
            notes=_("The payment provider could not pay this payout."),
            provider_response=raw_response,
            detail=message or "Provider reported failure",
        )

    if new_status in ("returned", "cancelled") and payout.status not in (
        "completed",
        "failed",
        "cancelled",
    ):
        changed = payout.cancel(
            notes=_("The payment provider cancelled or returned this payout."),
            detail=message or f"Provider status: {new_status}",
        )
        payout.provider_response = raw_response
        payout.save(update_fields=["provider_response"])
        return changed

    # No status transition; persist the latest response for the audit trail.
    payout.provider_response = raw_response
    payout.save(update_fields=["provider_response"])
    return False


def _map_provider_status(provider_status):
    """
    Map provider status enum to payout model status string.

    Args:
        provider_status: PayoutStatus enum value

    Returns:
        str: Status string for Payout model
    """
    from .providers.base import PayoutStatus

    if isinstance(provider_status, str):
        # Already a string
        return provider_status

    status_map = {
        PayoutStatus.PENDING: "pending",
        PayoutStatus.PROCESSING: "processing",
        PayoutStatus.COMPLETED: "completed",
        PayoutStatus.FAILED: "failed",
        PayoutStatus.CANCELLED: "cancelled",
        PayoutStatus.RETURNED: "cancelled",  # Map returned to cancelled
        PayoutStatus.REVERSED: "reversed",  # Paid, then taken back: held for staff
    }

    return status_map.get(provider_status, "pending")
