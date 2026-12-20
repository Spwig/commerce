"""A connection to a terminal's customer display socket that misbehaves is closed.

Before this release a connection could try till tokens and send messages without
end, and messages from a connection that had not signed in as the till were
dropped one by one. Now:

- the third failed till sign-in (AUTHENTICATE_TERMINAL) on a connection closes it
  (4003). The count is per connection, so someone guessing cannot lock the real
  till out;
- a connection that sends a message to relay before it has signed in as the till
  is closed at once (4003);
- a connection that sends more than 100 messages in 10 seconds is closed (4029);
- a connection is closed once: frames that arrive after the close are dropped, and
  nothing is sent to it after its close;
- a connection to a terminal that is unknown or out of use, or to an address that is
  not a terminal's, is accepted and closed at once (4004), so the browser sees why;
  what it sends after that is dropped.

The consumer times its message window with ``time.monotonic``; these tests hold
that clock still, or move it on, instead of sleeping.
"""

import uuid
from datetime import timedelta

import pytest
from asgiref.sync import async_to_sync
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.utils import timezone

from pos_app.models import DisplayPairingCode, POSTerminal
from pos_app.ws_routing import websocket_urlpatterns
from tests.factories import POSTerminalFactory
from tests.integration.pos.customer_display import (
    AUTH_FAILED,
    CART_UPDATE,
    CLOSED_TOO_MANY_ATTEMPTS,
    PAYMENT_PENDING,
    REPLY_TIMEOUT,
    SALE_COMPLETE,
    TERMINAL_AUTHENTICATED,
    authenticate_till,
    hang_up,
    merchant_app_sign_in,
    next_output,
    open_display,
    open_socket,
    open_till,
    receive,
    sends_nothing,
    sign_in_on,
    wrong_code,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.pos,
    pytest.mark.usefixtures("display_channel_layer"),
]

CLOSED_MISBEHAVING = {"type": "websocket.close", "code": 4003}
CLOSED_NOT_IN_USE = {"type": "websocket.close", "code": 4004}
CLOSED_TOO_MANY_MESSAGES = {"type": "websocket.close", "code": 4029}
MESSAGES_PER_WINDOW = 100
WINDOW_SECONDS = 10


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
    monkeypatch.setattr("pos_app.consumers.time", clock)
    return clock


@pytest.fixture
def terminal(db):
    return POSTerminalFactory()


@pytest.fixture
def till_token(pos_staff_user, terminal):
    return sign_in_on(pos_staff_user, terminal)


@pytest.fixture
def code(terminal):
    return DisplayPairingCode.create_for_terminal(terminal).code


async def _drain(socket, count):
    """The next ``count`` messages on ``socket``, cut short by a close or a silence."""
    messages = []
    for _ in range(count):
        message = await receive(socket)
        messages.append(message)
        if message is None or message["type"] == "websocket.close":
            break
    return messages


# -- Failed till sign-ins -----------------------------------------------------------------


def test_third_failed_till_sign_in_closes_the_connection(terminal):
    """Each failed sign-in is answered AUTH_FAILED; the third then closes the socket (4003)."""

    async def scenario():
        socket = await open_socket(terminal.uuid)
        answers = [await authenticate_till(socket, f"not-a-token-{n}") for n in range(3)]
        ending = await next_output(socket)
        await hang_up(socket)
        return answers, ending

    answers, ending = async_to_sync(scenario)()

    assert answers == [AUTH_FAILED] * 3
    assert ending == CLOSED_MISBEHAVING


def test_two_failed_till_sign_ins_leave_the_connection_free_to_sign_in(terminal, till_token, code):
    """A till that got its token wrong twice still signs in and drives its display."""

    async def scenario():
        display = await open_display(terminal, code)
        till = await open_socket(terminal.uuid)
        failed = [await authenticate_till(till, f"not-a-token-{n}") for n in range(2)]
        still_open = await sends_nothing(till)
        signed_in = await authenticate_till(till, till_token.token)
        await till.send_json_to(CART_UPDATE)
        shown = await receive(display)
        await hang_up(till, display)
        return failed, still_open, signed_in, shown

    failed, still_open, signed_in, shown = async_to_sync(scenario)()

    assert failed == [AUTH_FAILED] * 2
    assert still_open
    assert signed_in == TERMINAL_AUTHENTICATED
    assert shown == CART_UPDATE


def test_real_tokens_that_may_not_drive_this_display_count_as_failed_till_sign_ins(
    terminal, pos_staff_user
):
    """A Merchant app token, another terminal's till token and an expired till token are
    refused, and they count: the third closes the socket."""
    merchant_app = merchant_app_sign_in(pos_staff_user)
    other_till = sign_in_on(pos_staff_user, POSTerminalFactory())
    expired = sign_in_on(pos_staff_user, terminal)
    expired.expires_at = timezone.now() - timedelta(minutes=1)
    expired.save(update_fields=["expires_at"])

    async def scenario():
        socket = await open_socket(terminal.uuid)
        answers = [
            await authenticate_till(socket, token.token)
            for token in (merchant_app, other_till, expired)
        ]
        ending = await next_output(socket)
        await hang_up(socket)
        return answers, ending

    answers, ending = async_to_sync(scenario)()

    assert answers == [AUTH_FAILED] * 3
    assert ending == CLOSED_MISBEHAVING


def test_each_connection_gets_its_own_three_till_sign_ins(terminal, till_token, code):
    """Failed sign-ins on another connection do not count against the till's: someone
    guessing tokens cannot keep the real till from signing in."""

    async def scenario():
        display = await open_display(terminal, code)
        guesser = await open_socket(terminal.uuid)
        for n in range(3):
            await authenticate_till(guesser, f"not-a-token-{n}")
        guesser_ending = await next_output(guesser)

        till = await open_socket(terminal.uuid)
        failed = [await authenticate_till(till, f"typo-{n}") for n in range(2)]
        signed_in = await authenticate_till(till, till_token.token)
        await till.send_json_to(SALE_COMPLETE)
        shown = await receive(display)
        await hang_up(guesser, till, display)
        return guesser_ending, failed, signed_in, shown

    guesser_ending, failed, signed_in, shown = async_to_sync(scenario)()

    assert guesser_ending == CLOSED_MISBEHAVING
    assert failed == [AUTH_FAILED] * 2
    assert signed_in == TERMINAL_AUTHENTICATED
    assert shown == SALE_COMPLETE


# -- Relaying without having signed in as the till -----------------------------------------


def test_relay_before_signing_in_as_the_till_closes_the_connection(terminal, code):
    """A connection that only knows the terminal's address is closed (4003) at its first
    message to relay, and the display never shows it."""

    async def scenario():
        display = await open_display(terminal, code)
        socket = await open_socket(terminal.uuid)
        await socket.send_json_to(CART_UPDATE)
        ending = await next_output(socket)
        shown = await receive(display, timeout=0.5)
        await hang_up(socket, display)
        return ending, shown

    ending, shown = async_to_sync(scenario)()

    assert ending == CLOSED_MISBEHAVING
    assert shown is None


def test_relay_after_a_failed_till_sign_in_closes_the_connection(terminal, code):
    """The till sends its sign-in and the messages it queued at once; when the sign-in
    fails, the first queued message closes the socket and the display shows none of them."""

    async def scenario():
        display = await open_display(terminal, code)
        socket = await open_socket(terminal.uuid)
        await socket.send_json_to({"type": "AUTHENTICATE_TERMINAL", "token": "expired-token"})
        await socket.send_json_to(CART_UPDATE)
        await socket.send_json_to(PAYMENT_PENDING)
        answer = await receive(socket)
        ending = await next_output(socket)
        after = await next_output(socket, timeout=0.5)
        shown = await receive(display, timeout=0.5)
        await hang_up(socket, display)
        return answer, ending, after, shown

    answer, ending, after, shown = async_to_sync(scenario)()

    assert answer == AUTH_FAILED
    assert ending == CLOSED_MISBEHAVING
    assert after is None  # PAYMENT_PENDING, after the close, was dropped
    assert shown is None


def test_paired_display_that_sends_a_message_to_relay_is_closed(terminal, till_token, code):
    """A pairing code lets a display watch, not speak: its relay closes it (4003) and the
    till, still connected, gets nothing."""

    async def scenario():
        till = await open_till(terminal, till_token.token)
        display = await open_display(terminal, code, till=till)
        await display.send_json_to(SALE_COMPLETE)
        ending = await next_output(display)
        till_got = await next_output(till, timeout=0.5)
        await hang_up(till, display)
        return ending, till_got

    ending, till_got = async_to_sync(scenario)()

    assert ending == CLOSED_MISBEHAVING
    assert till_got is None


def test_paired_display_closed_for_misbehaving_is_sent_nothing_after_its_close(
    terminal, till_token, code
):
    async def scenario():
        till = await open_till(terminal, till_token.token)
        display = await open_display(terminal, code, till=till)
        for n in range(3):
            await authenticate_till(display, f"not-a-token-{n}")
        ending = await next_output(display)
        await till.send_json_to(CART_UPDATE)
        after = await next_output(display, timeout=0.5)
        await hang_up(till, display)
        return ending, after

    ending, after = async_to_sync(scenario)()

    assert ending == CLOSED_MISBEHAVING
    assert after is None


# -- Too many messages ---------------------------------------------------------------------


def test_till_may_send_a_hundred_messages_in_ten_seconds(terminal, till_token, code, clock):
    """Its sign-in and 99 cart updates make 100 messages: all are relayed and the till stays
    connected."""

    async def scenario():
        till = await open_till(terminal, till_token.token)  # message 1
        display = await open_display(terminal, code, till=till)
        for _ in range(MESSAGES_PER_WINDOW - 1):
            await till.send_json_to(CART_UPDATE)
        shown = await _drain(display, MESSAGES_PER_WINDOW - 1)
        till_open = await sends_nothing(till)
        await hang_up(till, display)
        return shown, till_open

    shown, till_open = async_to_sync(scenario)()

    assert shown == [CART_UPDATE] * (MESSAGES_PER_WINDOW - 1)
    assert till_open


def test_hundred_and_first_message_in_ten_seconds_closes_the_connection(
    terminal, till_token, code, clock
):
    """The 101st message closes the till's socket (4029) and is not relayed."""

    async def scenario():
        till = await open_till(terminal, till_token.token)
        display = await open_display(terminal, code, till=till)
        for _ in range(MESSAGES_PER_WINDOW - 1):
            await till.send_json_to(CART_UPDATE)
        shown = await _drain(display, MESSAGES_PER_WINDOW - 1)
        await till.send_json_to(SALE_COMPLETE)  # the 101st
        ending = await next_output(till)
        extra = await receive(display, timeout=0.5)
        await hang_up(till, display)
        return shown, ending, extra

    shown, ending, extra = async_to_sync(scenario)()

    assert shown == [CART_UPDATE] * (MESSAGES_PER_WINDOW - 1)
    assert ending == CLOSED_TOO_MANY_MESSAGES
    assert extra is None


def test_every_message_counts_towards_the_hundred_not_only_relays(terminal, till_token, clock):
    """A hundred sign-ins with a good token are answered; the 101st closes the socket, so a
    connection cannot keep the server's database busy with sign-ins either."""

    async def scenario():
        socket = await open_socket(terminal.uuid)
        answers = [
            await authenticate_till(socket, till_token.token) for _ in range(MESSAGES_PER_WINDOW)
        ]
        await socket.send_json_to({"type": "AUTHENTICATE_TERMINAL", "token": till_token.token})
        ending = await next_output(socket)
        await hang_up(socket)
        return answers, ending

    answers, ending = async_to_sync(scenario)()

    assert answers == [TERMINAL_AUTHENTICATED] * MESSAGES_PER_WINDOW
    assert ending == CLOSED_TOO_MANY_MESSAGES


def test_message_count_starts_again_after_ten_seconds(terminal, till_token, code, clock):
    """A hundred messages, ten seconds, then a hundred more: all are relayed."""

    async def scenario():
        till = await open_till(terminal, till_token.token)
        display = await open_display(terminal, code, till=till)
        for _ in range(MESSAGES_PER_WINDOW - 1):
            await till.send_json_to(CART_UPDATE)
        first = await _drain(display, MESSAGES_PER_WINDOW - 1)
        clock.advance(WINDOW_SECONDS)
        for _ in range(MESSAGES_PER_WINDOW):
            await till.send_json_to(PAYMENT_PENDING)
        second = await _drain(display, MESSAGES_PER_WINDOW)
        till_open = await sends_nothing(till)
        await hang_up(till, display)
        return first, second, till_open

    first, second, till_open = async_to_sync(scenario)()

    assert first == [CART_UPDATE] * (MESSAGES_PER_WINDOW - 1)
    assert second == [PAYMENT_PENDING] * MESSAGES_PER_WINDOW
    assert till_open


# -- Closed once -----------------------------------------------------------------------------


def test_frames_after_the_close_for_too_many_messages_are_dropped(
    terminal, till_token, code, clock
):
    """After the 4029 close nothing more comes back, not even a second close, and nothing more
    is relayed, even once the message window has passed."""

    async def scenario():
        till = await open_till(terminal, till_token.token)
        display = await open_display(terminal, code, till=till)
        for _ in range(MESSAGES_PER_WINDOW):  # the last one is the 101st
            await till.send_json_to(CART_UPDATE)
        await _drain(display, MESSAGES_PER_WINDOW - 1)
        ending = await next_output(till)
        clock.advance(WINDOW_SECONDS)
        await till.send_json_to({"type": "AUTHENTICATE_TERMINAL", "token": till_token.token})
        await till.send_json_to(SALE_COMPLETE)
        await till.send_json_to({"type": "AUTHENTICATE", "code": "000000"})
        till_after = await next_output(till, timeout=0.5)
        shown_after = await receive(display, timeout=0.5)
        await hang_up(till, display)
        return ending, till_after, shown_after

    ending, till_after, shown_after = async_to_sync(scenario)()

    assert ending == CLOSED_TOO_MANY_MESSAGES
    assert till_after is None
    assert shown_after is None


def test_connection_closed_for_failed_sign_ins_ignores_a_right_token_sent_after(
    terminal, till_token, code
):
    """After the 4003 close, a good token gets no answer and no second close, and does not
    make the connection a till: what it sends next is not relayed."""

    async def scenario():
        display = await open_display(terminal, code)
        socket = await open_socket(terminal.uuid)
        for n in range(3):
            await authenticate_till(socket, f"not-a-token-{n}")
        ending = await next_output(socket)
        await socket.send_json_to({"type": "AUTHENTICATE_TERMINAL", "token": till_token.token})
        await socket.send_json_to(CART_UPDATE)
        after = await next_output(socket, timeout=0.5)
        shown = await receive(display, timeout=0.5)
        await hang_up(socket, display)
        return ending, after, shown

    ending, after, shown = async_to_sync(scenario)()

    assert ending == CLOSED_MISBEHAVING
    assert after is None
    assert shown is None


def test_paired_display_closed_after_three_wrong_codes_is_sent_nothing_more(
    terminal, till_token, code
):
    """A paired display that then sends three wrong codes is closed (4029) and the till's next
    message is not sent to it."""

    async def scenario():
        till = await open_till(terminal, till_token.token)
        display = await open_display(terminal, code, till=till)
        for n in range(1, 4):
            await display.send_json_to({"type": "AUTHENTICATE", "code": wrong_code(code, n)})
        answers = [await receive(display) for _ in range(3)]
        ending = await next_output(display)
        await till.send_json_to(CART_UPDATE)
        after = await next_output(display, timeout=0.5)
        await hang_up(till, display)
        return answers, ending, after

    answers, ending, after = async_to_sync(scenario)()

    assert answers == [AUTH_FAILED] * 3
    assert ending == CLOSED_TOO_MANY_ATTEMPTS
    assert after is None


# -- Turned away -------------------------------------------------------------------------


async def _turned_away(address):
    """Connect to ``address``; return whether it was accepted, what came next, and the socket."""
    socket = WebsocketCommunicator(URLRouter(websocket_urlpatterns), address)
    connected, _ = await socket.connect(timeout=REPLY_TIMEOUT)
    return connected, await next_output(socket), socket


def test_connection_turned_away_from_a_terminal_out_of_use_cannot_pair_with_its_code(
    terminal, till_token, code
):
    """The terminal was taken out of use with its till's code still unused. A display that
    connects is told 4004; the code and a good till token sent after that get no answer, and
    the code stays unused."""
    POSTerminal.objects.filter(pk=terminal.pk).update(is_active=False)

    async def scenario():
        connected, ending, socket = await _turned_away(f"/ws/pos/display/{terminal.uuid}/")
        await socket.send_json_to({"type": "AUTHENTICATE", "code": code})
        await socket.send_json_to({"type": "AUTHENTICATE_TERMINAL", "token": till_token.token})
        after = await next_output(socket, timeout=0.5)
        await hang_up(socket)
        return connected, ending, after

    connected, ending, after = async_to_sync(scenario)()

    assert connected
    assert ending == CLOSED_NOT_IN_USE
    assert after is None
    assert DisplayPairingCode.objects.get(terminal=terminal, code=code).used_at is None


@pytest.mark.parametrize(
    "address",
    [f"/ws/pos/display/{uuid.UUID(int=1)}/", "/ws/pos/display/abc-def/"],
    ids=["unknown terminal", "not a terminal's address"],
)
def test_connection_turned_away_ignores_what_it_sends_after_its_close(db, address):
    """Accepted, closed with 4004, and then deaf: a pairing code, a till sign-in and a message
    to relay get no answer, and the connection ends cleanly."""

    async def scenario():
        connected, ending, socket = await _turned_away(address)
        await socket.send_json_to({"type": "AUTHENTICATE", "code": "123456"})
        await socket.send_json_to({"type": "AUTHENTICATE_TERMINAL", "token": "not-a-token"})
        await socket.send_json_to(CART_UPDATE)
        after = await next_output(socket, timeout=0.5)
        await hang_up(socket)  # raises if the connection broke on what it was sent
        return connected, ending, after

    connected, ending, after = async_to_sync(scenario)()

    assert connected
    assert ending == CLOSED_NOT_IN_USE
    assert after is None
