"""
Celery tasks for accounts app.

Background tasks for:
- Cleaning up expired preference change logs (GDPR retention)
"""

import logging

from celery import shared_task

from core.celery_utils import BackgroundDBTask

logger = logging.getLogger(__name__)


@shared_task(name="accounts.cleanup_old_preference_logs", base=BackgroundDBTask, ignore_result=True)
def cleanup_old_preference_logs(days=90):
    """
    Clean up preference change logs older than specified days.

    GDPR best practice: Retain consent logs for 90 days minimum,
    then clean up to minimize data storage.

    Args:
        days: Number of days to retain logs (default: 90)

    Returns:
        int: Number of logs deleted
    """
    from accounts.models import PreferenceChangeLog

    try:
        deleted_count = PreferenceChangeLog.cleanup_old_logs(days=days)

        logger.info(f"Cleaned up {deleted_count} preference change logs older than {days} days")

        return deleted_count

    except Exception as e:
        logger.error(f"Error cleaning up preference logs: {e}", exc_info=True)
        raise


@shared_task(name="accounts.cleanup_expired_sms_codes", base=BackgroundDBTask, ignore_result=True)
def cleanup_expired_sms_codes():
    """
    Clean up expired SMS verification codes.

    Clears codes sent more than 15 minutes ago to prevent reuse
    and reduce attack surface. Runs every 60 minutes.

    Returns:
        int: Number of codes cleared
    """
    from datetime import timedelta

    from django.utils import timezone

    from accounts.models import CommunicationPreference

    try:
        # TTL is 15 minutes
        cutoff_time = timezone.now() - timedelta(minutes=15)

        # Find preferences with expired codes
        expired_prefs = CommunicationPreference.objects.filter(
            sms_verification_sent_at__lt=cutoff_time, sms_verification_code__isnull=False
        ).exclude(sms_verification_code="")

        count = expired_prefs.count()

        # Clear codes
        expired_prefs.update(sms_verification_code="", updated_at=timezone.now())

        logger.info(f"Cleaned up {count} expired SMS verification codes")

        return count

    except Exception as e:
        logger.error(f"Error cleaning up SMS codes: {e}", exc_info=True)
        raise


@shared_task(name="accounts.notify_sms_verification_limit_reached", ignore_result=True)
def notify_sms_verification_limit_reached(limit):
    """Email the store owner that today's SMS verification codes are used up."""
    from html import escape

    from django.conf import settings

    from core.models import SiteSettings

    owner = SiteSettings.get_settings().admin_email
    if not owner:
        logger.warning("SMS verification limit reached; no admin email to tell")
        return

    subject = "Spwig: today's SMS verification codes are used up"
    lines = [
        f"Your store has sent {limit} SMS verification codes today, its daily limit.",
        "Customers who ask for a code are asked to try again tomorrow.",
        "",
        "If that is more than your customers need, someone may be requesting codes to run "
        "up your SMS costs. You can change the limit, the countries codes go to, or turn "
        "phone verification off in Site Settings, under Communications.",
    ]
    text_body = "\n".join(lines)
    html_body = "".join(f"<p>{escape(line)}</p>" for line in lines if line)
    try:
        from email_system.services.email_sender import EmailSendingService

        result = EmailSendingService.send_immediate(
            to_email=owner, subject=subject, html_body=html_body, text_body=text_body
        )
        if result.get("success"):
            return
        logger.warning("SMS verification limit notice not sent: %s", result.get("message"))
    except Exception as e:
        logger.warning("SMS verification limit notice: email system failed (%s)", e)

    from django.core.mail import send_mail

    send_mail(subject, text_body, getattr(settings, "DEFAULT_FROM_EMAIL", None), [owner])
