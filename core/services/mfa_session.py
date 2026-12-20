"""
Two-factor state of the current sign-in session.

An account with 2FA is only fully signed in once *this session* has finished
2FA, by one of:

- the storefront 2FA step (allauth records an ``"mfa"`` authentication method),
- the admin 2FA page or enterprise SSO (both set ``MFA_VERIFIED_SESSION_KEY``),
- the headless API's 2FA login step (sets both),
- a trusted device ("remember this device" cookie),
- turning 2FA on in this session (the code entered at setup proves possession).

A password alone (admin sign-in form, headless API login) can create a session
that has none of these. ``MFASessionGateMiddleware`` treats such a session as
signed out outside the admin, and ``MFAEnforcementMiddleware`` sends it to the
admin 2FA page on admin URLs.
"""

from django.utils import timezone

MFA_VERIFIED_SESSION_KEY = "mfa_verified_at"


def code_authenticator_types():
    """Authenticator types that make allauth ask for 2FA at sign-in.

    Recovery codes alone do not (allauth 65 skips the 2FA step for them), so a
    recovery-codes-only account must not be held to a step it is never shown.
    """
    from allauth.mfa.models import Authenticator

    types = [Authenticator.Type.TOTP]
    webauthn = getattr(Authenticator.Type, "WEBAUTHN", None)
    if webauthn is not None:
        types.append(webauthn)
    return types


def user_has_mfa(user) -> bool:
    """Whether ``user`` has 2FA that sign-in must ask for (TOTP or a security key)."""
    if user is None or not getattr(user, "pk", None):
        return False
    from allauth.mfa.models import Authenticator

    return Authenticator.objects.filter(user=user, type__in=code_authenticator_types()).exists()


def session_mfa_verified(request) -> bool:
    """Whether this session has finished 2FA (any of the ways listed in the module docstring)."""
    session = getattr(request, "session", None)
    if session is None:
        return False
    if session.get(MFA_VERIFIED_SESSION_KEY):
        return True
    # allauth's own record counts only for an authenticator of the user who is signed in:
    # the session may have been used by someone else before (a shared browser)
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return False
    ids = [
        m.get("id")
        for m in session.get("account_authentication_methods") or []
        if isinstance(m, dict) and m.get("method") == "mfa"
    ]
    if not ids:
        return False
    from allauth.mfa.models import Authenticator

    return Authenticator.objects.filter(user=user, pk__in=ids).exists()


def mark_session_mfa_verified(request) -> None:
    """Record that this session has finished 2FA."""
    request.session[MFA_VERIFIED_SESSION_KEY] = timezone.now().isoformat()
    request.session.modified = True


def complete_session_mfa(request) -> None:
    """
    Finish 2FA on this session after a code was entered, under a new session id.

    Django keeps the session id when the same user signs in again, so without
    rotating it, anyone holding a copy of the password-only session (for example
    one planted in this browser) would become fully signed in too.
    """
    request.session.cycle_key()
    mark_session_mfa_verified(request)


def mfa_code_attempts_exhausted(request, user) -> bool:
    """
    Count one 2FA code attempt for ``user`` and report whether they are over the limit.

    Five attempts per five minutes per account, shared by the admin 2FA page, the
    mobile admin API and the headless login, so switching between them or changing
    IP address does not buy extra guesses. Call it before checking the code.
    """
    from django_ratelimit.core import is_ratelimited

    return is_ratelimited(
        request=request,
        group="mfa_code_attempts",
        key=lambda _group, _request: str(user.pk),
        rate="5/5m",
        increment=True,
    )


def session_awaits_mfa(request, user) -> bool:
    """
    Whether ``user`` is signed in on this session with only a password so far.

    True when the account has 2FA and this session has not finished it. A trusted
    device counts as finished: the session is marked verified the first time it
    is seen, so the cookie is only checked once per session.
    """
    if user is None or not user.is_authenticated:
        return False
    if session_mfa_verified(request):
        return False
    if not user_has_mfa(user):
        return False

    from core.services.trusted_devices import is_trusted_device

    if is_trusted_device(request, user):
        mark_session_mfa_verified(request)
        return False
    return True
