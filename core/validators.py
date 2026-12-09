"""Field validators shared by core models."""

from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def validate_storefront_base_url(value):
    """
    Accept the address of a storefront that links can be built onto.

    Password reset links carry a one-time secret, so the address must be https
    (except on the merchant's own machine), and it must not contain a sign-in,
    query or fragment, which would break or misdirect the link.
    """
    parts = urlsplit(value)
    if parts.scheme != "https" and not (parts.scheme == "http" and parts.hostname in LOCAL_HOSTS):
        raise ValidationError(_("Enter an address that starts with https://."), code="not_https")
    if "@" in parts.netloc or "?" in value or "#" in value:
        raise ValidationError(
            _("Enter only the address of the site, for example https://shop.example.com."),
            code="not_a_base_url",
        )
