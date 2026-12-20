"""Signing in at the till with two-factor sign-in."""

import re

import pytest
from playwright.sync_api import expect

from tests.auth.conftest import TEST_TOTP_SECRET, enable_totp, totp_code, wrong_code
from tests.factories import POSTerminalFactory, UserFactory, WarehouseFactory
from tests.integration.pos.conftest import _create_pos_role

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.e2e]


@pytest.fixture
def till(page, target_url):
    """A paired till showing the sign-in form, and a cashier with an authenticator app."""
    cashier = UserFactory(username="cashier", email="cashier@shop.test", is_staff=True)
    cashier.set_password("till-pass-1")
    cashier.save()
    cashier.groups.add(_create_pos_role("POS Cashiers", "POS Cashier", {"pos_access": True}))
    enable_totp(cashier)
    terminal = POSTerminalFactory(name="Front", warehouse=WarehouseFactory())

    page.goto(f"{target_url}/pos/login")
    page.locator("input").first.fill(terminal.pairing_code)
    page.locator("button[type=submit]").click()
    page.get_by_placeholder("Username or email").fill(cashier.email)
    page.get_by_placeholder("Password").fill("till-pass-1")
    page.locator("button[type=submit]").click()
    return page


def test_the_till_asks_for_the_code_and_signs_in_with_it(till):
    code = till.get_by_placeholder("Code or recovery code")
    expect(code).to_be_visible()

    code.fill(wrong_code(TEST_TOTP_SECRET))
    till.locator("button[type=submit]").click()
    expect(till.get_by_text("Incorrect code")).to_be_visible()

    code.fill(totp_code(TEST_TOTP_SECRET))
    till.locator("button[type=submit]").click()
    expect(code).to_be_hidden()
    expect(till).not_to_have_url(re.compile(r"/login"))


def test_another_account_can_be_used_instead(till):
    till.get_by_role("button", name="Use another account").click()
    expect(till.get_by_placeholder("Password")).to_have_value("")
