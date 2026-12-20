"""A customer display closes when its terminal goes, when another display pairs, or after a day.

Before this release a paired display stayed paired for as long as its connection
lasted. Taking its terminal out of use closed it only when the till next sent it
something, and pairing another display left the first one watching. Now:

- taking a terminal out of use, or deleting it, closes its till's and display's
  connections (4001) as soon as the change is committed, whether or not the till
  sends anything;
- a terminal has one customer display: pairing a display closes the one paired
  before it (4001), and the till signed in on the terminal is told (DISPLAY_PAIRED);
- a display stays paired for a day at most, then closes (4001) and has to be
  paired again. The day's timer stops when the display disconnects.

The terminal's till and display are told only once the change is committed, so
these tests run the commit's callbacks themselves
(``django_capture_on_commit_callbacks``) or commit for real (``transaction=True``).
The consumer's clock is held still, so nothing closes because a re-check fell due.
"""

import asyncio

import pytest
from asgiref.sync import async_to_sync
from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import Client
from django.urls import reverse

from admin_api.models import MobileAuthToken
from pos_app.models import DisplayPairingCode, POSTerminal
from tests.factories import POSTerminalFactory
from tests.integration.pos.customer_display import (
    AUTH_FAILED,
    AUTHENTICATED,
    CART_UPDATE,
    CLOSED_NO_LONGER_ALLOWED,
    DISPLAY_PAIRED,
    PAYMENT_PENDING,
    SALE_COMPLETE,
    authenticate_till,
    db,
    hang_up,
    next_output,
    open_display,
    open_socket,
    open_till,
    receive,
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

DAY = 24 * 60 * 60
MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


class _Clock:
    """Stands in for the monotonic clock the display consumer times its re-checks with."""

    def __init__(self):
        self.now = 10_000.0

    def monotonic(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class _Timers:
    """Stands in for ``asyncio`` in the display consumer: its sleeps wait for this clock,
    which the test moves on, and the tasks it starts are kept so the test can see them."""

    def __init__(self):
        self.now = 0.0
        self.sleeping = []  # (wake-up time, future) for each sleep
        self.tasks = []

    def __getattr__(self, name):
        return getattr(asyncio, name)

    async def sleep(self, seconds, result=None):
        future = asyncio.get_running_loop().create_future()
        self.sleeping.append((self.now + seconds, future))
        await future
        return result

    def ensure_future(self, coroutine_or_future, **kwargs):
        task = asyncio.ensure_future(coroutine_or_future, **kwargs)
        self.tasks.append(task)
        return task

    async def advance(self, seconds):
        """Move the clock on and let every sleep that has run its course wake up."""
        self.now += seconds
        for wake_at, future in self.sleeping:
            if wake_at <= self.now and not future.done():
                future.set_result(None)
        for _ in range(5):
            await asyncio.sleep(0)


@pytest.fixture
def clock(monkeypatch):
    clock = _Clock()
    monkeypatch.setattr("pos_app.consumers.time", clock)
    return clock


@pytest.fixture
def timers(monkeypatch):
    timers = _Timers()
    # raising=False: a consumer with no day timer has no asyncio, and should fail the
    # tests' assertions rather than this set-up
    monkeypatch.setattr("pos_app.consumers.asyncio", timers, raising=False)
    return timers


@pytest.fixture
def terminal(warehouse):
    """A terminal in a store location, so the admin's form accepts it as it is."""
    return POSTerminalFactory(warehouse=warehouse)


@pytest.fixture
def till_token(pos_staff_user, terminal):
    return sign_in_on(pos_staff_user, terminal)


@pytest.fixture
def code(terminal):
    return DisplayPairingCode.create_for_terminal(terminal).code


@pytest.fixture
def merchant(db):
    return get_user_model().objects.create_superuser(
        "terminal-owner", "terminal-owner@staff.test.invalid", "not-a-real-password"
    )


def _new_code(terminal):
    """The till shows a new pairing code."""
    return db(lambda: DisplayPairingCode.create_for_terminal(terminal).code)


async def _till_driving_its_display(terminal, till_token, code):
    """A till and its paired display, the display showing the till's cart."""
    till = await open_till(terminal, till_token.token)
    display = await open_display(terminal, code, till=till)
    await till.send_json_to(CART_UPDATE)
    shown = await receive(display)
    assert shown == CART_UPDATE, shown
    return till, display


def _form_errors(response):
    """The admin form's errors, for a save that did not go through."""
    context = response.context or {}
    adminform = context.get("adminform")
    return adminform.form.errors if adminform is not None else response.status_code


def _committed(change, capture):
    """``change``, then the callbacks it left for the commit, run as a commit runs them."""

    def run():
        with capture(execute=True):
            change()

    return run


def _after_committed(change, *, terminal, till_token, code, capture):
    """What the till's and the display's sockets got next after ``change`` was committed."""

    async def scenario():
        till, display = await _till_driving_its_display(terminal, till_token, code)
        await db(_committed(change, capture))
        got = [await next_output(till), await next_output(display)]
        await hang_up(till, display)
        return got

    return async_to_sync(scenario)()


# -- The terminal taken out of use or deleted ----------------------------------------------


def test_taking_the_terminal_out_of_use_closes_its_till_and_display_at_once(
    terminal, till_token, code, clock, django_capture_on_commit_callbacks
):
    """No time passes and the till sends nothing: the save alone closes both."""

    def take_out_of_use():
        terminal.is_active = False
        terminal.save()

    got = _after_committed(
        take_out_of_use,
        terminal=terminal,
        till_token=till_token,
        code=code,
        capture=django_capture_on_commit_callbacks,
    )

    assert got == [CLOSED_NO_LONGER_ALLOWED] * 2


def test_deleting_the_terminal_closes_its_till_and_display_at_once(
    terminal, till_token, code, clock, django_capture_on_commit_callbacks
):
    got = _after_committed(
        terminal.delete,
        terminal=terminal,
        till_token=till_token,
        code=code,
        capture=django_capture_on_commit_callbacks,
    )

    assert got == [CLOSED_NO_LONGER_ALLOWED] * 2


def test_till_and_display_are_closed_only_once_the_change_is_committed(
    terminal, till_token, code, clock, django_capture_on_commit_callbacks
):
    """Until the commit, the till and the display are left alone (on another server worker
    they could not see the change yet); the commit then closes both."""
    commit_callbacks = []

    def take_out_of_use_uncommitted():
        with django_capture_on_commit_callbacks() as callbacks:
            terminal.is_active = False
            terminal.save()
        commit_callbacks.extend(callbacks)

    def commit():
        for callback in commit_callbacks:
            callback()

    async def scenario():
        till, display = await _till_driving_its_display(terminal, till_token, code)
        await db(take_out_of_use_uncommitted)
        before_commit = [await sends_nothing(till), await sends_nothing(display)]
        await db(commit)
        after_commit = [await next_output(till), await next_output(display)]
        await hang_up(till, display)
        return before_commit, after_commit

    before_commit, after_commit = async_to_sync(scenario)()

    assert before_commit == [True, True]
    assert after_commit == [CLOSED_NO_LONGER_ALLOWED] * 2


class _UndoTheChange(Exception):
    pass


def test_taking_the_terminal_out_of_use_and_rolling_back_leaves_till_and_display_open(
    terminal, till_token, code, clock, django_capture_on_commit_callbacks
):
    """A change that is rolled back closes nothing, and the till goes on driving the display
    after its next check of the terminal."""

    def take_out_of_use_then_roll_back():
        with django_capture_on_commit_callbacks(execute=True):
            try:
                with transaction.atomic():
                    rolled_back = POSTerminal.objects.get(pk=terminal.pk)
                    rolled_back.is_active = False
                    rolled_back.save()
                    raise _UndoTheChange
            except _UndoTheChange:
                pass

    async def scenario():
        till, display = await _till_driving_its_display(terminal, till_token, code)
        await db(take_out_of_use_then_roll_back)
        quiet = [await sends_nothing(till), await sends_nothing(display)]
        clock.advance(6)  # past the re-check window: the till checks the terminal again
        await till.send_json_to(SALE_COMPLETE)
        shown = await receive(display)
        await hang_up(till, display)
        return quiet, shown

    quiet, shown = async_to_sync(scenario)()

    assert quiet == [True, True]
    assert shown == SALE_COMPLETE
    assert POSTerminal.objects.get(pk=terminal.pk).is_active


def test_saving_a_terminal_that_stays_in_use_leaves_its_till_and_display_open(
    terminal, till_token, code, clock, django_capture_on_commit_callbacks
):
    def rename():
        terminal.name = "Front counter"
        terminal.save()

    async def scenario():
        till, display = await _till_driving_its_display(terminal, till_token, code)
        await db(_committed(rename, django_capture_on_commit_callbacks))
        quiet = [await sends_nothing(till), await sends_nothing(display)]
        await till.send_json_to(PAYMENT_PENDING)
        shown = await receive(display)
        await hang_up(till, display)
        return quiet, shown

    quiet, shown = async_to_sync(scenario)()

    assert quiet == [True, True]
    assert shown == PAYMENT_PENDING


def test_taking_one_terminal_out_of_use_leaves_another_terminals_display_open(
    terminal, till_token, code, clock, pos_staff_user, django_capture_on_commit_callbacks
):
    other = POSTerminalFactory()
    others_token = sign_in_on(pos_staff_user, other)
    others_code = DisplayPairingCode.create_for_terminal(other).code

    def take_out_of_use():
        terminal.is_active = False
        terminal.save()

    async def scenario():
        till, display = await _till_driving_its_display(terminal, till_token, code)
        other_till, other_display = await _till_driving_its_display(
            other, others_token, others_code
        )
        await db(_committed(take_out_of_use, django_capture_on_commit_callbacks))
        closed = [await next_output(till), await next_output(display)]
        others_quiet = [await sends_nothing(other_till), await sends_nothing(other_display)]
        await other_till.send_json_to(SALE_COMPLETE)
        others_shown = await receive(other_display)
        await hang_up(till, display, other_till, other_display)
        return closed, others_quiet, others_shown

    closed, others_quiet, others_shown = async_to_sync(scenario)()

    assert closed == [CLOSED_NO_LONGER_ALLOWED] * 2
    assert others_quiet == [True, True]
    assert others_shown == SALE_COMPLETE


@pytest.mark.django_db(transaction=True)
def test_terminal_taken_out_of_use_and_committed_closes_its_till_and_display(
    terminal, till_token, code, clock
):
    """A real commit, with no test help: the change is saved outside any transaction."""

    def take_out_of_use():
        saved = POSTerminal.objects.get(pk=terminal.pk)
        saved.is_active = False
        saved.save()

    async def scenario():
        till, display = await _till_driving_its_display(terminal, till_token, code)
        await db(take_out_of_use)
        got = [await next_output(till), await next_output(display)]
        await hang_up(till, display)
        return got

    assert async_to_sync(scenario)() == [CLOSED_NO_LONGER_ALLOWED] * 2


def test_merchant_taking_a_terminal_out_of_use_in_the_admin_closes_its_till_and_display(
    terminal, till_token, code, clock, merchant, django_capture_on_commit_callbacks
):
    """End to end: the merchant unticks Active on the terminal's page and saves."""
    url = reverse("admin:pos_app_posterminal_change", args=[terminal.pk])
    form = {
        "name": terminal.name,
        "warehouse": terminal.warehouse_id,
        "currency": terminal.currency,
        "pairing_code": terminal.pairing_code or "",
        "hardware_config": "{}",
        "order_sync_days": terminal.order_sync_days,
        "order_sync_limit": terminal.order_sync_limit,
        "_save": "Save",
        # "is_active" left out: the box is unticked
    }
    responses = []

    def save_in_admin():
        client = Client()
        client.force_login(merchant, backend=MODEL_BACKEND)
        responses.append(client.post(url, form))

    got = _after_committed(
        save_in_admin,
        terminal=terminal,
        till_token=till_token,
        code=code,
        capture=django_capture_on_commit_callbacks,
    )

    assert responses[0].status_code == 302, _form_errors(responses[0])
    assert not POSTerminal.objects.get(pk=terminal.pk).is_active
    assert got == [CLOSED_NO_LONGER_ALLOWED] * 2


def test_merchant_deleting_terminals_from_the_admin_list_closes_their_till_and_display(
    terminal, till_token, code, clock, merchant, django_capture_on_commit_callbacks
):
    """The list's "Delete selected" deletes terminals as a batch; each one's till and display
    still close."""
    url = reverse("admin:pos_app_posterminal_changelist")
    responses = []

    def delete_in_admin():
        client = Client()
        client.force_login(merchant, backend=MODEL_BACKEND)
        responses.append(
            client.post(
                url,
                {"action": "delete_selected", "_selected_action": [terminal.pk], "post": "yes"},
            )
        )

    got = _after_committed(
        delete_in_admin,
        terminal=terminal,
        till_token=till_token,
        code=code,
        capture=django_capture_on_commit_callbacks,
    )

    assert responses[0].status_code == 302, responses[0].content[:2000]
    assert not POSTerminal.objects.filter(pk=terminal.pk).exists()
    assert got == [CLOSED_NO_LONGER_ALLOWED] * 2


def test_terminal_is_saved_even_when_its_displays_cannot_be_told(
    terminal, monkeypatch, caplog, django_capture_on_commit_callbacks
):
    """With the channel layer down, taking a terminal out of use still works; the displays
    then close at their next check, and a warning is logged."""

    class _LayerDown:
        async def group_send(self, group, message):
            raise ConnectionError("channel layer unavailable")

    monkeypatch.setattr("channels.layers.get_channel_layer", lambda *args, **kwargs: _LayerDown())

    with django_capture_on_commit_callbacks(execute=True):
        terminal.is_active = False
        terminal.save()

    assert not POSTerminal.objects.get(pk=terminal.pk).is_active
    assert "Could not tell the displays of terminal" in caplog.text


# -- One display per terminal ----------------------------------------------------------------


def test_pairing_a_second_display_closes_the_first(terminal, till_token, code, clock):
    """The first display closes (4001) and shows nothing more; the till drives the new one."""

    async def scenario():
        till, first = await _till_driving_its_display(terminal, till_token, code)
        second = await open_display(terminal, await _new_code(terminal), till=till)
        first_got = await next_output(first)
        till_open = await sends_nothing(till)
        await till.send_json_to(SALE_COMPLETE)
        second_shown = await receive(second)
        first_after = await next_output(first, timeout=0.5)
        await hang_up(till, first, second)
        return first_got, till_open, second_shown, first_after

    first_got, till_open, second_shown, first_after = async_to_sync(scenario)()

    assert first_got == CLOSED_NO_LONGER_ALLOWED
    assert till_open
    assert second_shown == SALE_COMPLETE
    assert first_after is None


def _late_news_of_a_pairing(terminal, generation):
    """Deliver a display.paired event to the terminal's group, as a pairing on another
    server process whose news arrives late."""
    from channels.layers import get_channel_layer

    from pos_app.display_access import display_group_name

    return get_channel_layer().group_send(
        display_group_name(terminal.uuid),
        {"type": "display.paired", "display": "a-display-elsewhere", "generation": generation},
    )


def test_two_displays_paired_back_to_back_leave_the_later_one_paired(
    terminal, till_token, code, clock
):
    """Two displays pair one after the other, each before it has heard of the other; the
    news of the first reaches the second only once both are paired. The first closes and
    the second, which paired later, stays paired and shows the till's sale."""

    async def scenario():
        till = await open_till(terminal, till_token.token)
        first = await open_display(terminal, code, till=till)
        second = await open_display(terminal, await _new_code(terminal), till=till)
        first_got = await next_output(first)
        await _late_news_of_a_pairing(terminal, generation=1)  # the first's, arriving late
        second_open = await sends_nothing(second)
        till_heard = await receive(till)  # the late news reaches the till as well
        await till.send_json_to(SALE_COMPLETE)
        shown = await receive(second)
        await hang_up(till, first, second)
        return first_got, second_open, till_heard, shown

    first_got, second_open, till_heard, shown = async_to_sync(scenario)()

    assert first_got == CLOSED_NO_LONGER_ALLOWED
    assert second_open
    assert till_heard == DISPLAY_PAIRED
    assert shown == SALE_COMPLETE


def test_news_of_a_later_pairing_closes_the_display(terminal, till_token, code, clock):
    """A pairing numbered after this display's closes it (4001), whenever its news arrives."""

    async def scenario():
        till, display = await _till_driving_its_display(terminal, till_token, code)
        await _late_news_of_a_pairing(terminal, generation=2)
        display_got = await next_output(display)
        await hang_up(till, display)
        return display_got

    assert async_to_sync(scenario)() == CLOSED_NO_LONGER_ALLOWED


def test_connection_not_yet_paired_stays_open_when_a_display_pairs_and_may_pair_after(
    terminal, till_token, code, clock
):
    """A display still entering its code is not closed by another display pairing; when it
    pairs in turn, the other one closes and the till is told."""

    async def scenario():
        waiting = await open_socket(terminal.uuid)
        till, display = await _till_driving_its_display(terminal, till_token, code)
        waiting_open = await sends_nothing(waiting)
        paired = await try_code(waiting, await _new_code(terminal))
        display_got = await next_output(display)
        till_heard = await receive(till)
        await till.send_json_to(SALE_COMPLETE)
        shown = await receive(waiting)
        await hang_up(till, display, waiting)
        return waiting_open, paired, display_got, till_heard, shown

    waiting_open, paired, display_got, till_heard, shown = async_to_sync(scenario)()

    assert waiting_open
    assert paired == AUTHENTICATED
    assert display_got == CLOSED_NO_LONGER_ALLOWED
    assert till_heard == DISPLAY_PAIRED
    assert shown == SALE_COMPLETE


def test_pairing_a_display_on_another_terminal_leaves_this_display_paired(
    terminal, till_token, code, clock
):
    """One display per terminal, not per store: this terminal's display stays paired and its
    till is not told of the other terminal's display."""
    other = POSTerminalFactory()
    others_code = DisplayPairingCode.create_for_terminal(other).code

    async def scenario():
        till, display = await _till_driving_its_display(terminal, till_token, code)
        others_display = await open_display(other, others_code)
        display_open = await sends_nothing(display)
        till_quiet = await sends_nothing(till)
        await till.send_json_to(SALE_COMPLETE)
        shown = await receive(display)
        await hang_up(till, display, others_display)
        return display_open, till_quiet, shown

    display_open, till_quiet, shown = async_to_sync(scenario)()

    assert display_open
    assert till_quiet
    assert shown == SALE_COMPLETE


# -- The till told when a display pairs -------------------------------------------------------

CLOSED_TOO_MANY_MESSAGES = {"type": "websocket.close", "code": 4029}


def test_connection_whose_till_sign_in_failed_is_not_told_when_a_display_pairs(
    terminal, code, clock
):
    """Only a connection signed in as the till hears DISPLAY_PAIRED."""

    async def scenario():
        socket = await open_socket(terminal.uuid)
        failed = [await authenticate_till(socket, f"not-a-token-{n}") for n in range(2)]
        display = await open_display(terminal, code)
        quiet = await sends_nothing(socket)
        await hang_up(socket, display)
        return failed, quiet

    failed, quiet = async_to_sync(scenario)()

    assert failed == [AUTH_FAILED] * 2
    assert quiet


def test_till_closed_for_too_many_messages_is_not_told_when_a_display_pairs(
    terminal, till_token, code, clock
):
    """A till's connection closed for sending too much is sent nothing after its close, not
    even the notice of a display pairing."""

    async def scenario():
        till = await open_till(terminal, till_token.token)  # message 1
        for _ in range(100):  # the last one is the 101st
            await till.send_json_to(CART_UPDATE)
        ending = await next_output(till)
        display = await open_display(terminal, code)
        after = await next_output(till, timeout=0.5)
        await hang_up(till, display)
        return ending, after

    ending, after = async_to_sync(scenario)()

    assert ending == CLOSED_TOO_MANY_MESSAGES
    assert after is None


def _sign_out(till_token):
    MobileAuthToken.revoke_all_for_device(till_token.user, till_token.device_id)


def test_till_that_has_signed_out_is_not_told_when_a_display_pairs(
    terminal, till_token, code, clock
):
    async def scenario():
        till = await open_till(terminal, till_token.token)
        await db(_sign_out, till_token)
        clock.advance(6)  # past the re-check window
        display = await open_display(terminal, code)
        till_got = await next_output(till, timeout=0.5)
        await hang_up(till, display)
        return till_got

    till_got = async_to_sync(scenario)()

    assert till_got in (None, CLOSED_NO_LONGER_ALLOWED)


def test_till_that_has_signed_out_cannot_answer_a_new_display_with_its_sale(
    terminal, till_token, code, clock
):
    """Whatever the till is told, the sale it sends the new display after signing out is not
    shown: its connection closes (4001)."""

    async def scenario():
        till = await open_till(terminal, till_token.token)
        await db(_sign_out, till_token)
        clock.advance(6)  # past the re-check window
        display = await open_display(terminal, code)
        await till.send_json_to(CART_UPDATE)
        till_got = []
        for _ in range(3):  # perhaps the notice, then the close
            till_got.append(await receive(till))
            if till_got[-1] in (None, CLOSED_NO_LONGER_ALLOWED):
                break
        shown = await receive(display, timeout=0.5)
        await hang_up(till, display)
        return till_got, shown

    till_got, shown = async_to_sync(scenario)()

    assert till_got[-1] == CLOSED_NO_LONGER_ALLOWED
    assert shown is None


# -- A day at most -----------------------------------------------------------------------------


def test_display_closes_once_it_has_been_paired_for_a_day(
    terminal, till_token, code, clock, timers
):
    """A second short of a day the display still shows the till's sale; at a day it closes
    (4001) and is sent nothing more. The till stays connected."""

    async def scenario():
        till, display = await _till_driving_its_display(terminal, till_token, code)
        await timers.advance(DAY - 1)
        await till.send_json_to(PAYMENT_PENDING)
        shown_before = await receive(display)
        await timers.advance(1)
        display_got = await next_output(display)
        till_open = await sends_nothing(till)
        await till.send_json_to(SALE_COMPLETE)
        display_after = await next_output(display, timeout=0.5)
        await hang_up(till, display)
        return shown_before, display_got, till_open, display_after

    shown_before, display_got, till_open, display_after = async_to_sync(scenario)()

    assert shown_before == PAYMENT_PENDING
    assert display_got == CLOSED_NO_LONGER_ALLOWED
    assert till_open
    assert display_after is None


def test_displays_day_runs_from_when_it_paired_not_from_when_it_connected(
    terminal, till_token, code, clock, timers
):
    async def scenario():
        display = await open_socket(terminal.uuid)
        await timers.advance(DAY // 2)  # connected, still entering its code
        paired = await try_code(display, code)
        till = await open_till(terminal, till_token.token)
        await timers.advance(DAY - 1)
        await till.send_json_to(CART_UPDATE)
        shown = await receive(display)
        await timers.advance(1)
        display_got = await next_output(display)
        await hang_up(till, display)
        return paired, shown, display_got

    paired, shown, display_got = async_to_sync(scenario)()

    assert paired == AUTHENTICATED
    assert shown == CART_UPDATE
    assert display_got == CLOSED_NO_LONGER_ALLOWED


async def _cancelled(tasks):
    """Whether each task was cancelled, once each has had its chance to finish.

    Read inside the test's event loop: when that loop ends, it cancels what is left anyway.
    """
    for _ in range(20):
        if all(task.done() for task in tasks):
            break
        await asyncio.sleep(0)
    return [task.cancelled() for task in tasks]


def test_pairing_again_on_the_same_connection_starts_the_day_again(
    terminal, till_token, code, clock, timers
):
    """The display pairs again with a new code 20 hours in: it is not closed by its own
    pairing, the till is told again, the first day's timer stops, and the display closes a
    day after the second pairing."""

    async def scenario():
        till, display = await _till_driving_its_display(terminal, till_token, code)
        await timers.advance(20 * 60 * 60)
        paired_again = await try_code(display, await _new_code(terminal))
        till_heard = await receive(till)
        first_day, second_day = timers.tasks
        first_day_stopped = await _cancelled([first_day])
        await timers.advance(5 * 60 * 60)  # 25 hours after the first pairing
        await till.send_json_to(SALE_COMPLETE)
        shown = await receive(display)
        await timers.advance(DAY - 5 * 60 * 60)  # a day after the second pairing
        display_got = await next_output(display)
        second_day_ran_out = second_day.done() and not second_day.cancelled()
        await hang_up(till, display)
        return paired_again, till_heard, first_day_stopped, shown, display_got, second_day_ran_out

    paired_again, till_heard, first_day_stopped, shown, display_got, second_day_ran_out = (
        async_to_sync(scenario)()
    )

    assert paired_again == AUTHENTICATED
    assert till_heard == DISPLAY_PAIRED
    assert first_day_stopped == [True]
    assert shown == SALE_COMPLETE
    assert display_got == CLOSED_NO_LONGER_ALLOWED
    assert second_day_ran_out


def test_display_that_disconnects_leaves_no_day_timer_running(terminal, code, clock, timers):
    """The day's timer is cancelled when the display's connection ends, so a server does not
    keep a sleeping task, holding the closed connection, for every display that came and went."""

    async def scenario():
        display = await open_display(terminal, code)
        started = list(timers.tasks)
        running_while_paired = [not task.done() for task in started]
        await hang_up(display)
        cancelled = await _cancelled(started)
        await timers.advance(DAY)  # nothing left to wake
        return running_while_paired, cancelled

    running_while_paired, cancelled = async_to_sync(scenario)()

    assert running_while_paired == [True]
    assert cancelled == [True]


def test_display_closed_by_a_newer_display_stops_its_day_timer_when_it_disconnects(
    terminal, till_token, code, clock, timers
):
    """The first display's timer stops when it hangs up; the new display's keeps running
    until it hangs up in turn."""

    async def scenario():
        till, first = await _till_driving_its_display(terminal, till_token, code)
        second = await open_display(terminal, await _new_code(terminal), till=till)
        first_got = await next_output(first)
        await hang_up(first)
        first_day, second_day = timers.tasks
        after_first_left = await _cancelled([first_day]) + [second_day.done()]
        await hang_up(till, second)
        after_second_left = await _cancelled([second_day])
        return first_got, after_first_left, after_second_left

    first_got, after_first_left, after_second_left = async_to_sync(scenario)()

    assert first_got == CLOSED_NO_LONGER_ALLOWED
    assert after_first_left == [True, False]  # first stopped, second still running
    assert after_second_left == [True]
