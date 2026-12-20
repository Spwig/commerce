"""Who may drive a till's customer display, and who may watch it.

A till drives its display with the sign-in it made on that till. POS sign-in marks
each token with the terminal it was made on (``pos-<terminal uuid>``), so a token
drives the display of that terminal only, and only while the terminal is in use, the
account may use the POS on it, and the till is still signed in. A sign-in made
without a terminal, or in the Merchant app, drives no display. The display connection
checks this again while the till sends to it, so signing out, losing POS access or
taking the terminal out of use stops a display that is already showing.

A display watches with a short-lived pairing code. Wrong codes are counted per
terminal: after five, no code is accepted for that terminal for a minute, so a code
can't be found by trying them all. The till's code is kept, so someone guessing can
only hold up pairing, never make the till's code useless.
"""

import logging
import uuid

from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

PAIRING_ATTEMPTS = 5
# Wrong codes add up over this long (longer than a code lives, 5 minutes).
# Showing a new code starts the count again.
PAIRING_WINDOW_SECONDS = 15 * 60
# After the fifth wrong code, no code is accepted for this long
PAIRING_PAUSE_SECONDS = 60

PAIRED = "paired"
WRONG_CODE = "wrong_code"
TOO_MANY_ATTEMPTS = "too_many_attempts"

# Why a till may not drive a display
TERMINAL_GONE = "terminal_gone"
NOT_THIS_TILL = "not_this_till"  # the sign-in was made on another terminal, or on none
NOT_ASSIGNED = "not_assigned"
NO_POS_ACCESS = "no_pos_access"
SIGNED_OUT = "signed_out"


def _terminal_uuid(value):
    try:
        return uuid.UUID(str(value))
    except ValueError:
        return None


def display_group_name(terminal_uuid):
    """The channel group a terminal's till and displays meet in."""
    return f"pos_display_{_terminal_uuid(terminal_uuid)}"


def close_terminal_displays(terminal_uuid):
    """Have a terminal's till and displays check their rights now, once this transaction is
    committed, so they close at once when the terminal was taken out of use or deleted."""
    group = display_group_name(terminal_uuid)

    def send():
        from asgiref.sync import async_to_sync
        from channels.layers import get_channel_layer

        try:
            layer = get_channel_layer()
            if layer is not None:
                async_to_sync(layer.group_send)(group, {"type": "display.recheck"})
        except Exception:  # a terminal is saved whether or not its displays can be told
            logger.warning(
                "Could not tell the displays of terminal %s to check again",
                terminal_uuid,
                exc_info=True,
            )

    transaction.on_commit(send)


def _attempts_key(terminal_uuid):
    return f"pos_display_pairing_attempts:{terminal_uuid}"


def next_pairing_generation(terminal_uuid):
    """Number a terminal's display pairings in the order they happen, across processes.

    A terminal has one display. When two pair at nearly the same moment, each hears of
    the other; the number tells which paired last, so only the earlier one closes. The
    count never expires, since a display may stay paired for a day.
    """
    key = f"pos_display_pairing_generation:{_terminal_uuid(terminal_uuid)}"
    cache.add(key, 0, None)
    try:
        return cache.incr(key)
    except ValueError:  # gone between the two calls
        cache.set(key, 1, None)
        return 1


def forget_pairing_attempts(terminal_uuid):
    """Start the count of wrong pairing codes for a terminal again."""
    parsed = _terminal_uuid(terminal_uuid)
    if parsed is not None:
        cache.delete(_attempts_key(parsed))


def _count_pairing_attempt(key):
    cache.add(key, 0, PAIRING_WINDOW_SECONDS)
    try:
        return cache.incr(key)
    except ValueError:  # expired between the two calls
        cache.set(key, 1, PAIRING_WINDOW_SECONDS)
        return 1


def _give_back_pairing_attempt(key):
    try:
        if cache.decr(key) < 0:
            cache.delete(key)
    except ValueError:  # the window is over
        pass


def redeem_pairing_code(terminal_uuid, code):
    """Pair a customer display with a terminal's code, counting wrong codes per terminal.

    Each attempt is counted before the code is checked and given back only when it
    was right, so attempts sent all at once are counted too. The fifth wrong code
    pauses pairing for the terminal: for a minute no code is checked, the right one
    included, and then the count starts again. The till showing a new code also
    starts it again.
    """
    from pos_app.models import DisplayPairingCode

    parsed = _terminal_uuid(terminal_uuid)
    if parsed is None:
        return WRONG_CODE

    key = _attempts_key(parsed)
    attempt = _count_pairing_attempt(key)
    if attempt <= PAIRING_ATTEMPTS and isinstance(code, str) and code:
        if DisplayPairingCode.validate_code(parsed, code):
            _give_back_pairing_attempt(key)
            return PAIRED

    if attempt == PAIRING_ATTEMPTS:
        # The count, now at the limit, lasts for the pause and then starts again
        cache.touch(key, PAIRING_PAUSE_SECONDS)
    if attempt >= PAIRING_ATTEMPTS:
        return TOO_MANY_ATTEMPTS
    return WRONG_CODE


def till_terminal_uuid(device_id):
    """The terminal a POS sign-in was made on, from its token's device id, or None."""
    from admin_api.models import MobileAuthToken

    prefix = MobileAuthToken.POS_DEVICE_PREFIX
    if not isinstance(device_id, str) or not device_id.startswith(prefix):
        return None
    return _terminal_uuid(device_id[len(prefix) :])


def till_display_refusal(user, device_id, terminal_uuid):
    """Why a till signed in as ``user`` may not drive a terminal's display, or None if it may.

    The sign-in must have been made on that terminal, the terminal must be in use,
    the account must be active staff with POS access, the terminal must be one the
    account is assigned to (when it has assigned staff at all), and the till must
    still be signed in: its refresh token is neither revoked nor expired. The
    access token's own short life is left to the caller.
    """
    from admin_api.models import MobileAuthToken
    from pos_app.models import POSTerminal
    from staff_roles.services import can_access_pos

    wanted = _terminal_uuid(terminal_uuid)
    if wanted is None or till_terminal_uuid(device_id) != wanted:
        return NOT_THIS_TILL

    terminal = POSTerminal.objects.filter(uuid=wanted, is_active=True).first()
    if terminal is None:
        return TERMINAL_GONE

    if not (user.is_active and user.is_staff and can_access_pos(user)):
        return NO_POS_ACCESS

    assigned = terminal.assigned_users
    if assigned.exists() and not assigned.filter(pk=user.pk).exists():
        return NOT_ASSIGNED

    signed_in = MobileAuthToken.objects.filter(
        user=user,
        device_id=device_id,
        token_type="refresh",
        is_revoked=False,
        expires_at__gt=timezone.now(),
    ).exists()
    if not signed_in:
        return SIGNED_OUT

    return None
