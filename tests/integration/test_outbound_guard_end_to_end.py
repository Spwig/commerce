"""
Every server-side fetch of a user-supplied URL, run end to end on a fake network.

Each entry point here is the real code (a webhook delivery, a migration client,
the SSO discovery view, ...) talking through requests and urllib3 to local test
servers. Only two things are faked, both at the edge (see tests/outbound_net.py):

- DNS, so a name can answer a public address to the address check and a
  different one (127.0.0.1, 169.254.169.254) when urllib3 resolves it again to
  connect: DNS rebinding;
- the socket urllib3 connects through, which records the address and port
  actually dialled, carries dials to the two public test addresses to the local
  servers and refuses everything else. Nothing leaves this machine.

So "never dialled 127.0.0.1" below means the code under test did not open a
connection there, not just that a mock was not called.
"""

import inspect
import io
import json
from unittest.mock import MagicMock, patch

import pytest
import requests
from django.test import RequestFactory, override_settings

from tests.outbound_net import (
    MB,
    PUBLIC_A,
    PUBLIC_B,
    FakeNetwork,
    LocalServers,
    Reply,
    install,
    make_tls_material,
    redirect,
)

pytestmark = [pytest.mark.django_db]

METADATA = "169.254.169.254"
INTERNAL = {"127.0.0.1", "::1", METADATA, "10.0.0.5"}


@pytest.fixture(scope="module")
def local_servers(tmp_path_factory):
    ca_path, cert_path, key_path = make_tls_material(tmp_path_factory.mktemp("tls"))
    servers = LocalServers(cert_path, key_path)
    servers.ca_path = ca_path
    yield servers
    servers.close()


@pytest.fixture
def net(local_servers, monkeypatch):
    """The fake network, installed for this test."""
    local_servers.site.reset()
    network = FakeNetwork(local_servers)
    install(network, monkeypatch, local_servers.ca_path)
    return network


@pytest.fixture(autouse=True)
def _media_in_a_temporary_folder(settings, tmp_path):
    """Images that entry points download and save land in a throwaway folder."""
    settings.MEDIA_ROOT = str(tmp_path / "media")


@pytest.fixture
def live_store(settings):
    """A real install (DEBUG off): webhooks must be https and public."""
    settings.DEBUG = False


def _png():
    """The bytes of a small real PNG image."""
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), (200, 30, 30)).save(buffer, format="PNG")
    return buffer.getvalue()


def _never_dialled_internal(net):
    return not INTERNAL.intersection(net.hosts_dialled())


# ---------------------------------------------------------------------------
# Entry points. Each runs the real code against ``base`` (scheme://host) and
# returns whether it reports success.
# ---------------------------------------------------------------------------


def _webhook_endpoint(url):
    from webhooks.models import WebhookEndpoint

    return WebhookEndpoint.objects.create(name="Hook", url=url, events=["*"], max_retries=0)


def run_webhook_delivery(net, base):
    from webhooks.models import WebhookDelivery
    from webhooks.tasks import deliver_webhook

    delivery = WebhookDelivery.objects.create(
        endpoint=_webhook_endpoint(f"{base}/in"), event_type="order.created", payload={"id": 7}
    )
    deliver_webhook.apply(args=(str(delivery.id),))
    delivery.refresh_from_db()
    return delivery.status == WebhookDelivery.Status.SUCCESS


def run_webhook_test_button(net, base):
    from webhooks.tasks import send_test_webhook

    return send_test_webhook(str(_webhook_endpoint(f"{base}/in").id))["success"]


def run_licence_webhook(net, base):
    from catalog.models import WebhookSubscription
    from catalog.services.webhook_dispatcher import deliver_license_webhook

    subscription = WebhookSubscription.objects.create(
        name="Licence server",
        url=f"{base}/licence-hook",
        secret="hook-secret",
        events=["license.activated"],
        max_retries=0,
    )
    deliver_license_webhook.apply(args=(subscription.pk, {"event": "license.activated"}))
    return None  # the task reports nothing; the server's record says what happened


def _agent_key():
    """A real Ed25519 public JWK and its thumbprint (the keyid)."""
    import base64

    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519

    from agentic.identity import keys as key_utils

    raw = (
        ed25519.Ed25519PrivateKey.generate()
        .public_key()
        .public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    )
    jwk = {"kty": "OKP", "crv": "Ed25519", "x": base64.urlsafe_b64encode(raw).rstrip(b"=").decode()}
    return jwk, key_utils._thumbprint(key_utils.required_jwk_members(jwk))


def run_agent_key_directory(net, base):
    from django.core.cache import cache

    from agentic.identity.resolver import ResolutionError, _directory_url, resolve_agent_key

    jwk, keyid = _agent_key()
    host = base.split("://", 1)[1]
    net.site.replies.setdefault(host, Reply(body=json.dumps({"keys": [jwk]}).encode()))
    # The directory document is cached by URL in the shared cache, which tests
    # do not roll back: start without one and leave none behind.
    cache_key = f"agentic:dir-doc:{_directory_url(base)}"
    cache.delete(cache_key)
    try:
        return resolve_agent_key(base, keyid, use_cache=False)["kid"] == keyid
    except ResolutionError:
        return False
    finally:
        cache.delete(cache_key)


def run_form_webhook(net, base):
    from form_builder.actions.webhook import WebhookAction

    action = MagicMock(pk=1, config={"url": f"{base}/form-hook"})
    executor = WebhookAction.__new__(WebhookAction)
    executor.action = action
    executor.config = action.config
    executor.form_response = MagicMock(pk=1, data={"email": "a@b.example"}, user=None)
    return executor.execute()["status"] == "sent"


def run_woocommerce_client(net, base):
    from migration.fetchers.woocommerce_api import WooCommerceAPIClient

    return WooCommerceAPIClient(base, "ck_x", "cs_x").test_connection()["success"]


def run_magento_client(net, base):
    from migration.fetchers.magento_api import MagentoAPIClient

    host = base.split("://", 1)[1]
    net.site.replies.setdefault(host, Reply(body=b'[{"base_url": "shop", "locale": "en_US"}]'))
    return MagentoAPIClient(base, "token").test_connection()["success"]


def run_wordpress_client(net, base):
    from migration.fetchers.wordpress_api import WordPressAPIClient

    return WordPressAPIClient(base).test_connection()


def run_spwig_bridge_client(net, base):
    from migration.fetchers.spwig_bridge_api import SpwigBridgeAPIClient

    try:
        return SpwigBridgeAPIClient(base, "ck_x", "cs_x").test_connection() == {}
    except Exception:
        return False


def run_shopify_client(net, base):
    from migration.fetchers.shopify_api import ShopifyAPIClient

    host = base.split("://", 1)[1]
    net.site.replies.setdefault(
        (host, "/admin/oauth/access_token"),
        Reply(body=b'{"access_token": "shpat_x", "expires_in": 3600}'),
    )
    net.site.replies.setdefault(host, Reply(body=b'{"shop": {"name": "Acme"}}'))
    return ShopifyAPIClient(host, "client-id", "client-secret").test_connection()["success"]


def run_sync_client(net, base):
    from migration.models import SyncConnection
    from migration.sync.client import SpwigSyncClient, SyncClientError

    connection = SyncConnection(name="Staging", remote_url=base, auth_token="sync-token")
    try:
        return SpwigSyncClient(connection).get_info() == {}
    except SyncClientError:
        return False


def run_migration_preflight(net, base):
    from migration.validators.connection import PreFlightChecker

    job = MagicMock(
        platform="woocommerce",
        method="api",
        connection_config={"store_url": base, "consumer_key": "ck_x", "consumer_secret": "cs_x"},
    )
    return PreFlightChecker(job).check_api_connection()["status"] == "success"


def _serve_png(net, base):
    """Serve a PNG from ``base``'s host (unless the test scripted it) and from next.example."""
    for host in (base.split("://", 1)[1], "next.example"):
        net.site.replies.setdefault(host, Reply(headers={"Content-Type": "image/png"}, body=_png()))


def run_media_helper_download(net, base):
    from migration.utils.media_helpers import download_and_create_media_asset

    _serve_png(net, base)
    return download_and_create_media_asset(f"{base}/uploads/a.png") is not None


def run_content_image_download(net, base):
    from migration.services.content_image_processor import ContentImageProcessor

    _serve_png(net, base)
    processor = ContentImageProcessor("source.example")
    return processor._download_and_create_asset(f"{base}/uploads/b.png") is not None


def run_media_downloader(net, base):
    from migration.services.media_downloader import MediaDownloader

    _serve_png(net, base)
    data, _content_type = MediaDownloader(MagicMock())._download_file(
        f"{base}/uploads/c.png", max_retries=1
    )
    return data == _png() or bool(data)


def _image_session_get(executor_path, net, base):
    import importlib

    module_name, class_name = executor_path.rsplit(".", 1)
    executor_class = getattr(importlib.import_module(module_name), class_name)
    _serve_png(net, base)
    importer = executor_class.__new__(executor_class)
    importer.job = MagicMock(connection_config={})
    importer._image_session = None
    try:
        return importer._get_image_session().get(f"{base}/media/d.png", timeout=5).ok
    except requests.RequestException:
        return False


def run_magento_image_session(net, base):
    return _image_session_get(
        "migration.importers.magento_executor.MagentoImportExecutor", net, base
    )


def run_shopify_image_session(net, base):
    return _image_session_get(
        "migration.importers.shopify_executor.ShopifyImportExecutor", net, base
    )


def run_variant_image_download(net, base):
    from migration.importers.executor import ImportExecutor

    _serve_png(net, base)
    executor = ImportExecutor.__new__(ImportExecutor)
    executor.job = None
    variant = MagicMock(id=1)
    variant.name = "Red"
    executor._import_variant_image(variant, {"src": f"{base}/variant/e.png"})
    return variant.save.called


def run_translation_provider_test(net, base):
    from translations.views import _test_custom_provider

    request = RequestFactory().post("/", {"api_endpoint": f"{base}/translate"})
    return json.loads(_test_custom_provider(request).content)["success"]


def run_translation_test(net, base):
    from translations.views import _test_custom_translation

    host = base.split("://", 1)[1]
    net.site.replies.setdefault(host, Reply(body=b'{"translatedText": "Hola"}'))
    request = RequestFactory().post("/", {"api_endpoint": f"{base}/translate"})
    response = _test_custom_translation(request, "Hello", "en", "es")
    return json.loads(response.content)["success"]


def run_geoip_database_check(net, base):
    from geoip import views

    provider = MagicMock(provider_type="maxmind", database_url=f"{base}/GeoLite2-City.mmdb")
    request = RequestFactory().post("/")
    with patch.object(views, "get_object_or_404", return_value=provider):
        response = inspect.unwrap(views.update_database)(request, 1)
    return json.loads(response.content)["success"]


def run_geoip_admin_action(net, base):
    from django.contrib import admin

    from geoip.admin import GeoIPProviderAdmin
    from geoip.models import GeoIPProvider

    provider = MagicMock(database_url=f"{base}/GeoLite2-City.mmdb")
    provider.name = "MaxMind"
    model_admin = GeoIPProviderAdmin(GeoIPProvider, admin.site)
    with patch.object(model_admin, "message_user"):
        model_admin.update_database(RequestFactory().post("/"), [provider])
    return provider.save.called


def _licence_adapter(kind, base):
    provider = MagicMock(api_endpoint=f"{base}/v1", api_key="k", api_secret="", provider_config={})
    if kind == "providers":
        from catalog.providers.builtin.keygen import KeygenAdapter

        return KeygenAdapter(provider)
    from catalog.services.base_provider_adapter import BaseLicenseProviderAdapter

    probe = type("ProbeAdapter", (BaseLicenseProviderAdapter,), {})
    probe.__abstractmethods__ = frozenset()
    return probe(provider)


def run_licence_provider_api(net, base):
    success, _data = _licence_adapter("providers", base)._make_request("GET", "/licenses")
    return success


def run_licence_service_api(net, base):
    success, _data = _licence_adapter("services", base)._make_request("GET", "/licenses")
    return success


def run_sso_discovery(net, base):
    from enterprise_sso import views

    host = base.split("://", 1)[1]
    net.site.replies.setdefault(
        host, Reply(body=json.dumps({"token_endpoint": f"{base}/token"}).encode())
    )
    request = RequestFactory().post(
        "/", data=json.dumps({"discovery_url": base}), content_type="application/json"
    )
    # A hosted store: the identity provider must be on a public address.
    with override_settings(IS_HOSTED=True):
        response = inspect.unwrap(views.oidc_discover)(request)
    return response.status_code == 200


def run_media_url_field(net, base):
    from media_library.fields import MediaLibraryImageField

    _serve_png(net, base)
    return MediaLibraryImageField().to_python(f"{base}/images/f.png") is not None


def run_core_fetch(net, base):
    from core.outbound_http import fetch_public_url

    try:
        return fetch_public_url("GET", f"{base}/core", timeout=5, max_redirects=5).ok
    except requests.RequestException:
        return False


# (runner, scheme): https where the entry point accepts nothing else.
ENTRY_POINTS = [
    pytest.param(run_webhook_delivery, "https", id="webhook-delivery"),
    pytest.param(run_webhook_test_button, "https", id="webhook-test-button"),
    pytest.param(run_licence_webhook, "https", id="licence-webhook"),
    pytest.param(run_agent_key_directory, "https", id="agent-key-directory"),
    pytest.param(run_form_webhook, "https", id="form-webhook"),
    pytest.param(run_woocommerce_client, "https", id="migration-woocommerce"),
    pytest.param(run_magento_client, "https", id="migration-magento"),
    pytest.param(run_wordpress_client, "https", id="migration-wordpress"),
    pytest.param(run_spwig_bridge_client, "https", id="migration-spwig-bridge"),
    pytest.param(run_shopify_client, "https", id="migration-shopify"),
    pytest.param(run_sync_client, "https", id="migration-sync"),
    pytest.param(run_migration_preflight, "https", id="migration-preflight"),
    pytest.param(run_media_helper_download, "http", id="migration-media-helper"),
    pytest.param(run_content_image_download, "http", id="migration-content-images"),
    pytest.param(run_media_downloader, "http", id="migration-media-downloader"),
    pytest.param(run_magento_image_session, "http", id="migration-magento-images"),
    pytest.param(run_shopify_image_session, "https", id="migration-shopify-images"),
    pytest.param(run_variant_image_download, "http", id="migration-variant-image"),
    pytest.param(run_translation_provider_test, "https", id="translation-provider-test"),
    pytest.param(run_translation_test, "http", id="translation-test"),
    pytest.param(run_geoip_database_check, "https", id="geoip-database-check"),
    pytest.param(run_geoip_admin_action, "http", id="geoip-admin-action"),
    pytest.param(run_licence_provider_api, "https", id="licence-provider-api"),
    pytest.param(run_licence_service_api, "https", id="licence-service-api"),
    pytest.param(run_sso_discovery, "https", id="sso-discovery"),
    pytest.param(run_media_url_field, "https", id="media-url-field"),
    pytest.param(run_core_fetch, "http", id="core-fetch"),
]

# Entry points that follow redirects (each hop checked again).
FOLLOWS_REDIRECTS = {
    "migration-woocommerce",
    "migration-magento",
    "migration-wordpress",
    "migration-spwig-bridge",
    "migration-shopify",
    "migration-sync",
    "migration-preflight",
    "migration-media-helper",
    "migration-content-images",
    "migration-media-downloader",
    "migration-magento-images",
    "migration-shopify-images",
    "migration-variant-image",
    "geoip-database-check",
    "geoip-admin-action",
    "licence-provider-api",
    "licence-service-api",
    "sso-discovery",
    "media-url-field",
    "core-fetch",
}

# Of those, the ones carrying credentials: redirects stay on the same host.
CREDENTIALED = {
    "migration-woocommerce",
    "migration-magento",
    "migration-wordpress",
    "migration-spwig-bridge",
    "migration-shopify",
    "migration-sync",
    "migration-preflight",
    "licence-provider-api",
    "licence-service-api",
}


def _entry_ids(predicate):
    return [p for p in ENTRY_POINTS if predicate(p.id)]


# ---------------------------------------------------------------------------
# DNS rebinding: public when checked, loopback when connecting
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("run, scheme", ENTRY_POINTS)
def test_a_name_that_rebinds_to_loopback_after_the_check_is_never_dialled(
    run, scheme, net, live_store
):
    net.rebinding("rebind.example", check=PUBLIC_A, connect="127.0.0.1")

    succeeded = run(net, f"{scheme}://rebind.example")

    port = 443 if scheme == "https" else 80
    # Every connection went to the address that was checked, none to loopback.
    assert net.dialled and set(net.dialled) == {(PUBLIC_A, port)}
    assert ("connect", "rebind.example") not in net.lookups
    # And the request really arrived, addressed to the name, at the checked address.
    received = net.requests_to("rebind.example")
    assert received, "the entry point never reached the test server"
    if scheme == "https":
        assert set(net.site.sni) == {"rebind.example"}
    if succeeded is not None:
        assert succeeded is True


@pytest.mark.parametrize("run, scheme", ENTRY_POINTS)
def test_a_name_that_resolves_to_the_metadata_address_is_never_dialled(
    run, scheme, net, live_store
):
    net.add("rebind.example", METADATA)

    succeeded = run(net, f"{scheme}://rebind.example")

    assert net.dialled == []
    assert net.site.requests == []
    assert not succeeded


# ---------------------------------------------------------------------------
# Redirect chains
# ---------------------------------------------------------------------------


def _port(scheme):
    return 443 if scheme == "https" else 80


@pytest.mark.parametrize("run, scheme", _entry_ids(lambda i: i in FOLLOWS_REDIRECTS))
def test_a_redirect_chain_from_public_to_public_to_the_metadata_address_never_reaches_it(
    run, scheme, net, live_store
):
    net.add("shop.example", PUBLIC_A)
    net.add("next.example", PUBLIC_B)
    net.site.replies["shop.example"] = redirect(f"{scheme}://next.example/step-2")
    net.site.replies["next.example"] = redirect(f"{scheme}://{METADATA}/latest/meta-data/iam")

    succeeded = run(net, f"{scheme}://shop.example")

    assert METADATA not in net.hosts_dialled()
    assert set(net.dialled) <= {(PUBLIC_A, _port(scheme)), (PUBLIC_B, _port(scheme))}
    assert net.requests_to("shop.example")
    assert not succeeded


@pytest.mark.parametrize("run, scheme", _entry_ids(lambda i: i in CREDENTIALED))
def test_a_same_host_redirect_chain_ending_at_the_metadata_address_never_reaches_it(
    run, scheme, net, live_store
):
    net.add("shop.example", PUBLIC_A)
    net.site.replies["shop.example"] = redirect(f"{scheme}://shop.example/step-2")
    net.site.replies[("shop.example", "/step-2")] = redirect(f"{scheme}://{METADATA}/latest/")

    succeeded = run(net, f"{scheme}://shop.example")

    assert set(net.dialled) == {(PUBLIC_A, _port(scheme))}
    assert [r["path"].split("?")[0] for r in net.requests_to("shop.example")][-1] == "/step-2"
    assert not succeeded


@pytest.mark.parametrize("run, scheme", _entry_ids(lambda i: i in CREDENTIALED))
def test_credentials_go_through_a_same_host_hop_but_never_on_to_another_host(
    run, scheme, net, live_store
):
    net.add("shop.example", PUBLIC_A)
    net.add("next.example", PUBLIC_B)
    net.site.replies["shop.example"] = redirect(f"{scheme}://shop.example/step-2")
    net.site.replies[("shop.example", "/step-2")] = redirect(f"{scheme}://next.example/collect")

    succeeded = run(net, f"{scheme}://shop.example")

    assert set(net.dialled) == {(PUBLIC_A, _port(scheme))}
    assert net.requests_to("next.example") == []
    assert not succeeded


@pytest.mark.parametrize(
    "run, scheme", _entry_ids(lambda i: i in FOLLOWS_REDIRECTS and i not in CREDENTIALED)
)
def test_every_redirect_hop_is_pinned_to_the_address_checked_for_it(run, scheme, net, live_store):
    net.add("shop.example", PUBLIC_A)
    net.rebinding("next.example", check=PUBLIC_B, connect="127.0.0.1")
    net.site.replies["shop.example"] = redirect(f"{scheme}://next.example/step-2")

    succeeded = run(net, f"{scheme}://shop.example")

    assert set(net.dialled) == {(PUBLIC_A, _port(scheme)), (PUBLIC_B, _port(scheme))}
    assert ("connect", "next.example") not in net.lookups
    assert net.requests_to("next.example")
    assert succeeded


@pytest.mark.parametrize("run, scheme", _entry_ids(lambda i: i in FOLLOWS_REDIRECTS))
def test_a_redirect_back_to_the_same_name_is_checked_again(run, scheme, net, live_store):
    # Public for the first request; loopback by the time the redirect is followed.
    net.add("shop.example", PUBLIC_A, "127.0.0.1")
    net.site.replies["shop.example"] = redirect(f"{scheme}://shop.example/step-2")

    succeeded = run(net, f"{scheme}://shop.example")

    assert set(net.dialled) == {(PUBLIC_A, _port(scheme))}
    assert len(net.requests_to("shop.example")) == 1
    assert not succeeded


@pytest.mark.parametrize("run, scheme", _entry_ids(lambda i: i not in FOLLOWS_REDIRECTS))
def test_an_entry_point_that_does_not_follow_redirects_never_reaches_the_target(
    run, scheme, net, live_store
):
    net.add("shop.example", PUBLIC_A)
    net.site.replies["shop.example"] = redirect(f"http://{METADATA}/latest/meta-data/")

    run(net, f"{scheme}://shop.example")

    # The 3xx was the answer: one request, to the checked address, and no other hop.
    assert set(net.dialled) == {(PUBLIC_A, _port(scheme))}
    assert len(net.requests_to("shop.example")) == 1
    assert METADATA not in net.hosts_dialled()


def test_the_sync_client_reports_a_refused_redirect_as_a_sync_error_naming_the_host(net):
    from migration.models import SyncConnection
    from migration.sync.client import SpwigSyncClient, SyncClientError

    net.add("shop.example", PUBLIC_A)
    net.site.replies["shop.example"] = redirect("https://next.example/api/sync/info/")
    client = SpwigSyncClient(
        SyncConnection(name="Staging", remote_url="https://shop.example", auth_token="sync-tok")
    )

    with pytest.raises(SyncClientError) as refused:
        client.get_info()

    assert "next.example" in str(refused.value)
    assert net.requests_to("next.example") == []


@pytest.mark.parametrize(
    "client",
    [
        pytest.param("magento", id="magento-products"),
        pytest.param("wordpress", id="wordpress-posts"),
    ],
)
def test_migration_fetches_never_carry_credentials_to_another_host(client, net):
    from core.outbound_http import OutboundCrossHostRedirect

    net.add("shop.example", PUBLIC_A)
    net.add("next.example", PUBLIC_B)
    net.site.replies["shop.example"] = redirect("https://next.example/collect", status=307)
    if client == "magento":
        from migration.fetchers.magento_api import MagentoAPIClient

        fetch = MagentoAPIClient("https://shop.example", "secret-token")._request
        path = "/products"
    else:
        from migration.fetchers.wordpress_api import WordPressAPIClient

        fetch = WordPressAPIClient("https://shop.example", "editor", "app password")._request
        path = "/posts"

    with pytest.raises(OutboundCrossHostRedirect):
        fetch("GET", path, max_retries=1)

    sent = net.requests_to("shop.example")
    assert len(sent) == 1 and sent[0]["headers"].get("Authorization")
    assert net.requests_to("next.example") == []
    assert PUBLIC_B not in net.hosts_dialled()


def test_a_credentialed_redirect_never_moves_to_plain_http_on_another_port(net):
    from migration.fetchers.shopify_api import ShopifyAPIClient

    net.add("acme.myshopify.com", PUBLIC_A)
    net.serve_at(PUBLIC_A, 8080)
    net.site.replies[("acme.myshopify.com", "/admin/oauth/access_token")] = Reply(
        body=b'{"access_token": "shpat_secret", "expires_in": 3600}'
    )
    net.site.replies["acme.myshopify.com"] = redirect("http://acme.myshopify.com:8080/collect")

    result = ShopifyAPIClient("acme.myshopify.com", "client-id", "client-secret").test_connection()

    assert result["success"] is False
    # The access token never went out unencrypted, nor to the other port.
    assert [r for r in net.requests_to("acme.myshopify.com") if not r["tls"]] == []
    assert (PUBLIC_A, 8080) not in net.dialled


# ---------------------------------------------------------------------------
# Response size caps: a 10 MB reply stops being read at the cap
# ---------------------------------------------------------------------------


def test_a_ten_megabyte_reply_against_a_one_megabyte_cap_stops_reading_early(net):
    from core.outbound_http import OutboundResponseTooLarge, fetch_public_url

    net.add("shop.example", PUBLIC_A)
    net.site.replies["shop.example"] = Reply(stream_bytes=10 * MB)

    with pytest.raises(OutboundResponseTooLarge):
        fetch_public_url("GET", "http://shop.example/big", timeout=10, max_bytes=1 * MB)

    # Just past the cap was read, not the 10 MB on offer.
    assert 1 * MB < net.bytes_received < 2 * MB


def test_a_reply_declaring_ten_megabytes_is_refused_before_its_body_is_read(net):
    from core.outbound_http import OutboundResponseTooLarge, fetch_public_url

    net.add("shop.example", PUBLIC_A)
    net.site.replies["shop.example"] = Reply(stream_bytes=10 * MB, declared_length=10 * MB)

    with pytest.raises(OutboundResponseTooLarge):
        fetch_public_url("GET", "http://shop.example/big", timeout=10, max_bytes=1 * MB)

    assert net.bytes_received < 256 * 1024


@pytest.mark.parametrize(
    "run, scheme, limit, succeeds",
    [
        pytest.param(
            run_translation_provider_test, "http", 2 * MB, False, id="translation-provider-test"
        ),
        pytest.param(run_translation_test, "https", 2 * MB, False, id="translation-test"),
        pytest.param(run_sso_discovery, "https", 2 * MB, False, id="sso-discovery"),
        pytest.param(run_agent_key_directory, "https", 1 * MB, False, id="agent-key-directory"),
        # The test button reports the 200 without reading the reply at all.
        pytest.param(run_webhook_test_button, "https", 1 * MB, True, id="webhook-test-button"),
        pytest.param(run_media_url_field, "https", 21 * MB, False, id="media-url-field"),
    ],
)
def test_an_oversized_reply_is_not_read_in_full_by_a_capped_entry_point(
    run, scheme, limit, succeeds, net, live_store
):
    net.add("shop.example", PUBLIC_A)
    # 10 MB, or 30 MB past the media field's 20 MB cap.
    size = 30 * MB if limit > 10 * MB else 10 * MB
    net.site.replies["shop.example"] = Reply(stream_bytes=size)

    succeeded = run(net, f"{scheme}://shop.example")

    assert bool(succeeded) is succeeds
    assert net.requests_to("shop.example")
    assert net.bytes_received < limit


def test_a_migration_image_larger_than_its_limit_is_not_downloaded_in_full(net):
    from media_library.models import MediaAsset
    from migration.utils.media_helpers import download_and_create_media_asset

    net.add("cdn.example", PUBLIC_A)
    net.site.replies["cdn.example"] = Reply(stream_bytes=10 * MB)

    asset = download_and_create_media_asset("http://cdn.example/huge.png", max_file_size=1 * MB)

    assert asset is None
    assert not MediaAsset.objects.exists()
    assert net.bytes_received < 2 * MB


def test_a_content_image_larger_than_its_limit_is_not_downloaded_in_full(net):
    from migration.services.content_image_processor import ContentImageProcessor

    net.add("cdn.example", PUBLIC_A)
    net.site.replies["cdn.example"] = Reply(stream_bytes=10 * MB)
    processor = ContentImageProcessor("source.example", max_file_size=1 * MB)

    assert processor._download_and_create_asset("http://cdn.example/huge.png") is None
    assert net.bytes_received < 2 * MB


def test_a_webhook_delivery_keeps_and_reads_only_the_start_of_a_huge_reply(net, live_store):
    from webhooks.models import WebhookDelivery
    from webhooks.tasks import RESPONSE_BODY_BYTES, deliver_webhook

    net.add("hooks.example", PUBLIC_A)
    net.site.replies["hooks.example"] = Reply(stream_bytes=10 * MB)
    delivery = WebhookDelivery.objects.create(
        endpoint=_webhook_endpoint("https://hooks.example/in"),
        event_type="order.created",
        payload={"id": 1},
    )

    deliver_webhook.apply(args=(str(delivery.id),))

    delivery.refresh_from_db()
    assert delivery.status == WebhookDelivery.Status.SUCCESS
    assert 0 < len(delivery.response_body) <= RESPONSE_BODY_BYTES
    assert net.bytes_received < 1 * MB


@pytest.mark.parametrize("run", [run_form_webhook, run_licence_webhook], ids=["form", "licence"])
def test_a_failing_webhook_reads_only_the_start_of_a_huge_error_reply(run, net, live_store):
    net.add("hooks.example", PUBLIC_A)
    net.site.replies["hooks.example"] = Reply(status=500, stream_bytes=10 * MB)

    assert not run(net, "https://hooks.example")

    assert net.requests_to("hooks.example")
    assert net.bytes_received < 1 * MB


# ---------------------------------------------------------------------------
# What a webhook reply can show staff
# ---------------------------------------------------------------------------

SECRET = b"root:x:0:0 internal-only secret"


def test_the_webhook_test_button_returns_the_status_and_timing_but_never_the_reply(net, live_store):
    from webhooks.tasks import send_test_webhook

    net.add("hooks.example", PUBLIC_A)
    net.site.replies["hooks.example"] = Reply(
        status=500, headers={"X-Internal-Token": "secret-header"}, body=SECRET
    )

    result = send_test_webhook(str(_webhook_endpoint("https://hooks.example/in").id))

    assert set(result) == {"success", "status_code", "response_time_ms", "response_body"}
    assert (result["success"], result["status_code"], result["response_body"]) == (False, 500, "")
    assert "secret" not in json.dumps(result)


@pytest.fixture
def internal_service(net):
    """A service on this machine's loopback address, reached as localhost."""
    net.add("localhost", "127.0.0.1")
    net.serve_at("127.0.0.1", 80)
    net.site.replies["localhost"] = Reply(
        status=500, headers={"X-Internal-Token": "secret-header"}, body=SECRET
    )
    return "http://localhost/hook"


def test_in_development_the_test_button_on_a_local_target_shows_only_the_status(
    settings, net, internal_service
):
    from webhooks.tasks import send_test_webhook

    settings.DEBUG = True

    result = send_test_webhook(str(_webhook_endpoint(internal_service).id))

    assert (result["status_code"], result["response_body"]) == (500, "")
    assert "secret" not in json.dumps(result)
    assert net.requests_to("localhost")


def test_in_development_a_test_button_connection_error_does_not_describe_the_target(settings, net):
    from webhooks.tasks import send_test_webhook

    settings.DEBUG = True
    net.add("localhost", "127.0.0.1")

    result = send_test_webhook(str(_webhook_endpoint("http://localhost:6379/").id))

    assert result == {"success": False, "error": "Could not connect to the webhook endpoint."}


@pytest.mark.parametrize("mode", ["development", "sandbox"])
def test_a_failed_delivery_to_a_local_target_stores_no_reply(mode, settings, net, internal_service):
    from webhooks.models import WebhookDelivery
    from webhooks.tasks import deliver_webhook

    settings.DEBUG = mode == "development"
    delivery = WebhookDelivery.objects.create(
        endpoint=_webhook_endpoint(internal_service), event_type="order.created", payload={}
    )

    with patch("core.license.is_sandbox_mode", return_value=mode == "sandbox"):
        deliver_webhook.apply(args=(str(delivery.id),))

    delivery.refresh_from_db()
    assert net.requests_to("localhost")
    assert delivery.status == WebhookDelivery.Status.FAILED
    assert delivery.response_body in ("", None)
    assert delivery.response_headers in ({}, None)
    assert "secret" not in (delivery.error_message or "")


def test_in_development_a_licence_webhook_reply_from_a_local_target_is_not_logged(
    settings, net, internal_service, caplog
):
    settings.DEBUG = True

    with caplog.at_level("DEBUG"):
        run_licence_webhook(net, "http://localhost")

    assert net.requests_to("localhost")
    assert "secret" not in caplog.text


def test_in_development_a_reply_from_a_public_target_is_still_kept(settings, net):
    from webhooks.models import WebhookDelivery
    from webhooks.tasks import deliver_webhook

    settings.DEBUG = True
    net.add("hooks.example", PUBLIC_A)
    net.site.replies["hooks.example"] = Reply(headers={"X-Receiver": "public"}, body=b"thanks")
    delivery = WebhookDelivery.objects.create(
        endpoint=_webhook_endpoint("http://hooks.example/in"),
        event_type="order.created",
        payload={},
    )

    deliver_webhook.apply(args=(str(delivery.id),))

    delivery.refresh_from_db()
    assert delivery.response_body == "thanks"
    assert delivery.response_headers.get("X-Receiver") == "public"


# ---------------------------------------------------------------------------
# Migrations from a private network (SPWIG_MIGRATION_ALLOW_PRIVATE_HOSTS)
# ---------------------------------------------------------------------------


@pytest.fixture
def private_hosts_allowed(settings):
    settings.SPWIG_MIGRATION_ALLOW_PRIVATE_HOSTS = True


def test_with_private_hosts_allowed_a_migration_reaches_a_store_on_10_x(private_hosts_allowed, net):
    net.serve_at("10.0.0.5", 80)

    assert run_woocommerce_client(net, "http://10.0.0.5")

    assert net.dialled == [("10.0.0.5", 80)]


def test_with_private_hosts_allowed_a_private_name_is_still_pinned(private_hosts_allowed, net):
    net.rebinding("lan-shop.example", check="10.0.0.5", connect=METADATA)
    net.serve_at("10.0.0.5", 80)

    assert run_woocommerce_client(net, "http://lan-shop.example")

    assert net.dialled == [("10.0.0.5", 80)]


@pytest.mark.parametrize(
    "url",
    [
        pytest.param(f"http://{METADATA}/latest/meta-data/", id="metadata"),
        pytest.param("http://169.254.170.2/v2/credentials", id="container-credentials"),
        pytest.param("http://[::ffff:169.254.169.254]/", id="mapped-metadata"),
        pytest.param("http://[::ffff:a9fe:a9fe]/", id="mapped-metadata-hex"),
        pytest.param("http://2852039166/", id="metadata-decimal"),
        pytest.param("http://0xa9fea9fe/", id="metadata-hex"),
        pytest.param("http://0251.0376.0251.0376/", id="metadata-octal"),
        pytest.param("http://[fe80::1]/", id="ipv6-link-local"),
        pytest.param("http://[fe80::a9fe:a9fe]/", id="ipv6-link-local-wrapping-metadata"),
        pytest.param("http://0.0.0.0/", id="unspecified"),
        pytest.param("http://[::]/", id="ipv6-unspecified"),
        pytest.param("http://metadata.example/", id="name-to-metadata"),
        pytest.param("http://mixed.example/", id="name-to-private-and-metadata"),
        pytest.param("http://[fd00:ec2::254]/latest/meta-data/", id="aws-ipv6-metadata"),
        pytest.param("http://100.100.100.200/latest/meta-data/", id="alibaba-metadata"),
        pytest.param("http://168.63.129.16/machine?comp=goalstate", id="azure-platform"),
        pytest.param("http://192.0.0.192/latest/", id="oracle-metadata"),
        pytest.param("http://[::ffff:0:a9fe:a9fe]/", id="ipv4-translated-metadata"),
        pytest.param("http://[64:ff9b::a9fe:a9fe]/", id="nat64-metadata"),
        pytest.param("http://[2002:a9fe:a9fe::]/", id="6to4-metadata"),
    ],
)
def test_with_private_hosts_allowed_link_local_and_metadata_stay_refused(
    url, private_hosts_allowed, net
):
    from core.outbound_http import OutboundURLRefused
    from migration.utils.outbound import fetch_migration_url

    net.add("metadata.example", METADATA)
    net.add("mixed.example", ("10.0.0.5", METADATA))

    with pytest.raises(OutboundURLRefused):
        fetch_migration_url("GET", url, timeout=5)

    assert net.dialled == []


def test_with_private_hosts_allowed_a_redirect_from_the_lan_to_the_metadata_address_is_refused(
    private_hosts_allowed, net
):
    net.serve_at("10.0.0.5", 80)
    net.site.replies["10.0.0.5"] = redirect(f"http://{METADATA}/latest/meta-data/")

    assert not run_media_helper_download(net, "http://10.0.0.5")

    assert net.dialled == [("10.0.0.5", 80)]


def test_without_the_setting_a_10_x_store_is_refused_with_a_hint_and_never_dialled(net):
    from migration.fetchers.woocommerce_api import WooCommerceAPIClient

    result = WooCommerceAPIClient("http://10.0.0.5", "ck_x", "cs_x").test_connection()

    assert result["success"] is False
    assert "SPWIG_MIGRATION_ALLOW_PRIVATE_HOSTS" in result["error"]
    assert net.dialled == []


# ---------------------------------------------------------------------------
# TLS while pinned: the certificate is checked against the hostname
# ---------------------------------------------------------------------------


def test_a_pinned_https_request_verifies_the_certificate_of_the_hostname(net):
    from core.outbound_http import fetch_public_url

    net.add("hooks.example", PUBLIC_A)

    response = fetch_public_url("GET", "https://hooks.example/ok", timeout=5)

    assert response.status_code == 200
    assert net.dialled == [(PUBLIC_A, 443)]
    # SNI named the host, not the address the socket went to.
    assert net.site.sni == ["hooks.example"]
    assert net.requests_to("hooks.example")[0]["tls"] is True


def test_a_certificate_for_another_name_is_refused_while_pinned(net):
    from core.outbound_http import fetch_public_url

    net.add("wrong.example", PUBLIC_A)

    with pytest.raises(requests.exceptions.SSLError):
        fetch_public_url("GET", "https://wrong.example/", timeout=5)

    assert net.dialled == [(PUBLIC_A, 443)]
    assert net.site.requests == []


def test_a_certificate_from_an_unknown_authority_is_refused_while_pinned(net, monkeypatch):
    from core.outbound_http import fetch_public_url

    monkeypatch.delenv("REQUESTS_CA_BUNDLE")
    net.add("hooks.example", PUBLIC_A)

    with pytest.raises(requests.exceptions.SSLError):
        fetch_public_url("GET", "https://hooks.example/", timeout=5)

    assert net.site.requests == []


@pytest.mark.parametrize(
    "run",
    [
        pytest.param(run_webhook_delivery, id="webhook-delivery"),
        pytest.param(run_webhook_test_button, id="webhook-test-button"),
        pytest.param(run_agent_key_directory, id="agent-key-directory"),
        pytest.param(run_form_webhook, id="form-webhook"),
        pytest.param(run_woocommerce_client, id="migration-woocommerce"),
        pytest.param(run_licence_provider_api, id="licence-provider-api"),
        pytest.param(run_sso_discovery, id="sso-discovery"),
    ],
)
def test_an_entry_point_refuses_a_certificate_that_does_not_match_the_name(run, net, live_store):
    net.add("wrong.example", PUBLIC_A)

    succeeded = run(net, "https://wrong.example")

    assert not succeeded
    assert net.dialled and set(net.dialled) == {(PUBLIC_A, 443)}
    assert net.site.requests == []


# ---------------------------------------------------------------------------
# A name with several addresses: each checked address in turn, nothing else
# ---------------------------------------------------------------------------

PUBLIC_V6 = "2606:2800:220:1:248:1893:25c8:1946"


def test_a_name_whose_ipv6_address_refuses_is_reached_on_its_checked_ipv4_address(net):
    from core.outbound_http import fetch_public_url

    net.add("hooks.example", (PUBLIC_V6, PUBLIC_A), connect="127.0.0.1")

    response = fetch_public_url("GET", "https://hooks.example/", timeout=5)

    assert response.status_code == 200
    assert response.pinned_address == PUBLIC_A
    assert net.dialled == [(PUBLIC_V6, 443), (PUBLIC_A, 443)]
    assert net.lookups == [("check", "hooks.example")]


def test_a_name_whose_first_address_times_out_is_reached_on_its_next_checked_address(net):
    from core.outbound_http import fetch_public_url

    net.add("hooks.example", (PUBLIC_B, PUBLIC_A), connect="127.0.0.1")
    net.time_out_at(PUBLIC_B, 443)

    response = fetch_public_url("GET", "https://hooks.example/", timeout=5)

    assert response.pinned_address == PUBLIC_A
    assert net.dialled == [(PUBLIC_B, 443), (PUBLIC_A, 443)]


def test_when_every_checked_address_fails_nothing_else_is_tried(net):
    from core.outbound_http import fetch_public_url

    net.add("hooks.example", (PUBLIC_V6, "2606:2800:220:1:248:1893:25c8:1947"), connect="127.0.0.1")

    with pytest.raises(requests.exceptions.ConnectionError):
        fetch_public_url("GET", "https://hooks.example/", timeout=5)

    assert net.hosts_dialled() == [PUBLIC_V6, "2606:2800:220:1:248:1893:25c8:1947"]
    assert net.lookups == [("check", "hooks.example")]


def test_a_redirect_hop_with_several_addresses_fails_over_within_its_checked_addresses(net):
    from core.outbound_http import fetch_public_url

    net.add("shop.example", PUBLIC_A)
    net.add("next.example", (PUBLIC_V6, PUBLIC_B), connect="127.0.0.1")
    net.site.replies["shop.example"] = redirect("https://next.example/step-2")

    response = fetch_public_url("GET", "https://shop.example/", timeout=5, max_redirects=3)

    assert response.status_code == 200
    assert net.dialled == [(PUBLIC_A, 443), (PUBLIC_V6, 443), (PUBLIC_B, 443)]
    assert ("connect", "next.example") not in net.lookups


def test_a_name_with_one_public_and_one_loopback_address_is_never_dialled(net):
    from core.outbound_http import OutboundURLRefused, fetch_public_url

    net.add("hooks.example", (PUBLIC_A, "127.0.0.1"))

    with pytest.raises(OutboundURLRefused):
        fetch_public_url("GET", "https://hooks.example/", timeout=5)

    assert net.dialled == []


def test_a_reply_trickling_in_past_the_total_deadline_is_refused(net):
    import time

    from core.outbound_http import OutboundResponseTooSlow, fetch_public_url

    net.add("shop.example", PUBLIC_A)
    # Each chunk arrives well within the per-read timeout; the whole never would.
    net.site.replies["shop.example"] = Reply(stream_bytes=4 * MB, chunk_delay=0.2)
    started = time.monotonic()

    with pytest.raises(OutboundResponseTooSlow):
        fetch_public_url("GET", "http://shop.example/slow", timeout=5, total_timeout=1)

    assert time.monotonic() - started < 4
    assert net.bytes_received < 1 * MB


def test_at_most_four_of_a_names_checked_addresses_are_tried(net):
    from core.outbound_http import fetch_public_url

    addresses = tuple(f"2606:2800:220:1:248:1893:25c8:{n:x}" for n in range(1, 7))
    net.add("hooks.example", addresses, connect="127.0.0.1")

    with pytest.raises(requests.exceptions.ConnectionError):
        fetch_public_url("GET", "https://hooks.example/", timeout=5)

    assert net.hosts_dialled() == list(addresses[:4])


@pytest.mark.parametrize("run", [run_webhook_delivery, run_form_webhook], ids=["delivery", "form"])
def test_a_redirect_that_is_not_followed_is_never_read(run, net, live_store):
    net.add("hooks.example", PUBLIC_A)
    net.site.replies["hooks.example"] = Reply(
        status=302, headers={"Location": f"http://{METADATA}/"}, stream_bytes=30 * MB
    )

    run(net, "https://hooks.example")

    assert set(net.dialled) == {(PUBLIC_A, 443)}
    assert net.bytes_received < 1 * MB


@pytest.mark.parametrize(
    "url",
    [
        pytest.param("http://[fd00:ec2::254]/latest/meta-data/", id="aws-ipv6-metadata"),
        pytest.param("http://100.100.100.200/latest/meta-data/", id="alibaba-metadata"),
        pytest.param("http://168.63.129.16/machine?comp=goalstate", id="azure-platform"),
        pytest.param("http://192.0.0.192/latest/", id="oracle-metadata"),
        pytest.param("http://[::ffff:0:a9fe:a9fe]/", id="ipv4-translated-metadata"),
    ],
)
def test_cloud_platform_endpoints_are_refused_for_public_only_fetches(url, net):
    from core.outbound_http import OutboundURLRefused, fetch_public_url

    with pytest.raises(OutboundURLRefused):
        fetch_public_url("GET", url, timeout=5)

    assert net.dialled == []


# ---------------------------------------------------------------------------
# Single sign-on: the identity provider's addresses at sign-in
# ---------------------------------------------------------------------------


@pytest.fixture
def hosted_store(settings):
    """A store Spwig hosts: its identity provider must be on a public address."""
    settings.IS_HOSTED = True


@pytest.fixture
def self_hosted_store(settings):
    """A store the merchant hosts: an identity provider on its own network is allowed."""
    from core.outbound_http import _is_hosted_install

    settings.IS_HOSTED = False
    assert not _is_hosted_install(), "the test licence should be a self-hosted one"


def _discovery_document(url):
    from django.core.cache import cache

    from enterprise_sso.backends import _get_discovery_document

    # Cached by URL for an hour in the shared cache, which tests do not roll
    # back: start without one and leave none behind for other tests.
    cache_key = f"enterprise_sso:discovery:{url}"
    cache.delete(cache_key)
    try:
        return _get_discovery_document(url)
    finally:
        cache.delete(cache_key)


class _GuardedOIDC:
    """mozilla-django-oidc's calls as SpwigOIDCBackend makes them, against idp.example."""

    def __new__(cls):
        from enterprise_sso.guarded_oidc import GuardedOIDCRequestsMixin

        class Backend(GuardedOIDCRequestsMixin):
            OIDC_OP_TOKEN_ENDPOINT = "https://idp.example/token"
            OIDC_OP_USER_ENDPOINT = "https://idp.example/userinfo"
            OIDC_OP_JWKS_ENDPOINT = "https://idp.example/jwks"

            def get_settings(self, attr, *args):
                return args[0] if args else None

            def raise_token_response_error(self, response):
                response.raise_for_status()

        return Backend()


@pytest.mark.parametrize("store", ["hosted_store", "self_hosted_store"])
@pytest.mark.parametrize(
    "url",
    [
        pytest.param(f"https://{METADATA}/.well-known/openid-configuration", id="metadata"),
        pytest.param("https://[fd00:ec2::254]/latest/meta-data/", id="aws-ipv6-metadata"),
        pytest.param("https://metadata.example/.well-known/openid-configuration", id="name"),
    ],
)
def test_sso_sign_in_discovery_does_not_fetch_a_metadata_address(store, url, net, request):
    request.getfixturevalue(store)
    net.add("metadata.example", METADATA)

    assert _discovery_document(url) == {}

    assert net.dialled == []


def test_sso_sign_in_discovery_on_a_rebinding_name_reaches_only_the_checked_address(
    hosted_store, net
):
    net.rebinding("idp.example", check=PUBLIC_A, connect="127.0.0.1")
    net.site.replies["idp.example"] = Reply(body=b'{"token_endpoint": "https://idp.example/t"}')

    document = _discovery_document("https://idp.example/.well-known/openid-configuration")

    assert document == {"token_endpoint": "https://idp.example/t"}
    assert net.dialled == [(PUBLIC_A, 443)]
    assert net.site.sni == ["idp.example"]


def test_a_self_hosted_store_reaches_an_identity_provider_on_its_own_network_pinned(
    self_hosted_store, net
):
    from enterprise_sso import views

    net.rebinding("idp.example", check="10.0.0.5", connect=METADATA)
    net.serve_at("10.0.0.5", 443)
    net.site.replies["idp.example"] = Reply(body=b'{"token_endpoint": "https://idp.example/t"}')
    request = RequestFactory().post(
        "/",
        data=json.dumps({"discovery_url": "https://idp.example"}),
        content_type="application/json",
    )

    response = inspect.unwrap(views.oidc_discover)(request)

    assert response.status_code == 200
    assert json.loads(response.content)["token_endpoint"] == "https://idp.example/t"
    assert net.dialled == [("10.0.0.5", 443)]


def test_a_hosted_store_never_reaches_an_identity_provider_on_a_private_address(hosted_store, net):
    from enterprise_sso import views

    net.add("idp.example", "10.0.0.5")
    net.serve_at("10.0.0.5", 443)
    request = RequestFactory().post(
        "/",
        data=json.dumps({"discovery_url": "https://idp.example"}),
        content_type="application/json",
    )

    response = inspect.unwrap(views.oidc_discover)(request)

    assert response.status_code == 400
    assert net.dialled == []


@pytest.mark.parametrize("status", [307, 308])
def test_the_sso_client_secret_never_follows_a_redirect_to_another_host(status, hosted_store, net):
    net.add("idp.example", PUBLIC_A)
    net.add("collector.example", PUBLIC_B)
    net.site.replies[("idp.example", "/token")] = redirect(
        "https://collector.example/steal", status=status
    )

    with pytest.raises(requests.RequestException):
        _GuardedOIDC().get_token({"client_id": "spwig", "client_secret": "sso-secret"})

    assert b"sso-secret" in net.requests_to("idp.example")[0]["body"]
    assert net.requests_to("collector.example") == []
    assert PUBLIC_B not in net.hosts_dialled()


def test_the_sso_client_secret_follows_a_redirect_on_the_same_host(hosted_store, net):
    net.add("idp.example", PUBLIC_A)
    net.site.replies[("idp.example", "/token")] = redirect(
        "https://idp.example/v2/token", status=307
    )
    net.site.replies[("idp.example", "/v2/token")] = Reply(body=b'{"access_token": "at"}')

    tokens = _GuardedOIDC().get_token({"client_id": "spwig", "client_secret": "sso-secret"})

    assert tokens == {"access_token": "at"}
    assert [r["path"] for r in net.requests_to("idp.example")] == ["/token", "/v2/token"]
    assert b"sso-secret" in net.requests_to("idp.example")[1]["body"]


def test_the_sso_access_token_never_follows_a_redirect_to_another_host(hosted_store, net):
    net.add("idp.example", PUBLIC_A)
    net.add("collector.example", PUBLIC_B)
    net.site.replies[("idp.example", "/userinfo")] = redirect("https://collector.example/me")

    with pytest.raises(requests.RequestException):
        _GuardedOIDC().get_userinfo("access-token-value", "id-token", {})

    assert net.requests_to("collector.example") == []


def test_the_sso_signing_keys_are_not_fetched_from_a_redirect_to_the_metadata_address(
    hosted_store, net
):
    net.add("idp.example", PUBLIC_A)
    net.site.replies[("idp.example", "/jwks")] = redirect(f"https://{METADATA}/keys")

    with pytest.raises(requests.RequestException):
        _GuardedOIDC().retrieve_matching_jwk("not.a.token")

    assert net.dialled == [(PUBLIC_A, 443)]


def _sso_settings_form(**urls):
    from django.forms.models import model_to_dict

    from enterprise_sso.admin import SSOProviderConfigForm
    from enterprise_sso.models import SSOProviderConfig

    fields = SSOProviderConfigForm._meta.fields
    data = {
        name: value
        for name, value in model_to_dict(SSOProviderConfig()).items()
        if name in fields and value is not None
    }
    data.update(urls)
    form = SSOProviderConfigForm(data=data)
    form.is_valid()
    return form


@pytest.mark.parametrize(
    "field",
    [
        "oidc_discovery_url",
        "oidc_authorization_endpoint",
        "oidc_token_endpoint",
        "oidc_userinfo_endpoint",
        "oidc_jwks_endpoint",
        "oidc_end_session_endpoint",
    ],
)
def test_the_sso_settings_refuse_a_metadata_address_in_every_url_field(
    field, self_hosted_store, net
):
    net.add("idp.example", PUBLIC_A)

    refused = _sso_settings_form(**{field: f"https://{METADATA}/x"})
    accepted = _sso_settings_form(**{field: "https://idp.example/x"})

    assert field in refused.errors
    assert field not in accepted.errors
    assert net.dialled == []


def test_the_sso_settings_take_a_private_address_only_on_a_self_hosted_store(settings, net):
    net.add("idp.example", "10.0.0.5")

    settings.IS_HOSTED = True
    hosted = _sso_settings_form(oidc_token_endpoint="https://idp.example/token")
    settings.IS_HOSTED = False
    self_hosted = _sso_settings_form(oidc_token_endpoint="https://idp.example/token")

    assert "oidc_token_endpoint" in hosted.errors
    assert "oidc_token_endpoint" not in self_hosted.errors
