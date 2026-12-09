"""
Two-step sign-in for headless storefronts.

``POST /api/accounts/login/`` checks the password. For an account with 2FA it
does not sign in: it returns a short-lived, signed challenge instead, and
``POST /api/accounts/login/2fa/`` finishes the sign-in with that challenge and a
code from the authenticator app or a recovery code.

A challenge names the account, expires after ``CHALLENGE_MAX_AGE`` seconds,
stops working if the password changes, and finishes at most one sign-in.
"""

import secrets

from django.contrib.auth import get_user_model
from django.core import signing
from django.core.cache import cache
from django.utils.crypto import constant_time_compare, salted_hmac

CHALLENGE_SALT = "accounts.headless_login.mfa_challenge"
CHALLENGE_MAX_AGE = 300  # seconds
_USED_KEY = "accounts:headless-mfa-challenge-used:{nonce}"


class ChallengeError(Exception):
    """The challenge is malformed, expired, already used, or no longer matches the account."""


def _password_fingerprint(user):
    return salted_hmac(CHALLENGE_SALT, user.password or "").hexdigest()[:24]


def issue_mfa_login_challenge(user):
    """Return a signed challenge that lets ``user`` finish signing in with a 2FA code."""
    payload = {"u": user.pk, "p": _password_fingerprint(user), "n": secrets.token_urlsafe(16)}
    return signing.dumps(payload, salt=CHALLENGE_SALT)


def resolve_mfa_login_challenge(challenge):
    """
    Return ``(user, nonce)`` for a valid challenge, or raise ``ChallengeError``.

    Does not use the challenge up: a wrong code can be retried with it until it
    expires (allauth's per-account 2FA rate limit still applies).
    """
    if not isinstance(challenge, str) or not challenge:
        raise ChallengeError
    try:
        payload = signing.loads(challenge, salt=CHALLENGE_SALT, max_age=CHALLENGE_MAX_AGE)
    except signing.BadSignature as exc:  # includes SignatureExpired
        raise ChallengeError from exc
    if not isinstance(payload, dict):
        raise ChallengeError

    User = get_user_model()
    try:
        user = User.objects.get(pk=payload.get("u"), is_active=True)
    except (User.DoesNotExist, ValueError, TypeError) as exc:
        raise ChallengeError from exc
    if not constant_time_compare(str(payload.get("p", "")), _password_fingerprint(user)):
        raise ChallengeError
    nonce = payload.get("n")
    if not isinstance(nonce, str) or not nonce:
        raise ChallengeError
    return user, nonce


def consume_mfa_login_challenge(nonce):
    """Mark a challenge as used. Returns False if it was already used."""
    return cache.add(_USED_KEY.format(nonce=nonce), 1, CHALLENGE_MAX_AGE + 60)


def mfa_login_methods(user):
    """The kinds of code ``user`` can enter at the 2FA step, for the client to label its input."""
    from allauth.mfa.models import Authenticator

    types = set(Authenticator.objects.filter(user=user).values_list("type", flat=True))
    return [t for t in (Authenticator.Type.TOTP, Authenticator.Type.RECOVERY_CODES) if t in types]


def get_authenticate_form_class():
    """allauth's 2FA code form (it moved in allauth 64)."""
    try:
        from allauth.mfa.base.forms import AuthenticateForm
    except ImportError:  # allauth < 64
        from allauth.mfa.forms import AuthenticateForm
    return AuthenticateForm
