"""Helpers for tests of a till's customer display: its WebSocket and its pairing codes.

A till and its customer display meet on one WebSocket address per terminal. The till
proves itself with the access token of a POS sign-in made on that terminal; the
display with the six-digit pairing code the till shows. These helpers drive that
socket the way the till and the display do.

The tests that use them need the ``display_channel_layer`` fixture (see conftest).
"""

import json
import threading
import uuid

from asgiref.sync import async_to_sync
from channels.db import database_sync_to_async
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.db import connections
from rest_framework.test import APIClient

from pos_app.ws_routing import websocket_urlpatterns
from tests.factories import MobileAuthTokenFactory

LOGIN_URL = "/api/pos/auth/login/"
LOGOUT_URL = "/api/pos/auth/logout/"
PAIRING_URL = "/api/pos/terminals/display-pairing/"

# A reply needs the database at most; it normally comes at once
REPLY_TIMEOUT = 5
# How long the socket must stay silent to count as having sent nothing
QUIET_TIMEOUT = 0.5

AUTHENTICATED = {"type": "AUTHENTICATED"}
TERMINAL_AUTHENTICATED = {"type": "TERMINAL_AUTHENTICATED"}
DISPLAY_PAIRED = {"type": "DISPLAY_PAIRED"}  # told to the till when a display pairs
AUTH_FAILED = {"type": "AUTH_FAILED"}
TOO_MANY_ATTEMPTS = {"type": "AUTH_FAILED", "reason": "too_many_attempts"}
CLOSED_TOO_MANY_ATTEMPTS = {"type": "websocket.close", "code": 4029}
CLOSED_NO_LONGER_ALLOWED = {"type": "websocket.close", "code": 4001}

# What a till sends its display during a sale
CART_UPDATE = {
    "type": "CART_UPDATE",
    "payload": {"items": [{"name": "Espresso", "quantity": 1, "total": "3.20"}], "total": "3.20"},
}
PAYMENT_PENDING = {"type": "PAYMENT_PENDING", "payload": {"total": "3.20", "method": "card"}}
SALE_COMPLETE = {"type": "SALE_COMPLETE", "payload": {"total": "3.20", "change": "0.00"}}


# -- Signing in -------------------------------------------------------------------


def sign_in_on(user, terminal):
    """Sign ``user`` in at ``terminal``'s till as the POS sign-in does; return the access token.

    The POS sign-in marks both tokens with the terminal (``pos-<uuid>``). With
    ``terminal=None`` it is a POS sign-in made without a terminal (``pos-unknown``).
    """
    device_id = f"pos-{terminal.uuid}" if terminal is not None else "pos-unknown"
    MobileAuthTokenFactory(user=user, device_id=device_id, refresh=True)
    return MobileAuthTokenFactory(user=user, device_id=device_id)


def merchant_app_sign_in(user):
    """Sign ``user`` in to the Merchant app on a phone; return the access token."""
    device_id = str(uuid.uuid4()).upper()  # a phone's identifier, not a till's
    MobileAuthTokenFactory(user=user, device_id=device_id, refresh=True)
    return MobileAuthTokenFactory(user=user, device_id=device_id)


def pos_login(user, terminal, password="testpass123"):
    """Sign in through the POS sign-in endpoint on ``terminal``; return its JSON reply."""
    response = APIClient().post(
        LOGIN_URL,
        {"email": user.email, "password": password, "terminal_uuid": str(terminal.uuid)},
        format="json",
    )
    assert response.status_code == 200, response.content
    return response.json()


def till_api(access_token):
    """An API client holding a till's access token."""
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
    return client


def request_pairing_code(access_token, terminal_uuid):
    """Ask for a display pairing code as the till does; return the response."""
    return till_api(access_token).post(PAIRING_URL, HTTP_X_TERMINAL_UUID=str(terminal_uuid))


def wrong_code(code, offset=1):
    """A six-digit code other than ``code``."""
    assert 0 < offset < 1_000_000
    return f"{(int(code) + offset) % 1_000_000:06d}"


# -- The socket -------------------------------------------------------------------


def db(function, *args, **kwargs):
    """Run database work from inside a socket test, on the test's own connection."""
    return database_sync_to_async(function)(*args, **kwargs)


async def open_socket(terminal_uuid):
    """Connect to the customer display socket of a terminal, as the till or the display does."""
    socket = WebsocketCommunicator(
        URLRouter(websocket_urlpatterns), f"/ws/pos/display/{terminal_uuid}/"
    )
    connected, _ = await socket.connect(timeout=REPLY_TIMEOUT)
    assert connected, f"the display socket of terminal {terminal_uuid} refused the connection"
    greeting = await receive(socket)
    assert greeting is not None and greeting["type"] == "CONNECTED", greeting
    return socket


async def next_output(socket, timeout=REPLY_TIMEOUT):
    """The next thing the server sends on ``socket``, or None if it sends nothing in time.

    Unlike ``receive_output``, waiting in vain leaves the connection running.
    """
    if await socket.receive_nothing(timeout=timeout, interval=0.01):
        return None
    return await socket.receive_output()


async def receive(socket, timeout=REPLY_TIMEOUT):
    """The next message on ``socket`` as JSON; a close as its ASGI event; None for nothing."""
    output = await next_output(socket, timeout)
    if output is not None and output["type"] == "websocket.send":
        return json.loads(output["text"])
    return output


async def sends_nothing(socket):
    """True when the server sends nothing on ``socket`` for a while."""
    return await socket.receive_nothing(timeout=QUIET_TIMEOUT, interval=0.01)


async def authenticate_till(socket, access_token):
    """Present a till's access token on ``socket``; return the server's answer."""
    await socket.send_json_to({"type": "AUTHENTICATE_TERMINAL", "token": access_token})
    return await receive(socket)


async def try_code(socket, code):
    """Present a pairing code on ``socket`` as the display does; return the server's answer."""
    await socket.send_json_to({"type": "AUTHENTICATE", "code": code})
    return await receive(socket)


async def open_till(terminal, access_token):
    """A till's socket, authenticated with its access token."""
    socket = await open_socket(terminal.uuid)
    answer = await authenticate_till(socket, access_token)
    assert answer == TERMINAL_AUTHENTICATED, answer
    return socket


async def open_display(terminal, code, till=None):
    """A display's socket, paired with ``code``.

    Pass the terminal's open ``till`` socket to take the DISPLAY_PAIRED notice it is
    sent, so the till's next message is what the test is about.
    """
    socket = await open_socket(terminal.uuid)
    answer = await try_code(socket, code)
    assert answer == AUTHENTICATED, answer
    if till is not None:
        notice = await receive(till)
        assert notice == DISPLAY_PAIRED, notice
    return socket


async def hang_up(*sockets):
    """Disconnect each socket, as a browser tab closing does."""
    for socket in sockets:
        await socket.disconnect(timeout=REPLY_TIMEOUT)


def try_code_on_a_new_display(terminal_uuid, code):
    """Open a display socket on this thread, present ``code``, hang up; return the answer.

    Each call runs its own event loop, and its database work runs on the calling
    thread's own connection, so calls from several threads are truly concurrent.
    """

    async def attempt():
        socket = await open_socket(terminal_uuid)
        answer = await try_code(socket, code)
        await hang_up(socket)
        return answer

    return async_to_sync(attempt)()


def at_once(*calls):
    """Run ``calls`` at the same moment, each on its own thread and database connection.

    Returns their results in order. Needs ``django_db(transaction=True)``, so each
    connection sees the others' writes.
    """
    results = [None] * len(calls)
    start = threading.Barrier(len(calls))

    def run(index, call):
        try:
            start.wait(timeout=30)
            results[index] = call()
        except Exception as error:  # reported below, with the others
            results[index] = error
        finally:
            connections.close_all()

    threads = [threading.Thread(target=run, args=pair) for pair in enumerate(calls)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
    assert not any(thread.is_alive() for thread in threads), "a call never finished"
    errors = [result for result in results if isinstance(result, Exception)]
    assert not errors, errors
    return results
