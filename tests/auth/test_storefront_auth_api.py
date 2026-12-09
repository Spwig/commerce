"""
Layer G2: the storefront auth API is an external contract.

spwig-headless-sdk, spwig-react and the starting points call these five
endpoints and parse their JSON. They are our own views (not dj-rest-auth), but
login authenticates through allauth's backend, so the shapes and outcomes are
pinned here across the allauth upgrade.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.authtoken.models import Token

from tests.auth.conftest import PASSWORD, is_logged_in_as, password_login

User = get_user_model()

REGISTER = "/api/accounts/register/"
LOGIN = "/api/accounts/login/"
LOGOUT = "/api/accounts/logout/"
RESET = "/api/accounts/password-reset/"


def _register(client, email="api@shop.test", **overrides):
    payload = {
        "username": "apiuser",
        "email": email,
        "first_name": "Api",
        "last_name": "User",
        "password": PASSWORD,
        "password_confirm": PASSWORD,
        **overrides,
    }
    return client.post(REGISTER, payload, content_type="application/json")


def _login(client, username, password=PASSWORD):
    return client.post(
        LOGIN, {"username": username, "password": password}, content_type="application/json"
    )


def test_register_contract(client):
    resp = _register(client)
    assert resp.status_code == 201
    body = resp.json()
    assert body["success"] is True
    assert set(body["data"]) >= {"user", "token"}
    user = User.objects.get(email="api@shop.test")
    assert Token.objects.get(user=user).key == body["data"]["token"]
    assert is_logged_in_as(client, user)


def test_registered_api_user_can_use_storefront_login_page(client):
    """Parity: an API-registered account signs in through allauth's login form too."""
    _register(client)
    client.post("/accounts/logout/")
    resp = password_login(client, "api@shop.test")
    assert resp.status_code == 302
    assert is_logged_in_as(client, User.objects.get(email="api@shop.test"))


def test_register_duplicate_email_contract(client, customer):
    resp = _register(client, email=customer.email)
    assert resp.status_code == 400
    body = resp.json()
    assert body["success"] is False
    assert "email" in body["errors"]


@pytest.mark.parametrize("identifier", ["email", "email_upper", "username"])
def test_login_contract(client, customer, identifier):
    value = {
        "email": customer.email,
        "email_upper": customer.email.upper(),
        "username": customer.username,
    }[identifier]
    resp = _login(client, value)
    assert resp.status_code == 200, resp.json()
    body = resp.json()
    assert body["success"] is True
    assert set(body["data"]) >= {"user", "token"}
    assert is_logged_in_as(client, customer)


@pytest.mark.parametrize("who", ["wrong_password", "unknown", "inactive"])
def test_login_failure_contract(client, customer, inactive_user, who):
    if who == "wrong_password":
        resp = _login(client, customer.email, password="not-the-password")
    elif who == "unknown":
        resp = _login(client, "nobody@shop.test")
    else:
        resp = _login(client, inactive_user.email)
    assert resp.status_code == 400
    body = resp.json()
    assert body["success"] is False
    assert "errors" in body
    assert "_auth_user_id" not in client.session


def test_logout_contract_revokes_token(client, customer):
    token = _login(client, customer.email).json()["data"]["token"]
    resp = client.post(LOGOUT, HTTP_AUTHORIZATION=f"Token {token}")
    assert resp.status_code == 200
    assert resp.json()["success"] is True
    assert not Token.objects.filter(key=token).exists()


def test_password_reset_request_contract(client, customer):
    known = client.post(RESET, {"email": customer.email}, content_type="application/json")
    unknown = client.post(RESET, {"email": "nobody@shop.test"}, content_type="application/json")
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    bad = client.post(RESET, {"email": "not-an-email"}, content_type="application/json")
    assert bad.status_code == 400


def test_password_reset_confirm_contract_single_use(client, customer):
    uid = urlsafe_base64_encode(force_bytes(customer.pk))
    token = default_token_generator.make_token(customer)
    url = f"/api/accounts/password-reset-confirm/{uid}/{token}/"
    new = {"new_password": "Brand-New-pw!77", "new_password_confirm": "Brand-New-pw!77"}

    resp = client.post(url, new, content_type="application/json")
    assert resp.status_code == 200
    assert resp.json()["success"] is True
    customer.refresh_from_db()
    assert customer.check_password("Brand-New-pw!77")

    again = client.post(url, new, content_type="application/json")
    assert again.status_code == 400
    assert again.json()["success"] is False


def _requested_reset_url(client, user):
    """Ask for a reset through the API and return the link the email would contain."""
    from unittest import mock

    with mock.patch(
        "email_system.services.email_sender.EmailSendingService.send_template_email"
    ) as send:
        resp = client.post(RESET, {"email": user.email}, content_type="application/json")
    assert resp.status_code == 200
    return send.call_args.kwargs["context"]["reset_url"]


@pytest.fixture
def store_urls(db):
    """SiteSettings with the store's own address set and no headless storefront."""
    from core.models import SiteSettings

    site_settings = SiteSettings.get_settings()
    site_settings.site_url = "https://shop.test"
    site_settings.headless_storefront_url = ""
    site_settings.save()
    return site_settings


def test_password_reset_link_opens_the_headless_storefront(client, customer, store_urls):
    """With a headless storefront in Site Settings: <it>/reset-password/<uid>/<token>/ (SDK route)."""
    store_urls.headless_storefront_url = "https://headless.example/"
    store_urls.save()

    reset_url = _requested_reset_url(client, customer)
    uid = urlsafe_base64_encode(force_bytes(customer.pk))
    prefix = f"https://headless.example/reset-password/{uid}/"
    assert reset_url.startswith(prefix)

    token = reset_url[len(prefix) :].strip("/")
    new = {"new_password": "Brand-New-pw!77", "new_password_confirm": "Brand-New-pw!77"}
    confirm = f"/api/accounts/password-reset-confirm/{uid}/{token}/"
    assert client.post(confirm, new, content_type="application/json").status_code == 200


def test_password_reset_link_works_without_a_headless_storefront(client, customer, store_urls):
    """With none set, the link opens the store's own reset page, and that page accepts it."""
    reset_url = _requested_reset_url(client, customer)
    assert reset_url.startswith("https://shop.test/accounts/password/reset/key/")

    page = client.get(reset_url.removeprefix("https://shop.test"), follow=True)
    assert page.status_code == 200
    assert not page.context.get("token_fail")
    form_url = page.redirect_chain[-1][0]
    resp = client.post(form_url, {"password1": "Brand-New-pw!77", "password2": "Brand-New-pw!77"})
    assert resp.status_code == 302
    customer.refresh_from_db()
    assert customer.check_password("Brand-New-pw!77")


def test_staff_reset_links_never_go_to_the_headless_storefront(client, staff_user, store_urls):
    store_urls.headless_storefront_url = "https://headless.example"
    store_urls.save()
    assert _requested_reset_url(client, staff_user).startswith("https://shop.test/accounts/")


@pytest.mark.parametrize(
    "url,ok",
    [
        ("https://shop.example.com", True),
        ("https://example.com/shop/", True),
        ("http://localhost:3000", True),
        ("http://shop.example.com", False),
        ("https://user:pw@shop.example.com", False),
        ("https://shop.example.com/?next=", False),
        ("https://shop.example.com/#", False),
    ],
)
def test_headless_storefront_url_must_be_a_plain_https_address(url, ok):
    from django.core.exceptions import ValidationError

    from core.models import SiteSettings

    field = SiteSettings._meta.get_field("headless_storefront_url")
    if ok:
        field.run_validators(url)
    else:
        with pytest.raises(ValidationError):
            field.run_validators(url)


def test_headless_storefront_url_is_editable_in_site_settings(admin_client, store_urls):
    """The hand-written Site Settings form must render the field, or it cannot be set."""
    page = admin_client.get(f"/en/admin/core/sitesettings/{store_urls.pk}/change/")
    assert page.status_code == 200
    assert b'id="id_headless_storefront_url"' in page.content
