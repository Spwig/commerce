"""Wrong pairing codes for a till's customer display are counted, per terminal.

In 1.9.1 a display could try one six-digit code after another and was never
stopped: sixty wrong codes, and the right one still paired. Now the fifth wrong
code for a terminal closes the socket (4029) and pauses pairing there for a
minute: no code pairs a display, the right one included, until the pause is over
or the till shows a new code. The till's code is kept. A connection is also
closed (4029) after its third wrong code, so five wrong codes take two.
"""

import asyncio

import pytest
from asgiref.sync import async_to_sync

from pos_app.models import DisplayPairingCode
from tests.factories import POSTerminalFactory
from tests.integration.pos.customer_display import (
    AUTH_FAILED,
    AUTHENTICATED,
    CART_UPDATE,
    CLOSED_TOO_MANY_ATTEMPTS,
    TOO_MANY_ATTEMPTS,
    at_once,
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
    try_code,
    try_code_on_a_new_display,
    wrong_code,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.pos,
    pytest.mark.usefixtures("display_channel_layer"),
]


@pytest.fixture
def terminal(db):
    return POSTerminalFactory()


@pytest.fixture
def code(terminal):
    """The code the terminal's till is showing."""
    return DisplayPairingCode.create_for_terminal(terminal).code


def _unused_codes(terminal):
    return DisplayPairingCode.objects.filter(terminal=terminal, used_at__isnull=True)


async def _wrong_codes_on_one_socket(terminal, code, offsets):
    """Send wrong codes on one new socket; return the answers and how the socket ended."""
    socket = await open_socket(terminal.uuid)
    answers = [await try_code(socket, wrong_code(code, n)) for n in offsets]
    ending = await next_output(socket)
    await hang_up(socket)
    return answers, ending


async def _lock_out(terminal, code):
    """Send five wrong codes for ``terminal``, three on one socket and two on the next.

    Returns the five answers and how the second socket ended.
    """
    first, _ = await _wrong_codes_on_one_socket(terminal, code, range(1, 4))
    second, ending = await _wrong_codes_on_one_socket(terminal, code, range(4, 6))
    return first + second, ending


async def _four_wrong_codes_then(terminal, code, right_code):
    """Four wrong codes for ``terminal`` (three, then one on a new socket), then ``right_code``
    on that socket; return the wrong codes' answers and the right code's."""
    answers, _ = await _wrong_codes_on_one_socket(terminal, code, range(1, 4))
    socket = await open_socket(terminal.uuid)
    answers.append(await try_code(socket, wrong_code(code, 4)))
    paired = await try_code(socket, right_code)
    await hang_up(socket)
    return answers, paired


def test_two_wrong_codes_leave_the_display_free_to_enter_the_right_one(terminal, code):
    """Up to two wrong codes on a socket are just refused; the right code then pairs."""

    async def scenario():
        socket = await open_socket(terminal.uuid)
        answers = [await try_code(socket, wrong_code(code, n)) for n in range(1, 3)]
        still_open = await sends_nothing(socket)
        paired = await try_code(socket, code)
        await hang_up(socket)
        return answers, still_open, paired

    answers, still_open, paired = async_to_sync(scenario)()

    assert answers == [AUTH_FAILED] * 2
    assert still_open
    assert paired == AUTHENTICATED


def test_third_wrong_code_on_a_socket_closes_it(terminal, code):
    """The third wrong code is refused like the others, then the socket closes (4029)."""
    answers, ending = async_to_sync(_wrong_codes_on_one_socket)(terminal, code, range(1, 4))

    assert answers == [AUTH_FAILED] * 3
    assert ending == CLOSED_TOO_MANY_ATTEMPTS


def test_four_wrong_codes_for_a_terminal_leave_the_right_one_free_to_pair(terminal, code):
    """Four wrong codes, over two sockets, are just refused; the right code then pairs."""
    answers, paired = async_to_sync(_four_wrong_codes_then)(terminal, code, code)

    assert answers == [AUTH_FAILED] * 4
    assert paired == AUTHENTICATED


def test_fifth_wrong_code_is_refused_as_too_many_and_closes_the_socket(terminal, code):
    """The fifth wrong code gets AUTH_FAILED with reason too_many_attempts, then close 4029."""
    answers, ending = async_to_sync(_lock_out)(terminal, code)

    assert answers[:4] == [AUTH_FAILED] * 4
    assert answers[4] == TOO_MANY_ATTEMPTS
    assert ending == CLOSED_TOO_MANY_ATTEMPTS


def test_fifth_wrong_code_keeps_the_tills_code(terminal, code):
    """Guessing can pause pairing but never makes the code the till shows useless."""
    other = POSTerminalFactory()
    others_code = DisplayPairingCode.create_for_terminal(other)

    async_to_sync(_lock_out)(terminal, code)

    assert _unused_codes(terminal).filter(code=code).exists()
    assert _unused_codes(other).filter(pk=others_code.pk).exists()


def test_right_code_during_the_pause_does_not_pair(terminal, code):
    """While pairing is paused, even the code the till showed is refused, and nothing is
    claimed."""

    async def scenario():
        await _lock_out(terminal, code)
        socket = await open_socket(terminal.uuid)
        answer = await try_code(socket, code)
        ending = await next_output(socket)
        await hang_up(socket)
        return answer, ending

    answer, ending = async_to_sync(scenario)()

    assert answer == TOO_MANY_ATTEMPTS
    assert ending == CLOSED_TOO_MANY_ATTEMPTS
    assert not DisplayPairingCode.objects.filter(terminal=terminal, used_at__isnull=False).exists()


def test_right_code_pairs_once_the_pause_is_over(terminal, code, monkeypatch):
    """After the pause the count starts again: the code the till still shows pairs."""
    monkeypatch.setattr("pos_app.display_access.PAIRING_PAUSE_SECONDS", 1)

    async def scenario():
        await _lock_out(terminal, code)
        socket = await open_socket(terminal.uuid)
        during = await try_code(socket, code)
        await hang_up(socket)
        await asyncio.sleep(1.5)
        return during, await _four_wrong_codes_then(terminal, code, code)

    during, (answers, paired) = async_to_sync(scenario)()

    assert during == TOO_MANY_ATTEMPTS
    assert answers == [AUTH_FAILED] * 4
    assert paired == AUTHENTICATED


def test_wrong_codes_are_counted_across_connections(terminal, code):
    """Reconnecting after each guess does not start the count again."""

    async def scenario():
        answers = []
        for n in range(1, 6):
            socket = await open_socket(terminal.uuid)
            answers.append(await try_code(socket, wrong_code(code, n)))
            ending = await next_output(socket) if n == 5 else None
            await hang_up(socket)
        return answers, ending

    answers, ending = async_to_sync(scenario)()

    assert answers == [AUTH_FAILED] * 4 + [TOO_MANY_ATTEMPTS]
    assert ending == CLOSED_TOO_MANY_ATTEMPTS


def test_wrong_codes_are_counted_however_the_terminal_is_written_in_the_address(terminal, code):
    """The same terminal written five ways in the socket address shares one count."""
    hex_ = terminal.uuid.hex
    addresses = [
        str(terminal.uuid),
        hex_,
        "-".join(hex_[i : i + 4] for i in range(0, 32, 4)),
        f"{hex_[:1]}-{hex_[1:]}",
        "-".join(hex_[i : i + 8] for i in range(0, 32, 8)),
    ]

    async def scenario():
        answers = []
        for n, address in enumerate(addresses, start=1):
            socket = await open_socket(address)
            answers.append(await try_code(socket, wrong_code(code, n)))
            await hang_up(socket)
        return answers

    answers = async_to_sync(scenario)()

    assert answers == [AUTH_FAILED] * 4 + [TOO_MANY_ATTEMPTS]
    assert _unused_codes(terminal).filter(code=code).exists()


def test_wrong_codes_for_one_terminal_do_not_lock_out_another(terminal, code):
    """Another terminal locked out leaves this one's count where it was."""
    other = POSTerminalFactory()
    others_code = DisplayPairingCode.create_for_terminal(other).code

    async def scenario():
        await _lock_out(other, others_code)
        return await _four_wrong_codes_then(terminal, code, code)

    answers, paired = async_to_sync(scenario)()

    assert answers == [AUTH_FAILED] * 4
    assert paired == AUTHENTICATED


def test_a_new_code_from_the_till_starts_the_count_again(terminal, code):
    """During a pause, a new code from the till allows four wrong codes again and then pairs."""

    async def scenario():
        await _lock_out(terminal, code)
        fresh = (await db(DisplayPairingCode.create_for_terminal, terminal)).code
        return await _four_wrong_codes_then(terminal, fresh, fresh)

    answers, paired = async_to_sync(scenario)()

    assert answers == [AUTH_FAILED] * 4
    assert paired == AUTHENTICATED


def test_the_right_code_is_not_counted_as_a_wrong_one(terminal, code):
    """After a display pairs, it still takes five wrong codes, not four, to lock out."""

    async def scenario():
        display = await open_display(terminal, code)
        answers, ending = await _lock_out(terminal, code)
        await hang_up(display)
        return answers, ending

    answers, ending = async_to_sync(scenario)()

    assert answers == [AUTH_FAILED] * 4 + [TOO_MANY_ATTEMPTS]
    assert ending == CLOSED_TOO_MANY_ATTEMPTS


@pytest.mark.django_db(transaction=True)
def test_wrong_codes_sent_all_at_once_are_each_counted(terminal, code):
    """Ten guesses from ten displays at the same moment: only four are plain refusals."""
    guesses = [wrong_code(code, n) for n in range(1, 11)]

    answers = at_once(
        *[lambda guess=guess: try_code_on_a_new_display(terminal.uuid, guess) for guess in guesses]
    )

    assert answers.count(AUTH_FAILED) == 4
    assert answers.count(TOO_MANY_ATTEMPTS) == 6
    assert try_code_on_a_new_display(terminal.uuid, code) == TOO_MANY_ATTEMPTS


def test_guessing_codes_no_longer_pairs_a_display_but_the_till_can_pair_it_again(pos_staff_user):
    """End to end: sixty guesses, then the right code, pair nothing; the till's next code does.

    Every socket closes after its third wrong code or its first refusal as too many."""
    terminal = POSTerminalFactory()
    access_token = pos_login(pos_staff_user, terminal)["access_token"]
    response = request_pairing_code(access_token, terminal.uuid)
    assert response.status_code == 200, response.content
    code = response.json()["code"]

    async def scenario():
        answers, closes = [], []
        socket = await open_socket(terminal.uuid)
        wrong_on_socket = 0
        for n in range(1, 61):
            answer = await try_code(socket, wrong_code(code, n))
            answers.append(answer)
            wrong_on_socket += 1
            if answer == TOO_MANY_ATTEMPTS or wrong_on_socket == 3:
                closes.append(await next_output(socket))
                await hang_up(socket)
                socket = await open_socket(terminal.uuid)
                wrong_on_socket = 0
        right_code = await try_code(socket, code)
        await hang_up(socket)

        response = await db(request_pairing_code, access_token, terminal.uuid)
        assert response.status_code == 200, response.content
        till = await open_till(terminal, access_token)
        display = await open_display(terminal, response.json()["code"])
        await till.send_json_to(CART_UPDATE)
        shown = await receive(display)
        await hang_up(till, display)
        return answers, closes, right_code, shown

    answers, closes, right_code, shown = async_to_sync(scenario)()

    assert answers[:4] == [AUTH_FAILED] * 4
    assert answers[4:] == [TOO_MANY_ATTEMPTS] * 56
    assert closes == [CLOSED_TOO_MANY_ATTEMPTS] * 57  # after the third guess, then each refusal
    assert right_code == TOO_MANY_ATTEMPTS
    assert shown == CART_UPDATE
