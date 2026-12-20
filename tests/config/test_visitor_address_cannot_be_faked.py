"""
The visitor's address is the one they cannot choose (core/client_ip.py).

Throttles, IP allowlists, lockouts and audit lines all read it, so a made-up
X-Forwarded-For, CF-Connecting-IP or True-Client-IP must never change it.
"""

from unittest import mock

import pytest
from django.http import HttpResponse
from django.test import RequestFactory, override_settings
from rest_framework.request import Request

from core.api.throttling import BurstRateThrottle, GiftCardBalanceAnonThrottle
from core.authentication import APITokenAuthentication
from core.client_ip import client_ip, cloudflare_edge_ip
from core.middleware.client_ip import ClientIPMiddleware

PROXY = "172.18.0.5"  # the bundled nginx, on Docker's network
CLOUDFLARE_EDGE = "172.67.10.20"  # inside Cloudflare's published ranges
STRANGER = "203.0.113.50"  # a machine anyone can run
CUSTOMER_A = "198.51.100.10"
CUSTOMER_B = "198.51.100.11"
MADE_UP = "192.0.2.99"
FORGED = {
    "HTTP_X_FORWARDED_FOR": MADE_UP,
    "HTTP_CF_CONNECTING_IP": MADE_UP,
    "HTTP_TRUE_CLIENT_IP": MADE_UP,
    "HTTP_X_CLIENT_IP": MADE_UP,
    "HTTP_FORWARDED": f"for={MADE_UP}",
}


def through_middleware(peer, behind_cloudflare=False, **headers):
    """Run a request through ClientIPMiddleware and return it as the views see it."""
    seen = {}

    def view(request):
        seen["request"] = request
        return HttpResponse()

    with override_settings(BEHIND_CLOUDFLARE=behind_cloudflare):
        middleware = ClientIPMiddleware(view)
    middleware(RequestFactory().get("/", REMOTE_ADDR=peer, **headers))
    return seen["request"]


def test_made_up_forwarding_headers_never_change_the_visitor_address():
    for peer in (STRANGER, PROXY, CLOUDFLARE_EDGE):
        for cloudflare in (False, True):
            request = through_middleware(peer, behind_cloudflare=cloudflare, **FORGED)
            expected = MADE_UP if (peer, cloudflare) == (CLOUDFLARE_EDGE, True) else peer
            if expected == MADE_UP:
                continue  # Cloudflare itself says so; covered by the Cloudflare tests below
            assert client_ip(request) == expected


def test_x_forwarded_for_is_not_a_new_guest_allowance():
    """A visitor sending a different X-Forwarded-For each time stays one guest for throttles."""
    keys = set()
    for number in range(5):
        request = through_middleware(
            STRANGER, HTTP_X_FORWARDED_FOR=f"192.0.2.{number}, 192.0.2.{number + 100}"
        )
        throttle = BurstRateThrottle()
        keys.add(throttle.get_cache_key(Request(request), view=None))
    assert len(keys) == 1


def test_gift_card_throttle_counts_the_visitor_address_not_a_header():
    keys = {
        GiftCardBalanceAnonThrottle().get_cache_key(
            Request(through_middleware(STRANGER, HTTP_X_FORWARDED_FOR=f"192.0.2.{n}")), view=None
        )
        for n in range(3)
    }
    assert len(keys) == 1


def test_behind_cloudflare_each_customer_gets_their_own_guest_allowance():
    keys = {}
    for customer in (CUSTOMER_A, CUSTOMER_B):
        request = through_middleware(
            CLOUDFLARE_EDGE,
            behind_cloudflare=True,
            HTTP_CF_CONNECTING_IP=customer,
            HTTP_X_FORWARDED_FOR=MADE_UP,
        )
        assert client_ip(request) == customer
        assert cloudflare_edge_ip(request) == CLOUDFLARE_EDGE
        keys[customer] = BurstRateThrottle().get_cache_key(Request(request), view=None)
    assert keys[CUSTOMER_A] != keys[CUSTOMER_B]


def test_cloudflare_through_the_store_proxy_is_believed_when_the_store_says_so():
    request = through_middleware(
        PROXY,
        behind_cloudflare=True,
        HTTP_X_REAL_IP=CLOUDFLARE_EDGE,
        HTTP_CF_CONNECTING_IP=CUSTOMER_A,
    )
    assert client_ip(request) == CUSTOMER_A


def test_cf_connecting_ip_is_ignored_when_the_store_is_not_behind_cloudflare():
    """Anyone can send requests from Cloudflare's addresses with any CF-Connecting-IP."""
    request = through_middleware(CLOUDFLARE_EDGE, HTTP_CF_CONNECTING_IP=MADE_UP)
    assert client_ip(request) == CLOUDFLARE_EDGE
    assert cloudflare_edge_ip(request) is None


def test_cf_connecting_ip_from_outside_cloudflare_is_ignored_even_when_behind_it():
    request = through_middleware(STRANGER, behind_cloudflare=True, HTTP_CF_CONNECTING_IP=MADE_UP)
    assert client_ip(request) == STRANGER


def test_without_cloudflare_the_trusted_proxys_x_real_ip_is_the_visitor():
    request = through_middleware(
        PROXY,
        HTTP_X_REAL_IP=CUSTOMER_A,
        HTTP_CF_CONNECTING_IP=MADE_UP,
        **{"HTTP_TRUE_CLIENT_IP": MADE_UP},
    )
    assert client_ip(request) == CUSTOMER_A


def test_an_untrusted_peers_headers_are_ignored():
    request = through_middleware(STRANGER, HTTP_X_REAL_IP=MADE_UP, **FORGED)
    assert client_ip(request) == STRANGER


def test_a_made_up_edge_marker_cannot_be_sent_as_a_header():
    request = through_middleware(STRANGER, **{"HTTP_SPWIG_EDGE_ADDR": CLOUDFLARE_EDGE})
    assert cloudflare_edge_ip(request) is None


@pytest.mark.parametrize("header_value", [MADE_UP, "10.0.0.1", "127.0.0.1"])
def test_api_token_allowlist_is_checked_against_the_real_address(header_value):
    """Naming an allowed address in X-Forwarded-For does not pass an API token's allowlist."""
    request = through_middleware(STRANGER, **{**FORGED, "HTTP_X_FORWARDED_FOR": header_value})
    assert APITokenAuthentication()._get_client_ip(request) == STRANGER


def test_sync_token_allowlist_is_checked_against_the_real_address():
    from migration.sync import authentication as sync_auth

    request = through_middleware(STRANGER, **FORGED)
    request.META["HTTP_AUTHORIZATION"] = "SyncToken abc"
    request.is_secure = lambda: True
    with mock.patch.object(sync_auth, "validate_api_token", return_value=None) as validate:
        with pytest.raises(sync_auth.SyncTokenAuthError):
            sync_auth.authenticate_sync_request(request)
    assert validate.call_args.kwargs["ip_address"] == STRANGER
