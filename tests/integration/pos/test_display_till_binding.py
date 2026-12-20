"""A till drives, and pairs, only the customer display of the terminal it signed in on.

In 1.9.1 any POS sign-in could relay cart and sale events to any terminal's
display, and make a pairing code for any terminal (deleting that till's own
code). Now the till's token must come from a POS sign-in made on that terminal
(device id ``pos-<terminal uuid>``), by staff the terminal is assigned to when it
has assigned staff, while the terminal is in use.
"""

import uuid

import pytest
from asgiref.sync import async_to_sync
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator

from pos_app.models import DisplayPairingCode
from pos_app.ws_routing import websocket_urlpatterns
from tests.factories import POSTerminalFactory, UserFactory
from tests.helpers import assert_pos_error, assert_pos_success
from tests.integration.pos.customer_display import (
    AUTH_FAILED,
    AUTHENTICATED,
    CART_UPDATE,
    DISPLAY_PAIRED,
    PAYMENT_PENDING,
    SALE_COMPLETE,
    authenticate_till,
    db,
    hang_up,
    merchant_app_sign_in,
    open_display,
    open_socket,
    open_till,
    pos_login,
    receive,
    request_pairing_code,
    sends_nothing,
    sign_in_on,
    try_code,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.pos,
    pytest.mark.usefixtures("display_channel_layer"),
]

# What a till that may not drive the display tries to show on it
SPOOFED_SALE = [
    {"type": "CART_UPDATE", "payload": {"items": [{"name": "Spoofed", "total": "0.01"}]}},
    {"type": "PAYMENT_PENDING", "payload": {"total": "0.01"}},
    {"type": "SALE_COMPLETE", "payload": {"total": "0.01"}},
]
# What the terminal's own till sends afterwards
OWN_TILL = {"type": "IDLE", "payload": {"from": "own till"}}


@pytest.fixture
def terminal(db):
    return POSTerminalFactory(name="Front counter")


@pytest.fixture
def other_terminal(db):
    return POSTerminalFactory(name="Back counter")


@pytest.fixture
def cashier(pos_staff_user):
    return pos_staff_user


@pytest.fixture
def second_cashier(pos_cashier_group):
    user = UserFactory(is_staff=True, email="second@pos.test")
    user.groups.add(pos_cashier_group)
    return user


@pytest.fixture
def own_till_token(cashier, terminal):
    return sign_in_on(cashier, terminal)


@pytest.fixture
def code(terminal):
    return DisplayPairingCode.create_for_terminal(terminal).code


def _what_the_display_shows(terminal, code, own_token, other_token):
    """A till holding ``other_token`` tries to drive the terminal's paired display, then
    the terminal's own till sends a message.

    Returns the answer the other till got, the first message the display shows, and
    whether the display shows anything after that. The display's queue is in order:
    had the other till's messages been relayed, they would come first.
    """

    async def scenario():
        display = await open_display(terminal, code)
        other = await open_socket(terminal.uuid)
        answer = await authenticate_till(other, other_token)
        for message in SPOOFED_SALE:
            await other.send_json_to(message)
        await sends_nothing(other)  # its messages are handled before the own till's
        own = await open_till(terminal, own_token)
        await own.send_json_to(OWN_TILL)
        first = await receive(display)
        nothing_else = await sends_nothing(display)
        await hang_up(display, other, own)
        return answer, first, nothing_else

    return async_to_sync(scenario)()


# -- The display socket -----------------------------------------------------------


def test_till_signed_in_on_the_terminal_drives_its_display(terminal, own_till_token, code):
    """A sale's cart, payment and completion reach the paired display in order."""

    async def scenario():
        till = await open_till(terminal, own_till_token.token)
        display = await open_display(terminal, code)
        for message in (CART_UPDATE, PAYMENT_PENDING, SALE_COMPLETE):
            await till.send_json_to(message)
        shown = [await receive(display) for _ in range(3)]
        await hang_up(till, display)
        return shown

    assert async_to_sync(scenario)() == [CART_UPDATE, PAYMENT_PENDING, SALE_COMPLETE]


def test_till_is_told_when_a_display_pairs(terminal, own_till_token, code):
    """The till hears DISPLAY_PAIRED, so it can send the new display its current state;
    the display and a connection that has not signed in as the till hear nothing of it."""

    async def scenario():
        till = await open_till(terminal, own_till_token.token)
        bystander = await open_socket(terminal.uuid)
        display = await open_display(terminal, code)
        heard = await receive(till)
        display_quiet = await sends_nothing(display)
        bystander_quiet = await sends_nothing(bystander)
        await hang_up(till, bystander, display)
        return heard, display_quiet, bystander_quiet

    heard, display_quiet, bystander_quiet = async_to_sync(scenario)()

    assert heard == DISPLAY_PAIRED
    assert display_quiet
    assert bystander_quiet


def test_till_signed_in_on_another_terminal_cannot_drive_this_display(
    terminal, other_terminal, cashier, second_cashier, own_till_token, code
):
    """Another terminal's till is refused, and its sale never reaches this display."""
    other_token = sign_in_on(second_cashier, other_terminal)

    answer, first, nothing_else = _what_the_display_shows(
        terminal, code, own_till_token.token, other_token.token
    )

    assert answer == AUTH_FAILED
    assert first == OWN_TILL
    assert nothing_else


def test_same_account_signed_in_on_another_terminal_cannot_drive_this_display(
    terminal, other_terminal, cashier, own_till_token, code
):
    """Staff may use both tills, but each till's sign-in drives only its own display."""
    other_token = sign_in_on(cashier, other_terminal)

    answer, first, nothing_else = _what_the_display_shows(
        terminal, code, own_till_token.token, other_token.token
    )

    assert answer == AUTH_FAILED
    assert first == OWN_TILL
    assert nothing_else


def test_pos_sign_in_made_without_a_terminal_cannot_drive_a_display(
    terminal, cashier, own_till_token, code
):
    """A sign-in recorded as pos-unknown drives no display."""
    unknown = sign_in_on(cashier, None)
    assert unknown.device_id == "pos-unknown"

    answer, first, nothing_else = _what_the_display_shows(
        terminal, code, own_till_token.token, unknown.token
    )

    assert answer == AUTH_FAILED
    assert first == OWN_TILL
    assert nothing_else


def test_merchant_app_sign_in_cannot_drive_a_display(terminal, own_till_token, code):
    """The owner's Merchant app token drives no display, though the owner may use the POS."""
    owner = UserFactory(is_staff=True, is_superuser=True)

    answer, first, nothing_else = _what_the_display_shows(
        terminal, code, own_till_token.token, merchant_app_sign_in(owner).token
    )

    assert answer == AUTH_FAILED
    assert first == OWN_TILL
    assert nothing_else


def test_cashier_not_assigned_to_the_terminal_cannot_drive_its_display(
    terminal, cashier, second_cashier, code
):
    """When a terminal has assigned staff, a till signed in by anyone else is refused."""
    terminal.assigned_users.add(cashier)
    unassigned_token = sign_in_on(second_cashier, terminal)

    answer, first, nothing_else = _what_the_display_shows(
        terminal, code, sign_in_on(cashier, terminal).token, unassigned_token.token
    )

    assert answer == AUTH_FAILED
    assert first == OWN_TILL
    assert nothing_else


def test_cashier_assigned_to_the_terminal_drives_its_display(
    terminal, cashier, second_cashier, code
):
    """An assigned cashier's till drives the display of a terminal with assigned staff."""
    terminal.assigned_users.add(cashier, second_cashier)
    token = sign_in_on(second_cashier, terminal)

    async def scenario():
        till = await open_till(terminal, token.token)
        display = await open_display(terminal, code)
        await till.send_json_to(CART_UPDATE)
        shown = await receive(display)
        await hang_up(till, display)
        return shown

    assert async_to_sync(scenario)() == CART_UPDATE


def test_till_cannot_drive_the_display_of_a_terminal_taken_out_of_use(
    terminal, own_till_token, code
):
    """A till that authenticates after its terminal was disabled is refused, and relays nothing."""

    def take_out_of_use():
        terminal.is_active = False
        terminal.save(update_fields=["is_active"])

    async def scenario():
        display = await open_display(terminal, code)
        till = await open_socket(terminal.uuid)
        await db(take_out_of_use)
        answer = await authenticate_till(till, own_till_token.token)
        await till.send_json_to(SALE_COMPLETE)
        display_quiet = await sends_nothing(display)
        await hang_up(display, till)
        return answer, display_quiet

    answer, display_quiet = async_to_sync(scenario)()

    assert answer == AUTH_FAILED
    assert display_quiet


def _turned_away(address):
    """Connect to a display socket address; return whether it was accepted and what came next.

    A socket that may not open is accepted and closed at once, so the browser sees its code
    (a close before accepting reaches a browser as 1006, like a dropped connection).
    """

    async def scenario():
        socket = WebsocketCommunicator(URLRouter(websocket_urlpatterns), address)
        connected, _ = await socket.connect()
        output = await socket.receive_output()
        await socket.disconnect()
        return connected, output

    return async_to_sync(scenario)()


CLOSED_NOT_IN_USE = {"type": "websocket.close", "code": 4004}


def test_display_socket_of_a_terminal_taken_out_of_use_refuses_connections(terminal):
    """Neither a till nor a display can use a disabled terminal's socket: it closes with 4004."""
    terminal.is_active = False
    terminal.save(update_fields=["is_active"])

    assert _turned_away(f"/ws/pos/display/{terminal.uuid}/") == (True, CLOSED_NOT_IN_USE)


def test_display_socket_of_an_unknown_terminal_closes_with_4004(db):
    assert _turned_away(f"/ws/pos/display/{uuid.uuid4()}/") == (True, CLOSED_NOT_IN_USE)


def test_display_socket_address_that_is_not_a_terminal_closes_with_4004(db):
    assert _turned_away("/ws/pos/display/abc-def/") == (True, CLOSED_NOT_IN_USE)


# -- Making a pairing code ----------------------------------------------------------


def test_till_gets_a_pairing_code_for_its_own_terminal(terminal, own_till_token):
    """The code is stored for the till's terminal and pairs that terminal's display."""
    data = assert_pos_success(request_pairing_code(own_till_token.token, terminal.uuid))

    assert DisplayPairingCode.objects.filter(
        terminal=terminal, code=data["code"], used_at__isnull=True
    ).exists()

    async def scenario():
        display = await open_socket(terminal.uuid)
        answer = await try_code(display, data["code"])
        await hang_up(display)
        return answer

    assert async_to_sync(scenario)() == AUTHENTICATED


def test_till_cannot_get_a_pairing_code_for_another_terminal(
    terminal, other_terminal, own_till_token
):
    """403 TERMINAL_NOT_AUTHORIZED; the other terminal's own code is kept and still pairs."""
    others_code = DisplayPairingCode.create_for_terminal(other_terminal)

    response = request_pairing_code(own_till_token.token, other_terminal.uuid)

    assert_pos_error(response, "TERMINAL_NOT_AUTHORIZED", 403)
    assert list(DisplayPairingCode.objects.filter(terminal=other_terminal)) == [others_code]
    assert not DisplayPairingCode.objects.filter(terminal=terminal).exists()

    async def scenario():
        display = await open_socket(other_terminal.uuid)
        answer = await try_code(display, others_code.code)
        await hang_up(display)
        return answer

    assert async_to_sync(scenario)() == AUTHENTICATED


@pytest.mark.parametrize(
    "header",
    ["not-a-terminal", "12345", "0" * 33, "'; DROP TABLE pos_app_posterminal; --"],
    ids=["words", "short-number", "too-long", "sql"],
)
def test_pairing_request_with_an_unreadable_terminal_header_is_refused(
    terminal, own_till_token, header
):
    """403, not a server error, and no code is made."""
    response = request_pairing_code(own_till_token.token, header)

    assert_pos_error(response, "TERMINAL_NOT_AUTHORIZED", 403)
    assert not DisplayPairingCode.objects.exists()


def test_pairing_request_without_a_terminal_header_is_a_bad_request(own_till_token):
    """400 MISSING_TERMINAL, as before."""
    response = request_pairing_code(own_till_token.token, "")

    assert_pos_error(response, "MISSING_TERMINAL", 400)


def test_pairing_request_for_a_terminal_taken_out_of_use_is_not_found(terminal, own_till_token):
    """404 TERMINAL_NOT_FOUND for the till's own terminal once disabled; no code is made."""
    terminal.is_active = False
    terminal.save(update_fields=["is_active"])

    response = request_pairing_code(own_till_token.token, terminal.uuid)

    assert_pos_error(response, "TERMINAL_NOT_FOUND", 404)
    assert not DisplayPairingCode.objects.exists()


def test_pairing_request_from_a_sign_in_without_a_terminal_is_refused(terminal, cashier):
    """A pos-unknown sign-in gets no code for any terminal."""
    response = request_pairing_code(sign_in_on(cashier, None).token, terminal.uuid)

    assert_pos_error(response, "TERMINAL_NOT_AUTHORIZED", 403)
    assert not DisplayPairingCode.objects.exists()


def test_pairing_request_from_a_merchant_app_sign_in_is_refused(terminal):
    """The owner's Merchant app token gets no code for a till's display."""
    owner = UserFactory(is_staff=True, is_superuser=True)

    response = request_pairing_code(merchant_app_sign_in(owner).token, terminal.uuid)

    assert_pos_error(response, "TERMINAL_NOT_AUTHORIZED", 403)
    assert not DisplayPairingCode.objects.exists()


def test_pairing_request_from_a_cashier_not_assigned_to_the_terminal_is_refused(
    terminal, cashier, second_cashier
):
    """A terminal with assigned staff gives codes only to their tills."""
    terminal.assigned_users.add(cashier)

    response = request_pairing_code(sign_in_on(second_cashier, terminal).token, terminal.uuid)

    assert_pos_error(response, "TERMINAL_NOT_AUTHORIZED", 403)
    assert not DisplayPairingCode.objects.exists()


# -- End to end ----------------------------------------------------------------------


def test_till_on_another_terminal_can_neither_drive_nor_pair_this_display(
    terminal, other_terminal, cashier, second_cashier
):
    """End to end: a cashier signed in at the back counter cannot show a sale on the front
    counter's display, nor get a code to watch it; the front counter's till carries on."""
    front = pos_login(cashier, terminal)["access_token"]
    back = pos_login(second_cashier, other_terminal)["access_token"]
    front_code = assert_pos_success(request_pairing_code(front, terminal.uuid))["code"]

    async def scenario():
        display = await open_display(terminal, front_code)

        intruder = await open_socket(terminal.uuid)
        answer = await authenticate_till(intruder, back)
        for message in SPOOFED_SALE:
            await intruder.send_json_to(message)
        await sends_nothing(intruder)

        pairing = await db(request_pairing_code, back, terminal.uuid)

        till = await open_till(terminal, front)
        await till.send_json_to(CART_UPDATE)
        first = await receive(display)
        nothing_else = await sends_nothing(display)
        await hang_up(display, intruder, till)
        return answer, pairing, first, nothing_else

    answer, pairing, first, nothing_else = async_to_sync(scenario)()

    assert answer == AUTH_FAILED
    assert first == CART_UPDATE
    assert nothing_else
    assert_pos_error(pairing, "TERMINAL_NOT_AUTHORIZED", 403)
    # The front counter's code was not replaced by one the back counter could see
    assert DisplayPairingCode.objects.filter(terminal=terminal).count() == 1
    assert DisplayPairingCode.objects.get(terminal=terminal).code == front_code
