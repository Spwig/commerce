"""Failed sign-in attempts per account.

The limits per address in front of the sign-ins do not stop guessing spread over many
addresses. These count the account that is being signed in to, and only
attempts with a wrong password, so that nobody can lock a person out by signing in correctly
or by sending their name from far away a few times.

- Per account and address (the visitor's address, core.client_ip): 10 a minute
  and 60 an hour. This stops guessing from one place.
- Per account from everywhere: 300 an hour. This stops guessing spread over many addresses,
  while making it costly to lock someone out.
"""

import hashlib
from collections.abc import Mapping

from django.core.cache import cache

from core.client_ip import client_ip

PER_ADDRESS = ((60, 10), (3600, 60))
PER_ACCOUNT = ((3600, 300),)


def sign_in_name(data, *fields):
    """The name a sign-in is attempted for: the first of ``fields`` that the request has."""
    if not isinstance(data, Mapping):
        return ""
    for field in fields:
        value = data.get(field)
        if isinstance(value, str) and value.strip():
            return value.strip().lower()
    return ""


def _keys(request, name):
    account = hashlib.sha256(name.encode()).hexdigest()
    address = client_ip(request) or ""
    for seconds, limit in PER_ADDRESS:
        yield f"sign_in_failures:{account}:{address}:{seconds}", seconds, limit
    for seconds, limit in PER_ACCOUNT:
        yield f"sign_in_failures:{account}:{seconds}", seconds, limit


def sign_in_blocked(request, name):
    """Whether this account has had too many wrong passwords recently."""
    if not name:
        return False
    return any((cache.get(key) or 0) >= limit for key, _seconds, limit in _keys(request, name))


def record_failed_sign_in(request, name):
    """Count a wrong password for this account."""
    if not name:
        return
    for key, seconds, _limit in _keys(request, name):
        cache.add(key, 0, seconds)
        try:
            cache.incr(key)
        except ValueError:  # expired between the two calls
            cache.set(key, 1, seconds)
