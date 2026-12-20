"""
Email System Signal Handlers
Automatically sends emails when events occur
"""

import logging
from urllib.parse import urljoin

from django.conf import settings
from django.contrib.sites.models import Site
from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.translation import gettext as _
from django_countries import countries

from accounts.services.guest_accounts import is_guest_account
from accounts.services.guest_links import guest_path
from email_system.utils.language import get_order_email_language
from orders.services.placement import order_placed

logger = logging.getLogger(__name__)

# Display names for payment method types
PAYMENT_TYPE_DISPLAY = {
    "credit_card": "Credit Card",
    "debit_card": "Debit Card",
    "bank_transfer": "Bank Transfer",
    "apple_pay": "Apple Pay",
    "google_pay": "Google Pay",
    "paypal": "PayPal",
    "card": "Credit/Debit Card",
    "cash": "Cash",
}


def _get_payment_method_display(order):
    """Build human-readable payment method string from order data."""
    if not order.payment_method_type:
        return "Credit Card"
    display = _payment_type_name(order.payment_method_type)
    if order.payment_method_last4:
        display += f" ending in {order.payment_method_last4}"
    return display


def _payment_type_name(payment_type):
    return PAYMENT_TYPE_DISPLAY.get(payment_type, payment_type.replace("_", " ").title())


def build_order_url(order, site_url, language):
    """Build the absolute storefront order-confirmation URL for the order's language."""
    with translation.override(language):
        path = reverse(
            "page_builder:order_confirmation",
            kwargs={"order_number": order.order_number},
        )
    return f"{site_url}{path}"


# ============================================================================
# Order Signals
# ============================================================================


class _Address(str):
    """
    A postal address for email templates.

    Templates print the parts (``shipping_address.city``). Printed as a whole, it is the
    one-line text that templates made by merchants already use.
    """

    def __new__(cls, name, street, city, state, postal_code, country):
        region = " ".join(part for part in (state, postal_code) if part)
        text = super().__new__(
            cls, ", ".join(part for part in (name, street, city, region, country) if part)
        )
        text.name, text.street, text.city = name, street, city
        text.state, text.postal_code, text.country = state, postal_code, country
        return text

    @property
    def full_address(self):
        return str(self)


def _shipping_address(order):
    """Return where an order is sent, or None if nothing is shipped."""
    # The till writes "In-store purchase" in the address
    if not order.shipping_address1 or order.channel == "pos":
        return None
    return _Address(
        name=order.shipping_name,
        street=", ".join(
            part for part in (order.shipping_address1, order.shipping_address2) if part
        ),
        city=order.shipping_city,
        state=order.shipping_state,
        postal_code=order.shipping_postal_code,
        country=countries.name(order.shipping_country) or order.shipping_country,
    )


def _money(value):
    return f"{value.currency} {value.amount}"


def _order_items(order, site_url):
    """Describe the items of an order for an email. The parts of a bundle are left out."""
    items = []
    for item in (
        order.items.filter(parent_bundle__isnull=True).select_related("product").order_by("pk")
    ):
        image = item.product.primary_image
        thumbnail = image.get_thumbnail("small") if image else ""
        items.append(
            {
                "name": f"{item.product_name} - {item.variant_name}"
                if item.variant_name
                else item.product_name,
                "sku": item.sku,
                "quantity": item.quantity,
                "price": _money(item.unit_price),
                "subtotal": _money(item.total_price),
                "product_url": f"{site_url}{item.product.get_absolute_url()}",
                "product_thumbnail_url": urljoin(f"{site_url}/", thumbnail) if thumbnail else "",
            }
        )
    return items


def get_site_url():
    try:
        site = Site.objects.get_current()
        return f"http://{site.domain}" if settings.DEBUG else f"https://{site.domain}"
    except Exception:
        return getattr(settings, "SITE_URL", "http://localhost:8000")


def _guest_activation_url(order, site_url, language):
    """Return the link with which a guest turns their order into an account, or None."""
    if not order.user or not is_guest_account(order.user):
        return None
    return f"{site_url}{guest_path(order.user, 'activate_guest_account', language)}"


def order_confirmation_context(order, language):
    """Build the variables of the order_confirmation template."""
    site_url = get_site_url()
    delivery = order.estimated_delivery_date
    delivery = delivery.strftime("%B %d, %Y") if delivery else ""
    with translation.override(language):
        context = {
            "customer_name": order.shipping_name or order.billing_name,
            "customer_email": order.email,
            "order_number": order.order_number,
            "order_date": order.created_at.strftime("%B %d, %Y"),
            "order_total": _money(order.total_amount),
            "order_url": build_order_url(order, site_url, language),
            "timeline_stages": [
                {"stage": stage, "label": label, "active": reached, "completed": reached}
                for stage, label, reached in (
                    ("ordered", _("Order Placed"), True),
                    ("processing", _("Processing"), False),
                    ("shipped", _("Shipped"), False),
                    ("delivered", _("Delivered"), False),
                )
            ],
            "items": _order_items(order, site_url),
            "subtotal": _money(order.subtotal),
            "shipping": _money(order.shipping_cost),
            "tax": _money(order.tax_amount),
            "total": _money(order.total_amount),
            # The template leaves these out if they are empty
            "discount": _money(order.discount_amount) if order.discount_amount.amount else "",
            "shipping_address": _shipping_address(order) or "",
            "estimated_delivery_date": delivery,
            "estimated_delivery_start": delivery,
            "estimated_delivery_end": delivery,
            "payment_method": _get_payment_method_display(order),
        }
    activation_url = _guest_activation_url(order, site_url, language)
    if activation_url:
        context["activation_url"] = activation_url
        context["is_guest_order"] = True
    return context


@receiver(order_placed, dispatch_uid="email_order_confirmation")
def send_order_confirmation_email(sender, order, **kwargs):
    """
    Send the order confirmation when the order is placed.

    Not when it is created: checkout creates the order before the customer has paid.
    """
    # Skip license checkout orders — they use their own email templates
    # (license_purchase_confirmation) sent from license_checkout.services
    meta = order.metadata or {}
    if meta.get("license_checkout") or meta.get("dev_license_purchase"):
        logger.debug(f"Skipping generic order confirmation for license order {order.order_number}")
        return
    if not order.email:
        return

    from email_system.services.email_sender import EmailSendingService

    # Language captured at checkout, with user/site fallback
    language = get_order_email_language(order)
    EmailSendingService.send_template_email(
        to_email=order.email,
        template_type="order_confirmation",
        context=order_confirmation_context(order, language),
        language=language,
        enable_tracking=True,
    )
    logger.info(f"Sent order confirmation email for order {order.order_number} to {order.email}")


@receiver(pre_save, sender="orders.Order")
def track_order_status_changes(sender, instance, **kwargs):
    """
    Track original status before save for comparison in post_save

    Stores _original_status attribute on instance
    """
    if instance.pk:
        try:
            original = sender.objects.get(pk=instance.pk)
            instance._original_status = original.status
            instance._original_tracking = original.tracking_number
        except sender.DoesNotExist:
            instance._original_status = None
            instance._original_tracking = None
    else:
        instance._original_status = None
        instance._original_tracking = None


@receiver(post_save, sender="orders.Order")
def send_order_status_emails(sender, instance, created, **kwargs):
    """
    Send emails when order status changes

    Triggers:
    - Status changed to 'shipped' → shipping_confirmation
    - Status changed to 'delivered' → delivery_confirmation
    - Status changed to 'refunded' → refund_notification
    """
    if created:
        return  # Handled by order confirmation signal

    # Allow callers to suppress the automatic status-change notification for a
    # specific save (e.g. bulk fulfillment with notify_customers=False). Consume
    # the flag so it only suppresses this one save, not every later save on the
    # same Order instance.
    if getattr(instance, "_suppress_status_email", False):
        instance._suppress_status_email = False
        return

    # Check if status changed
    if not hasattr(instance, "_original_status"):
        return

    original_status = instance._original_status
    new_status = instance.status

    if original_status == new_status:
        # Check if tracking number was added
        if hasattr(instance, "_original_tracking"):
            if not instance._original_tracking and instance.tracking_number:
                # Tracking number just added, send shipping notification
                transaction.on_commit(lambda: _send_shipping_confirmation(instance))
        return

    def _send():
        try:
            # Shipped status - send shipping confirmation
            if new_status == "shipped":
                _send_shipping_confirmation(instance)

            # Delivered status - send delivery confirmation
            elif new_status == "delivered":
                _send_delivery_confirmation(instance)

            # Refunded status - send refund notification, unless the refund did it itself
            elif (
                new_status == "refunded"
                and not instance.refunds.filter(customer_told_at__isnull=False).exists()
            ):
                _send_refund_notification(instance)

        except Exception as e:
            logger.error(
                f"Failed to send order status email for {instance.order_number}: {e}", exc_info=True
            )

    transaction.on_commit(_send)


def _send_shipping_confirmation(order):
    """Send shipping confirmation email"""
    from email_system.services.email_sender import EmailSendingService

    site_url = get_site_url()

    # Get order language (captured at checkout, with user/site fallback)
    language = get_order_email_language(order)
    order_url = build_order_url(order, site_url, language)

    context = {
        "customer_name": order.shipping_name,
        "order_number": order.order_number,
        "order_url": order_url,
        "tracking_number": order.tracking_number or "Not available",
        # The order confirmation page also displays tracking information.
        "tracking_url": order_url,
        "carrier": order.carrier.name if order.carrier_id else "Carrier",
        "estimated_delivery": order.estimated_delivery_date.strftime("%B %d, %Y")
        if order.estimated_delivery_date
        else "Soon",
        "shipped_date": order.updated_at.strftime("%B %d, %Y"),
        "shipping_address": _shipping_address(order) or "",
    }

    EmailSendingService.send_template_email(
        to_email=order.email,
        template_type="shipping_confirmation",
        context=context,
        language=language,
        enable_tracking=True,
    )

    logger.info(f"Sent shipping confirmation for order {order.order_number}")


def _send_delivery_confirmation(order):
    """Send delivery confirmation email"""
    from email_system.services.email_sender import EmailSendingService

    site_url = get_site_url()

    # Get order language (captured at checkout, with user/site fallback)
    language = get_order_email_language(order)

    context = {
        "customer_name": order.shipping_name,
        "order_number": order.order_number,
        "order_url": build_order_url(order, site_url, language),
        "delivery_date": order.updated_at.strftime("%B %d, %Y"),
        "delivered_to": (
            f"{order.shipping_address1}, "
            f"{order.shipping_city}, {order.shipping_state} "
            f"{order.shipping_postal_code}"
        ),
        "signature_required": False,
    }

    EmailSendingService.send_template_email(
        to_email=order.email,
        template_type="delivery_confirmation",
        context=context,
        language=language,
        enable_tracking=True,
    )

    logger.info(f"Sent delivery confirmation for order {order.order_number}")


def _send_refund_notification(order):
    """Send the refund email for an order that staff set to "refunded" themselves."""
    from orders.models import Refund

    # Without a refund on record, all of it counts as refunded
    refund = order.refunds.order_by("-created_at").first() or Refund(
        order=order, total_amount=order.total_amount
    )
    _send_refund(refund, parts=[])


def send_order_cancelled_email(order, reason: str = "") -> None:
    """
    Tell a customer that their order is cancelled.

    Only for orders that had been confirmed to them. They do not know about the others.

    Args:
        order: The order
        reason: Why, in the customer's language (optional)
    """
    from email_system.services.email_sender import EmailSendingService

    language = get_order_email_language(order)
    try:
        EmailSendingService.send_template_email(
            to_email=order.email,
            template_type="order_cancelled",
            context={
                "customer_name": order.shipping_name or order.billing_name,
                "order_number": order.order_number,
                "order_url": build_order_url(order, get_site_url(), language),
                "cancellation_reason": reason,
                "cancellation_date": timezone.now().strftime("%B %d, %Y"),
            },
            language=language,
            enable_tracking=True,
        )
    except Exception as e:
        logger.error(
            f"Failed to send cancellation email for {order.order_number}: {e}", exc_info=True
        )


def send_refund_email(refund, parts):
    """
    Tell the customer that a refund has been paid out.

    Call it through ``Refund.tell_customer()``, which makes sure that they hear of it once.
    """
    try:
        return_request = getattr(refund, "return_request", None)
        if return_request:
            from orders.emails import send_refund_processed_notification

            send_refund_processed_notification(return_request)
        elif refund.order.email:
            _send_refund(refund, parts)
    except Exception:
        # The money has gone back. That must not look like a failure.
        logger.exception(f"Could not email the refund for order {refund.order.order_number}")


def _send_refund(refund, parts):
    from email_system.services.email_sender import EmailSendingService

    order = refund.order
    # Language captured at checkout, with user/site fallback
    language = get_order_email_language(order)
    EmailSendingService.send_template_email(
        to_email=order.email,
        template_type="refund_notification",
        context=refund_notification_context(refund, language, parts),
        language=language,
        enable_tracking=True,
    )
    logger.info(f"Sent refund notification for order {order.order_number}")


def refund_notification_context(refund, language, parts):
    """
    Build the variables of the refund_notification template.

    Args:
        refund: The refund
        language: Language of the email
        parts: Where the money went (see ``Refund.tell_customer``), or an empty list if that
            is not known
    """
    order = refund.order
    with translation.override(language):
        names = {"gift_card": _("Gift Card"), "wallet": _("Store Credit"), "cash": _("Cash")}
        refund_parts = []
        for part in parts:
            name = names.get(part["tender_type"]) or part.get("name")
            if not name and part.get("method"):
                name = _(_payment_type_name(part["method"]))
            name = name or _("Original payment method")
            if part.get("last4"):
                name = f"{name} •••• {part['last4']}"
            refund_parts.append({"method": name, "amount": _money(part["amount"])})
        reason = refund.get_reason_display() if refund.reason else "Refund requested"
    # Gift cards, store credit and cash don't take days
    waits = not parts or any(part["tender_type"] not in names for part in parts)
    return {
        "customer_name": order.shipping_name or order.billing_name,
        "order_number": order.order_number,
        "order_url": build_order_url(order, get_site_url(), language),
        "refund_amount": _money(refund.total_amount),
        "refund_parts": refund_parts,
        "refund_method": ", ".join(part["method"] for part in refund_parts)
        or refund.refund_method_display
        or _get_payment_method_display(order),
        "refund_date": timezone.now().strftime("%B %d, %Y"),
        "refund_reason": reason,
        "refund_days": "5-7" if waits else "",
        "processing_days": "5-7 business days",
    }


# ============================================================================
# Auth Signals (Password Reset, Email Verification)
# ============================================================================

# Note: Django's built-in password reset already sends emails
# We can override these by customizing the password reset views
# to use our template system. This would be done in the accounts app.

# For now, document that auth emails can be integrated by:
# 1. Overriding password_reset_form in accounts/forms.py
# 2. Using EmailSendingService.send_template_email()
# 3. With template_type='password_reset' or 'email_verification'


# ============================================================================
# Site Settings Signals - Auto-Translation
# ============================================================================


@receiver(post_save, sender="core.SiteSettings")
def auto_translate_email_templates_on_language_change(sender, instance, created, **kwargs):
    """
    Automatically create email template translations when site default language changes
    to a non-admin language.

    Triggers when:
    - Admin saves SiteSettings with a default_language
    - Language is NOT one of the 9 admin languages

    What it does:
    - Creates translation jobs for all 12 email templates
    - Dispatches jobs to Celery for async processing
    - Translations are customer-facing (EmailTemplateTranslation model)

    Admin languages (templates already exist):
    - en, es, fr, de, pt, zh-hans, ja, ar, ru

    Custom languages (auto-translate on demand):
    - Any other ISO language code (it, ko, hi, th, etc.)
    """
    # Get admin language codes from settings
    ADMIN_LANGUAGES = [lang[0] for lang in settings.LANGUAGES]

    site_language = instance.default_language

    # Check if this is a non-admin language
    if site_language not in ADMIN_LANGUAGES:
        logger.info(
            f"Site default language set to non-admin language: {site_language}. "
            f"Triggering auto-translation for email templates."
        )

        # Import here to avoid circular imports
        from email_system.services.site_language_translation_service import (
            SiteLanguageTranslationService,
        )

        # Trigger auto-translation (async via Celery)
        translation_service = SiteLanguageTranslationService()
        result = translation_service.auto_translate_for_site_language(
            target_language=site_language, triggered_by="site_settings_change"
        )

        if result["success"]:
            logger.info(
                f"Auto-translation initiated for {site_language}: "
                f"{result['jobs_created']} translation jobs created"
            )
        else:
            logger.warning(
                f"Auto-translation failed for {site_language}: {result.get('message', 'Unknown error')}"
            )
    else:
        logger.debug(
            f"Site language {site_language} is an admin language. "
            f"Using existing base templates, no auto-translation needed."
        )


# ============================================================================
# Admin Notification Signals
# ============================================================================


@receiver(order_placed, dispatch_uid="email_admin_new_order")
def send_admin_new_order_notification(sender, order, **kwargs):
    """Tell the merchant about a new order when it is placed."""
    admin_email = getattr(settings, "ADMIN_ORDER_EMAIL", None)
    if not admin_email:
        logger.debug("Admin order notifications disabled (ADMIN_ORDER_EMAIL not set)")
        return

    from email_system.services.email_sender import EmailSendingService

    with translation.override("en"):
        admin_url = f"{get_site_url()}{reverse('admin:orders_order_change', args=[order.pk])}"
    EmailSendingService.send_template_email(
        to_email=admin_email,
        template_type="admin_new_order",
        context={
            "order_number": order.order_number,
            "customer_name": order.shipping_name or order.billing_name,
            "customer_email": order.email,
            "order_total": _money(order.total_amount),
            "order_date": order.created_at.strftime("%B %d, %Y"),
            "items_count": order.items.count(),
            "admin_order_url": admin_url,
            "admin_url": admin_url,
        },
        language="en",
        enable_tracking=False,  # Don't track admin emails
    )
    logger.info(f"Sent admin notification for new order {order.order_number}")


# ============================================================================
# Email Delivery Mode Signals
# ============================================================================


@receiver(pre_save, sender="core.SiteSettings")
def track_delivery_mode_change(sender, instance, **kwargs):
    """Track email delivery mode changes for auto-release."""
    if instance.pk:
        try:
            original = sender.objects.get(pk=instance.pk)
            instance._original_delivery_mode = original.email_delivery_mode
        except sender.DoesNotExist:
            instance._original_delivery_mode = None
    else:
        instance._original_delivery_mode = None


@receiver(post_save, sender="core.SiteSettings")
def auto_release_held_emails_on_mode_change(sender, instance, **kwargs):
    """Release held emails when delivery mode changes from paused to live."""
    original_mode = getattr(instance, "_original_delivery_mode", None)
    new_mode = instance.email_delivery_mode

    if original_mode == "paused" and new_mode == "live":

        def _release():
            try:
                from email_system.services.email_sender import EmailSendingService

                result = EmailSendingService.release_held_emails(send_now=True)
                logger.info(
                    f"Auto-released held emails on mode change: "
                    f"{result['released']} released, {result['sent']} sent, "
                    f"{result['failed']} failed"
                )
            except Exception as e:
                logger.error(f"Failed to auto-release held emails: {e}", exc_info=True)

        transaction.on_commit(_release)
