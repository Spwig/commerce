"""Entering the keys of a payment provider in the browser."""

import json

import pytest
from django.urls import reverse
from playwright.sync_api import expect

from payment_providers.views import wizard
from tests.factories import ComponentRegistryFactory

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.e2e]


def _key(label, group, **extra):
    return {"type": "password", "label": label, "group": f"{group}_credentials", **extra}


@pytest.fixture
def keys_page(admin_authenticated_page, target_url, tmp_path, monkeypatch):
    """The page for the keys, of a provider that marks only its test keys as required."""
    ComponentRegistryFactory(slug="acme_pay", component_type="payment_provider")
    folder = tmp_path / "payment_provider" / "acme_pay" / "current"
    folder.mkdir(parents=True)
    schema = {
        "test_mode": {"type": "boolean", "label": "Test Mode", "required": True, "default": True},
        "test_secret_key": _key("Test Secret Key", "test", required=True),
        "live_secret_key": _key("Live Secret Key", "live", required=False),
        "live_webhook_secret": _key("Live Webhook Secret", "live"),
    }
    (folder / "manifest.json").write_text(json.dumps({"credential_schema": schema}))
    monkeypatch.setattr(wizard, "INTEGRATIONS_DIR", tmp_path)

    page = admin_authenticated_page
    page.goto(f"{target_url}{reverse('payment_providers:wizard_step1')}?provider=acme_pay")
    page.goto(f"{target_url}{reverse('payment_providers:wizard_step3')}")
    return page


def _continue(page):
    page.locator("button[form=credentials-form]").click()


def test_live_keys_can_be_sent_without_test_keys(keys_page):
    keys_page.locator("label.credential-toggle").click()
    expect(keys_page.locator("#id_test_secret_key")).to_be_hidden()

    # Without the live key the browser keeps the page and points to the field
    _continue(keys_page)
    expect(keys_page.locator("#id_live_secret_key:invalid")).to_be_focused()

    keys_page.fill("#id_live_secret_key", "sk_live_x")
    _continue(keys_page)
    keys_page.wait_for_url("**/wizard/step4/")


def test_test_mode_asks_for_the_test_key_only(keys_page):
    _continue(keys_page)
    expect(keys_page.locator("#id_test_secret_key:invalid")).to_be_focused()
    keys_page.fill("#id_test_secret_key", "sk_test_x")
    _continue(keys_page)
    keys_page.wait_for_url("**/wizard/step4/")
