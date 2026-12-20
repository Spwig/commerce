"""
The shared outbound-request guard (core.outbound_http) refuses internal targets.

Requests to URLs that merchants, staff or remote data supply must not reach the
store's own network. These tests pin down the guard every such caller now uses:
which addresses it refuses, that a redirect hop is checked again, and that the
connection goes to the address that was checked even if DNS answers differently
a moment later. No test here opens a real network connection.
"""

import io
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

import pytest
import requests

from core.outbound_http import (
    OutboundResponseTooLarge,
    OutboundURLRefused,
    PublicURLSession,
    fetch_public_url,
    is_public_address,
    resolve_public_address,
)

pytestmark = [pytest.mark.unit]

PUBLIC = "93.184.216.34"


def _answer(*addresses):
    """A getaddrinfo result listing ``addresses``."""
    return [
        (socket.AF_INET6 if ":" in a else socket.AF_INET, socket.SOCK_STREAM, 6, "", (a, 0))
        for a in addresses
    ]


@pytest.fixture
def connections():
    """Record every socket connection attempt instead of making it."""
    attempts = []

    def refuse(address, *args, **kwargs):
        attempts.append(address)
        raise ConnectionRefusedError("no network in tests")

    with patch("urllib3.util.connection.create_connection", side_effect=refuse):
        yield attempts


@pytest.mark.parametrize(
    "address",
    [
        pytest.param("127.0.0.1", id="loopback"),
        pytest.param("::1", id="ipv6-loopback"),
        pytest.param("169.254.169.254", id="cloud-metadata"),
        pytest.param("10.1.2.3", id="private-10"),
        pytest.param("100.64.0.1", id="carrier-grade-nat"),
        pytest.param("::ffff:10.1.2.3", id="ipv4-mapped-ipv6"),
        pytest.param("::ffff:169.254.169.254", id="ipv4-mapped-metadata"),
        pytest.param("64:ff9b::a01:203", id="nat64-wrapped"),
        pytest.param("0.0.0.0", id="unspecified"),
    ],
)
def test_a_host_resolving_to_an_internal_address_is_refused_before_connecting(address, connections):
    with patch("socket.getaddrinfo", return_value=_answer(address)):
        with pytest.raises(OutboundURLRefused):
            fetch_public_url("GET", "https://shop.example/", timeout=5)

    assert connections == []


@pytest.mark.parametrize(
    "url",
    [
        pytest.param("http://127.0.0.1:8000/", id="loopback-literal"),
        pytest.param("http://169.254.169.254/latest/meta-data/", id="metadata-literal"),
        pytest.param("http://[::ffff:127.0.0.1]/", id="mapped-literal"),
        pytest.param("file:///etc/passwd", id="file-scheme"),
        pytest.param("gopher://shop.example/", id="gopher-scheme"),
        pytest.param("http:///no-host", id="no-host"),
    ],
)
def test_an_internal_or_non_http_url_is_refused(url, connections):
    with pytest.raises(OutboundURLRefused):
        fetch_public_url("GET", url, timeout=5)

    assert connections == []


def test_a_host_with_one_public_and_one_internal_address_is_refused():
    with patch("socket.getaddrinfo", return_value=_answer(PUBLIC, "169.254.169.254")):
        with pytest.raises(OutboundURLRefused):
            resolve_public_address("mixed.example")


def test_public_addresses_are_allowed():
    assert is_public_address(PUBLIC)
    assert is_public_address("2606:2800:220:1:248:1893:25c8:1946")


def test_private_hosts_can_be_allowed_but_link_local_never_is():
    with patch("socket.getaddrinfo", return_value=_answer("192.168.1.20")):
        assert resolve_public_address("lan-shop.example", allow_private=True) == "192.168.1.20"
    with patch("socket.getaddrinfo", return_value=_answer("169.254.169.254")):
        with pytest.raises(OutboundURLRefused):
            resolve_public_address("metadata.example", allow_private=True)


@pytest.mark.parametrize(
    "answer",
    [
        pytest.param(("::1",), id="ipv6-loopback"),
        pytest.param(("::1", "127.0.0.1"), id="localhost-both-families"),
        pytest.param(("::ffff:127.0.0.1",), id="ipv4-mapped-loopback"),
    ],
)
def test_loopback_is_allowed_when_private_hosts_are_but_not_otherwise(answer):
    with patch("socket.getaddrinfo", return_value=_answer(*answer)):
        assert resolve_public_address("localhost", allow_private=True) == answer[0]
        with pytest.raises(OutboundURLRefused):
            resolve_public_address("localhost")


@pytest.mark.parametrize("allow_private", [False, True], ids=["public-only", "private-allowed"])
@pytest.mark.parametrize(
    "address",
    [
        pytest.param("169.254.169.254", id="metadata"),
        pytest.param("169.254.170.2", id="link-local"),
        pytest.param("fe80::1", id="ipv6-link-local"),
        pytest.param("fd00:ec2::254", id="aws-ipv6-metadata"),
        pytest.param("100.100.100.200", id="alibaba-metadata"),
        pytest.param("168.63.129.16", id="azure-platform"),
        pytest.param("192.0.0.192", id="oracle-metadata"),
        pytest.param("::ffff:0:a00:1", id="ipv4-translated-private"),
        pytest.param("::ffff:0:808:808", id="ipv4-translated-public"),
        pytest.param("64:ff9b::a9fe:a9fe", id="nat64-metadata"),
    ],
)
def test_metadata_and_link_local_addresses_are_refused_in_every_mode(address, allow_private):
    with patch("socket.getaddrinfo", return_value=_answer(address)):
        with pytest.raises(OutboundURLRefused):
            resolve_public_address("platform.example", allow_private=allow_private)


def test_a_nat64_address_is_judged_by_the_ipv4_address_inside():
    assert is_public_address("64:ff9b::808:808")  # 8.8.8.8
    assert not is_public_address("64:ff9b::a00:1")  # 10.0.0.1
    assert not is_public_address("64:ff9b::7f00:1")  # 127.0.0.1


@pytest.mark.parametrize("address", ["fe80::1", "169.254.169.254", "::ffff:169.254.169.254"])
def test_link_local_stays_refused_when_private_hosts_are_allowed(address):
    with patch("socket.getaddrinfo", return_value=_answer(address)):
        with pytest.raises(OutboundURLRefused):
            resolve_public_address("link-local.example", allow_private=True)


def test_a_dns_answer_that_changes_after_the_check_does_not_move_the_connection(connections):
    answers = [_answer(PUBLIC), _answer("127.0.0.1")]
    real_getaddrinfo = socket.getaddrinfo

    def rebinding(host, *args, **kwargs):
        if host == "rebind.example":
            return answers.pop(0)
        return real_getaddrinfo(host, *args, **kwargs)

    with patch("socket.getaddrinfo", side_effect=rebinding):
        with pytest.raises(requests.exceptions.ConnectionError):
            fetch_public_url("GET", "http://rebind.example/", timeout=5)

    # The name was looked up once, and the socket went to the address checked,
    # never to the loopback answer the name would have given next.
    assert len(answers) == 1
    assert [host for host, _port in connections] == [PUBLIC]


class _Hello(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", "5")
        self.end_headers()
        self.wfile.write(b"hello")

    def log_message(self, *args):
        pass


def test_a_host_whose_first_address_refuses_is_reached_on_its_next_checked_address():
    # Two loopback addresses (allowed here only because private targets are):
    # nothing listens on 127.0.0.2, so the first connection is refused.
    server = HTTPServer(("127.0.0.1", 0), _Hello)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    lookups = []
    real_getaddrinfo = socket.getaddrinfo

    def two_addresses(host, *args, **kwargs):
        if host == "multi.example":
            lookups.append(host)
            return _answer("127.0.0.2", "127.0.0.1")
        return real_getaddrinfo(host, *args, **kwargs)  # IP literals only

    try:
        with patch("socket.getaddrinfo", side_effect=two_addresses):
            response = fetch_public_url(
                "GET", f"http://multi.example:{server.server_port}/", timeout=5, allow_private=True
            )
    finally:
        server.shutdown()
        server.server_close()

    assert response.status_code == 200
    assert response.text == "hello"
    assert response.pinned_address == "127.0.0.1"
    assert lookups == ["multi.example"]  # tried in turn, never looked up again


def test_a_failure_after_connecting_is_not_retried_on_the_next_address():
    from urllib3.exceptions import MaxRetryError, ProtocolError

    sent = []

    def drops_after_sending(request, **kwargs):
        sent.append(request.url)
        reason = ProtocolError("Connection aborted.")
        raise requests.exceptions.ConnectionError(MaxRetryError(None, request.url, reason))

    with (
        patch("socket.getaddrinfo", return_value=_answer(PUBLIC, "93.184.216.35")),
        patch("requests.adapters.HTTPAdapter.send", side_effect=drops_after_sending),
    ):
        with pytest.raises(requests.exceptions.ConnectionError):
            fetch_public_url("POST", "https://hooks.example/in", timeout=5, data=b"{}")

    assert sent == [f"https://{PUBLIC}/in"]


def _response(request, status, headers=None, body=b""):
    """A requests Response for ``request`` as an adapter would build it."""
    response = requests.Response()
    response.status_code = status
    response.headers.update(headers or {})
    response.raw = io.BytesIO(body)
    response.request = request
    response.url = request.url
    return response


def test_a_redirect_to_an_internal_address_is_refused():
    sent = []

    def first_hop_redirects(request, **kwargs):
        sent.append(request.url)
        return _response(request, 302, {"Location": "http://10.0.0.5/admin"})

    real_getaddrinfo = socket.getaddrinfo

    def shop_is_public(host, *args, **kwargs):
        if host == "shop.example":
            return _answer(PUBLIC)
        return real_getaddrinfo(host, *args, **kwargs)  # IP literals only: no lookup

    with (
        patch("socket.getaddrinfo", side_effect=shop_is_public),
        patch("requests.adapters.HTTPAdapter.send", side_effect=first_hop_redirects),
    ):
        with pytest.raises(OutboundURLRefused):
            fetch_public_url("GET", "http://shop.example/start", timeout=5, max_redirects=3)

    assert sent == [f"http://{PUBLIC}/start"]


def test_with_no_redirects_allowed_a_redirect_comes_back_as_the_response():
    sent = []

    def redirects(request, **kwargs):
        sent.append(request.url)
        return _response(request, 302, {"Location": "https://elsewhere.example/"})

    with (
        patch("socket.getaddrinfo", return_value=_answer(PUBLIC)),
        patch("requests.adapters.HTTPAdapter.send", side_effect=redirects),
    ):
        response = fetch_public_url("POST", "https://hooks.example/in", timeout=5)
        same_on_a_session = PublicURLSession(max_redirects=0).get(
            "https://hooks.example/in", timeout=5
        )

    assert response.status_code == 302
    assert same_on_a_session.status_code == 302
    assert len(sent) == 2


@pytest.mark.parametrize(
    "start, location, followed",
    [
        pytest.param("http://shop.example/a", "https://shop.example/b", True, id="http-to-https"),
        pytest.param("https://shop.example/a", "https://shop.example/b", True, id="same-channel"),
        pytest.param("https://shop.example/a", "http://shop.example/b", False, id="https-to-http"),
        pytest.param(
            "https://shop.example/a", "https://shop.example:8443/b", False, id="other-port"
        ),
        pytest.param(
            "http://shop.example:8080/a", "https://shop.example/b", False, id="upgrade-off-port"
        ),
        pytest.param(
            "https://shop.example/a", "https://acme.myshopify.com/b", True, id="extra-host-https"
        ),
        pytest.param(
            "https://shop.example/a", "http://acme.myshopify.com/b", False, id="extra-host-http"
        ),
    ],
)
def test_credentials_follow_a_redirect_only_on_the_same_scheme_and_port(start, location, followed):
    from core.outbound_http import OutboundCrossHostRedirect

    sent = []

    def moved_then_answer(request, **kwargs):
        sent.append((request.url.split(":")[0], request.headers.get("X-API-Key")))
        if len(sent) == 1:
            return _response(request, 302, {"Location": location})
        return _response(request, 200)

    session = PublicURLSession(same_host_redirects=True, extra_redirect_hosts=(".myshopify.com",))
    session.headers["X-API-Key"] = "secret"
    with (
        patch("socket.getaddrinfo", return_value=_answer(PUBLIC)),
        patch("requests.adapters.HTTPAdapter.send", side_effect=moved_then_answer),
    ):
        if followed:
            assert session.get(start, timeout=5).status_code == 200
        else:
            with pytest.raises(OutboundCrossHostRedirect):
                session.get(start, timeout=5)

    assert len(sent) == (2 if followed else 1)


def test_with_redirects_off_the_redirect_body_is_never_read():
    body = io.BytesIO(b"x" * 1_000_000)

    def large_redirect(request, **kwargs):
        response = _response(request, 302, {"Location": "https://elsewhere.example/"})
        response.raw = body
        return response

    with (
        patch("socket.getaddrinfo", return_value=_answer(PUBLIC)),
        patch("requests.adapters.HTTPAdapter.send", side_effect=large_redirect),
    ):
        response = fetch_public_url(
            "POST", "https://hooks.example/in", timeout=5, max_bytes=None, stream=True
        )

    assert response.status_code == 302
    assert body.tell() == 0  # not a byte read


def test_a_host_that_does_not_resolve_and_one_that_is_not_allowed_read_the_same():
    with patch("socket.getaddrinfo", side_effect=socket.gaierror("no such host")):
        with pytest.raises(OutboundURLRefused) as unresolved:
            resolve_public_address("intranet.example")
    with patch("socket.getaddrinfo", return_value=_answer("10.0.0.5")):
        with pytest.raises(OutboundURLRefused) as internal:
            resolve_public_address("intranet.example")

    assert str(unresolved.value) == str(internal.value)


def _cannot_connect(request):
    from urllib3.exceptions import MaxRetryError, NewConnectionError

    return requests.exceptions.ConnectionError(
        MaxRetryError(None, request.url, NewConnectionError(None, "refused"))
    )


def test_at_most_four_addresses_of_a_host_are_tried():
    sent = []

    def refuse(request, **kwargs):
        sent.append(request.url)
        raise _cannot_connect(request)

    addresses = [f"93.184.216.{n}" for n in range(30, 36)]
    with (
        patch("socket.getaddrinfo", return_value=_answer(*addresses)),
        patch("requests.adapters.HTTPAdapter.send", side_effect=refuse),
    ):
        with pytest.raises(requests.exceptions.ConnectionError):
            fetch_public_url("GET", "https://many.example/", timeout=5)

    assert len(sent) == 4


def test_no_further_address_is_tried_once_the_total_time_is_up():
    sent = []

    def slow_refusal(request, **kwargs):
        sent.append(request.url)
        time.sleep(0.05)
        raise _cannot_connect(request)

    with (
        patch("socket.getaddrinfo", return_value=_answer(PUBLIC, "93.184.216.35")),
        patch("requests.adapters.HTTPAdapter.send", side_effect=slow_refusal),
    ):
        with pytest.raises(requests.exceptions.ConnectionError):
            fetch_public_url("GET", "https://slow.example/", timeout=5, total_timeout=0.01)

    assert len(sent) == 1


class _SlowBody(io.RawIOBase):
    """A body that trickles in four bytes at a time."""

    def readable(self):
        return True

    def readinto(self, buffer):
        time.sleep(0.02)
        buffer[:4] = b"xxxx"
        return 4


def test_a_body_that_trickles_in_past_the_total_time_is_refused():
    from core.outbound_http import OutboundResponseTooSlow

    def trickle(request, **kwargs):
        response = _response(request, 200)
        response.raw = _SlowBody()
        return response

    with (
        patch("socket.getaddrinfo", return_value=_answer(PUBLIC)),
        patch("requests.adapters.HTTPAdapter.send", side_effect=trickle),
    ):
        with pytest.raises(OutboundResponseTooSlow):
            fetch_public_url("GET", "https://slow.example/", timeout=5, total_timeout=0.1)


def test_a_response_larger_than_the_cap_is_refused():
    def large(request, **kwargs):
        return _response(request, 200, body=b"x" * 2048)

    with (
        patch("socket.getaddrinfo", return_value=_answer(PUBLIC)),
        patch("requests.adapters.HTTPAdapter.send", side_effect=large),
    ):
        with pytest.raises(OutboundResponseTooLarge):
            fetch_public_url("GET", "http://shop.example/", timeout=5, max_bytes=1024)


def test_a_session_ignores_mounted_adapters_and_still_checks(connections):
    session = PublicURLSession()
    session.mount("http://", requests.adapters.HTTPAdapter())

    with pytest.raises(OutboundURLRefused):
        session.get("http://127.0.0.1/", timeout=5)

    assert connections == []
