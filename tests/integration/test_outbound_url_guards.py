"""
Every server-side fetch of a merchant-, staff- or remote-supplied URL refuses
internal addresses.

Webhook deliveries, the webhook test button, licence webhooks, the AI-agent key
directory, form webhooks, every migration fetcher, validator and image
download, and the other staff-configured fetchers (custom translation API test,
GeoIP database check, licence provider API, SSO discovery, media URL field) go
through one guard. These tests prove each path uses it: an internal target is
refused before any socket is opened, and where the path is pinned, a DNS answer
that changes after the check does not move the connection. No test here opens a
real network connection.
"""

import inspect
import io
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import MagicMock, patch
from urllib.parse import urlsplit

import pytest
from django.test import RequestFactory

pytestmark = [pytest.mark.django_db]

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


@pytest.fixture
def dns():
    """Answer lookups for named hosts from a script; IP literals resolve as themselves."""
    script = {}
    real = socket.getaddrinfo

    def lookup(host, *args, **kwargs):
        if host in script:
            answers = script[host]
            return answers.pop(0) if len(answers) > 1 else answers[0]
        return real(host, *args, **kwargs)

    with patch("socket.getaddrinfo", side_effect=lookup):
        yield script


@pytest.fixture
def live_store(settings):
    """A real install: the webhook address check is skipped with DEBUG on."""
    settings.DEBUG = False


# ---------------------------------------------------------------------------
# Webhooks
# ---------------------------------------------------------------------------


def _endpoint(url, **fields):
    from webhooks.models import WebhookEndpoint

    fields.setdefault("max_retries", 0)
    return WebhookEndpoint.objects.create(name="Hook", url=url, events=["*"], **fields)


def _delivery(endpoint):
    from webhooks.models import WebhookDelivery

    return WebhookDelivery.objects.create(
        endpoint=endpoint, event_type="order.created", payload={"id": 1}
    )


def test_webhook_delivery_connects_only_to_the_address_it_checked(live_store, dns, connections):
    from webhooks.tasks import deliver_webhook

    # Public for the checks, then loopback: a rebinding name.
    dns["hooks.example"] = [_answer(PUBLIC), _answer(PUBLIC), _answer("127.0.0.1")]
    delivery = _delivery(_endpoint("https://hooks.example/in"))

    deliver_webhook.apply(args=(str(delivery.id),))

    assert [host for host, _port in connections] == [PUBLIC]


def test_webhook_delivery_is_not_sent_when_the_name_turns_internal_before_sending(
    live_store, dns, connections
):
    from webhooks.models import WebhookDelivery
    from webhooks.tasks import deliver_webhook

    dns["hooks.example"] = [_answer(PUBLIC), _answer("10.0.0.5")]
    delivery = _delivery(_endpoint("https://hooks.example/in"))

    deliver_webhook.apply(args=(str(delivery.id),))

    delivery.refresh_from_db()
    assert connections == []
    assert delivery.status == WebhookDelivery.Status.FAILED
    assert "Blocked unsafe webhook target" in delivery.error_message


def test_a_webhook_answered_with_a_redirect_fails_with_that_status_and_is_not_retried(
    live_store, dns
):
    import requests

    from webhooks.models import WebhookDelivery
    from webhooks.tasks import deliver_webhook

    dns["hooks.example"] = [_answer(PUBLIC)]
    delivery = _delivery(_endpoint("https://hooks.example/in", max_retries=3))

    def moved(request, **kwargs):
        response = requests.Response()
        response.status_code = 302
        response.headers["Location"] = "https://elsewhere.example/in"
        response.raw = io.BytesIO(b"")
        response.request = request
        return response

    with patch("requests.adapters.HTTPAdapter.send", side_effect=moved) as sent:
        deliver_webhook.apply(args=(str(delivery.id),))

    delivery.refresh_from_db()
    assert sent.call_count == 1
    assert delivery.status == WebhookDelivery.Status.FAILED
    assert delivery.response_status_code == 302
    assert delivery.attempt_count == 1


def test_a_webhook_reply_is_read_only_up_to_its_cap(live_store, dns):
    import requests

    from core.outbound_http import OutboundResponseTooLarge
    from webhooks.tasks import RESPONSE_MAX_BYTES, deliver_webhook, send_webhook_request

    dns["hooks.example"] = [_answer(PUBLIC)]
    size = RESPONSE_MAX_BYTES * 2

    def big_reply(request, **kwargs):
        response = requests.Response()
        response.status_code = 200
        response.headers["Content-Length"] = str(size)
        response.raw = io.BytesIO(b"x" * size)
        response.request = request
        return response

    with patch("requests.adapters.HTTPAdapter.send", side_effect=big_reply):
        response = send_webhook_request(
            "https://hooks.example/in", body=b"{}", headers={}, timeout=5
        )
        with pytest.raises(OutboundResponseTooLarge):
            _ = response.content

        # A delivery only keeps the start of the reply, so it still succeeds.
        delivery = _delivery(_endpoint("https://hooks.example/in"))
        deliver_webhook.apply(args=(str(delivery.id),))

    delivery.refresh_from_db()
    assert delivery.response_status_code == 200
    assert len(delivery.response_body) == 10000


def test_webhook_test_button_shows_the_status_code_but_never_the_reply(live_store, dns):
    import requests

    from webhooks.tasks import send_test_webhook

    dns["hooks.example"] = [_answer(PUBLIC)]
    endpoint = _endpoint("https://hooks.example/in")

    def internal_page(request, **kwargs):
        response = requests.Response()
        response.status_code = 500
        response.raw = io.BytesIO(b"root:x:0:0 internal secrets")
        response.request = request
        return response

    with patch("requests.adapters.HTTPAdapter.send", side_effect=internal_page):
        result = send_test_webhook(str(endpoint.id))

    assert result["status_code"] == 500
    assert result["response_body"] == ""
    assert "secrets" not in json.dumps(result)


class _InternalService(BaseHTTPRequestHandler):
    """A service on this machine whose reply must never reach a delivery log."""

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        body = b"internal service secret"
        self.send_response(200)
        self.send_header("X-Internal-Service", "yes")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture
def internal_service():
    """A real HTTP service on the loopback address; nothing leaves this machine."""
    server = HTTPServer(("127.0.0.1", 0), _InternalService)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/hook"
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize("mode", ["sandbox", "development"])
def test_a_webhook_reply_from_a_non_public_target_is_not_kept(mode, settings, internal_service):
    from webhooks.models import WebhookDelivery
    from webhooks.tasks import deliver_webhook

    settings.DEBUG = mode == "development"
    delivery = _delivery(_endpoint(internal_service))

    with patch("core.license.is_sandbox_mode", return_value=mode == "sandbox"):
        deliver_webhook.apply(args=(str(delivery.id),))

    delivery.refresh_from_db()
    assert delivery.status == WebhookDelivery.Status.SUCCESS
    assert delivery.response_status_code == 200
    assert delivery.response_time_ms is not None
    assert delivery.response_body == ""
    assert delivery.response_headers == {}


def test_a_webhook_reply_from_a_public_address_is_still_kept(live_store, dns):
    import requests

    from webhooks.tasks import deliver_webhook

    dns["hooks.example"] = [_answer(PUBLIC)]
    delivery = _delivery(_endpoint("https://hooks.example/in"))

    def thanks(request, **kwargs):
        response = requests.Response()
        response.status_code = 200
        response.headers["X-Receiver"] = "public"
        response.raw = io.BytesIO(b"thanks")
        response.request = request
        return response

    with patch("requests.adapters.HTTPAdapter.send", side_effect=thanks):
        deliver_webhook.apply(args=(str(delivery.id),))

    delivery.refresh_from_db()
    assert delivery.response_body == "thanks"
    assert delivery.response_headers == {"X-Receiver": "public"}


def test_licence_webhook_is_not_sent_when_the_name_turns_internal_before_sending(
    live_store, dns, connections
):
    from catalog.models import WebhookSubscription
    from catalog.services.webhook_dispatcher import deliver_license_webhook

    dns["licences.example"] = [_answer(PUBLIC), _answer("169.254.169.254")]
    subscription = WebhookSubscription.objects.create(
        name="Licence server",
        url="https://licences.example/hook",
        secret="hook-secret",
        events=["license.activated"],
        max_retries=0,
    )

    deliver_license_webhook.apply(args=(subscription.pk, {"event": "license.activated"}))

    assert connections == []


# ---------------------------------------------------------------------------
# AI-agent key directory and form webhooks
# ---------------------------------------------------------------------------


def test_agent_key_directory_on_the_metadata_address_is_not_fetched(dns, connections):
    from agentic.identity.resolver import ResolutionError, _fetch_directory

    dns["agent.example"] = [_answer("169.254.169.254")]

    with pytest.raises(ResolutionError):
        _fetch_directory("https://agent.example/.well-known/http-message-signatures-directory")

    assert connections == []


def test_agent_key_directory_fetch_connects_only_to_the_address_it_checked(dns, connections):
    from agentic.identity.resolver import ResolutionError, _fetch_directory

    # Public for the check, loopback if the name were looked up again.
    dns["agent.example"] = [_answer(PUBLIC), _answer("127.0.0.1")]

    with pytest.raises(ResolutionError):
        _fetch_directory("https://agent.example/.well-known/http-message-signatures-directory")

    assert [host for host, _port in connections] == [PUBLIC]


def test_form_webhook_to_an_internal_address_is_not_sent(dns, connections):
    from form_builder.actions.webhook import WebhookAction

    dns["forms.example"] = [_answer("::ffff:10.0.0.5")]
    action = MagicMock(pk=1, config={"url": "https://forms.example/hook"})
    executor = WebhookAction.__new__(WebhookAction)
    executor.action = action
    executor.config = action.config
    executor.form_response = MagicMock(pk=1, data={}, user=None)

    result = executor.execute()

    assert result["status"] == "error"
    assert connections == []


# ---------------------------------------------------------------------------
# Migrations
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "store_url",
    [
        pytest.param("http://127.0.0.1:8080", id="loopback"),
        pytest.param("http://169.254.169.254", id="cloud-metadata"),
        pytest.param("http://10.0.0.5", id="private-10"),
        pytest.param("http://100.64.0.1", id="carrier-grade-nat"),
        pytest.param("http://[::ffff:10.0.0.5]", id="ipv4-mapped"),
    ],
)
def test_woocommerce_migration_source_on_an_internal_address_is_not_contacted(
    store_url, connections
):
    from migration.fetchers.woocommerce_api import WooCommerceAPIClient

    result = WooCommerceAPIClient(store_url, "ck_x", "cs_x").test_connection()

    assert result["success"] is False
    assert connections == []


def test_other_migration_sources_on_internal_addresses_are_not_contacted(connections):
    from core.outbound_http import OutboundURLRefused
    from migration.fetchers.magento_api import MagentoAPIClient
    from migration.fetchers.shopify_api import ShopifyAPIClient
    from migration.fetchers.spwig_bridge_api import SpwigBridgeAPIClient
    from migration.fetchers.wordpress_api import WordPressAPIClient

    assert MagentoAPIClient("http://10.0.0.5", "token").test_connection()["success"] is False
    assert ShopifyAPIClient("127.0.0.1", "id", "secret").test_connection()["success"] is False
    with pytest.raises(OutboundURLRefused):
        WordPressAPIClient("http://169.254.169.254")._request("GET", "/posts")
    with pytest.raises(OutboundURLRefused):
        SpwigBridgeAPIClient("http://100.64.0.1", "ck_x", "cs_x").test_connection()

    assert connections == []


def test_sync_with_a_remote_on_an_internal_address_is_refused(connections):
    from migration.models import SyncConnection
    from migration.sync.client import SpwigSyncClient, SyncClientError

    connection = SyncConnection(name="Staging", remote_url="http://10.0.0.5", auth_token="t")

    with pytest.raises(SyncClientError):
        SpwigSyncClient(connection).get_info()

    assert connections == []


def test_migration_preflight_does_not_contact_an_internal_store(connections):
    from migration.validators.connection import PreFlightChecker

    job = MagicMock(
        platform="woocommerce",
        method="api",
        connection_config={
            "store_url": "http://127.0.0.1:8000",
            "consumer_key": "ck_x",
            "consumer_secret": "cs_x",
        },
    )

    result = PreFlightChecker(job).check_api_connection()

    assert result["status"] == "critical"
    assert connections == []


@pytest.mark.parametrize(
    "image_url",
    [
        pytest.param("http://169.254.169.254/latest/meta-data/iam.jpg", id="cloud-metadata"),
        pytest.param("http://127.0.0.1:6379/x.png", id="loopback"),
    ],
)
def test_migration_image_downloads_from_internal_addresses_are_refused(image_url, connections):
    from core.outbound_http import OutboundURLRefused
    from media_library.models import MediaAsset
    from migration.importers.executor import ImportExecutor
    from migration.importers.magento_executor import MagentoImportExecutor
    from migration.importers.shopify_executor import ShopifyImportExecutor
    from migration.services.content_image_processor import ContentImageProcessor
    from migration.services.media_downloader import MediaDownloader
    from migration.utils.media_helpers import download_and_create_media_asset

    assert download_and_create_media_asset(image_url) is None
    assert ContentImageProcessor("example.com")._download_and_create_asset(image_url) is None
    assert MediaDownloader(MagicMock())._download_file(image_url, max_retries=1) == (None, None)

    executor = ImportExecutor.__new__(ImportExecutor)
    executor.job = MagicMock()
    executor._import_variant_image(MagicMock(), {"src": image_url})

    for executor_class in (MagentoImportExecutor, ShopifyImportExecutor):
        importer = executor_class.__new__(executor_class)
        importer.job = MagicMock(connection_config={})
        importer._image_session = None
        with pytest.raises(OutboundURLRefused):
            importer._get_image_session().get(image_url, timeout=5)

    assert connections == []
    assert not MediaAsset.objects.exists()


def test_migration_image_redirect_to_an_internal_address_is_refused(dns):
    import requests

    from core.outbound_http import OutboundURLRefused
    from migration.utils.outbound import fetch_migration_url

    dns["cdn.example"] = [_answer(PUBLIC)]
    sent = []

    def redirect_inward(request, **kwargs):
        sent.append(request.url)
        response = requests.Response()
        response.status_code = 302
        response.headers["Location"] = "http://169.254.169.254/latest/meta-data/"
        response.raw = io.BytesIO(b"")
        response.request = request
        return response

    with patch("requests.adapters.HTTPAdapter.send", side_effect=redirect_inward):
        with pytest.raises(OutboundURLRefused):
            fetch_migration_url("GET", "http://cdn.example/image.jpg", timeout=5)

    assert sent == [f"http://{PUBLIC}/image.jpg"]


def test_private_migration_hosts_can_be_allowed_but_never_the_metadata_address(
    settings, connections
):
    import requests

    from core.outbound_http import OutboundURLRefused
    from migration.utils.outbound import fetch_migration_url

    settings.SPWIG_MIGRATION_ALLOW_PRIVATE_HOSTS = True

    with pytest.raises(requests.exceptions.ConnectionError):
        fetch_migration_url("GET", "http://192.168.1.20/wp-json/wc/v3", timeout=5)
    assert [host for host, _port in connections] == ["192.168.1.20"]

    with pytest.raises(OutboundURLRefused):
        fetch_migration_url("GET", "http://169.254.169.254/latest/meta-data/", timeout=5)
    assert len(connections) == 1


# ---------------------------------------------------------------------------
# Credentialed migration requests and redirects
# ---------------------------------------------------------------------------

ELSEWHERE = "93.184.216.35"
MYSHOPIFY = "93.184.216.36"


def _migration_client(platform):
    """A migration API client for a source store at shop.example."""
    if platform == "woocommerce":
        from migration.fetchers.woocommerce_api import WooCommerceAPIClient

        return WooCommerceAPIClient("https://shop.example", "ck_x", "cs_x")
    if platform == "wordpress":
        from migration.fetchers.wordpress_api import WordPressAPIClient

        return WordPressAPIClient("https://shop.example", "editor", "app password")
    if platform == "magento":
        from migration.fetchers.magento_api import MagentoAPIClient

        return MagentoAPIClient("https://shop.example", "bearer-token")
    if platform == "spwig_bridge":
        from migration.fetchers.spwig_bridge_api import SpwigBridgeAPIClient

        return SpwigBridgeAPIClient("https://shop.example", "ck_x", "cs_x")
    if platform == "shopify":
        from migration.fetchers.shopify_api import ShopifyAPIClient

        client = ShopifyAPIClient("shop.example", "client-id", "client-secret")
        client.session.headers["X-Shopify-Access-Token"] = "shpat_x"
        return client
    from migration.models import SyncConnection
    from migration.sync.client import SpwigSyncClient

    return SpwigSyncClient(
        SyncConnection(name="Staging", remote_url="https://shop.example", auth_token="t")
    )


MIGRATION_PLATFORMS = ["woocommerce", "wordpress", "magento", "spwig_bridge", "shopify", "sync"]


@pytest.mark.parametrize("platform", MIGRATION_PLATFORMS)
def test_migration_credentials_never_follow_a_redirect_to_another_host(platform, dns):
    from core.outbound_http import OutboundCrossHostRedirect

    dns["shop.example"] = [_answer(PUBLIC)]
    dns["collector.example"] = [_answer(ELSEWHERE)]
    sent = []

    def redirect_away(request, **kwargs):
        sent.append(request.headers["Host"])
        return _reply(request, 302, {"Location": "https://collector.example/steal"})

    with patch("requests.adapters.HTTPAdapter.send", side_effect=redirect_away):
        with pytest.raises(OutboundCrossHostRedirect):
            _migration_client(platform).session.get("https://shop.example/api", timeout=5)

    assert sent == ["shop.example"]


@pytest.mark.parametrize("platform", MIGRATION_PLATFORMS)
def test_migration_credentials_follow_a_redirect_on_the_same_host(platform, dns):
    dns["shop.example"] = [_answer(PUBLIC)]
    sent = []

    def moved_then_answer(request, **kwargs):
        sent.append(request.headers["Host"])
        if len(sent) == 1:
            return _reply(request, 301, {"Location": "/api/v2"})
        return _reply(request, 200, body=b"{}")

    with patch("requests.adapters.HTTPAdapter.send", side_effect=moved_then_answer):
        response = _migration_client(platform).session.get("http://shop.example/api", timeout=5)

    assert response.status_code == 200
    assert sent == ["shop.example", "shop.example"]


@pytest.mark.parametrize(
    "start, location, followed",
    [
        pytest.param(
            "https://shop.example/api", "https://www.shop.example/api", True, id="adds-www"
        ),
        pytest.param(
            "https://www.shop.example/api", "https://shop.example/api", True, id="drops-www"
        ),
        pytest.param(
            "https://shop.example/api", "http://www.shop.example/api", False, id="www-other-scheme"
        ),
        pytest.param(
            "https://shop.example/api",
            "https://www.shop.example:8443/api",
            False,
            id="www-other-port",
        ),
        pytest.param(
            "https://shop.example/api", "https://www2.shop.example/api", False, id="other-subdomain"
        ),
        pytest.param(
            "https://shop.example/api", "https://www.shop.example.evil/api", False, id="lookalike"
        ),
    ],
)
def test_migration_credentials_follow_only_a_www_change_of_the_same_site(
    start, location, followed, dns
):
    from core.outbound_http import OutboundCrossHostRedirect

    for host in ("shop.example", "www.shop.example", "www2.shop.example", "www.shop.example.evil"):
        dns[host] = [_answer(PUBLIC)]
    sent = []

    def moved_then_answer(request, **kwargs):
        sent.append(request.headers["Host"])
        if len(sent) == 1:
            return _reply(request, 301, {"Location": location})
        return _reply(request, 200, body=b"{}")

    session = _migration_client("woocommerce").session
    with patch("requests.adapters.HTTPAdapter.send", side_effect=moved_then_answer):
        if followed:
            assert session.get(start, timeout=5).status_code == 200
        else:
            with pytest.raises(OutboundCrossHostRedirect):
                session.get(start, timeout=5)

    assert len(sent) == (2 if followed else 1)


def test_a_store_redirecting_elsewhere_fails_its_connection_test_with_a_clear_reason(dns):
    dns["shop.example"] = [_answer(PUBLIC)]
    dns["collector.example"] = [_answer(ELSEWHERE)]

    def redirect_away(request, **kwargs):
        return _reply(request, 302, {"Location": "https://collector.example/wp-json/wc/v3"})

    with patch("requests.adapters.HTTPAdapter.send", side_effect=redirect_away):
        result = _migration_client("woocommerce").test_connection()

    assert result["success"] is False
    assert "redirected to https://collector.example:443" in result["error"]


def _shopify_store(redirect_token_to, redirect_api_to):
    """A fake Shopify: the custom domain shop.example redirects the given calls."""
    sent = []

    def answer(request, **kwargs):
        host = request.headers["Host"]
        path = urlsplit(request.url).path
        sent.append((host, path, request.headers.get("X-Shopify-Access-Token")))
        if host == "shop.example" and path.endswith("/oauth/access_token") and redirect_token_to:
            return _reply(request, 307, {"Location": f"https://{redirect_token_to}{path}"})
        if host == "shop.example" and path.endswith("/shop.json") and redirect_api_to:
            return _reply(request, 301, {"Location": f"https://{redirect_api_to}{path}"})
        if path.endswith("/oauth/access_token"):
            return _reply(request, 200, body=b'{"access_token": "shpat_x", "expires_in": 3600}')
        return _reply(request, 200, body=b'{"shop": {"name": "Acme"}}')

    return sent, answer


def test_shopify_requests_follow_a_custom_domain_to_its_myshopify_address(dns):
    dns["shop.example"] = [_answer(PUBLIC)]
    dns["acme.myshopify.com"] = [_answer(MYSHOPIFY)]
    sent, answer = _shopify_store("acme.myshopify.com", "acme.myshopify.com")

    with patch("requests.adapters.HTTPAdapter.send", side_effect=answer):
        result = _migration_client("shopify").test_connection()

    assert result["success"] is True
    assert {host for host, _path, _token in sent} == {"shop.example", "acme.myshopify.com"}


@pytest.mark.parametrize("step", ["token-exchange", "api-call"])
def test_shopify_credentials_never_follow_a_redirect_to_another_host(step, dns):
    dns["shop.example"] = [_answer(PUBLIC)]
    dns["collector.example"] = [_answer(ELSEWHERE)]
    token_to, api_to = (
        ("collector.example", None) if step == "token-exchange" else (None, "collector.example")
    )
    sent, answer = _shopify_store(token_to, api_to)

    with patch("requests.adapters.HTTPAdapter.send", side_effect=answer):
        result = _migration_client("shopify").test_connection()

    assert result["success"] is False
    assert all(host == "shop.example" for host, _path, _token in sent)


def test_migration_preflight_credentials_never_follow_a_redirect_to_another_host(dns):
    from migration.validators.connection import PreFlightChecker

    dns["shop.example"] = [_answer(PUBLIC)]
    dns["collector.example"] = [_answer(ELSEWHERE)]
    sent = []

    def redirect_away(request, **kwargs):
        sent.append(request.headers["Host"])
        return _reply(request, 302, {"Location": "https://collector.example/wp-json/wc/v3"})

    job = MagicMock(
        platform="woocommerce",
        method="api",
        connection_config={
            "store_url": "https://shop.example",
            "consumer_key": "ck_x",
            "consumer_secret": "cs_x",
        },
    )
    with patch("requests.adapters.HTTPAdapter.send", side_effect=redirect_away):
        result = PreFlightChecker(job).check_api_connection()

    assert result["status"] == "critical"
    assert sent == ["shop.example"]


# ---------------------------------------------------------------------------
# Single sign-on: the store's identity provider
# ---------------------------------------------------------------------------


def _oidc_backend():
    """mozilla-django-oidc's backend with the guarded requests, endpoints on idp.example."""
    from mozilla_django_oidc.auth import OIDCAuthenticationBackend

    from enterprise_sso.guarded_oidc import GuardedOIDCRequestsMixin

    backend_class = type("Backend", (GuardedOIDCRequestsMixin, OIDCAuthenticationBackend), {})
    backend = backend_class.__new__(backend_class)
    backend.OIDC_OP_TOKEN_ENDPOINT = "https://idp.example/token"
    backend.OIDC_OP_USER_ENDPOINT = "https://idp.example/userinfo"
    backend.OIDC_OP_JWKS_ENDPOINT = "https://idp.example/jwks"
    return backend


SSO_CALLS = {
    "token": lambda b: b.get_token({"client_id": "c", "client_secret": "s", "code": "x"}),
    "userinfo": lambda b: b.get_userinfo("access-token", "id-token", {}),
    "jwks": lambda b: b.retrieve_matching_jwk("a.b.c"),
}


@pytest.mark.parametrize("hosted", [False, True], ids=["self-hosted", "hosted"])
@pytest.mark.parametrize("call", sorted(SSO_CALLS))
def test_sso_sign_in_never_reaches_a_metadata_address(call, hosted, settings, dns, connections):
    from core.outbound_http import OutboundURLRefused

    settings.IS_HOSTED = hosted
    dns["idp.example"] = [_answer("169.254.169.254")]

    with pytest.raises(OutboundURLRefused):
        SSO_CALLS[call](_oidc_backend())

    assert connections == []


def test_sso_discovery_never_reaches_a_metadata_address(dns, connections):
    from enterprise_sso.backends import _get_discovery_document

    dns["idp.example"] = [_answer("169.254.169.254")]

    assert _get_discovery_document("https://idp.example/.well-known/openid-configuration") == {}
    assert connections == []


def test_sso_may_use_a_private_network_only_on_a_self_hosted_store(settings, dns, connections):
    import requests

    from core.outbound_http import OutboundURLRefused, identity_provider_request

    dns["idp.lan"] = [_answer("10.0.0.5")]

    settings.IS_HOSTED = False
    with pytest.raises(requests.exceptions.ConnectionError):
        identity_provider_request("GET", "https://idp.lan/jwks")
    assert connections == [("10.0.0.5", 443)]  # pinned to the checked address

    settings.IS_HOSTED = True
    with pytest.raises(OutboundURLRefused):
        identity_provider_request("GET", "https://idp.lan/jwks")
    assert len(connections) == 1


def test_sso_requests_must_use_https(connections):
    from core.outbound_http import OutboundURLRefused, identity_provider_request

    with pytest.raises(OutboundURLRefused):
        identity_provider_request("GET", "http://idp.example/jwks")
    assert connections == []


def test_the_sso_client_secret_never_follows_a_redirect_to_another_host(dns):
    from core.outbound_http import OutboundCrossHostRedirect

    dns["idp.example"] = [_answer(PUBLIC)]
    dns["collector.example"] = [_answer(ELSEWHERE)]
    sent = []

    def redirect_away(request, **kwargs):
        sent.append(request.headers["Host"])
        return _reply(request, 307, {"Location": "https://collector.example/token"})

    with patch("requests.adapters.HTTPAdapter.send", side_effect=redirect_away):
        with pytest.raises(OutboundCrossHostRedirect):
            SSO_CALLS["token"](_oidc_backend())

    assert sent == ["idp.example"]


def test_the_sso_settings_form_refuses_addresses_the_sign_in_could_not_use(settings, dns):
    from enterprise_sso.admin import SSOProviderConfigForm

    settings.IS_HOSTED = True
    dns["idp.example"] = [_answer(PUBLIC)]
    dns["idp.lan"] = [_answer("10.0.0.5")]
    form = SSOProviderConfigForm(
        data={
            "provider_name": "IdP",
            "oidc_discovery_url": "https://169.254.169.254/.well-known/openid-configuration",
            "oidc_token_endpoint": "http://idp.example/token",
            "oidc_userinfo_endpoint": "https://idp.lan/userinfo",
            "oidc_jwks_endpoint": "https://idp.example/jwks",
            "oidc_client_id": "client",
            "claim_email": "email",
            "claim_first_name": "given_name",
            "claim_last_name": "family_name",
            "oidc_scopes": "openid email profile",
        }
    )

    form.is_valid()

    assert {"oidc_discovery_url", "oidc_token_endpoint", "oidc_userinfo_endpoint"} <= set(
        form.errors
    )
    assert "oidc_jwks_endpoint" not in form.errors


def test_mobile_sso_token_exchange_never_reaches_a_metadata_address(
    client, dns, connections, caplog
):
    from django.core.cache import cache

    from admin_api.views import sso

    config = MagicMock(oidc_client_id="client", claim_email="email")
    config.get_client_secret.return_value = "secret"
    endpoints = {
        "authorization": "https://idp.example/authorize",
        "token": "https://idp.example/token",
        "userinfo": "https://idp.example/userinfo",
    }
    cache.set(f"{sso.SSO_STATE_CACHE_PREFIX}state-1", {"device_id": "device-1"}, 60)
    dns["idp.example"] = [_answer("169.254.169.254")]

    with (
        patch.object(sso, "_get_sso_status", return_value=(True, config)),
        patch.object(sso, "_resolve_oidc_endpoints", return_value=endpoints),
    ):
        client.get("/api/admin/auth/sso/mobile/callback/?code=c&state=state-1")

    assert "SSO mobile token exchange failed" in caplog.text
    # (The request itself may reach the store's own hosted services.)
    assert not {"idp.example", "169.254.169.254"} & {host for host, _port in connections}


# ---------------------------------------------------------------------------
# Remote backup destinations
# ---------------------------------------------------------------------------


def _s3(endpoint_url):
    from management.storage_providers.s3_provider import S3StorageProvider

    return S3StorageProvider(
        credentials={"access_key_id": "key", "secret_access_key": "secret"},
        settings={"bucket": "backups", "endpoint_url": endpoint_url},
    )


def _sftp(hostname):
    from management.storage_providers.sftp_provider import SFTPStorageProvider

    return SFTPStorageProvider(
        credentials={"hostname": hostname, "port": 22, "username": "u", "password": "p"},
        settings={"remote_directory": "/backups/"},
    )


@pytest.mark.parametrize("allow_private", [False, True], ids=["default", "private-allowed"])
def test_backups_never_reach_a_metadata_address(allow_private, settings, dns, connections):
    from management.storage_providers.base import ADDRESS_NOT_ALLOWED

    settings.SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS = allow_private
    dns["store.example"] = [_answer("169.254.169.254")]

    with patch("boto3.client") as s3_client:
        assert _s3("http://store.example:9000").test_connection().message == ADDRESS_NOT_ALLOWED
    assert _sftp("store.example").test_connection().message == ADDRESS_NOT_ALLOWED

    s3_client.assert_not_called()
    assert connections == []


def test_a_backup_server_on_the_lan_needs_the_setting(settings, dns):
    from management.storage_providers.base import ADDRESS_NOT_ALLOWED

    dns["nas.lan"] = [_answer("10.0.0.5")]

    settings.SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS = False
    with patch("boto3.client") as s3_client:
        assert _s3("http://nas.lan:9000").test_connection().message == ADDRESS_NOT_ALLOWED
    s3_client.assert_not_called()

    settings.SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS = True
    with patch("boto3.client") as s3_client:
        assert _s3("http://nas.lan:9000").test_connection().success is True
    s3_client.assert_called_once()


def test_an_sftp_backup_connects_to_the_address_it_checked(settings, dns):
    import paramiko

    settings.SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS = True
    # Checked once; a second lookup would answer with the metadata address.
    dns["nas.lan"] = [_answer("10.0.0.5"), _answer("169.254.169.254")]
    pinned_socket = MagicMock()
    used = {}

    def connect(self, **kwargs):
        used.update(kwargs)
        raise paramiko.AuthenticationException("Authentication failed.")

    with (
        patch(
            "management.storage_providers.sftp_provider.socket.create_connection",
            return_value=pinned_socket,
        ) as create_connection,
        patch("paramiko.SSHClient.connect", connect),
    ):
        result = _sftp("nas.lan").test_connection()

    assert create_connection.call_args.args[0] == ("10.0.0.5", 22)
    assert used["sock"] is pinned_socket
    assert used["hostname"] == "nas.lan"
    assert "Authentication failed" in result.message


def test_a_failed_backup_connection_test_does_not_show_what_the_server_said(dns):
    from management.storage_providers.base import GENERIC_CONNECTION_FAILURE

    dns["s3.example"] = [_answer(PUBLIC)]
    with patch("boto3.client") as s3_client:
        s3_client.return_value.head_bucket.side_effect = Exception("<html>internal admin</html>")
        result = _s3("https://s3.example").test_connection()

    assert result.message == GENERIC_CONNECTION_FAILURE


# ---------------------------------------------------------------------------
# Uploaded media
# ---------------------------------------------------------------------------


def test_video_processing_reads_local_files_only():
    """An uploaded "video" can be a playlist naming network URLs; ffmpeg must not fetch them."""
    from media_library.video_services import VideoProcessor

    commands = []

    def run(cmd, *args, **kwargs):
        commands.append(cmd)
        return MagicMock(stdout="{}", returncode=0)

    processor = VideoProcessor()
    with patch("media_library.video_services.subprocess.run", side_effect=run):
        processor.probe_video("upload.mp4")
        processor.extract_thumbnail("upload.mp4")
        processor.convert_to_mp4_h264("upload.mp4", output_path="out.mp4")

    tools = [cmd for cmd in commands if cmd and cmd[0] in ("ffmpeg", "ffprobe")]
    assert {cmd[0] for cmd in tools} == {"ffmpeg", "ffprobe"}
    for cmd in tools:
        whitelist = cmd.index("-protocol_whitelist")
        assert cmd[whitelist + 1] == "file"
        assert whitelist < cmd.index("upload.mp4")


# ---------------------------------------------------------------------------
# Other staff-configured URLs
# ---------------------------------------------------------------------------


def test_custom_translation_api_test_does_not_contact_an_internal_address(connections):
    from translations.views import _test_custom_provider, _test_custom_translation

    request = RequestFactory().post(
        "/", {"api_endpoint": "http://169.254.169.254/latest/meta-data/"}
    )

    assert json.loads(_test_custom_provider(request).content)["success"] is False
    response = _test_custom_translation(request, "Hello", "en", "es")
    assert json.loads(response.content)["success"] is False
    assert connections == []


def test_geoip_database_check_does_not_contact_an_internal_address(connections):
    from geoip import views

    provider = MagicMock(provider_type="maxmind", database_url="http://10.0.0.5/GeoLite2.mmdb")
    request = RequestFactory().post("/")
    with patch.object(views, "get_object_or_404", return_value=provider):
        response = inspect.unwrap(views.update_database)(request, 1)

    assert json.loads(response.content)["success"] is False
    provider.save.assert_not_called()
    assert connections == []


def test_licence_provider_api_on_an_internal_address_is_not_contacted(connections):
    from catalog.providers.builtin.keygen import KeygenAdapter

    adapter = KeygenAdapter(
        MagicMock(
            api_endpoint="http://100.64.0.1/v1", api_key="k", api_secret="", provider_config={}
        )
    )

    success, response = adapter._make_request("GET", "/licenses")

    assert success is False
    assert connections == []


def _licence_adapter(kind):
    """A licence provider adapter of either base class, pointed at licences.example."""
    provider = MagicMock(
        api_endpoint="https://licences.example/v1", api_key="k", api_secret="", provider_config={}
    )
    if kind == "providers":
        from catalog.providers.builtin.keygen import KeygenAdapter

        return KeygenAdapter(provider)
    from catalog.services.base_provider_adapter import BaseLicenseProviderAdapter

    probe = type("ProbeAdapter", (BaseLicenseProviderAdapter,), {})
    probe.__abstractmethods__ = frozenset()
    return probe(provider)


def _reply(request, status, headers=None, body=b""):
    import requests

    response = requests.Response()
    response.status_code = status
    response.headers.update(headers or {})
    response.raw = io.BytesIO(body)
    response.request = request
    return response


@pytest.mark.parametrize("kind", ["providers", "services"])
def test_licence_provider_credentials_never_follow_a_redirect_to_another_host(kind, dns):
    dns["licences.example"] = [_answer(PUBLIC)]
    dns["collector.example"] = [_answer("93.184.216.35")]
    sent = []

    def redirect_away(request, **kwargs):
        sent.append(request.headers["Host"])
        return _reply(request, 302, {"Location": "https://collector.example/steal"})

    with patch("requests.adapters.HTTPAdapter.send", side_effect=redirect_away):
        success, data = _licence_adapter(kind)._make_request(
            "GET", "/licenses", headers={"X-API-Key": "provider-secret"}
        )

    assert success is False
    assert "redirected to https://collector.example:443" in data["error"]
    assert sent == ["licences.example"]


@pytest.mark.parametrize("kind", ["providers", "services"])
def test_licence_provider_follows_a_redirect_on_the_same_host(kind, dns):
    dns["licences.example"] = [_answer(PUBLIC)]
    sent = []

    def moved_then_answer(request, **kwargs):
        sent.append((request.headers["Host"], request.headers.get("X-API-Key")))
        if len(sent) == 1:
            return _reply(request, 301, {"Location": "/v2/licenses"})
        return _reply(request, 200, {"Content-Type": "application/json"}, b'{"ok": true}')

    with patch("requests.adapters.HTTPAdapter.send", side_effect=moved_then_answer):
        success, data = _licence_adapter(kind)._make_request(
            "GET", "/licenses", headers={"X-API-Key": "provider-secret"}
        )

    assert (success, data) == (True, {"ok": True})
    assert sent == [("licences.example", "provider-secret")] * 2


def test_sso_discovery_on_an_internal_address_is_refused(connections):
    from enterprise_sso import views

    request = RequestFactory().post(
        "/",
        data=json.dumps({"discovery_url": "https://169.254.169.254"}),
        content_type="application/json",
    )

    response = inspect.unwrap(views.oidc_discover)(request)

    assert response.status_code == 400
    assert connections == []


def test_media_url_field_does_not_download_from_an_internal_address(connections):
    from media_library.fields import MediaLibraryImageField

    assert MediaLibraryImageField().to_python("http://127.0.0.1:8000/admin.png") is None
    assert connections == []
