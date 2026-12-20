"""
Signing in, signing up and two-factor authentication in a real browser.

tests/auth/ covers the rules through HTTP. These tests cover what only a browser shows:
that each page has a form a person can fill in and send, and that cookies survive the way
through it. They run in Chromium and WebKit, which is what every iPhone browser uses.

Set SPWIG_AUTH_SHOTS to a folder to save a picture of each page, for example to compare
two versions of django-allauth.
"""

import os
import re
from pathlib import Path

import pytest
from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from django.conf import settings
from django.test import Client
from playwright.sync_api import Page, expect

from tests.auth.conftest import (
    MODEL_BACKEND,
    PASSWORD,
    TEST_TOTP_SECRET,
    _with_email,
    enable_totp,
    forget_used_totp_codes,
    totp_code,
)
from tests.factories import UserFactory

ENGINES = ["chromium", "webkit"]
pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.e2e,
    pytest.mark.parametrize("browser_engine", ENGINES, indirect=True),
]

DASHBOARD = re.compile(r"/en/account/dashboard/")
ADMIN = re.compile(r"/en/admin/(?!login|mfa)")  # it goes on to the dashboard
TWO_FACTOR = re.compile(r"/accounts/2fa/authenticate/")


@pytest.fixture(autouse=True)
def _store(site_settings):
    from django.core.cache import cache

    cache.clear()  # rate limits and used codes
    site_settings.staff_2fa_enforcement = "disabled"
    site_settings.allow_trusted_devices = True
    site_settings.trusted_device_duration_days = 30
    site_settings.save()
    yield
    cache.clear()


@pytest.fixture
def customer(db):
    return _with_email(UserFactory(username="c", email="customer@shop.test", password=PASSWORD))


@pytest.fixture
def owner(db):
    return _with_email(
        UserFactory(username="o", email="owner@shop.test", password=PASSWORD, staff=True)
    )


def _open(page: Page, path: str):
    page.goto(page._live_server_url + path)


def _shot(page: Page, name: str, browser_engine: str):
    if folder := os.environ.get("SPWIG_AUTH_SHOTS"):
        page.wait_for_load_state("networkidle")
        page.screenshot(path=Path(folder) / f"{browser_engine}-{name}.png", full_page=True)


def _send(page: Page, field: str):
    """Send the form that has this field."""
    page.locator(f"form:has([name='{field}']) [type=submit]").first.click()


def _sign_in(page: Page, user, password=PASSWORD):
    _open(page, "/accounts/login/")
    page.fill("[name=login]", user.email)
    page.fill("[name=password]", password)
    _send(page, "password")


def _sign_out(page: Page):
    _open(page, "/accounts/logout/")
    page.locator("form[action*='logout'] [type=submit]").first.click()
    page.wait_for_url(lambda url: "/logout/" not in url)


def _link_in_email(mailoutbox, to: str) -> str:
    (message,) = [m for m in mailoutbox if to in m.to]
    return re.search(r"https?://[^/\s]+(/accounts/\S+)", message.body).group(1)


def test_customer_signs_in_and_out(desktop_page, customer, browser_engine):
    page = desktop_page
    _open(page, "/accounts/login/")
    _shot(page, "login", browser_engine)
    _sign_in(page, customer, password="wrong-password")
    expect(page).to_have_url(re.compile("/accounts/login/"))
    _shot(page, "login-wrong-password", browser_engine)

    _sign_in(page, customer)
    expect(page).to_have_url(DASHBOARD)

    _open(page, "/accounts/logout/")
    _shot(page, "logout", browser_engine)
    _sign_out(page)
    _open(page, "/en/account/dashboard/")
    expect(page).to_have_url(re.compile("login"))


def test_new_customer_signs_up_and_confirms_the_address(desktop_page, mailoutbox, browser_engine):
    page, email = desktop_page, "new@shop.test"
    _open(page, "/accounts/signup/")
    _shot(page, "signup", browser_engine)
    page.fill("[name=email]", email)
    page.fill("[name=password1]", PASSWORD)
    page.fill("[name=password2]", PASSWORD)
    _send(page, "password2")
    expect(page).to_have_url(DASHBOARD)
    address = EmailAddress.objects.get(email=email)
    assert address.verified is False

    _open(page, _link_in_email(mailoutbox, email))
    _shot(page, "confirm-email", browser_engine)
    page.locator("form[action*='confirm-email'] [type=submit]").first.click()
    page.wait_for_url(lambda url: "confirm-email" not in url)
    address.refresh_from_db()
    assert address.verified is True


def test_forgotten_password_is_replaced(desktop_page, customer, mailoutbox, browser_engine):
    page, new = desktop_page, "An0ther-Secret-pw!77"
    _open(page, "/accounts/login/")
    page.locator("a[href*='password/reset']").first.click()
    _shot(page, "reset-1-ask", browser_engine)
    page.fill("[name=email]", customer.email)
    _send(page, "email")
    expect(page).to_have_url(re.compile("password/reset/done"))
    _shot(page, "reset-2-sent", browser_engine)

    _open(page, _link_in_email(mailoutbox, customer.email))
    _shot(page, "reset-3-new-password", browser_engine)
    page.fill("[name=password1]", new)
    page.fill("[name=password2]", new)
    _send(page, "password2")
    expect(page).to_have_url(re.compile("reset/key/done"))
    _shot(page, "reset-4-done", browser_engine)

    _sign_in(page, customer, password=new)
    expect(page).to_have_url(DASHBOARD)


def test_owner_turns_on_2fa_and_signs_in_with_a_recovery_code(desktop_page, owner, browser_engine):
    page = desktop_page
    _sign_in(page, owner)
    expect(page).to_have_url(ADMIN)

    _open(page, "/accounts/2fa/")
    _shot(page, "2fa-1-off", browser_engine)
    page.locator("a[href*='totp/activate']").first.click()
    expect(page).to_have_url(re.compile("reauthenticate"))
    _shot(page, "2fa-2-confirm-password", browser_engine)
    page.fill("[name=password]", PASSWORD)
    _send(page, "password")
    expect(page).to_have_url(re.compile("totp/activate"))

    # The QR code is there, and so is the secret for people who can't scan it.
    qr = page.locator("img[src^='data:image/svg+xml']")
    expect(qr).to_be_visible()
    assert qr.evaluate("image => image.complete && image.naturalWidth > 0")
    secret = page.locator("#authenticator_secret").input_value()
    _shot(page, "2fa-3-scan", browser_engine)
    page.fill("[name=code]", totp_code(secret))
    _send(page, "code")
    page.wait_for_url(lambda url: "activate" not in url)
    assert Authenticator.objects.filter(user=owner, type="totp").exists()

    _open(page, "/accounts/2fa/recovery-codes/")
    codes = page.locator("#recovery_codes").input_value().split()
    _shot(page, "2fa-4-recovery-codes", browser_engine)
    assert len(codes) == 10
    # WebKit on Linux shows the file instead of saving it, so ask for it like the link does.
    link = page.locator("a[href*='recovery-codes/download']").first.get_attribute("href")
    file = page.request.get(page._live_server_url + link)
    assert "attachment" in file.headers["content-disposition"] and codes[0] in file.text()

    _sign_out(page)
    _sign_in(page, owner)
    expect(page).to_have_url(TWO_FACTOR)
    _shot(page, "2fa-5-sign-in", browser_engine)
    page.fill("[name=code]", codes[0])
    _send(page, "code")
    expect(page).to_have_url(ADMIN)


def test_customer_without_a_password_confirms_access_by_email(
    desktop_page, customer, mailoutbox, browser_engine
):
    """Whoever only signs in with Google has no password to confirm 2FA changes with."""
    page = desktop_page
    customer.set_unusable_password()
    customer.save()
    client = Client()
    client.force_login(customer, backend=MODEL_BACKEND)
    session = client.cookies[settings.SESSION_COOKIE_NAME].value
    page.context.add_cookies(
        [{"name": settings.SESSION_COOKIE_NAME, "value": session, "url": page._live_server_url}]
    )

    _open(page, "/accounts/2fa/totp/activate/")
    expect(page).to_have_url(re.compile("reauthenticate/code"))
    _shot(page, "2fa-2b-confirm-by-email", browser_engine)
    page.locator("main [type=submit], form:not([action*='logout']) [type=submit]").last.click()
    expect(page).to_have_url(re.compile("reauthenticate/code/confirm"))
    (message,) = [m for m in mailoutbox if customer.email in m.to]
    _shot(page, "2fa-2c-enter-code", browser_engine)
    page.fill("[name=code]", re.search(r"^([A-Z0-9-]{6,})$", message.body, re.M).group(1))
    _send(page, "code")
    expect(page).to_have_url(re.compile("totp/activate"))
    expect(page.locator("#authenticator_secret")).to_be_visible()


def test_a_remembered_device_is_not_asked_again(desktop_page, owner, browser_engine):
    page = desktop_page
    enable_totp(owner)
    _sign_in(page, owner)
    expect(page).to_have_url(TWO_FACTOR)
    page.check("[name=remember_device]")
    page.fill("[name=code]", totp_code(TEST_TOTP_SECRET))
    _send(page, "code")
    expect(page).to_have_url(ADMIN)

    _sign_out(page)
    _sign_in(page, owner)
    expect(page).to_have_url(ADMIN)


def test_admin_login_asks_for_the_second_factor(desktop_page, owner, browser_engine):
    page = desktop_page
    enable_totp(owner)
    forget_used_totp_codes()
    _open(page, "/en/admin/login/")
    page.fill("[name=username]", owner.username)
    page.fill("[name=password]", PASSWORD)
    _send(page, "password")
    expect(page.locator(".mfa-verify-form")).to_be_visible()
    _shot(page, "admin-2fa", browser_engine)

    _open(page, "/en/admin/orders/order/")  # not past it by address either
    expect(page.locator(".mfa-verify-form")).to_be_visible()

    page.fill("[name=code]", totp_code(TEST_TOTP_SECRET))
    page.click(".mfa-submit-btn")
    page.wait_for_url(lambda url: "mfa" not in url)
    _open(page, "/en/admin/")
    expect(page).to_have_url(ADMIN)
