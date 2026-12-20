"""Only the store's own pages may open its customer display socket.

The socket accepted a connection from any web page, so another site could open
it in a visitor's browser. The server's socket router now checks the Origin
header against the store's allowed hosts: the ALLOWED_HOSTS setting, and the
domain the merchant has set up, looked up as the host middleware looks it up, so
every server process accepts a new domain at once. The till and its customer
display are pages of the store itself.

A connection without an Origin header is refused too. Every browser sends Origin
when a page opens a WebSocket, and the till and the display are browser pages
(the POS is a web app), so only a script leaves it out; and a script can send any
Origin it likes, so letting it in without one would protect nothing and admit
nothing legitimate.

These tests go through the application the server runs (``core.asgi``), imported
once with the test modules, before any test changes the settings.
"""

import uuid

import pytest
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.core.cache import cache
from django.test import RequestFactory

from core.asgi import application as server_application
from pos_app.models import DisplayPairingCode, POSTerminal
from tests.factories import POSTerminalFactory
from tests.integration.pos.customer_display import (
    AUTHENTICATED,
    CART_UPDATE,
    DISPLAY_PAIRED,
    REPLY_TIMEOUT,
    TERMINAL_AUTHENTICATED,
    authenticate_till,
    hang_up,
    receive,
    sign_in_on,
    try_code,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.pos,
    pytest.mark.usefixtures("display_channel_layer"),
]

STORE_HOST = "shop.example.test"
NEW_DOMAIN = "new-domain.example.test"


@pytest.fixture
def store_hosts(settings):
    """The store's allowed hosts (ALLOWED_HOSTS), which the socket router reads as it checks."""
    hosts = [STORE_HOST, "localhost", "testserver"]
    settings.ALLOWED_HOSTS = hosts
    return hosts


@pytest.fixture
def terminal(db):
    return POSTerminalFactory()


def _headers(origin):
    return [] if origin is None else [(b"origin", origin.encode("latin1"))]


async def _connect(terminal_uuid, origin):
    """Open the display socket through the server's application, sending ``origin``.

    Returns the socket when the connection was accepted (after its greeting), else None.
    """
    socket = WebsocketCommunicator(
        server_application, f"/ws/pos/display/{terminal_uuid}/", headers=_headers(origin)
    )
    connected, _ = await socket.connect(timeout=REPLY_TIMEOUT)
    if not connected:
        return None
    greeting = await receive(socket)
    assert greeting is not None and greeting["type"] == "CONNECTED", greeting
    return socket


def _is_accepted(terminal, origin):
    async def attempt():
        socket = await _connect(terminal.uuid, origin)
        if socket is None:
            return False
        await hang_up(socket)
        return True

    return async_to_sync(attempt)()


@pytest.mark.parametrize(
    "origin",
    [f"https://{STORE_HOST}", f"http://{STORE_HOST}:8000", "http://localhost:8000"],
)
def test_page_on_the_store_may_open_the_display_socket(store_hosts, terminal, origin):
    assert _is_accepted(terminal, origin)


def test_till_and_display_on_the_store_pages_work_through_the_origin_check(
    store_hosts, terminal, pos_staff_user
):
    """The check lets the store's own till and display through whole: they sign in, pair and
    the display shows the till's cart."""
    till_token = sign_in_on(pos_staff_user, terminal)
    code = DisplayPairingCode.create_for_terminal(terminal).code
    origin = f"https://{STORE_HOST}"

    async def scenario():
        till = await _connect(terminal.uuid, origin)
        display = await _connect(terminal.uuid, origin)
        signed_in = await authenticate_till(till, till_token.token)
        paired = await try_code(display, code)
        till_heard = await receive(till)
        await till.send_json_to(CART_UPDATE)
        shown = await receive(display)
        await hang_up(till, display)
        return signed_in, paired, till_heard, shown

    signed_in, paired, till_heard, shown = async_to_sync(scenario)()

    assert signed_in == TERMINAL_AUTHENTICATED
    assert paired == AUTHENTICATED
    assert till_heard == DISPLAY_PAIRED
    assert shown == CART_UPDATE


@pytest.mark.parametrize(
    "origin",
    [
        "https://attacker.example",
        f"https://{STORE_HOST}.attacker.example",  # the store's name as a prefix
        f"https://attacker-{STORE_HOST}",  # ... and as a suffix
        f"https://sub.{STORE_HOST}",  # a subdomain the store did not allow
        "null",  # a sandboxed frame or a page opened from a file
    ],
)
def test_page_on_another_site_may_not_open_the_display_socket(store_hosts, terminal, origin):
    assert not _is_accepted(terminal, origin)


def test_display_socket_refuses_a_connection_without_an_origin_since_every_browser_sends_one(
    store_hosts, terminal
):
    """The till and the display are browser pages, and browsers always send Origin; a client
    that leaves it out is a script, which could send any Origin it liked."""
    assert not _is_accepted(terminal, None)


CLOSED_NOT_IN_USE = {"type": "websocket.close", "code": 4004}


def _address(kind, terminal):
    if kind == "out of use":
        POSTerminal.objects.filter(pk=terminal.pk).update(is_active=False)
        return f"/ws/pos/display/{terminal.uuid}/"
    if kind == "unknown terminal":
        return f"/ws/pos/display/{uuid.UUID(int=1)}/"
    return "/ws/pos/display/abc-def/"  # not a terminal's address


@pytest.mark.parametrize("kind", ["out of use", "unknown terminal", "not a terminal's address"])
def test_store_page_is_told_why_its_terminal_is_turned_away(store_hosts, terminal, kind):
    """Past the origin check, a terminal that can't be used is accepted and closed with 4004,
    so the till or display sees why rather than a dropped connection."""
    address = _address(kind, terminal)

    async def scenario():
        socket = WebsocketCommunicator(
            server_application, address, headers=_headers(f"https://{STORE_HOST}")
        )
        connected, _ = await socket.connect(timeout=REPLY_TIMEOUT)
        ending = await socket.receive_output(timeout=REPLY_TIMEOUT)
        await hang_up(socket)
        return connected, ending

    assert async_to_sync(scenario)() == (True, CLOSED_NOT_IN_USE)


@pytest.mark.parametrize("kind", ["out of use", "unknown terminal", "not a terminal's address"])
def test_page_on_another_site_is_refused_before_learning_anything_of_the_terminal(
    store_hosts, terminal, kind
):
    """Another site's page is refused at the handshake whatever it asks for, so it can't tell
    a terminal that exists from one that doesn't."""
    address = _address(kind, terminal)

    async def scenario():
        socket = WebsocketCommunicator(
            server_application, address, headers=_headers("https://attacker.example")
        )
        connected, _ = await socket.connect(timeout=REPLY_TIMEOUT)
        return connected

    assert async_to_sync(scenario)() is False


@pytest.fixture
def new_domain(store_hosts):
    """The merchant has set the store up on a new domain; the server has not restarted."""
    from domain_ssl.middleware import _dynamic_hosts
    from domain_ssl.models import DomainConfiguration
    from domain_ssl.services.domain_service import DOMAIN_CACHE_KEY

    saved_dynamic = set(_dynamic_hosts)
    DomainConfiguration.objects.update_or_create(pk=1, defaults={"domain": NEW_DOMAIN})
    cache.delete(DOMAIN_CACHE_KEY)
    yield NEW_DOMAIN
    _dynamic_hosts.clear()
    _dynamic_hosts.update(saved_dynamic)
    cache.delete(DOMAIN_CACHE_KEY)


def test_domain_the_merchant_just_set_up_may_open_the_display_socket(new_domain, terminal):
    """The new domain's pages may open the socket in a server process that has not served a
    page on it (its ALLOWED_HOSTS doesn't have the domain), before the server restarts with
    the domain in its settings."""
    from django.conf import settings

    assert new_domain not in settings.ALLOWED_HOSTS
    assert _is_accepted(terminal, f"https://{new_domain}")
    assert not _is_accepted(terminal, f"https://other-{new_domain}")


def test_domain_the_merchant_just_set_up_is_accepted_from_the_shared_cache(new_domain, terminal):
    """Setting the domain up puts it in the shared cache, which every server process reads."""
    from domain_ssl.models import DomainConfiguration
    from domain_ssl.services.domain_service import DOMAIN_CACHE_KEY, get_current_domain

    assert get_current_domain() == new_domain  # now cached
    DomainConfiguration.objects.filter(pk=1).update(domain="")

    assert cache.get(DOMAIN_CACHE_KEY) == new_domain
    assert _is_accepted(terminal, f"https://{new_domain}")


def test_page_served_on_the_new_domain_leaves_it_accepted(new_domain, terminal):
    """The host middleware adding the domain in this process changes nothing for sockets."""
    from domain_ssl.middleware import DynamicAllowedHostsMiddleware

    page = RequestFactory().get("/pos/", HTTP_HOST=new_domain)
    DynamicAllowedHostsMiddleware(lambda request: None)(page)

    assert _is_accepted(terminal, f"https://{new_domain}")
