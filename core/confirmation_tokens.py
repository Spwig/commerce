"""Tokens for links that confirm a subscription, which carry the time they were issued.

A confirmation link should stop working after a while, and the time it was sent is not
always kept elsewhere: a request to subscribe again must not overwrite the consent
recorded earlier until it is confirmed. The token is compared whole with the stored
one, so the time in it cannot be changed.
"""

import secrets
import time
from datetime import UTC, datetime

# Marks the link of someone who had left and asked to subscribe again
_AGAIN = "again"


def new_confirmation_token(*, to_subscribe_again: bool = False) -> str:
    """Make a random token for a confirmation link, prefixed with the time it was issued.

    The link of someone who had unsubscribed and asked again is marked as such, so a link
    from before they left, still stored somewhere, can't pass for one.
    """
    marker = f"{_AGAIN}." if to_subscribe_again else ""
    return f"{int(time.time()):x}.{marker}{secrets.token_urlsafe(32)}"


def is_token_to_subscribe_again(token: str) -> bool:
    """Whether a token was issued to someone who had left and asked to subscribe again."""
    parts = (token or "").split(".")
    return (
        len(parts) == 3 and parts[1] == _AGAIN and confirmation_token_issued_at(token) is not None
    )


def confirmation_token_issued_at(token: str) -> datetime | None:
    """When a token of ``new_confirmation_token`` was issued; None for any other token."""
    stamp, separator, _rest = (token or "").partition(".")
    if not separator:
        return None
    try:
        return datetime.fromtimestamp(int(stamp, 16), tz=UTC)
    except (ValueError, OverflowError, OSError):
        return None
