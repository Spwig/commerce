import logging

from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from core.services.mfa_session import mark_session_mfa_verified

logger = logging.getLogger(__name__)


@receiver(user_logged_in)
def bypass_mfa_for_sso(sender, request, user, **kwargs):
    """
    Automatically mark MFA as verified when a user signs in via OIDC SSO.

    Enterprise identity providers enforce their own MFA policies (Azure AD
    Conditional Access, Google 2-Step Verification, etc.), so re-challenging
    with Spwig's TOTP would be redundant and disruptive.
    """
    backend = getattr(user, "backend", "")
    if "SpwigOIDCBackend" not in backend:
        return

    # Not only staff: any account with 2FA counts as signed out until its session
    # has finished it (MFASessionGateMiddleware).
    mark_session_mfa_verified(request)
    logger.info("SSO login: MFA verification bypassed for user %s", user.pk)
