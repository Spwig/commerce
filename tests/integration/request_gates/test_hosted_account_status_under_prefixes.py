"""A Spwig-hosted store's subscription status holds under every URL prefix.

The status (suspended, read-only, cancelled) was applied at ``/en/admin/`` and
``/api/admin/`` but not under a market (``/nz/en/admin/``, ``/nz/api/admin/``) or a
subpath install, where the admin stayed fully open. A cancelled store also sent a
signed-in staff member round between the admin and its sign-in page for ever.
"""

import json
import uuid

import pytest
from django.contrib.messages import get_messages
from django.test import Client
from rest_framework.authtoken.models import Token

from admin_api.models import MobileAuthToken
from catalog.models import Brand
from core.hosted_account_status import hosted_account_url
from core.models import APIToken

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db

CREATE_BRAND_API = "/api/admin/brands/create/"
SUBSCRIPTION_PAGE = hosted_account_url("hosting_reactivate")
CANCELLED_HEADING = "Your subscription has been cancelled"
SUSPENDED_MESSAGE = "Your account is currently suspended."


def _brand_form(name):
    slug = name.lower().replace(" ", "-")
    return {"name": name, "name_en": name, "slug": slug, "show_brand_page": "on"}


def _create_brand_through_the_api(client, url, name):
    return client.post(url, json.dumps({"name": name}), content_type="application/json")


# --- Suspended and read-only: reads stay open, writes are refused -------------------


@pytest.mark.parametrize("status", ["suspended", "read_only"])
@pytest.mark.parametrize("prefix", ["", "/nz"])
def test_a_suspended_or_read_only_store_refuses_brand_creation_on_the_admin_api(
    market, hosted_account, signed_in, owner, status, prefix
):
    hosted_account(status)

    response = _create_brand_through_the_api(
        signed_in(owner), prefix + CREATE_BRAND_API, "Refused Brand"
    )

    assert response.status_code == 403
    assert response.json()["error"] == "account_suspended"
    assert not Brand.objects.filter(name="Refused Brand").exists()


@pytest.mark.parametrize("status", ["suspended", "read_only"])
def test_a_suspended_or_read_only_store_refuses_brand_creation_on_the_admin_api_under_a_subpath(
    subpath, hosted_account, signed_in, owner, status
):
    hosted_account(status)

    response = _create_brand_through_the_api(signed_in(owner), CREATE_BRAND_API, "Refused Brand")

    assert response.status_code == 403
    assert not Brand.objects.filter(name="Refused Brand").exists()


def test_an_active_hosted_store_creates_the_brand_on_the_admin_api_under_a_market(
    market, hosted_account, signed_in, owner
):
    hosted_account("active")

    response = _create_brand_through_the_api(
        signed_in(owner), "/nz" + CREATE_BRAND_API, "Allowed Brand"
    )

    assert response.status_code == 201
    assert Brand.objects.filter(name="Allowed Brand").exists()


# --- The merchant app and API tokens: the user is only known inside DRF -----------


def _merchant_app(user):
    access, _refresh = MobileAuthToken.create_token_pair(user, device_id="gate-test-device")
    return Client(HTTP_AUTHORIZATION=f"Bearer {access.token}")


def _merchant_api_token(user):
    token = APIToken.objects.create(
        name="gate test token",
        token=f"tok_{uuid.uuid4().hex}",
        token_type="custom",
        created_by=user,
        scopes={"brands": "write"},
        is_active=True,
    )
    return Client(HTTP_AUTHORIZATION=f"Bearer {token.token}")


def _drf_token(user):
    token, _created = Token.objects.get_or_create(user=user)
    return Client(HTTP_AUTHORIZATION=f"Token {token.key}")


@pytest.mark.parametrize("status", ["suspended", "read_only"])
@pytest.mark.parametrize("credential", [_merchant_app, _merchant_api_token])
def test_a_suspended_or_read_only_store_refuses_brand_creation_from_a_token(
    hosted_account, owner, status, credential
):
    hosted_account(status)

    response = _create_brand_through_the_api(credential(owner), CREATE_BRAND_API, "App Brand")

    assert response.status_code == 403
    assert response.json()["error"] == "account_suspended"
    assert not Brand.objects.filter(name="App Brand").exists()


def test_a_suspended_store_refuses_brand_creation_from_the_merchant_app_under_a_market(
    market, hosted_account, owner
):
    hosted_account("suspended")

    response = _create_brand_through_the_api(
        _merchant_app(owner), "/nz" + CREATE_BRAND_API, "App Brand"
    )

    assert response.status_code == 403
    assert response.json()["error"] == "account_suspended"
    assert not Brand.objects.filter(name="App Brand").exists()


@pytest.mark.parametrize("credential", [_merchant_app])
def test_a_suspended_store_still_answers_reads_from_a_token(hosted_account, owner, credential):
    hosted_account("suspended")

    assert credential(owner).get("/api/admin/brands/").status_code == 200


@pytest.mark.parametrize("credential", [_merchant_app, _merchant_api_token])
def test_a_cancelled_store_refuses_even_reads_from_a_token(hosted_account, owner, credential):
    hosted_account("cancelled")

    response = credential(owner).get("/api/admin/brands/")

    assert response.status_code == 403
    assert response.json()["error"] == "account_cancelled"


# --- Storefront "Token" sign-ins: never a sign-in on the staff APIs, held to the status
# on the storefront APIs ------------------------------------------------------------

STOREFRONT_ADDRESSES_API = "/api/accounts/addresses/"


def test_a_storefront_token_does_not_sign_in_to_the_merchant_app_api(hosted_account, owner):
    hosted_account("suspended")

    response = _create_brand_through_the_api(_drf_token(owner), CREATE_BRAND_API, "App Brand")

    assert response.status_code in (401, 403)
    assert response.json().get("error") != "account_suspended"
    assert not Brand.objects.filter(name="App Brand").exists()


@pytest.mark.parametrize("status", ["suspended", "read_only"])
def test_a_staff_members_storefront_token_is_held_to_the_hosted_status(
    hosted_account, owner, status
):
    hosted_account(status)

    response = _drf_token(owner).post(
        STOREFRONT_ADDRESSES_API, data=json.dumps({}), content_type="application/json"
    )

    assert response.status_code == 403
    assert response.json()["error"] == "account_suspended"


def test_a_customers_storefront_token_is_not_held_to_the_hosted_status(hosted_account, db):
    from django.contrib.auth import get_user_model

    hosted_account("suspended")
    customer = get_user_model().objects.create_user(
        "gates-customer", "gates-customer@shop.test.invalid", PASSWORD
    )

    response = _drf_token(customer).post(
        STOREFRONT_ADDRESSES_API, data=json.dumps({}), content_type="application/json"
    )

    assert response.status_code != 403


def test_an_active_hosted_store_creates_the_brand_from_the_merchant_app(hosted_account, owner):
    hosted_account("active")

    response = _create_brand_through_the_api(_merchant_app(owner), CREATE_BRAND_API, "App Brand")

    assert response.status_code == 201
    assert Brand.objects.filter(name="App Brand").exists()


def test_the_merchant_app_can_still_sign_out_of_a_cancelled_store(hosted_account, owner):
    hosted_account("cancelled")

    response = _merchant_app(owner).post("/api/admin/auth/logout/")

    assert response.status_code != 403


@pytest.mark.parametrize("status", ["suspended", "read_only"])
@pytest.mark.parametrize("prefix", ["", "/nz"])
def test_a_suspended_or_read_only_store_refuses_to_add_a_brand_in_the_admin(
    market, hosted_account, signed_in, owner, status, prefix
):
    hosted_account(status)
    url = prefix + "/en/admin/catalog/brand/add/"

    response = signed_in(owner).post(url, _brand_form("Refused Brand"))

    assert response.status_code == 302
    assert response["Location"] == url
    assert any(SUSPENDED_MESSAGE in str(message) for message in get_messages(response.wsgi_request))
    assert not Brand.objects.filter(name="Refused Brand").exists()


def test_a_suspended_store_refuses_to_add_a_brand_in_the_admin_under_a_subpath(
    subpath, hosted_account, signed_in, owner
):
    hosted_account("suspended")

    response = signed_in(owner).post("/en/admin/catalog/brand/add/", _brand_form("Refused Brand"))

    assert response.status_code == 302
    assert response["Location"] == "/shop/en/admin/catalog/brand/add/"
    assert not Brand.objects.filter(name="Refused Brand").exists()


def test_an_active_hosted_store_adds_the_brand_in_the_admin_under_a_market(
    market, hosted_account, signed_in, owner
):
    hosted_account("active")

    signed_in(owner).post("/nz/en/admin/catalog/brand/add/", _brand_form("Allowed Brand"))

    assert Brand.objects.filter(name="Allowed Brand").exists()


@pytest.mark.parametrize("status", ["suspended", "read_only"])
def test_a_suspended_or_read_only_store_still_shows_the_admin_under_a_market(
    market, hosted_account, signed_in, owner, status
):
    hosted_account(status)

    assert signed_in(owner).get("/nz/en/admin/catalog/brand/").status_code == 200


# --- Cancelled: a "subscription cancelled" page, never a redirect loop -------------


@pytest.mark.parametrize(
    "path", ["/en/admin/", "/nz/en/admin/", "/nz/en/admin/orders/order/", "/nz/de/admin/"]
)
def test_a_cancelled_store_shows_the_subscription_cancelled_page(
    market, hosted_account, signed_in, owner, path
):
    hosted_account("cancelled")

    response = signed_in(owner).get(path)

    assert response.status_code == 403
    body = response.content.decode()
    assert CANCELLED_HEADING in body
    assert f'href="{SUBSCRIPTION_PAGE}"' in body


def test_a_cancelled_store_shows_the_subscription_cancelled_page_under_a_subpath(
    subpath, hosted_account, signed_in, owner
):
    hosted_account("cancelled")

    response = signed_in(owner).get("/en/admin/orders/order/")

    assert response.status_code == 403
    assert CANCELLED_HEADING in response.content.decode()


@pytest.mark.parametrize("path", ["/en/admin/", "/en/admin/login/", "/nz/en/admin/login/"])
def test_a_signed_in_staff_member_of_a_cancelled_store_is_not_sent_round_in_circles(
    market, hosted_account, signed_in, owner, path
):
    hosted_account("cancelled")

    # follow=True raises RedirectCycleError on a loop.
    response = signed_in(owner).get(path, follow=True)

    assert response.status_code == 403
    assert len(response.redirect_chain) <= 1
    assert CANCELLED_HEADING in response.content.decode()


def test_the_cancelled_page_signs_out_within_the_market(market, hosted_account, signed_in, owner):
    hosted_account("cancelled")

    response = signed_in(owner).get("/nz/en/admin/")

    assert response.status_code == 403
    body = response.content.decode()
    assert CANCELLED_HEADING in body
    assert 'action="/nz/en/admin/logout/"' in body


@pytest.mark.parametrize("prefix", ["", "/nz"])
def test_a_cancelled_store_answers_the_admin_api_with_403(
    market, hosted_account, signed_in, owner, prefix
):
    hosted_account("cancelled")

    response = signed_in(owner).get(prefix + "/api/admin/brands/")

    assert response.status_code == 403
    assert response.json()["error"] == "account_cancelled"


def test_signing_in_stays_open_for_a_cancelled_store_under_a_market(market, hosted_account, owner):
    hosted_account("cancelled")
    client = Client()

    assert client.get("/nz/en/admin/login/").status_code == 200
    client.post("/nz/en/admin/login/", {"username": owner.username, "password": PASSWORD})

    assert client.session.get("_auth_user_id") == str(owner.pk)
    landing = client.get("/nz/en/admin/")
    assert landing.status_code == 403
    assert CANCELLED_HEADING in landing.content.decode()


def test_signing_out_stays_open_for_a_cancelled_store_under_a_market(
    market, hosted_account, signed_in, owner
):
    hosted_account("cancelled")
    client = signed_in(owner)

    client.post("/nz/en/admin/logout/")

    assert "_auth_user_id" not in client.session


def test_changing_the_password_stays_open_for_a_cancelled_store_under_a_market(
    market, hosted_account, signed_in, owner
):
    hosted_account("cancelled")
    client = signed_in(owner)
    new_password = "gate-test-password-2"

    assert client.get("/nz/en/admin/password_change/").status_code == 200
    client.post(
        "/nz/en/admin/password_change/",
        {
            "old_password": PASSWORD,
            "new_password1": new_password,
            "new_password2": new_password,
        },
    )

    owner.refresh_from_db()
    assert owner.check_password(new_password)


# --- The POS: the same rules for its own tokens -------------------------------------


def _till(user):
    access, _refresh = MobileAuthToken.create_token_pair(
        user, device_id=MobileAuthToken.POS_DEVICE_PREFIX + "gate-test-till"
    )
    return Client(HTTP_AUTHORIZATION=f"Bearer {access.token}")


@pytest.mark.parametrize("status", ["suspended", "read_only"])
def test_a_suspended_or_read_only_store_refuses_writes_from_the_till(hosted_account, owner, status):
    hosted_account(status)

    response = _till(owner).post(
        "/api/pos/staff/set-pin/", json.dumps({"pin": "4821"}), content_type="application/json"
    )

    assert response.status_code == 403
    assert response.json()["error"] == "account_suspended"


@pytest.mark.parametrize("status", ["suspended", "read_only"])
@pytest.mark.parametrize(
    "unlock",
    [
        "/api/pos/terminals/unlock/",
        "/api/pos/terminals/unlock-card/",
        "/api/pos/webauthn/authenticate/begin/",
    ],
)
def test_a_suspended_or_read_only_store_still_lets_staff_unlock_the_till(
    hosted_account, owner, status, unlock
):
    # Unlocking (PIN, staff card or passkey) is signing in at the till; without it
    # cashiers can't reach the screens a suspended store still shows.
    hosted_account(status)

    response = _till(owner).post(unlock, json.dumps({}), content_type="application/json")

    assert response.status_code != 403


def test_the_till_can_still_sign_out_of_a_cancelled_store(hosted_account, owner):
    hosted_account("cancelled")

    response = _till(owner).post("/api/pos/auth/logout/")

    assert response.status_code != 403


# --- Licence re-acceptance on a restricted store: both middlewares at once ----------


class _ReacceptanceDue:
    """The licence-acceptance service after an upgrade: accepted once, due again."""

    def __init__(self):
        self.recorded = []

    def is_accepted(self):
        return True

    def needs_reacceptance(self):
        return (not self.recorded, "9.0.0" if not self.recorded else None)

    def get_license_text(self):
        return "Spwig Software Licence Agreement - gate test edition"

    def extract_license_version(self, text):
        return "9.0.0"

    def get_acceptance_info(self):
        return {"accepted": True}

    def record_acceptance(self, **details):
        self.recorded.append(details)


@pytest.mark.parametrize("status", ["suspended", "read_only", "cancelled"])
def test_staff_of_a_restricted_store_can_accept_the_licence_and_get_back_in(
    monkeypatch, hosted_account, signed_in, owner, status
):
    # LicenseAcceptanceMiddleware sends staff to /license/accept/ after an upgrade;
    # AccountStatusMiddleware must not then refuse the acceptance itself, or a
    # suspended store's staff lose even read access.
    from core import license_acceptance

    service = _ReacceptanceDue()
    monkeypatch.setattr(license_acceptance, "get_license_acceptance_service", lambda: service)
    hosted_account(status)
    client = signed_in(owner)

    sent = client.get("/en/admin/")
    assert (sent.status_code, sent["Location"]) == (302, "/license/accept/")
    assert client.get("/license/accept/").status_code == 200

    accepted = client.post("/license/accept/", {"accept": "true", "accept_checkbox": "on"})

    assert accepted.status_code == 302
    assert len(service.recorded) == 1
    back = client.get("/en/admin/")
    if status == "cancelled":
        assert back.status_code == 403
        assert CANCELLED_HEADING in back.content.decode()
    else:
        assert back.status_code == 200
