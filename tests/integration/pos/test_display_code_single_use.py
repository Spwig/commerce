"""A display pairing code pairs exactly one customer display.

In 1.9.1 a code was looked up and then marked used in a second step, so displays
redeeming the same code at the same moment (on different server workers) were
all paired. Now the code is claimed in one conditional step: of displays racing
for it, one wins.
"""

import threading
from contextlib import contextmanager
from unittest import mock

import pytest
from asgiref.sync import async_to_sync
from django.db.models.query import QuerySet
from django.utils import timezone

from pos_app.models import DisplayPairingCode
from tests.factories import POSTerminalFactory
from tests.helpers import assert_pos_success
from tests.integration.pos.customer_display import (
    AUTH_FAILED,
    AUTHENTICATED,
    CART_UPDATE,
    at_once,
    hang_up,
    open_display,
    open_socket,
    open_till,
    pos_login,
    receive,
    request_pairing_code,
    sends_nothing,
    sign_in_on,
    try_code,
    try_code_on_a_new_display,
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
    return DisplayPairingCode.create_for_terminal(terminal).code


def _claims(terminal):
    """How many of the terminal's codes have been used."""
    return DisplayPairingCode.objects.filter(terminal=terminal, used_at__isnull=False).count()


@contextmanager
def _displays_meet_after_looking_the_code_up(displays):
    """Hold each display that has looked the code up until all have, then let them go on.

    This forces the worst case for check-then-claim: every display has seen the
    code unused before any of them claims it.
    """
    met = threading.Barrier(displays, timeout=10)
    look_up = QuerySet.first

    def first(queryset):
        found = look_up(queryset)
        if queryset.model is DisplayPairingCode:
            try:
                met.wait()
            except threading.BrokenBarrierError:  # a display took another path
                pass
        return found

    with mock.patch.object(QuerySet, "first", first):
        yield


def test_a_code_pairs_one_display_and_is_refused_to_the_next(terminal, code, pos_staff_user):
    """The second display to enter a used code is refused and sees nothing of the sale."""
    till_token = sign_in_on(pos_staff_user, terminal)

    async def scenario():
        first = await open_display(terminal, code)
        second = await open_socket(terminal.uuid)
        refused = await try_code(second, code)
        till = await open_till(terminal, till_token.token)
        await till.send_json_to(CART_UPDATE)
        shown = await receive(first)
        second_quiet = await sends_nothing(second)
        await hang_up(first, second, till)
        return refused, shown, second_quiet

    refused, shown, second_quiet = async_to_sync(scenario)()

    assert refused == AUTH_FAILED
    assert shown == CART_UPDATE
    assert second_quiet
    assert _claims(terminal) == 1


def test_a_code_claimed_by_another_display_after_it_was_looked_up_is_refused(terminal, code):
    """When another display claims the code between this one's look-up and claim, this one fails."""
    look_up = QuerySet.first
    claimed_elsewhere = []

    def first(queryset):
        found = look_up(queryset)
        if queryset.model is DisplayPairingCode and not claimed_elsewhere:
            # Another worker's display claims the code at this moment
            DisplayPairingCode.objects.filter(terminal=terminal).update(used_at=timezone.now())
            claimed_elsewhere.append(True)
        return found

    with mock.patch.object(QuerySet, "first", first):
        paired = DisplayPairingCode.validate_code(terminal.uuid, code)

    assert claimed_elsewhere, "the code was never looked up"
    assert paired is False


@pytest.mark.django_db(transaction=True)
def test_two_displays_entering_one_code_at_the_same_moment_pair_only_one(terminal, code):
    """Two displays that both see the code unused: one is paired, the other refused."""
    with _displays_meet_after_looking_the_code_up(2):
        answers = at_once(
            lambda: try_code_on_a_new_display(terminal.uuid, code),
            lambda: try_code_on_a_new_display(terminal.uuid, code),
        )

    assert sorted(answer["type"] for answer in answers) == ["AUTHENTICATED", "AUTH_FAILED"]
    assert _claims(terminal) == 1


@pytest.mark.django_db(transaction=True)
def test_displays_racing_for_one_code_pair_exactly_one(terminal, code):
    """Four displays sent the same code at once, with no forced timing: exactly one is paired."""
    answers = at_once(*[lambda: try_code_on_a_new_display(terminal.uuid, code)] * 4)

    assert answers.count(AUTHENTICATED) == 1
    assert answers.count(AUTH_FAILED) == 3
    assert _claims(terminal) == 1


@pytest.mark.django_db(transaction=True)
def test_a_code_shown_on_the_till_pairs_one_display_however_many_race_for_it(pos_staff_user):
    """End to end: the till signs in and shows a code; two displays enter it at the same
    moment on separate workers; one is paired, and a third display later is refused too."""
    terminal = POSTerminalFactory()
    access_token = pos_login(pos_staff_user, terminal)["access_token"]
    code = assert_pos_success(request_pairing_code(access_token, terminal.uuid))["code"]

    with _displays_meet_after_looking_the_code_up(2):
        answers = at_once(
            lambda: try_code_on_a_new_display(terminal.uuid, code),
            lambda: try_code_on_a_new_display(terminal.uuid, code),
        )
    latecomer = try_code_on_a_new_display(terminal.uuid, code)

    assert sorted(answer["type"] for answer in answers) == ["AUTHENTICATED", "AUTH_FAILED"]
    assert latecomer == AUTH_FAILED
    assert _claims(terminal) == 1
