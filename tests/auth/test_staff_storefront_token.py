"""
A staff member's storefront API token is a customer's token.

Customer sign-in (/api/accounts/login/) gives anyone with a password a storefront
token ("Authorization: Token ...") that never expires, staff who shop included,
and for a password-only account it needs no 2FA. It must not work as a staff
sign-in: the Merchant app and till APIs ignore it, staff REST endpoints refuse it,
and customer endpoints that show staff every record show it the caller's own
records only. The same person's browser session keeps its staff access.

The store owner (a superuser) is used throughout: if their token is refused,
everyone's is.
"""

import itertools

import pytest
from django.test import Client
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate

from staff_roles.decorators import requires_permission
from tests.auth.conftest import MODEL_BACKEND, PASSWORD
from tests.factories import AddressFactory, OrderFactory, UserFactory, VoucherFactory

_client_numbers = itertools.count(1)


def _client(**extra):
    # Sign-in endpoints allow 5 calls a minute per client address.
    return Client(REMOTE_ADDR=f"192.0.2.{next(_client_numbers) % 250 + 1}", **extra)


def _sign_in(url, data):
    resp = _client().post(url, data, content_type="application/json")
    assert resp.status_code == 200, resp.content
    return resp.json()


@pytest.fixture
def owner_token(staff_user, auth_settings):
    """The owner's storefront token, from the storefront's own sign-in."""
    body = _sign_in("/api/accounts/login/", {"username": staff_user.username, "password": PASSWORD})
    return body["data"]["token"]


def with_token(token):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
    return client


@pytest.fixture
def owner_session(staff_user, auth_settings):
    client = APIClient()
    client.force_login(staff_user, backend=MODEL_BACKEND)
    return client


def _rows(resp):
    body = resp.json()
    return body["results"] if isinstance(body, dict) and "results" in body else body


# ---------------------------------------------------------------------------
# The Merchant app and till APIs take only their own sign-ins
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("url", ["/api/admin/auth/profile/", "/api/admin/orders/"])
def test_staff_storefront_token_does_not_sign_in_to_the_merchant_app_api(
    staff_user, owner_token, url
):
    app = _sign_in(
        "/api/admin/auth/login/",
        {
            "email": staff_user.email,
            "password": PASSWORD,
            "device_id": "owner-phone",
            "device_name": "Phone",
        },
    )
    app_access = app["data"]["tokens"]["access_token"]
    assert _client(HTTP_AUTHORIZATION=f"Bearer {app_access}").get(url).status_code == 200

    anonymous = _client().get(url)
    resp = with_token(owner_token).get(url)

    assert resp.status_code in (401, 403)
    assert resp.status_code == anonymous.status_code  # as if not signed in at all


def test_staff_storefront_token_does_not_sign_in_to_the_till_api(staff_user, owner_token):
    till = _sign_in("/api/pos/auth/login/", {"email": staff_user.email, "password": PASSWORD})
    url = "/api/pos/categories/"
    assert _client(HTTP_AUTHORIZATION=f"Bearer {till['access_token']}").get(url).status_code == 200

    anonymous = _client().get(url)
    resp = with_token(owner_token).get(url)

    assert resp.status_code in (401, 403)
    assert resp.status_code == anonymous.status_code


@pytest.mark.parametrize("stored", ["current", "deleted"])
def test_merchant_app_sign_in_still_works_for_a_client_sending_its_storefront_token(
    staff_user, owner_token, stored
):
    """Clients send their stored token on every call; the app's sign-in ignores it,
    even one that no longer exists."""
    if stored == "deleted":
        Token.objects.filter(key=owner_token).delete()
    resp = _client(HTTP_AUTHORIZATION=f"Token {owner_token}").post(
        "/api/admin/auth/login/",
        {
            "email": staff_user.email,
            "password": PASSWORD,
            "device_id": "owner-phone",
            "device_name": "Phone",
        },
        content_type="application/json",
    )
    assert resp.status_code == 200, resp.content
    assert resp.json()["data"]["tokens"]["access_token"]


# ---------------------------------------------------------------------------
# Staff REST endpoints elsewhere refuse it; the session still works
# ---------------------------------------------------------------------------


@pytest.fixture
def voucher(db):
    return VoucherFactory(code="STAFFONLY10")


# name -> (method, url for the voucher)
STAFF_ENDPOINTS = {
    "menus": ("get", lambda v: "/api/menu/"),
    "help topics": ("get", lambda v: "/api/core/help/topics/"),
    "media library": ("get", lambda v: "/api/media/assets/"),
    "webhooks": ("get", lambda v: "/api/webhooks/endpoints/"),
    "delete a voucher": ("delete", lambda v: f"/api/vouchers/vouchers/{v.pk}/"),
}


@pytest.mark.parametrize("endpoint", STAFF_ENDPOINTS)
def test_staff_storefront_token_is_refused_by_staff_endpoints(
    owner_token, owner_session, voucher, endpoint
):
    method, url_for = STAFF_ENDPOINTS[endpoint]
    url = url_for(voucher)

    assert getattr(with_token(owner_token), method)(url).status_code == 403
    # The same person, signed in to the admin, gets through
    assert getattr(owner_session, method)(url).status_code in (200, 204)


# ---------------------------------------------------------------------------
# Customer endpoints: the caller's own records, and only those
# ---------------------------------------------------------------------------


def test_staff_storefront_token_still_reaches_their_own_customer_records(staff_user, owner_token):
    mine = AddressFactory(user=staff_user, name="Owner at home")
    theirs = AddressFactory(user=UserFactory(), name="Someone else")
    client = with_token(owner_token)

    profile = client.get("/api/accounts/profile/")
    addresses = client.get("/api/addresses/")

    assert profile.status_code == 200
    assert profile.json()["data"]["email"] == staff_user.email
    assert addresses.status_code == 200
    ids = {row["id"] for row in _rows(addresses)}
    assert mine.pk in ids and theirs.pk not in ids


def test_staff_storefront_token_lists_only_their_own_orders(staff_user, owner_token):
    mine = OrderFactory(user=staff_user)
    theirs = OrderFactory(user=UserFactory())

    listed = {row["order_number"] for row in _rows(with_token(owner_token).get("/api/orders/"))}

    assert mine.order_number in listed and theirs.order_number not in listed


def test_staff_storefront_token_cannot_open_someone_elses_order(owner_token, owner_session):
    theirs = OrderFactory(user=UserFactory())
    url = f"/api/orders/{theirs.order_number}/"

    assert owner_session.get(url).status_code == 200  # staff session: every order
    assert with_token(owner_token).get(url).status_code == 404


def test_staff_storefront_token_lists_only_vouchers_issued_to_them(
    staff_user, owner_token, owner_session
):
    mine = VoucherFactory(code="MINE10", issued_to=staff_user)
    general = VoucherFactory(code="EVERYONE10")
    url = "/api/vouchers/vouchers/"

    with_session = {row["code"] for row in _rows(owner_session.get(url))}
    with_token_ = {row["code"] for row in _rows(with_token(owner_token).get(url))}

    assert {"MINE10", "EVERYONE10"} <= with_session  # staff session: every code
    assert with_token_ == {mine.code}
    assert general.code not in with_token_


# ---------------------------------------------------------------------------
# requires_permission: the owner's storefront token is refused too
# ---------------------------------------------------------------------------


@api_view(["GET"])
@requires_permission("catalog.view_brand", ajax=True)
def _brand_report(request):
    """A REST view gated on a model permission, as staff views are."""
    return Response({"brands": []})


def test_requires_permission_refuses_a_storefront_token_even_for_the_owner(staff_user, owner_token):
    factory = APIRequestFactory()
    by_token = factory.get("/api/brand-report/", HTTP_AUTHORIZATION=f"Token {owner_token}")
    by_session = factory.get("/api/brand-report/")
    force_authenticate(by_session, user=staff_user)

    assert _brand_report(by_token).status_code == 403
    assert _brand_report(by_session).status_code == 200
