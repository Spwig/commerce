"""
Links in password-reset emails requested through the headless API.

``POST /api/accounts/password-reset/`` serves merchants with a separate
(headless) storefront, set in Site Settings, and also stores without one. The
two need different links, because each page checks its own kind of token.
"""

from django.contrib.auth.tokens import default_token_generator
from django.urls import get_script_prefix, reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


def build_password_reset_url(user):
    """
    Return the link that lets ``user`` choose a new password.

    With a headless storefront configured, a customer's link opens its
    ``/reset-password/<uid>/<token>/`` page, which finishes through
    ``password-reset-confirm``. Otherwise it opens this store's own reset page.
    Staff always get this store's own page: a link that can reset an admin
    password should not pass through a separate site.
    """
    from core.models import SiteSettings

    site_settings = SiteSettings.get_settings()
    headless_url = (site_settings.headless_storefront_url or "").rstrip("/")
    if headless_url and not user.is_staff:
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        return f"{headless_url}/reset-password/{uid}/{token}/"
    return _built_in_reset_url(user, site_settings.site_url.rstrip("/"))


def _built_in_reset_url(user, site_url):
    """Link to the storefront's own reset page, with the token that page checks."""
    from allauth.account.forms import default_token_generator as storefront_token_generator
    from allauth.account.utils import user_pk_to_url_str

    path = reverse(
        "account_reset_password_from_key",
        kwargs={
            "uidb36": user_pk_to_url_str(user),
            "key": storefront_token_generator.make_token(user),
        },
    )
    # site_url already carries any deployment subpath; inside a request reverse()
    # adds it too.
    prefix = get_script_prefix()
    if prefix != "/" and path.startswith(prefix):
        path = "/" + path[len(prefix) :]
    return f"{site_url}{path}"
