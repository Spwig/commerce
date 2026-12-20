"""
What a password change ends.

Every way back into an account that was granted with the old password and
outlives a browser session ends when the password really changes: storefront
API tokens, Merchant app and till sign-ins, and trusted devices. Browser
sessions are handled by Django itself (the session hash follows the password),
and the session that made the change is kept where the change view asks for it.

``core.signals`` calls this for every real password change, whichever path made
it: the storefront and Merchant app password resets, the web account pages, the
admin password form, or code that calls ``set_password()``. Turning password
sign-in off for an account (``set_unusable_password()``) counts as a change.
"""

import logging

logger = logging.getLogger(__name__)

PASSWORD_CHANGED_REASON = "Password changed"


def revoke_sign_ins_after_password_change(user):
    """End the account's API tokens, app and till sign-ins and trusted devices after a password change."""
    from rest_framework.authtoken.models import Token

    from admin_api.models import MobileAuthToken
    from core.models import TrustedDevice

    api_tokens, _by_model = Token.objects.filter(user=user).delete()
    app_tokens = MobileAuthToken.revoke_all_for_user(user, reason=PASSWORD_CHANGED_REASON)
    devices = TrustedDevice.revoke_all_for_user(user, reason=PASSWORD_CHANGED_REASON)
    if api_tokens or app_tokens or devices:
        logger.info(
            "Password changed for user %s: removed %s API token(s), revoked %s app/till "
            "token(s) and %s trusted device(s)",
            user.pk,
            api_tokens,
            app_tokens,
            devices,
        )
