"""
SMS Sending Service.

Handles queuing and sending SMS/WhatsApp messages through configured providers.
"""

import logging
import re
from typing import Any

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

logger = logging.getLogger(__name__)

# The most texts the store sends a day on each channel, to everyone together, so no sending
# path can run up its bill without end
DAILY_LIMIT_SETTINGS = {"sms": "SMS_DAILY_LIMIT", "whatsapp": "WHATSAPP_DAILY_LIMIT"}
DAILY_LIMIT_REACHED = "The store has sent as many messages as it may today."


def take_daily_text(channel):
    """Count a text about to go out on ``channel`` ("sms" or "whatsapp").

    Returns the counter to give back if it doesn't go out after all, or None when the
    store's daily limit for the channel is reached.
    """
    limit = getattr(settings, DAILY_LIMIT_SETTINGS[channel], 1000)
    key = f"sms_system:texts:{channel}:{timezone.now():%Y%m%d}"
    lifetime = 2 * 24 * 60 * 60
    cache.add(key, 0, lifetime)
    try:
        count = cache.incr(key)
    except ValueError:  # The day ended in between
        cache.set(key, 1, lifetime)
        count = 1
    if count > limit:
        give_back_text(key)
        if count == limit + 1:
            logger.warning("Daily %s limit of %d reached; no more are sent today", channel, limit)
        return None
    return key


def give_back_text(counter):
    """Give back a text counted by take_daily_text that didn't go out."""
    try:
        cache.decr(counter)
    except ValueError:  # The day has ended
        pass


# Templates whose "code" lets whoever reads it act as the customer
CODE_TEMPLATE_TYPES = ("password_reset", "verification_code")


def customer_profiles_for(phone):
    """Every customer profile that has ``phone``, however either is written; [] for a guest.

    Numbers are compared in E.164, so "+1 (202) 555-0101" on a profile is the customer texted
    at "+12025550101", and an extension ("x123") doesn't make it another number. A profile
    with exactly ``phone`` matches too.
    """
    from django.db.models import F, Func, Q, Value

    from accounts.models import CustomerProfile
    from accounts.services.sms_verification_service import normalize_phone_number, store_country

    region = store_country()
    number = normalize_phone_number(phone, region)
    digits = re.sub(r"\D", "", number)

    match = Q(phone=phone) | Q(phone=number)
    if digits:
        # Narrow down in the database by the number's last digits. Every way of writing the
        # number has them in a row, though an extension may follow them.
        match |= Q(phone_digits__contains=digits[-7:])
    candidates = (
        CustomerProfile.objects.exclude(phone="")
        .annotate(
            phone_digits=Func(
                F("phone"), Value(r"\D"), Value(""), Value("g"), function="regexp_replace"
            )
        )
        .filter(match)
        .select_related("user")
        .order_by("pk")
    )
    return [
        profile
        for profile in candidates
        if profile.phone == phone or normalize_phone_number(profile.phone, region) == number
    ]


class SMSSendingService:
    """Service for sending SMS and WhatsApp messages."""

    def __init__(self):
        self._providers = {}

    @staticmethod
    def _skipped(account, channel, phone, message, reason, error, template=None):
        """Record a message the store didn't send, and say why."""
        from sms_system.models import SMSOutbox

        outbox = SMSOutbox.objects.create(
            account=account,
            message_type=channel,
            phone=phone,
            message=message,
            template=template,
            status="skipped",
            skip_reason=reason,
        )
        logger.info(f"Not sending {channel} to {phone}: {reason}")
        return {
            "success": False,
            "outbox_id": outbox.pk,
            "skipped": True,
            "reason": reason,
            "error": error,
            "not_sent": True,
        }

    @staticmethod
    def _number_problem(phone):
        """Why no message may go to ``phone``, or "" when it may.

        Only real mobile numbers in the countries the store sends to: never premium-rate,
        shared-cost, toll-free or similar numbers, which earn money for whoever runs them.
        """
        from accounts.services.sms_verification_service import textable_number

        return textable_number(phone)[1]

    def _get_provider(self, account):
        """Get provider instance for an account."""
        from sms_system.providers import get_provider_class

        cache_key = f"{account.provider_key}_{account.pk}"
        if cache_key not in self._providers:
            provider_class = get_provider_class(account.provider_key)
            if provider_class:
                self._providers[cache_key] = provider_class(account)
            else:
                raise ValueError(f"Unknown provider: {account.provider_key}")

        return self._providers[cache_key]

    def send_sms(
        self,
        phone: str,
        message: str,
        account=None,
        message_type: str | None = None,
        user=None,
        outbox_message: str | None = None,
        template=None,
    ) -> dict[str, Any]:
        """
        Send an SMS message.

        Args:
            phone: Recipient phone number (E.164 format preferred)
            message: Message text
            account: Optional SMSProviderAccount (uses default if not provided)
            message_type: Optional message type for preference checking (e.g., 'order_shipped')
            user: The customer the text is for, when the caller knows. Otherwise every
                customer with this number is checked, and the text goes only if none of them
                says no. If their preferences can't be read, the text isn't sent.
            outbox_message: What the outbox keeps instead of ``message``, for a text that
                carries a code no one should read later (see send_template_sms)
            template: The SMSTemplate the message was made from, recorded in the outbox

        Returns:
            Dict with success status and details
        """
        from sms_system.models import SMSOutbox, SMSProviderAccount, message_carries_code

        kept = message if outbox_message is None else outbox_message

        # Check communication preferences if message_type provided
        if message_type:
            from accounts.services.preference_service import PreferenceService

            try:
                if user is not None:
                    recipients = [user]
                else:
                    recipients = [profile.user for profile in customer_profiles_for(phone)]
                refused = any(
                    not PreferenceService.check_sms_permission(recipient, message_type, phone=phone)
                    for recipient in recipients
                )
                skip_reason = "user_preference_disabled" if refused else ""
            except Exception as e:
                # Without the preferences, the text may be one the customer refused
                logger.warning(f"Could not check SMS preferences for {phone}: {e}")
                skip_reason = "preference_check_failed"

            if skip_reason:
                logger.info(f"Skipping SMS to {phone} ({skip_reason}) for {message_type}")

                # Create skipped outbox entry for tracking
                outbox = SMSOutbox.objects.create(
                    account=account or SMSProviderAccount.get_default_sms_account(),
                    message_type="sms",
                    phone=phone,
                    message=kept,
                    template=template,
                    status="skipped",
                    skip_reason=skip_reason,
                    carries_code=message_carries_code(message_type),
                )

                return {
                    "success": False,
                    "outbox_id": outbox.pk,
                    "skipped": True,
                    "reason": skip_reason,
                    "not_sent": True,
                }

        # Get account
        if not account:
            account = SMSProviderAccount.get_default_sms_account()

        if not account:
            logger.error("No SMS account configured")
            return {
                "success": False,
                "error": "NO_ACCOUNT",
                "message": "No SMS provider account configured",
                "not_sent": True,
            }

        problem = self._number_problem(phone)
        if problem:
            return self._skipped(
                account, "sms", phone, kept, "number_not_textable", problem, template
            )

        # Sandbox mode: enforce SMS whitelist
        from core.sandbox.sms_guard import sandbox_filter_sms_recipient

        action, phone = sandbox_filter_sms_recipient(phone)
        if action == "log":
            outbox = SMSOutbox.objects.create(
                account=account,
                message_type="sms",
                phone=phone,
                message=f"[SANDBOX] {kept}",
                template=template,
                status="sandbox_logged",
                carries_code=message_carries_code(message_type),
            )
            logger.info(
                f"[SANDBOX] SMS to {phone} sandbox-logged (not whitelisted), outbox_id={outbox.pk}"
            )
            return {
                "success": False,
                "outbox_id": outbox.pk,
                "skipped": True,
                "reason": "sandbox_not_whitelisted",
                "not_sent": True,
            }

        counted = take_daily_text("sms")
        if counted is None:
            return self._skipped(
                account, "sms", phone, kept, "daily_limit_reached", DAILY_LIMIT_REACHED, template
            )

        # Create outbox entry
        outbox = SMSOutbox.objects.create(
            account=account,
            message_type="sms",
            phone=phone,
            message=kept,
            template=template,
            status="pending",
            carries_code=message_carries_code(message_type),
        )

        # Send via provider
        try:
            provider = self._get_provider(account)
            result = provider.send_sms(phone, message)

            if result.get("success"):
                outbox.mark_sent(result.get("message_id", ""))
                logger.info(f"SMS sent to {phone}, message_id={result.get('message_id')}")
                return {
                    "success": True,
                    "outbox_id": outbox.pk,
                    "message_id": result.get("message_id"),
                }
            else:
                # Given back only when the message certainly didn't go out: after a timeout
                # the provider may have taken it, and billed it
                refused = bool(result.get("refused"))
                if refused:
                    give_back_text(counted)
                outbox.mark_failed(result.get("error", "Unknown error"))
                return {
                    "success": False,
                    "outbox_id": outbox.pk,
                    "error": result.get("error"),
                    "not_sent": refused,
                }

        except Exception as e:
            logger.error(f"Failed to send SMS to {phone}: {e}", exc_info=True)
            outbox.mark_failed(str(e))
            return {
                "success": False,
                "outbox_id": outbox.pk,
                "error": str(e),
            }

    def send_whatsapp(
        self,
        phone: str,
        template_name: str,
        template_params: dict[str, str],
        account=None,
    ) -> dict[str, Any]:
        """
        Send a WhatsApp template message.

        Args:
            phone: Recipient phone number (E.164 format)
            template_name: WhatsApp template name (pre-approved by Meta)
            template_params: Template parameter values (e.g., {'1': 'value1', '2': 'value2'})
            account: Optional SMSProviderAccount (uses default WhatsApp if not provided)

        Returns:
            Dict with success status and details
        """
        from sms_system.models import SMSOutbox, SMSProviderAccount

        # Get account
        if not account:
            account = SMSProviderAccount.get_default_whatsapp_account()

        if not account:
            logger.error("No WhatsApp account configured")
            return {
                "success": False,
                "error": "NO_ACCOUNT",
                "message": "No WhatsApp provider account configured",
                "not_sent": True,
            }

        message_preview = f"[Template: {template_name}] {template_params}"
        problem = self._number_problem(phone)
        if problem:
            return self._skipped(
                account, "whatsapp", phone, message_preview, "number_not_textable", problem
            )

        # Sandbox mode: enforce SMS whitelist (applies to WhatsApp too)
        from core.sandbox.sms_guard import sandbox_filter_sms_recipient

        action, phone = sandbox_filter_sms_recipient(phone)
        if action == "log":
            message_preview = f"[SANDBOX] [Template: {template_name}] {template_params}"
            outbox = SMSOutbox.objects.create(
                account=account,
                message_type="whatsapp",
                phone=phone,
                message=message_preview,
                status="sandbox_logged",
            )
            logger.info(
                f"[SANDBOX] WhatsApp to {phone} sandbox-logged "
                f"(not whitelisted), outbox_id={outbox.pk}"
            )
            return {
                "success": False,
                "outbox_id": outbox.pk,
                "skipped": True,
                "reason": "sandbox_not_whitelisted",
                "not_sent": True,
            }

        counted = take_daily_text("whatsapp")
        if counted is None:
            return self._skipped(
                account,
                "whatsapp",
                phone,
                message_preview,
                "daily_limit_reached",
                DAILY_LIMIT_REACHED,
            )

        # Create outbox entry
        outbox = SMSOutbox.objects.create(
            account=account,
            message_type="whatsapp",
            phone=phone,
            message=message_preview,
            status="pending",
        )

        # Send via provider
        try:
            provider = self._get_provider(account)
            result = provider.send_whatsapp(phone, template_name, template_params)

            if result.get("success"):
                outbox.mark_sent(result.get("message_id", ""))
                logger.info(f"WhatsApp sent to {phone}, message_id={result.get('message_id')}")
                return {
                    "success": True,
                    "outbox_id": outbox.pk,
                    "message_id": result.get("message_id"),
                }
            else:
                # Given back only when the message certainly didn't go out: after a timeout
                # the provider may have taken it, and billed it
                refused = bool(result.get("refused"))
                if refused:
                    give_back_text(counted)
                outbox.mark_failed(result.get("error", "Unknown error"))
                return {
                    "success": False,
                    "outbox_id": outbox.pk,
                    "error": result.get("error"),
                    "not_sent": refused,
                }

        except Exception as e:
            logger.error(f"Failed to send WhatsApp to {phone}: {e}", exc_info=True)
            outbox.mark_failed(str(e))
            return {
                "success": False,
                "outbox_id": outbox.pk,
                "error": str(e),
            }

    def send_template_sms(
        self,
        phone: str,
        template_type: str,
        context: dict[str, Any],
        account=None,
        check_preferences: bool = True,
        user=None,
    ) -> dict[str, Any]:
        """
        Send SMS using a template.

        Args:
            phone: Recipient phone number
            template_type: Template type (e.g., 'pos_receipt')
            context: Template context variables
            account: Optional SMSProviderAccount
            check_preferences: False sends whatever the recipient's SMS preferences say. Only
                for a message the recipient just asked for, such as the code that verifies
                their number.
            user: The customer the text is for, when the caller knows (see send_sms)

        Returns:
            Dict with success status and details
        """
        from sms_system.models import SMSTemplate

        # Get template
        try:
            template = SMSTemplate.objects.get(
                template_type=template_type,
                is_active=True,
            )
        except SMSTemplate.DoesNotExist:
            logger.error(f"SMS template not found: {template_type}")
            return {
                "success": False,
                "error": "TEMPLATE_NOT_FOUND",
                "message": f"SMS template not found: {template_type}",
                "not_sent": True,
            }

        # Render message
        message = template.render(context)

        # The outbox keeps a sign-in or verification code hidden: staff read the outbox, and
        # the code would let them act as the customer
        outbox_message = None
        if template_type in CODE_TEMPLATE_TYPES and "code" in context:
            outbox_message = template.render({**context, "code": "••••••"})

        # Send with message_type for preference checking
        message_type = template_type if check_preferences else None
        return self.send_sms(
            phone,
            message,
            account,
            message_type=message_type,
            user=user,
            outbox_message=outbox_message,
            template=template,
        )

    def test_connection(self, account) -> dict[str, Any]:
        """
        Test connection to an SMS provider.

        Args:
            account: SMSProviderAccount to test

        Returns:
            Dict with success status and message
        """
        try:
            provider = self._get_provider(account)
            result = provider.test_connection()

            # Update account status
            account.connection_status = "success" if result.get("success") else "failed"
            account.last_checked = timezone.now()
            account.save(update_fields=["connection_status", "last_checked"])

            return result

        except Exception as e:
            logger.error(f"Connection test failed for {account}: {e}")
            account.connection_status = "failed"
            account.last_checked = timezone.now()
            account.save(update_fields=["connection_status", "last_checked"])

            return {
                "success": False,
                "message": str(e),
            }
