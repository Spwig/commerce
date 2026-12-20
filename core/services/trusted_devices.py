"""
Trusted-device ("remember this device") service for two-factor authentication.

There is one cookie and one validator. The storefront 2FA step
(``accounts.mfa_views``), the admin 2FA page (``accounts.admin`` ``mfa_verify``)
and ``MFAEnforcementMiddleware`` all go through this module, so trust set on one
path is honoured on the others, and revocation (password change, 2FA removal,
the staff-profile revoke buttons) applies everywhere.

The Merchant app's sign-in (``admin_api.views.auth``) trusts a device by its
app device id instead of a cookie, through ``trusted_app_device`` and
``trust_app_device`` below, under the same store setting and duration.
"""

import logging

logger = logging.getLogger(__name__)

TRUSTED_DEVICE_COOKIE = "spwig_trusted_device"


def _trust_settings():
    """Return (enabled, duration_days) from SiteSettings, treating errors as disabled."""
    from core.models import SiteSettings

    try:
        site_settings = SiteSettings.get_settings()
    except Exception:
        logger.exception("Could not read trusted-device settings; treating trust as disabled")
        return False, 0
    return bool(site_settings.allow_trusted_devices), site_settings.trusted_device_duration_days


def trust_current_device(request, response, user):
    """
    Trust the requesting browser for ``user``'s 2FA and set the cookie on ``response``.

    Returns the new ``TrustedDevice``, or ``None`` when the merchant has trusted
    devices turned off or the device could not be recorded. A failure here never
    blocks the sign-in that triggered it, but it is logged, not swallowed.
    """
    from core.models import TrustedDevice

    enabled, duration_days = _trust_settings()
    if not enabled:
        return None
    try:
        device, raw_token = TrustedDevice.create_trusted_device(
            user=user, request=request, duration_days=duration_days
        )
    except Exception:
        logger.exception("Failed to create trusted device for user %s", user.pk)
        return None
    response.set_cookie(
        TRUSTED_DEVICE_COOKIE,
        raw_token,
        max_age=duration_days * 24 * 60 * 60,
        httponly=True,
        secure=request.is_secure(),
        samesite="Lax",
    )
    return device


def is_trusted_device(request, user):
    """
    Whether the requesting browser holds a valid, unrevoked trust token for ``user``.

    Always False when the merchant has trusted devices turned off, even if the
    browser still carries an old cookie.
    """
    from core.models import TrustedDevice

    raw_token = request.COOKIES.get(TRUSTED_DEVICE_COOKIE)
    if not raw_token or user is None or not getattr(user, "pk", None):
        return False
    enabled, _days = _trust_settings()
    if not enabled:
        return False
    return TrustedDevice.validate_web_token(user, raw_token) is not None


def trusted_app_device(user, device_id):
    """
    Return the ``TrustedDevice`` that lets this Merchant app device skip 2FA, or ``None``.

    Always ``None`` when the merchant has trusted devices turned off, even for a
    device trusted before.
    """
    from core.models import TrustedDevice

    if not device_id or user is None or not getattr(user, "pk", None):
        return None
    enabled, _days = _trust_settings()
    if not enabled:
        return None
    return TrustedDevice.is_device_trusted(user, device_id)


def trust_app_device(user, device_id, device_name="", ip_address=None):
    """
    Trust a Merchant app device for ``user``'s 2FA for the store's trusted-device period.

    Returns the ``TrustedDevice``, or ``None`` when the merchant has trusted
    devices turned off.
    """
    from core.models import TrustedDevice

    enabled, duration_days = _trust_settings()
    if not enabled:
        return None
    return TrustedDevice.trust_device(
        user=user,
        device_id=device_id,
        device_name=device_name,
        ip_address=ip_address,
        trust_days=duration_days,
    )
