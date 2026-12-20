"""Wrong PINs and cards at the till, counted per signed-in account.

Besides the 10 checks a minute that every PIN view allows, a till account may enter 30
wrong PINs or unknown cards an hour. Each check is counted before it runs and given back
only when the PIN or card was right, so a check that fails in any other way, even with an
error, still counts. A busy till that is unlocked all day is never held up by the hourly
limit, while a four-digit PIN can't be found within a day.
"""

import functools

from django.core.cache import cache
from rest_framework import status
from rest_framework.response import Response

WRONG_PINS_PER_HOUR = 30
WINDOW_SECONDS = 3600


def _key(user):
    return f"pos_wrong_pins:{user.pk}"


def count_pin_check(user):
    """Count a PIN or card check for this account; returns the count in this hour."""
    key = _key(user)
    cache.add(key, 0, WINDOW_SECONDS)
    try:
        return cache.incr(key)
    except ValueError:  # expired between the two calls
        cache.set(key, 1, WINDOW_SECONDS)
        return 1


def give_back_pin_check(user):
    """Take back a check that turned out right, or that was refused before it ran."""
    try:
        if cache.decr(_key(user)) < 0:
            cache.delete(_key(user))
    except ValueError:  # the hour is over
        pass


def _was_right(response):
    data = getattr(response, "data", None)
    return isinstance(data, dict) and (data.get("success") is True or data.get("valid") is True)


def _seconds_left(user):
    ttl = getattr(cache, "ttl", None)
    try:
        seconds = ttl(_key(user)) if ttl else None
    except Exception:
        return None
    return seconds if isinstance(seconds, int) and seconds > 0 else None


def limit_wrong_pins(view):
    """Refuse a PIN view once the account has entered too many wrong PINs, and count them.

    Goes directly above the view function, below ``@api_view`` and the class decorators.
    """

    @functools.wraps(view)
    def wrapper(request, *args, **kwargs):
        user = request.user
        if count_pin_check(user) > WRONG_PINS_PER_HOUR:
            give_back_pin_check(user)
            response = Response(
                {
                    "success": False,
                    "valid": False,
                    "error": {
                        "code": "TOO_MANY_ATTEMPTS",
                        "message": "Too many wrong PINs. Try again later.",
                    },
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
            seconds = _seconds_left(user)
            if seconds:
                response["Retry-After"] = str(seconds)
            return response
        response = view(request, *args, **kwargs)
        if _was_right(response):
            give_back_pin_check(user)
        return response

    return wrapper
