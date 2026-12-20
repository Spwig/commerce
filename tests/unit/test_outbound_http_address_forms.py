"""
The outbound guard sees through every way of writing an internal address.

Loopback, link-local and the cloud metadata address can be written in many
forms: IPv4 in decimal, octal or hex, IPv6 that wraps an IPv4 address
(IPv4-mapped, IPv4-compatible, NAT64, 6to4), scoped link-local IPv6, a
trailing dot on a name. Each form is refused, whether it is typed into the URL
or comes back from DNS, both by the guard itself and by the places that use it.
The fake network (tests/outbound_net.py) records every connection urllib3
attempts, so "never dialled" means no socket was opened.
"""

import pytest
import requests

from core.outbound_http import (
    OutboundURLRefused,
    PinnedAddressAdapter,
    fetch_public_url,
    is_public_address,
)
from tests.outbound_net import (
    PUBLIC_A,
    FakeNetwork,
    LocalServers,
    Reply,
    install,
    make_tls_material,
)

pytestmark = [pytest.mark.unit]

PUBLIC_V6 = "2606:2800:220:1:248:1893:25c8:1946"


@pytest.fixture(scope="module")
def local_servers(tmp_path_factory):
    ca_path, cert_path, key_path = make_tls_material(tmp_path_factory.mktemp("tls"))
    servers = LocalServers(cert_path, key_path)
    servers.ca_path = ca_path
    yield servers
    servers.close()


@pytest.fixture
def net(local_servers, monkeypatch):
    local_servers.site.reset()
    network = FakeNetwork(local_servers)
    install(network, monkeypatch, local_servers.ca_path)
    return network


# Internal targets written as URL hosts. Numeric forms go to the system
# resolver, as they would in production (it accepts inet_aton() forms).
INTERNAL_URL_HOSTS = [
    pytest.param("2130706433", id="ipv4-decimal"),
    pytest.param("0177.0.0.1", id="ipv4-octal"),
    pytest.param("0x7f.1", id="ipv4-hex-short"),
    pytest.param("0x7f000001", id="ipv4-hex"),
    pytest.param("017700000001", id="ipv4-octal-long"),
    pytest.param("127.1", id="ipv4-short"),
    pytest.param("0", id="ipv4-zero"),
    pytest.param("localhost.", id="localhost-trailing-dot"),
    pytest.param("LOCALHOST", id="localhost-upper-case"),
    pytest.param("[::1]", id="ipv6-loopback"),
    pytest.param("[::1]:8000", id="ipv6-loopback-with-port"),
    pytest.param("[::]", id="ipv6-unspecified"),
    pytest.param("[::ffff:127.0.0.1]", id="ipv4-mapped"),
    pytest.param("[::ffff:7f00:1]", id="ipv4-mapped-hex"),
    pytest.param("[::127.0.0.1]", id="ipv4-compatible"),
    pytest.param("[::7f00:1]", id="ipv4-compatible-hex"),
    pytest.param("[64:ff9b::7f00:1]", id="nat64"),
    pytest.param("[64:ff9b:1::7f00:1]", id="nat64-local-use"),
    pytest.param("[2002:7f00:1::]", id="6to4"),
    pytest.param("[fe80::1]", id="ipv6-link-local"),
    pytest.param("[fe80::1%25eth0]", id="ipv6-link-local-scoped"),
    pytest.param("2852039166", id="metadata-decimal"),
    pytest.param("0xa9.0xfe.0xa9.0xfe", id="metadata-hex-dotted"),
    pytest.param("[::ffff:a9fe:a9fe]", id="metadata-ipv4-mapped"),
    pytest.param("[64:ff9b::a9fe:a9fe]", id="metadata-nat64"),
    pytest.param("[2002:a9fe:a9fe::]", id="metadata-6to4"),
]

# Internal addresses as a DNS server could answer them for a public-looking name.
INTERNAL_DNS_ANSWERS = [
    pytest.param("::ffff:7f00:1", id="ipv4-mapped"),
    pytest.param("::127.0.0.1", id="ipv4-compatible"),
    pytest.param("64:ff9b::a9fe:a9fe", id="nat64-metadata"),
    pytest.param("2002:a9fe:a9fe::", id="6to4-metadata"),
    pytest.param("fe80::1%eth0", id="ipv6-link-local-scoped"),
    pytest.param("::1", id="ipv6-loopback"),
    pytest.param("fd00::1", id="ipv6-unique-local"),
    pytest.param("100.64.0.1", id="carrier-grade-nat"),
    pytest.param("198.18.0.1", id="benchmarking"),
    pytest.param("192.0.0.8", id="ietf-protocol"),
    pytest.param("224.0.0.1", id="multicast"),
    pytest.param("255.255.255.255", id="broadcast"),
    pytest.param("ff02::1", id="ipv6-multicast"),
    pytest.param("2001:db8::1", id="ipv6-documentation"),
]


@pytest.mark.parametrize(
    "address",
    [
        "::ffff:127.0.0.1",
        "::ffff:7f00:1",
        "::127.0.0.1",
        "64:ff9b::7f00:1",
        "64:ff9b::a9fe:a9fe",
        "64:ff9b:1::808:808",
        "2002:7f00:1::",
        "2002:808:808::",
        "fe80::1%eth0",
        "fe80::1",
        "::",
        "::1",
        "fd00:ec2::254",
        "::ffff:0:7f00:1",
        "::ffff:0:808:808",
        "2001:0:4136:e378:8000:63bf:3fff:fdd2",
        "100.100.100.200",
        "168.63.129.16",
        "192.0.0.192",
        "ff02::1",
        "0.0.0.0",
        "169.254.169.254",
        "not an address",
        "",
    ],
)
def test_internal_and_ipv4_wrapping_ipv6_forms_are_not_public(address):
    assert is_public_address(address) is False


@pytest.mark.parametrize(
    "address",
    [
        PUBLIC_A,
        PUBLIC_V6,
        pytest.param("::ffff:93.184.216.34", id="ipv4-mapped-public"),
        # A public host reached through NAT64 is judged by the IPv4 address inside.
        pytest.param("64:ff9b::5db8:d822", id="nat64-public"),
    ],
)
def test_public_addresses_are_public_in_every_form(address):
    assert is_public_address(address) is True


@pytest.mark.parametrize("host", INTERNAL_URL_HOSTS)
def test_an_internal_address_in_any_written_form_is_refused_before_connecting(host, net):
    with pytest.raises(OutboundURLRefused):
        fetch_public_url("GET", f"http://{host}/latest/meta-data/", timeout=5)

    assert net.dialled == []


@pytest.mark.parametrize("answer", INTERNAL_DNS_ANSWERS)
def test_a_name_answering_an_internal_address_in_any_form_is_refused(answer, net):
    net.add("shop.example", answer)

    with pytest.raises(OutboundURLRefused):
        fetch_public_url("GET", "http://shop.example/", timeout=5)

    assert net.dialled == []


@pytest.mark.parametrize("answer", INTERNAL_DNS_ANSWERS)
def test_a_name_answering_an_internal_address_with_a_trailing_dot_is_refused(answer, net):
    net.add("shop.example", answer)

    with pytest.raises(OutboundURLRefused):
        fetch_public_url("GET", "http://shop.example./", timeout=5)

    assert net.dialled == []


def test_a_bracketed_public_ipv6_literal_is_dialled_at_that_address_and_port(net):
    with pytest.raises(requests.exceptions.ConnectionError):
        fetch_public_url("GET", f"http://[{PUBLIC_V6}]:8080/x", timeout=5)

    assert net.dialled == [(PUBLIC_V6, 8080)]


def test_a_pinned_ipv6_request_keeps_the_bracketed_host_header(monkeypatch):
    sent = []

    def capture(adapter, request, **kwargs):
        sent.append((request.url, request.headers["Host"]))
        raise requests.exceptions.ConnectionError("stop here")

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", capture)
    adapter = PinnedAddressAdapter(PUBLIC_V6, PUBLIC_V6, is_https=False)
    request = requests.Request("GET", f"http://[{PUBLIC_V6}]:8080/x?y=1").prepare()

    with pytest.raises(requests.exceptions.ConnectionError):
        adapter.send(request)

    assert sent == [(f"http://[{PUBLIC_V6}]:8080/x?y=1", f"[{PUBLIC_V6}]:8080")]


@pytest.mark.parametrize(
    "url",
    [
        pytest.param("http://127.0.0.1:80@shop.example/", id="loopback-as-userinfo"),
        pytest.param("http://shop.example\\@127.0.0.1/", id="backslash-before-at"),
        pytest.param("http://shop.example#@127.0.0.1/", id="fragment-before-at"),
        pytest.param("http://shop.example?@127.0.0.1/", id="query-before-at"),
        pytest.param("http://user@127.0.0.1@shop.example/", id="two-at-signs"),
    ],
)
def test_url_parser_tricks_never_reach_loopback(url, net):
    net.add("shop.example", PUBLIC_A, connect="127.0.0.1")

    try:
        fetch_public_url("GET", url, timeout=5)
    except (OutboundURLRefused, requests.exceptions.RequestException):
        pass

    # Whatever the parsers made of it, any connection went to the checked public address.
    assert set(net.dialled) <= {(PUBLIC_A, 80)}


# ---------------------------------------------------------------------------
# The same forms through the places that fetch user-supplied URLs
# ---------------------------------------------------------------------------

ENTRY_POINT_HOSTS = [
    pytest.param("2130706433", id="ipv4-decimal"),
    pytest.param("0177.0.0.1", id="ipv4-octal"),
    pytest.param("0x7f.1", id="ipv4-hex-short"),
    pytest.param("localhost.", id="localhost-trailing-dot"),
    pytest.param("[::ffff:7f00:1]", id="ipv4-mapped-hex"),
    pytest.param("[64:ff9b::a9fe:a9fe]", id="metadata-nat64"),
    pytest.param("[2002:a9fe:a9fe::]", id="metadata-6to4"),
    pytest.param("[::127.0.0.1]", id="ipv4-compatible"),
    pytest.param("[fe80::1%25eth0]", id="ipv6-link-local-scoped"),
    pytest.param("[::1]:8000", id="ipv6-loopback-with-port"),
]


def _webhook_target_refused(base):
    from webhooks.serializers import check_webhook_target_url

    try:
        check_webhook_target_url(f"{base}/hook")
    except ValueError:
        return True
    return False


def _form_webhook_refused(base):
    from form_builder.actions.webhook import validate_webhook_url

    ok, _reason = validate_webhook_url(f"{base}/hook")
    return not ok


def _agent_directory_refused(base):
    from agentic.identity.resolver import ResolutionError, _fetch_directory

    try:
        _fetch_directory(f"{base}/.well-known/http-message-signatures-directory")
    except ResolutionError:
        return True
    return False


def _migration_source_refused(base):
    from migration.fetchers.woocommerce_api import WooCommerceAPIClient

    return WooCommerceAPIClient(base, "ck_x", "cs_x").test_connection()["success"] is False


def _media_url_refused(base):
    from media_library.fields import MediaLibraryImageField

    return MediaLibraryImageField().to_python(f"{base}/image.png") is None


@pytest.mark.parametrize(
    "refused, scheme",
    [
        pytest.param(_webhook_target_refused, "https", id="webhook-target"),
        pytest.param(_form_webhook_refused, "http", id="form-webhook"),
        pytest.param(_agent_directory_refused, "https", id="agent-key-directory"),
        pytest.param(_migration_source_refused, "http", id="migration-source"),
        pytest.param(_media_url_refused, "http", id="media-url-field"),
    ],
)
@pytest.mark.parametrize("host", ENTRY_POINT_HOSTS)
def test_entry_points_refuse_internal_addresses_in_any_written_form(refused, scheme, host, net):
    assert refused(f"{scheme}://{host}")

    assert net.dialled == []


# ---------------------------------------------------------------------------
# TLS wiring of the pinned adapter
# ---------------------------------------------------------------------------


def test_a_pinned_https_adapter_sends_sni_and_checks_the_certificate_for_the_hostname():
    adapter = PinnedAddressAdapter("hooks.example", PUBLIC_A, is_https=True)

    pool_kw = adapter.poolmanager.connection_pool_kw

    assert pool_kw["server_hostname"] == "hooks.example"
    assert pool_kw["assert_hostname"] == "hooks.example"


def test_a_pinned_https_adapter_keeps_the_hostname_checks_through_a_proxy():
    adapter = PinnedAddressAdapter("hooks.example", PUBLIC_A, is_https=True)

    manager = adapter.proxy_manager_for("http://proxy.example:3128")

    assert manager.connection_pool_kw["server_hostname"] == "hooks.example"
    assert manager.connection_pool_kw["assert_hostname"] == "hooks.example"


def test_a_pinned_plain_http_adapter_sets_no_tls_options():
    adapter = PinnedAddressAdapter("hooks.example", PUBLIC_A, is_https=False)

    assert "server_hostname" not in adapter.poolmanager.connection_pool_kw
    assert "assert_hostname" not in adapter.poolmanager.connection_pool_kw


def test_a_plain_http_request_through_the_guard_reaches_the_checked_address(net):
    net.add("shop.example", PUBLIC_A, connect="127.0.0.1")
    net.site.replies["shop.example"] = Reply(body=b"hello")

    response = fetch_public_url("GET", "http://shop.example/hi", timeout=5)

    assert response.content == b"hello"
    assert response.pinned_address == PUBLIC_A
    assert net.dialled == [(PUBLIC_A, 80)]
    assert net.requests_to("shop.example")[0]["host"] == "shop.example"
