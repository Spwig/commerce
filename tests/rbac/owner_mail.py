"""Steps shared by the tests that follow the owner's credential emails end to end.

A live store (not a sandbox or a development install), the password reset email it ships
with, a reset asked for through the store's API as anyone can, and the hand-over of a
queued email to its account's provider, recorded instead of sent.
"""

import re
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from django.conf import settings as django_settings
from django.contrib.sites.models import Site
from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient

STORE_HOST = "shop.test.invalid"
STORE = f"https://{STORE_HOST}"

SHIPPED_TEMPLATES = Path(django_settings.BASE_DIR) / "email_templates_for_translation"


def make_live_store(monkeypatch, settings, site_settings):
    """Make the test store a live one at ``STORE``, its emails sent for real."""
    settings.DEBUG = False
    # No look-ups of the hosted GeoIP service for the test client's requests
    settings.GEOIP_CONFIG = {
        **settings.GEOIP_CONFIG,
        "PROVIDERS": [p for p in settings.GEOIP_CONFIG["PROVIDERS"] if "Spwig" not in p],
    }
    monkeypatch.setattr("core.license.LicenseManager.is_sandbox", lambda self: False)
    Site.objects.filter(pk=1).update(domain=STORE_HOST, name="Shop")
    Site.objects.clear_cache()
    site_settings.site_url = STORE
    site_settings.headless_storefront_url = ""
    site_settings.email_delivery_mode = "live"
    site_settings.email_test_redirect_address = ""
    site_settings.save()
    cache.clear()
    return site_settings


def install_shipped_template(template_type="password_reset"):
    """Make the store's own template of this type, as seeded, the active one."""
    from email_system.management.commands.seed_email_templates import parse_markdown_template
    from email_system.models import EmailTemplate

    shipped = parse_markdown_template(str(SHIPPED_TEMPLATES / f"{template_type}.md"))
    assert "error" not in shipped, shipped
    EmailTemplate.objects.filter(template_type=template_type).update(is_active=False)
    return EmailTemplate.objects.create(
        site_id=1,
        template_type=template_type,
        language_code="en",
        subject=shipped["subject"],
        html_content=shipped["html_content"],
        text_content=shipped["text_content"],
        is_active=True,
        is_system=False,
    )


def request_password_reset(email):
    """Ask for a password reset through the store's API, and return the email queued."""
    from email_system.models import EmailOutbox

    cache.clear()  # the email's theme CSS and values are cached for minutes
    EmailOutbox.objects.filter(template_type="password_reset").delete()
    response = APIClient().post(
        reverse("accounts_api:password_reset"), {"email": email}, format="json"
    )
    assert response.status_code == 200, response.content
    outbox = EmailOutbox.objects.get(template_type="password_reset")
    assert outbox.status == "queued", (outbox.status, outbox.error_message)
    return outbox


def reset_link(outbox):
    """The one reset link the plain-text part of a reset email gives."""
    links = [link for link in re.findall(r"https?://\S+", outbox.text_body) if "/reset/" in link]
    assert len(links) == 1, outbox.text_body
    return links[0]


class _RecordingProvider:
    """Stands in for an account's provider: records what it is handed."""

    def __init__(self, account, handed):
        self.account = account
        self.handed = handed

    def send(self, message):
        self.handed.append({"account": self.account, **message})
        return {"accepted": True, "provider_message_id": "recorded"}


@contextmanager
def providers_recorded():
    """Record what each account's provider is handed, instead of sending it."""
    from email_system.models import EmailAccount

    handed = []
    with mock.patch.object(
        EmailAccount,
        "get_provider_instance",
        autospec=True,
        side_effect=lambda account: _RecordingProvider(account, handed),
    ):
        yield handed


def deliver(outbox):
    """Send a queued email as the store does, and return what its provider was handed.

    The result is the provider's message (``to``, ``cc``, ``bcc``, ``from_email``,
    ``html``…) and the ``account`` whose provider it went to.
    """
    from email_system.services.email_sender import EmailSendingService

    with providers_recorded() as handed:
        assert EmailSendingService.send_email(str(outbox.id)), "the email was not sent"
    assert len(handed) == 1, handed
    return handed[0]
