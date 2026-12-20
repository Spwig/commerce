"""
SMS Verification Service

Handles SMS double opt-in verification with 6-digit OTP codes for TCPA compliance.
Includes rate limiting and security features.
"""

import hashlib
import logging
import math
import re
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)
User = get_user_model()

SEND_FAILED = "We couldn't send the code. Please check the number and try again later."
VERIFY_FAILED = "We couldn't check the code. Please try again."
NOT_AVAILABLE = "Phone verification by SMS isn't available in this store."
INVALID_NUMBER = "Please enter a valid phone number."
NOT_MOBILE = "Please enter a mobile phone number."
NOT_IN_COUNTRY = "We can't send codes to phone numbers in this country."
DAILY_LIMIT_REACHED = "We can't send more codes today. Please try again tomorrow."


# Default for ``region``: the store's country, looked up when a number needs it
STORE_COUNTRY = object()


def store_country():
    """The store's country, for numbers written without a country code; None if unknown."""
    try:
        from core.utils import get_default_country

        return get_default_country()
    except Exception:
        return None


def _parse_phone_number(phone, region=STORE_COUNTRY):
    """The number as phonenumbers reads it, or None if it isn't a phone number.

    Numbers without a country code are read as numbers in ``region``, by default the store's
    country. Pass it when reading many numbers, so the store isn't looked up for each.
    """
    import phonenumbers

    if not isinstance(phone, str) or not phone.strip():
        return None
    phone = phone.strip()
    if region is STORE_COUNTRY:
        region = None if phone.startswith("+") else store_country()
    try:
        return phonenumbers.parse(phone, region)
    except phonenumbers.NumberParseException:
        return None


def normalize_phone_number(phone, region=STORE_COUNTRY) -> str:
    """The number in one form (E.164, such as +15551234567), so one number written two ways
    is one number.

    A value that isn't a phone number comes back as given, without surrounding spaces.
    """
    import phonenumbers

    parsed = _parse_phone_number(phone, region)
    if parsed is None:
        return phone.strip() if isinstance(phone, str) else ""
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


def sms_verification_countries():
    """Countries verification codes may be texted to, as two-letter codes.

    The store's own list, or else only its own country. Not the countries it ships to: a
    "rest of the world" shipping zone would let codes go anywhere.
    """
    from core.models import SiteSettings

    configured = SiteSettings.get_settings().sms_verification_countries
    codes = {code.upper() for code in re.split(r"[\s,;]+", configured or "") if code}
    if codes:
        return codes
    country = store_country()
    return {country.upper()} if country else set()


def textable_number(phone):
    """``(number, "")`` when a code may be texted to ``phone``, else ``("", why not)``.

    The number comes back in E.164. It must be a real mobile number (or one that may be, where
    the country doesn't tell them apart) in a country the store sends codes to. Premium-rate,
    shared-cost, toll-free and other numbers are refused: a text to one can earn money for
    whoever runs it, at the store's cost.
    """
    import phonenumbers
    from phonenumbers import PhoneNumberType

    parsed = _parse_phone_number(phone)
    if parsed is None or not phonenumbers.is_valid_number(parsed):
        return "", INVALID_NUMBER
    if phonenumbers.number_type(parsed) not in (
        PhoneNumberType.MOBILE,
        PhoneNumberType.FIXED_LINE_OR_MOBILE,
    ):
        return "", NOT_MOBILE
    if phonenumbers.region_code_for_number(parsed) not in sms_verification_countries():
        return "", NOT_IN_COUNTRY
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164), ""


def code_digest(code, user_id, number) -> str:
    """What the store keeps of a verification code: a keyed hash, never the code itself.

    So the code can't be read from the database, a backup or a data export. The hash covers
    the account and the number too, so a stored hash is no use for any other.
    """
    from django.utils.crypto import salted_hmac

    return salted_hmac(
        "accounts.sms_verification_code", f"{user_id}:{number}:{code}", algorithm="sha256"
    ).hexdigest()


def _seconds_to_midnight():
    now = timezone.now()
    tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(1, int((tomorrow - now).total_seconds()))


def _seconds_left(key, default):
    """Seconds until a cache entry expires; ``default`` where the cache can't tell."""
    try:
        left = cache.ttl(key)
    except Exception:
        return default
    return left if isinstance(left, int) and left > 0 else default


def _incr(key, window):
    """Add one to a counter that lasts ``window`` seconds from its first count."""
    cache.add(key, 0, timeout=window)
    try:
        return cache.incr(key)
    except ValueError:  # The window ended in between
        cache.set(key, 1, timeout=window)
        return 1


def _decr(key):
    try:
        cache.decr(key)
    except ValueError:  # The window has ended, so there is nothing to give back
        pass


def _wait_for(counters):
    """Seconds until every (key, window, limit) counter is below its limit; 0 if all are."""
    used = cache.get_many([key for key, _, _ in counters])
    waits = [
        _seconds_left(key, window) for key, window, limit in counters if used.get(key, 0) >= limit
    ]
    return max(waits, default=0)


def _wait_text(seconds):
    minutes = max(1, math.ceil(seconds / 60))
    if minutes <= 1:
        return "Please wait a minute and try again."
    if minutes <= 90:
        return f"Please wait {minutes} minutes and try again."
    return f"Please try again in {math.ceil(minutes / 60)} hours."


class SMSVerificationService:
    """
    Service for SMS verification with OTP codes.

    Implements TCPA-compliant SMS verification with:
    - 6-digit OTP codes
    - 15-minute TTL
    - Rate limiting (5 attempts, 60-minute cooldown)
    - Constant-time comparison for security
    """

    # Constants
    CODE_LENGTH = 6
    CODE_TTL_MINUTES = 15
    MAX_ATTEMPTS = 5
    COOLDOWN_MINUTES = 60

    # How many codes may be sent, per account and per number, as (seconds, codes). Each text
    # costs the store money and lands on someone's phone.
    SEND_LIMITS = ((10 * 60, 3), (24 * 60 * 60, 10))

    # Codes the SMS provider didn't take are counted on their own, per account: they don't use
    # up the customer's codes, so an outage can't lock anyone out, but nobody can keep the
    # store asking a failing provider either.
    FAILED_SEND_LIMITS = ((10 * 60, 10),)

    @classmethod
    def generate_verification_code(cls) -> str:
        """
        Generate a secure 6-digit verification code.

        Uses secrets module for cryptographically strong randomness.

        Returns:
            str: 6-digit numeric code
        """
        # Generate 6 random digits using secrets
        code = "".join(str(secrets.randbelow(10)) for _ in range(cls.CODE_LENGTH))
        return code

    @classmethod
    def _send_counters(cls, user, number: str):
        number_key = hashlib.sha256(number.encode()).hexdigest()[:32]
        return [
            (f"sms_verification_sends:{scope}:{ident}:{window}", window, limit)
            for scope, ident in (("user", user.pk), ("number", number_key))
            for window, limit in cls.SEND_LIMITS
        ]

    @staticmethod
    def _texts_today_counters(limit):
        """The store's count of codes texted today (UTC), against its daily limit."""
        today = timezone.now().date().isoformat()
        return [(f"sms_verification_texts:{today}", 2 * 24 * 60 * 60, limit)]

    @staticmethod
    def _tell_owner_daily_limit_reached(limit):
        """Email the store owner that today's codes are used up; once a day."""
        today = timezone.now().date().isoformat()
        key = f"sms_verification_limit_notice:{today}"
        if not cache.add(key, 1, 2 * 24 * 60 * 60):
            return
        try:
            from accounts.tasks import notify_sms_verification_limit_reached

            notify_sms_verification_limit_reached.delay(limit)
        except Exception as e:
            cache.delete(key)  # Not queued, so a later request may try again
            logger.warning("Couldn't queue the SMS verification limit notice: %s", e)

    @classmethod
    def _daily_limit_reached(cls, limit):
        cls._tell_owner_daily_limit_reached(limit)
        return {
            "success": False,
            "error": DAILY_LIMIT_REACHED,
            "cooldown_seconds": _seconds_to_midnight(),
        }

    @classmethod
    def _failed_send_counters(cls, user):
        return [
            (f"sms_verification_failed_sends:user:{user.pk}:{window}", window, limit)
            for window, limit in cls.FAILED_SEND_LIMITS
        ]

    @classmethod
    def _reserve_send(cls, counters) -> int:
        """Count a code about to be sent.

        Returns 0 when it may be sent, or the seconds to wait when the account or the number
        has had as many codes as SEND_LIMITS allow. A refused request isn't counted.
        """
        wait = _wait_for(counters)
        if wait:
            return wait
        for key, window, limit in counters:
            if _incr(key, window) > limit:  # Another request took the last one first
                wait = max(wait, _seconds_left(key, window))
        if wait:
            for key, _, _ in counters:
                _decr(key)
        return wait

    @staticmethod
    def _not_sent(sends, failed_sends):
        """A code certainly didn't go out: give back its count, and count it as failed.

        The customer's codes aren't used up. Only when the sender says so (``not_sent``): a
        code that may have gone out, after a timeout say, stays counted. Either way the code
        the customer already has still works.
        """
        for key, _, _ in sends:
            _decr(key)
        for key, window, _ in failed_sends:
            _incr(key, window)

    @classmethod
    def send_verification_code(cls, user, phone_number: str) -> dict:
        """
        Send a code to ``phone_number``; only that number can be verified with it.

        Args:
            user: User instance
            phone_number: Phone number to send code to

        Returns:
            Dict with success status, expiry time, and last 4 digits of phone
        """
        from accounts.services.preference_service import PreferenceService
        from core.models import SiteSettings

        try:
            site_settings = SiteSettings.get_settings()
            if not site_settings.sms_verification_enabled:
                return {"success": False, "error": NOT_AVAILABLE}

            number, problem = textable_number(phone_number)
            if problem:
                return {"success": False, "error": problem}

            # Get or create preference
            prefs, _ = PreferenceService.get_or_create_for_user(user)

            # Check cooldown (rate limiting)
            if prefs.sms_verification_sent_at:
                time_since_last = timezone.now() - prefs.sms_verification_sent_at
                cooldown_remaining = timedelta(minutes=cls.COOLDOWN_MINUTES) - time_since_last

                if (
                    cooldown_remaining.total_seconds() > 0
                    and prefs.sms_verification_attempts >= cls.MAX_ATTEMPTS
                ):
                    return {
                        "success": False,
                        "error": "Too many attempts. Please try again later.",
                        "cooldown_seconds": int(cooldown_remaining.total_seconds()),
                    }

            failed_sends = cls._failed_send_counters(user)
            wait = _wait_for(failed_sends)
            if wait:
                return {"success": False, "error": SEND_FAILED, "cooldown_seconds": wait}

            # The store's daily limit, for every customer together
            texts_today = cls._texts_today_counters(site_settings.sms_verification_daily_limit)
            if _wait_for(texts_today):
                return cls._daily_limit_reached(site_settings.sms_verification_daily_limit)

            sends = cls._send_counters(user, number) + texts_today
            wait = cls._reserve_send(sends)
            if wait:
                if _wait_for(texts_today):  # Another request took the last one first
                    return cls._daily_limit_reached(site_settings.sms_verification_daily_limit)
                return {
                    "success": False,
                    "error": f"Too many codes requested. {_wait_text(wait)}",
                    "cooldown_seconds": wait,
                }

            # Generate code
            code = cls.generate_verification_code()

            # Send SMS
            from sms_system.services.sms_sender import SMSSendingService

            # The code goes out whatever the SMS preferences say: it is how a customer turns
            # SMS on, and they asked for it
            try:
                result = SMSSendingService().send_template_sms(
                    phone=number,
                    template_type="verification_code",
                    context={
                        "code": code,
                        "expiry_minutes": cls.CODE_TTL_MINUTES,
                    },
                    check_preferences=False,
                )
            except Exception:
                # It may have gone out, so the counts stay
                raise

            if not result.get("success"):
                if result.get("not_sent"):
                    cls._not_sent(sends, failed_sends)
                logger.warning(
                    "SMS verification code for user %s not sent: %s %s",
                    user.id,
                    result.get("error"),
                    result.get("message", ""),
                )
                return {"success": False, "error": SEND_FAILED}

            # The customer has the new code now, so it replaces the earlier one. Attempts
            # start again once the cooldown has passed. Read the row again under a lock:
            # wrong codes entered while the provider was sending must still count.
            from accounts.models import CommunicationPreference

            now = timezone.now()
            with transaction.atomic():
                prefs = CommunicationPreference.objects.select_for_update().get(pk=prefs.pk)
                fields = [
                    "sms_verification_code",
                    "sms_verification_phone",
                    "sms_verification_sent_at",
                    "updated_at",
                ]
                if (
                    prefs.sms_verification_sent_at
                    and now - prefs.sms_verification_sent_at
                    > timedelta(minutes=cls.COOLDOWN_MINUTES)
                ):
                    prefs.sms_verification_attempts = 0
                    fields.append("sms_verification_attempts")
                prefs.sms_verification_code = code_digest(code, user.pk, number)
                prefs.sms_verification_phone = number
                prefs.sms_verification_sent_at = now
                prefs.save(update_fields=fields)

            expiry_time = timezone.now() + timedelta(minutes=cls.CODE_TTL_MINUTES)

            logger.info(f"Sent SMS verification code to {number[-4:]} for user {user.id}")

            digits = re.sub(r"\D", "", phone_number)
            return {
                "success": True,
                "expires_at": expiry_time,
                "phone_last_4": digits[-4:],
            }

        except Exception as e:
            logger.error(f"Error sending SMS verification code: {e}", exc_info=True)
            return {"success": False, "error": SEND_FAILED}

    @classmethod
    def verify_code(
        cls, user, code: str, phone_number: str, ip_address: str = None, user_agent: str = None
    ) -> dict:
        """
        Verify SMS code with security measures.

        Only the number the code was sent to can be verified with it.

        Args:
            user: User instance
            code: 6-digit code from user
            phone_number: Phone number being verified
            ip_address: IP address for audit trail
            user_agent: User agent for audit trail

        Returns:
            Dict with success status
        """
        from accounts.models import CommunicationPreference, CustomerProfile
        from accounts.services.preference_audit_service import PreferenceAuditService
        from accounts.services.preference_service import PreferenceService

        try:
            # Get preference
            prefs, _ = PreferenceService.get_or_create_for_user(user)

            # Lock the preference row for the whole attempt-limit / comparison
            # critical section. Reading the attempt count, comparing the code,
            # and incrementing failures must be atomic: without the lock,
            # concurrent requests could all read the same sub-maximum count,
            # all pass the guard, and all reach compare_digest, letting more
            # than MAX_ATTEMPTS comparisons run before any increment lands.
            with transaction.atomic():
                prefs = CommunicationPreference.objects.select_for_update().get(pk=prefs.pk)

                # Check if code exists. One without the number it went to was made before
                # codes were tied to numbers.
                if not prefs.sms_verification_code or not prefs.sms_verification_phone:
                    return {
                        "success": False,
                        "error": "No verification code found. Please request a new code.",
                    }

                # Block once the attempt limit is reached and the cooldown has
                # not elapsed, before any comparison runs, so brute force is
                # bounded. Re-read under the lock so the guard sees committed
                # increments from concurrent requests.
                if prefs.sms_verification_attempts >= cls.MAX_ATTEMPTS:
                    cooldown_elapsed = (
                        prefs.sms_verification_sent_at is not None
                        and timezone.now() - prefs.sms_verification_sent_at
                        > timedelta(minutes=cls.COOLDOWN_MINUTES)
                    )
                    if not cooldown_elapsed:
                        return {
                            "success": False,
                            "error": (
                                f"Too many failed attempts. Please wait {cls.COOLDOWN_MINUTES} "
                                "minutes and request a new code."
                            ),
                        }

                # Check TTL (15 minutes)
                if prefs.sms_verification_sent_at:
                    time_since_sent = timezone.now() - prefs.sms_verification_sent_at
                    if time_since_sent > timedelta(minutes=cls.CODE_TTL_MINUTES):
                        # Clear expired code
                        prefs.sms_verification_code = ""
                        prefs.save(update_fields=["sms_verification_code", "updated_at"])

                        return {
                            "success": False,
                            "error": "Verification code has expired. Please request a new code.",
                        }

                # The code proves only that the customer has the phone it was sent to
                sent_to = prefs.sms_verification_phone
                if normalize_phone_number(phone_number) != normalize_phone_number(sent_to):
                    prefs.sms_verification_attempts += 1
                    prefs.save(update_fields=["sms_verification_attempts", "updated_at"])
                    return {
                        "success": False,
                        "error": (
                            "This code was sent to a different number. "
                            "Please request a code for this number."
                        ),
                    }

                # Verify code with constant-time comparison (security best practice)
                if not secrets.compare_digest(
                    prefs.sms_verification_code, code_digest(code, prefs.user_id, sent_to)
                ):
                    # Increment failed attempts while still holding the lock so
                    # concurrent invalid-code requests cannot read the same
                    # count and save the same incremented value (which would
                    # undercount failures and permit more than the configured
                    # maximum attempts).
                    prefs.sms_verification_attempts += 1
                    prefs.save(update_fields=["sms_verification_attempts", "updated_at"])

                    remaining_attempts = cls.MAX_ATTEMPTS - prefs.sms_verification_attempts

                    if remaining_attempts <= 0:
                        return {
                            "success": False,
                            "error": f"Too many failed attempts. Please wait {cls.COOLDOWN_MINUTES} minutes and request a new code.",
                        }

                    return {
                        "success": False,
                        "error": "Invalid verification code.",
                        "attempts_remaining": remaining_attempts,
                    }

                # Success! Mark the number as verified
                prefs.sms_verified = True
                prefs.sms_verified_at = timezone.now()
                prefs.sms_verified_phone = sent_to

                # Clear verification code and reset attempts
                prefs.sms_verification_code = ""
                prefs.sms_verification_phone = ""
                prefs.sms_verification_attempts = 0

                # Update consent tracking
                if ip_address:
                    prefs.consent_ip = ip_address
                if user_agent:
                    prefs.consent_user_agent = user_agent

                prefs.save()

            # Update phone number in CustomerProfile
            try:
                profile = CustomerProfile.objects.get(user=user)
                profile.phone = sent_to
                profile.save(update_fields=["phone", "updated_at"])
            except CustomerProfile.DoesNotExist:
                pass

            # Create audit log
            PreferenceAuditService.log_verification(
                preference=prefs,
                channel="sms",
            )

            # Invalidate caches
            PreferenceService.invalidate_cache(user.id, "sms")

            logger.info(f"SMS verified for user {user.id}")

            return {
                "success": True,
                "message": "SMS number verified successfully",
            }

        except Exception as e:
            logger.error(f"Error verifying SMS code: {e}", exc_info=True)
            return {"success": False, "error": VERIFY_FAILED}

    @classmethod
    def resend_code(cls, user, phone_number: str) -> dict:
        """
        Send a new code in place of the earlier one.

        The same limits apply as to the first code. While a new code is refused, the earlier
        one still works.

        Args:
            user: User instance
            phone_number: Phone number to send code to

        Returns:
            Dict with success status
        """
        return cls.send_verification_code(user, phone_number)
