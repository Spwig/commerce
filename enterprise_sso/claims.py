"""
What Spwig accepts from an identity provider's claims at single sign-on.

Both sign-in paths (the web admin's OIDC callback and the Merchant app's mobile
SSO callback) use these, so they accept and refuse exactly the same sign-ins.
"""

EMAIL_VERIFIED_CLAIM = "email_verified"


def is_email_verified_by_idp(claims, config):
    """Tell whether the identity provider vouches for the email address in ``claims``.

    Only ``email_verified`` set to boolean ``True`` or the string ``"true"`` (any
    letter case) counts. A claim that is present with any other value, ``false``
    included, is always refused. A missing claim is accepted only when the store
    has said its provider issues verified addresses alone
    (``SSOProviderConfig.idp_verifies_emails``); Microsoft Entra ID usually sends
    no such claim. When the store matches on a claim other than ``email``, the
    claim is treated as missing, since it only speaks for ``email``.
    """
    # email_verified speaks for the "email" claim only. Matching on another claim
    # (upn, preferred_username) is as if the provider had said nothing.
    if EMAIL_VERIFIED_CLAIM not in claims or (config.claim_email or "email") != "email":
        return provider_verifies_every_email(config)
    return says_email_verified(claims)


def provider_verifies_every_email(config):
    """
    Tell whether the store's switch says its provider only issues verified addresses.

    Never for Microsoft Entra ID's multi-tenant endpoints, where any organisation's
    users can sign in with addresses their own administrators set.
    """
    if not getattr(config, "idp_verifies_emails", False):
        return False
    return not config.uses_multi_tenant_entra_endpoint()


def says_email_verified(claims):
    """Tell whether ``claims`` carry ``email_verified`` as boolean ``True`` or "true" (any case)."""
    value = claims.get(EMAIL_VERIFIED_CLAIM)
    if value is True:
        return True
    return isinstance(value, str) and value.lower() == "true"


def mask_email(email):
    """Shorten an email address for logs: the first two characters and the domain."""
    local, _sep, domain = str(email or "").partition("@")
    return f"{local[:2]}***@{domain or '?'}"
