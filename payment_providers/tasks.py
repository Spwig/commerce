"""
Payment Provider Background Tasks

Celery tasks for payment provider operations.
"""

import logging

from celery import shared_task
from django.core.cache import cache
from django.utils import timezone

logger = logging.getLogger(__name__)

# How many orders, and how many undecided payments, one clean-up run asks about
ORDERS_PER_RUN = 100


@shared_task(
    name="payment_providers.notify_merchant_sdk_failure",
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
)
def notify_merchant_sdk_failure(
    provider_key, error_type="sdk_load_failure", page_url="", user_agent=""
):
    """
    Send notification email to merchant when a payment SDK fails to load.

    Rate limiting is handled by the calling view (cache-based, 1 per provider per hour).
    This task only runs when the rate limit allows it.
    """
    if not isinstance(provider_key, str) or not provider_key.strip():
        logger.warning(
            "Rejecting SDK failure notification - invalid provider_key: %r", provider_key
        )
        return {"status": "rejected", "reason": "invalid_provider_key"}

    try:
        from core.models import SiteSettings
        from email_system.services.email_sender import EmailSendingService

        # Get merchant admin email
        try:
            site_settings = SiteSettings.objects.first()
            admin_email = site_settings.admin_email if site_settings else None
        except Exception:
            admin_email = None

        if not admin_email:
            logger.warning("Cannot send SDK failure notification - no admin email configured")
            return {"status": "skipped", "reason": "no_admin_email"}

        # Get provider display name
        provider_name = provider_key.replace("_", " ").title()
        try:
            from payment_providers.models import PaymentProviderAccount

            account = (
                PaymentProviderAccount.objects.filter(is_active=True, component__slug=provider_key)
                .select_related("component")
                .first()
            )
            if account and account.component:
                provider_name = account.display_name or account.component.name or provider_name
        except Exception:
            pass

        # Get failure count from cache
        cache_key = f"payment_sdk_failure:{provider_key}"
        failure_count = cache.get(cache_key, 1)

        # Build admin URL
        try:
            site_url = (site_settings.site_url if site_settings else "").rstrip("/")
            if not site_url:
                site_url = "http://localhost:8000"
        except Exception:
            site_url = "http://localhost:8000"

        from core.translation_utils import get_primary_language

        admin_lang = get_primary_language()
        admin_url = f"{site_url}/{admin_lang}/admin/payment_providers/paymentprovideraccount/"

        context = {
            "provider_name": provider_name,
            "error_type": error_type,
            "timestamp": timezone.now().strftime("%B %d, %Y at %H:%M UTC"),
            "failure_count": failure_count,
            "admin_url": admin_url,
            "page_url": page_url,
        }

        EmailSendingService.send_template_email(
            to_email=admin_email,
            template_type="admin_payment_sdk_failure",
            context=context,
            language=admin_lang,
            enable_tracking=False,
        )

        logger.info(f"Sent SDK failure notification for provider '{provider_key}' to {admin_email}")
        return {"status": "sent", "provider": provider_key}

    except Exception as e:
        logger.error(f"Failed to send SDK failure notification: {e}", exc_info=True)
        raise


@shared_task(name="payment_providers.cancel_abandoned_orders")
def cancel_abandoned_orders():
    """
    Cancel unpaid orders whose online payment has expired, and release what they hold.

    Also finds out what became of payments that nobody has told us about for long. Each
    run asks the providers about ORDERS_PER_RUN orders at most, and as many payments.
    """
    from orders.services.order_release import release_forgotten_stock
    from payment_providers.services.checkout_attempts import (
        abandoned_orders,
        cancel_abandoned_order,
        undecided_payments,
    )
    from payment_providers.services.payment_orchestration_service import (
        PaymentOrchestrationService,
    )

    checked = 0
    for intent in undecided_payments().order_by("updated_at").iterator():
        if checked == ORDERS_PER_RUN:
            break
        # Debits and authorizations take days, so a few times a day is enough
        waits = "unfinished" if intent.checkout_session_id else "finished"
        if not cache.add(f"undecided-payment:{intent.pk}:{waits}", 1, 6 * 3600):
            continue
        checked += 1
        try:
            PaymentOrchestrationService.check_undecided_payment(intent)
        except Exception:
            logger.exception(f"Could not check payment intent {intent.pk}")

    checked = cancelled = 0
    for order in abandoned_orders().order_by("-created_at").iterator():
        if checked == ORDERS_PER_RUN:
            break
        # An order that could not be closed is not tried again for a few hours
        if not cache.add(f"abandoned-order:{order.pk}", 1, 3 * 3600):
            continue
        checked += 1
        try:
            if cancel_abandoned_order(order):
                cancelled += 1
                logger.info(f"Order {order.order_number} was never paid and is cancelled")
        except Exception:
            logger.exception(f"Could not cancel abandoned order {order.order_number}")
    release_forgotten_stock()
    return {"cancelled": cancelled}
