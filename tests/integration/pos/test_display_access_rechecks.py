"""A till's right to drive its customer display is checked again while it is connected.

In 1.9.1 the till was checked once, when it authenticated; after that it could
relay to the display whatever happened to its sign-in, its account or its
terminal. Now the connection checks again (at most every five seconds) as the
till sends, and closes the till's socket with 4001 once the till has signed out,
its account has lost staff status or POS access or been unassigned, or its
terminal has been taken out of use. In that last case the terminal's displays
close too. The access token's own 30-minute life is not checked again, so a
display does not go dark in the middle of a shift.

The consumer times its checks with ``time.monotonic``; these tests move that
clock on instead of sleeping.
"""

from datetime import timedelta

import pytest
from asgiref.sync import async_to_sync
from django.utils import timezone

from admin_api.models import MobileAuthToken
from pos_app.models import DisplayPairingCode
from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache
from tests.factories import POSTerminalFactory, UserFactory
from tests.helpers import assert_pos_success
from tests.integration.pos.customer_display import (
    AUTH_FAILED,
    CART_UPDATE,
    CLOSED_NO_LONGER_ALLOWED,
    LOGOUT_URL,
    PAYMENT_PENDING,
    SALE_COMPLETE,
    authenticate_till,
    db,
    hang_up,
    next_output,
    open_display,
    open_socket,
    open_till,
    pos_login,
    receive,
    request_pairing_code,
    sends_nothing,
    sign_in_on,
    till_api,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.pos,
    pytest.mark.usefixtures("display_channel_layer"),
]

# The consumer re-checks at most every five seconds; a change shows within about that
JUST_OVER_THE_RECHECK_WINDOW = 6


class _Clock:
    """Stands in for the monotonic clock the display consumer times its checks with."""

    def __init__(self):
        self.now = 10_000.0

    def monotonic(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture
def clock(monkeypatch):
    clock = _Clock()
    # raising=False: a consumer that never re-checks has no clock, and should fail the
    # tests' assertions rather than this set-up
    monkeypatch.setattr("pos_app.consumers.time", clock, raising=False)
    return clock


@pytest.fixture
def terminal(db):
    return POSTerminalFactory()


@pytest.fixture
def cashier(pos_staff_user):
    return pos_staff_user


@pytest.fixture
def till_token(cashier, terminal):
    return sign_in_on(cashier, terminal)


@pytest.fixture
def code(terminal):
    return DisplayPairingCode.create_for_terminal(terminal).code


def _after(change, *, terminal, token, code, clock):
    """Pair a display, let the till drive it, make ``change``, wait out the check window
    and let the till send the payment and the sale.

    Returns what the till's socket got next (None: nothing), what the display got
    next (None: nothing), and the first message the display had shown.
    """

    async def scenario():
        till = await open_till(terminal, token.token)
        display = await open_display(terminal, code, till=till)
        await till.send_json_to(CART_UPDATE)
        before = await receive(display)

        await db(change)
        clock.advance(JUST_OVER_THE_RECHECK_WINDOW)
        await till.send_json_to(PAYMENT_PENDING)
        await till.send_json_to(SALE_COMPLETE)
        till_got = await next_output(till)
        display_got = await receive(display, timeout=0.5)
        await hang_up(till, display)
        return till_got, display_got, before

    return async_to_sync(scenario)()


def _assert_till_stopped(till_got, display_got, before):
    assert before == CART_UPDATE, "the till drove its display before the change"
    assert till_got == CLOSED_NO_LONGER_ALLOWED
    assert display_got is None


# -- Signing out ---------------------------------------------------------------------


def test_till_that_signs_out_stops_driving_its_display(terminal, till_token, code, clock):
    """Revoking the till's refresh token (signing out) stops it, though its access token lives."""

    def sign_out():
        MobileAuthToken.objects.get(device_id=till_token.device_id, token_type="refresh").revoke(
            reason="POS logout"
        )

    result = _after(sign_out, terminal=terminal, token=till_token, code=code, clock=clock)

    _assert_till_stopped(*result)
    till_token.refresh_from_db()
    assert till_token.is_valid  # it is the sign-in that ended, not this token


def test_till_whose_sign_in_has_run_out_stops_driving_its_display(
    terminal, till_token, code, clock
):
    """An expired refresh token means the till is no longer signed in."""

    def run_out():
        MobileAuthToken.objects.filter(device_id=till_token.device_id, token_type="refresh").update(
            expires_at=timezone.now() - timedelta(seconds=1)
        )

    _assert_till_stopped(
        *_after(run_out, terminal=terminal, token=till_token, code=code, clock=clock)
    )


def test_till_keeps_driving_its_display_after_its_access_token_expires(
    terminal, till_token, code, clock
):
    """Past the access token's 30 minutes, a till still signed in keeps relaying, check after
    check; signing out then stops it (so the checks did run)."""

    def expire_access_token():
        MobileAuthToken.objects.filter(pk=till_token.pk).update(
            expires_at=timezone.now() - timedelta(minutes=1)
        )

    def sign_out():
        MobileAuthToken.revoke_all_for_device(till_token.user, till_token.device_id)

    async def scenario():
        till = await open_till(terminal, till_token.token)
        display = await open_display(terminal, code, till=till)
        await db(expire_access_token)
        shown = []
        for message in (CART_UPDATE, PAYMENT_PENDING, SALE_COMPLETE):
            clock.advance(JUST_OVER_THE_RECHECK_WINDOW)
            await till.send_json_to(message)
            shown.append(await receive(display))
        till_open = await sends_nothing(till)

        await db(sign_out)
        clock.advance(JUST_OVER_THE_RECHECK_WINDOW)
        await till.send_json_to(CART_UPDATE)
        till_got = await next_output(till)
        display_got = await receive(display, timeout=0.5)
        await hang_up(till, display)
        return shown, till_open, till_got, display_got

    shown, till_open, till_got, display_got = async_to_sync(scenario)()

    assert shown == [CART_UPDATE, PAYMENT_PENDING, SALE_COMPLETE]
    assert till_open
    assert till_got == CLOSED_NO_LONGER_ALLOWED
    assert display_got is None


# -- The account -----------------------------------------------------------------------


def test_till_stops_driving_its_display_when_its_account_is_no_longer_staff(
    terminal, cashier, till_token, code, clock
):
    def no_longer_staff():
        type(cashier).objects.filter(pk=cashier.pk).update(is_staff=False)

    _assert_till_stopped(
        *_after(no_longer_staff, terminal=terminal, token=till_token, code=code, clock=clock)
    )


def test_till_stops_driving_its_display_when_its_account_is_deactivated(
    terminal, cashier, till_token, code, clock
):
    def deactivate():
        type(cashier).objects.filter(pk=cashier.pk).update(is_active=False)

    _assert_till_stopped(
        *_after(deactivate, terminal=terminal, token=till_token, code=code, clock=clock)
    )


def test_till_stops_driving_its_display_when_its_role_loses_pos_access(
    terminal, till_token, code, clock, pos_cashier_group
):
    """The merchant unticks POS access on the cashier's role."""

    def role_loses_pos_access():
        StaffRole.objects.filter(group=pos_cashier_group).update(can_access_pos=False)

    _assert_till_stopped(
        *_after(role_loses_pos_access, terminal=terminal, token=till_token, code=code, clock=clock)
    )


def test_till_stops_driving_its_display_when_its_account_leaves_its_pos_role(
    terminal, cashier, till_token, code, clock, pos_cashier_group
):
    """The merchant takes the cashier out of their role, as the staff roles page does."""

    def leave_role():
        pos_cashier_group.user_set.remove(cashier)
        invalidate_user_cache(cashier)

    _assert_till_stopped(
        *_after(leave_role, terminal=terminal, token=till_token, code=code, clock=clock)
    )


def test_till_stops_driving_its_display_when_its_account_is_unassigned_from_the_terminal(
    terminal, cashier, till_token, code, clock
):
    """The terminal keeps other assigned staff; this cashier is no longer one of them."""
    colleague = UserFactory(is_staff=True, is_superuser=True)
    terminal.assigned_users.add(cashier, colleague)

    def unassign():
        terminal.assigned_users.remove(cashier)

    _assert_till_stopped(
        *_after(unassign, terminal=terminal, token=till_token, code=code, clock=clock)
    )


def test_till_stops_driving_its_display_when_its_account_is_deleted(
    terminal, cashier, till_token, code, clock
):
    def delete_account():
        type(cashier).objects.filter(pk=cashier.pk).delete()

    _assert_till_stopped(
        *_after(delete_account, terminal=terminal, token=till_token, code=code, clock=clock)
    )


# -- The terminal ----------------------------------------------------------------------


def _till_and_display_after(change, *, terminal, token, code, clock):
    """Like ``_after``; returns what the till and the display got next.

    A terminal has one display: pairing a second one closes the first.
    """

    async def scenario():
        till = await open_till(terminal, token.token)
        display = await open_display(terminal, code, till=till)
        await till.send_json_to(CART_UPDATE)
        before = [await receive(display)]

        await db(change)
        clock.advance(JUST_OVER_THE_RECHECK_WINDOW)
        await till.send_json_to(SALE_COMPLETE)
        got = [await next_output(till), await receive(display)]
        await hang_up(till, display)
        return got, before

    return async_to_sync(scenario)()


def test_till_and_its_displays_close_when_the_terminal_is_taken_out_of_use(
    terminal, till_token, code, clock
):
    """The till's socket and its paired display close with 4001; the display never shows the
    sale."""

    def take_out_of_use():
        type(terminal).objects.filter(pk=terminal.pk).update(is_active=False)

    got, before = _till_and_display_after(
        take_out_of_use, terminal=terminal, token=till_token, code=code, clock=clock
    )

    assert before == [CART_UPDATE]
    assert got == [CLOSED_NO_LONGER_ALLOWED] * 2


def test_till_and_its_displays_close_when_the_terminal_is_deleted(
    terminal, till_token, code, clock
):
    def delete_terminal():
        type(terminal).objects.filter(pk=terminal.pk).delete()

    got, before = _till_and_display_after(
        delete_terminal, terminal=terminal, token=till_token, code=code, clock=clock
    )

    assert before == [CART_UPDATE]
    assert got == [CLOSED_NO_LONGER_ALLOWED] * 2


def test_display_stays_paired_when_its_till_signs_out(
    terminal, till_token, code, clock, pos_cashier_group
):
    """Only the till is cut off: the next cashier's till drives the display without re-pairing."""
    next_cashier = UserFactory(is_staff=True)
    next_cashier.groups.add(pos_cashier_group)
    next_token = sign_in_on(next_cashier, terminal)

    async def scenario():
        till = await open_till(terminal, till_token.token)
        display = await open_display(terminal, code, till=till)
        await db(MobileAuthToken.revoke_all_for_device, till_token.user, till_token.device_id)
        clock.advance(JUST_OVER_THE_RECHECK_WINDOW)
        await till.send_json_to(SALE_COMPLETE)
        till_got = await next_output(till)

        next_till = await open_till(terminal, next_token.token)
        await next_till.send_json_to(CART_UPDATE)
        shown = await receive(display)
        await hang_up(till, display, next_till)
        return till_got, shown

    till_got, shown = async_to_sync(scenario)()

    assert till_got == CLOSED_NO_LONGER_ALLOWED
    assert shown == CART_UPDATE  # not the signed-out till's sale


# -- End to end ------------------------------------------------------------------------


def test_cashier_who_signs_out_at_the_till_no_longer_drives_the_customer_display(
    cashier, pos_cashier_group, clock
):
    """End to end: a cashier signs in, pairs the display and rings up a cart, then signs out.
    Within the check window the till's socket closes, the sale it sends never shows, its old
    token cannot authenticate again, and the next cashier drives the same display."""
    terminal = POSTerminalFactory()
    signed_in = pos_login(cashier, terminal)
    access_token = signed_in["access_token"]
    code = assert_pos_success(request_pairing_code(access_token, terminal.uuid))["code"]
    next_cashier = UserFactory(is_staff=True, email="next@pos.test")
    next_cashier.groups.add(pos_cashier_group)

    async def scenario():
        till = await open_till(terminal, access_token)
        display = await open_display(terminal, code, till=till)
        await till.send_json_to(CART_UPDATE)
        before = await receive(display)

        logout = await db(till_api(access_token).post, LOGOUT_URL)
        clock.advance(JUST_OVER_THE_RECHECK_WINDOW)
        await till.send_json_to(SALE_COMPLETE)
        till_got = await next_output(till)
        await hang_up(till)

        reconnected = await open_socket(terminal.uuid)
        again = await authenticate_till(reconnected, access_token)
        await hang_up(reconnected)

        next_access = (await db(pos_login, next_cashier, terminal))["access_token"]
        next_till = await open_till(terminal, next_access)
        await next_till.send_json_to(PAYMENT_PENDING)
        shown = await receive(display)
        await hang_up(display, next_till)
        return before, logout, till_got, again, shown

    before, logout, till_got, again, shown = async_to_sync(scenario)()

    assert before == CART_UPDATE
    assert logout.status_code == 200, logout.content
    assert till_got == CLOSED_NO_LONGER_ALLOWED
    assert again == AUTH_FAILED
    assert shown == PAYMENT_PENDING  # the signed-out till's SALE_COMPLETE never showed
