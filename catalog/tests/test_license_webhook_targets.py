"""
Licence webhook subscriptions only deliver to public HTTPS addresses.

A subscription took any URL, so the store could be made to send requests into
its own network or to a cloud metadata address, and deliveries followed
redirects wherever they led.
"""

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError

from catalog.models import WebhookSubscription
from catalog.services.webhook_dispatcher import deliver_license_webhook

pytestmark = [pytest.mark.django_db]


@pytest.fixture
def live_store(settings):
    """A real install: the address check is skipped with DEBUG on, as in development."""
    settings.DEBUG = False


PUBLIC_HTTPS = "https://93.184.216.34/licence-hook"  # an IP literal: no DNS lookup needed
PAYLOAD = {"event": "license.activated", "license": {"key": "ABCDE"}}


def _subscription(url, **fields):
    fields.setdefault("max_retries", 0)
    return WebhookSubscription(
        name="Licence server", url=url, secret="hook-secret", events=["license.activated"], **fields
    )


def _counts(subscription):
    subscription.refresh_from_db()
    return (
        subscription.total_deliveries,
        subscription.successful_deliveries,
        subscription.failed_deliveries,
    )


# ---------------------------------------------------------------------------
# Saving a subscription
# ---------------------------------------------------------------------------


def test_a_public_https_address_is_accepted(live_store):
    _subscription(PUBLIC_HTTPS).full_clean()


@pytest.mark.parametrize(
    "url",
    [
        pytest.param("https://127.0.0.1/hook", id="loopback"),
        pytest.param("https://localhost/hook", id="loopback-by-name"),
        pytest.param("https://[::1]/hook", id="ipv6-loopback"),
        pytest.param("https://10.1.2.3/hook", id="private-10"),
        pytest.param("https://172.16.5.4/hook", id="private-172"),
        pytest.param("https://192.168.1.20/hook", id="private-192"),
        pytest.param("https://[fd00::1]/hook", id="ipv6-private"),
        pytest.param("https://169.254.169.254/latest/meta-data/", id="link-local-metadata"),
        pytest.param("https://100.64.0.1/hook", id="cgnat"),
        pytest.param("http://93.184.216.34/licence-hook", id="not-https"),
    ],
)
def test_an_internal_or_plain_http_address_is_refused(live_store, url):
    with pytest.raises(ValidationError) as refused:
        _subscription(url).full_clean()

    assert "url" in refused.value.message_dict


# ---------------------------------------------------------------------------
# Delivering
# ---------------------------------------------------------------------------


def test_delivery_skips_an_internal_address_saved_before_the_check(live_store):
    subscription = _subscription("https://10.1.2.3/hook", max_retries=3)
    subscription.save()  # as an older subscription would have been, unchecked

    with patch("catalog.services.webhook_dispatcher.send_webhook_request") as post:
        deliver_license_webhook.apply(args=(subscription.pk, PAYLOAD))

    post.assert_not_called()
    assert _counts(subscription) == (1, 0, 1)


def test_delivery_to_a_public_address_is_sent(live_store):
    subscription = _subscription(PUBLIC_HTTPS)
    subscription.save()

    with patch("catalog.services.webhook_dispatcher.send_webhook_request") as post:
        post.return_value.status_code = 200
        deliver_license_webhook.apply(args=(subscription.pk, PAYLOAD))

    assert post.call_count == 1
    assert post.call_args.args[0] == PUBLIC_HTTPS
    assert _counts(subscription) == (1, 1, 0)


class _Receiver(BaseHTTPRequestHandler):
    """/hook answers 200, /moved redirects to /elsewhere; every path hit is recorded."""

    hits = []

    def do_POST(self):
        self.hits.append(self.path)
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.path == "/moved":
            self.send_response(307)
            self.send_header("Location", "/elsewhere")
        else:
            self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        """A followed 302 or 303 would arrive as a GET."""
        self.do_POST()

    def log_message(self, *args):
        pass


@pytest.fixture
def receiver(settings):
    """A real HTTP endpoint on this machine (the address check is off with DEBUG on)."""
    settings.DEBUG = True
    _Receiver.hits = []
    server = HTTPServer(("127.0.0.1", 0), _Receiver)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", _Receiver.hits
    finally:
        server.shutdown()
        server.server_close()


def test_delivery_reaches_a_plain_endpoint(receiver):
    base, hits = receiver
    subscription = _subscription(f"{base}/hook")
    subscription.save()

    deliver_license_webhook.apply(args=(subscription.pk, PAYLOAD))

    assert hits == ["/hook"]
    assert _counts(subscription) == (1, 1, 0)


def test_delivery_does_not_follow_a_redirect_and_counts_it_as_failed(receiver):
    base, hits = receiver
    subscription = _subscription(f"{base}/moved")
    subscription.save()

    deliver_license_webhook.apply(args=(subscription.pk, PAYLOAD))

    assert hits == ["/moved"]  # never /elsewhere
    assert _counts(subscription) == (1, 0, 1)
