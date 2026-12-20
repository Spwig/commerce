"""
A storefront API token never acts as staff.

Customer sign-in gives anyone with a password a storefront API token
(``Authorization: Token <key>``) that never expires, staff who shop included. The
storefront token authenticator (``admin_api.authentication.StorefrontTokenAuthentication``)
marks the user it signs in, and the staff gates treat a marked user as a customer:
``has_category_access``, ``staff_has_category``, ``category_access_permission`` and
the shared staff permission classes. The token still reaches the customer's own
records, so staff who shop keep using the storefront.

No Django imports here, so the authenticator can import it at load time.
"""

STOREFRONT_TOKEN_ATTR = "_spwig_storefront_token_sign_in"


def mark_storefront_token_sign_in(user):
    """Record on this request's user that it signed in with a storefront API token."""
    setattr(user, STOREFRONT_TOKEN_ATTR, True)


def is_storefront_token_sign_in(user):
    """Tell whether this request's user signed in with a storefront API token."""
    return bool(getattr(user, STOREFRONT_TOKEN_ATTR, False))


def acts_as_staff(user):
    """Tell whether ``user`` is active staff, signed in some way other than a storefront API token."""
    return bool(
        user
        and user.is_authenticated
        and user.is_active
        and user.is_staff
        and not is_storefront_token_sign_in(user)
    )
