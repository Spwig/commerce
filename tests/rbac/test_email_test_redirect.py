"""Only the owner sets the test redirect, and it never takes an email with credentials.

The test redirect in Site Settings sends the store's outgoing email to one address instead
of the real recipients. It used to apply to every email, and staff with full Settings
access could set it, so they could have the owner's password reset sent to themselves.
Now only the owner can change it, and an email that carries a sign-in link, an invitation
or a key still goes to its recipient, except in a sandbox or development store.
"""

import pytest
from django.urls import reverse

from core.models import SiteSettings
from email_system.confidential import CREDENTIAL_TEMPLATE_TYPES
from email_system.services.email_sender import EmailSendingService, redirect_address_for
from tests.factories import EmailAccountFactory, EmailTemplateFactory
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]

TEST_ADDRESS = "inbox@settings-staff.test.invalid"
OWNER_ADDRESS = "owner@shop.test.invalid"
RESET_MJML = (
    "<mjml><mj-body><mj-section><mj-column>"
    '<mj-button href="{{ reset_url }}">Reset</mj-button>'
    "</mj-column></mj-section></mj-body></mjml>"
)


@pytest.fixture
def redirected(site_settings):
    site_settings.email_delivery_mode = "live"
    site_settings.email_test_redirect_address = TEST_ADDRESS
    site_settings.save()
    EmailAccountFactory(default=True)
    return site_settings


@pytest.fixture
def settings_staff(staff_with_role):
    return staff_with_role("settings-full", {"settings": "full"})


def _change_url(site_settings):
    return reverse("admin:core_sitesettings_change", args=[site_settings.pk])


# --- Credential emails ---


def test_the_owners_password_reset_is_not_redirected(redirected, settings):
    settings.DEBUG = False
    EmailTemplateFactory(template_type="password_reset", html_content=RESET_MJML)

    outbox = EmailSendingService.send_template_email(
        to_email=OWNER_ADDRESS,
        template_type="password_reset",
        context={"reset_url": "https://shop.test.invalid/reset/MQ/token-1a2b/"},
        dispatch=False,
    )

    assert outbox.to_email == OWNER_ADDRESS
    assert not outbox.subject.startswith("[TEST]")


def test_a_queued_credential_email_is_not_redirected(redirected, settings):
    settings.DEBUG = False

    outbox = EmailSendingService.queue_email(
        to_email=OWNER_ADDRESS,
        subject="You're invited",
        html_body="<a href='https://shop.test.invalid/staff/accept/tok-1a2b/'>Accept</a>",
        template_type="staff_invitation",
    )

    assert outbox.to_email == OWNER_ADDRESS


@pytest.mark.parametrize("template_type", sorted(CREDENTIAL_TEMPLATE_TYPES))
def test_no_credential_type_is_redirected_in_a_live_store(redirected, settings, template_type):
    settings.DEBUG = False

    assert redirect_address_for(redirected, template_type) == ""


def test_other_emails_are_still_redirected(redirected, settings):
    settings.DEBUG = False

    outbox = EmailSendingService.queue_email(
        to_email=OWNER_ADDRESS,
        subject="Back in stock",
        html_body="<p>It's back</p>",
        template_type="back_in_stock",
    )

    assert outbox.to_email == TEST_ADDRESS
    assert outbox.subject.startswith("[TEST]")


def test_a_sandbox_store_still_redirects_credential_emails(redirected, settings, monkeypatch):
    settings.DEBUG = False
    monkeypatch.setattr("email_system.services.email_sender.is_sandbox_mode", lambda: True)

    assert redirect_address_for(redirected, "password_reset") == TEST_ADDRESS


def test_a_development_store_still_redirects_credential_emails(redirected, settings):
    settings.DEBUG = True

    assert redirect_address_for(redirected, "password_reset") == TEST_ADDRESS


# --- Who sets it ---


def test_settings_staff_cannot_set_the_test_redirect(signed_in, settings_staff, site_settings):
    client = signed_in(settings_staff)
    page = client.get(_change_url(site_settings))
    assert page.status_code == 200
    assert "email_test_redirect_address" not in page.context["adminform"].form.fields

    response = client.post(
        _change_url(site_settings),
        _filled_in(page, email_test_redirect_address=TEST_ADDRESS, site_tagline="Changed"),
    )

    assert response.status_code == 302, "the rest of the form saves"
    site_settings.refresh_from_db()
    assert site_settings.site_tagline == "Changed"
    assert site_settings.email_test_redirect_address == ""


def test_settings_staff_see_the_test_redirect_read_only(signed_in, settings_staff, redirected):
    html = signed_in(settings_staff).get(_change_url(redirected)).content.decode()

    assert TEST_ADDRESS in html
    assert 'name="email_test_redirect_address"' not in html
    assert "Only the store owner can change this." in html


def test_the_owner_sets_the_test_redirect(signed_in, owner, site_settings):
    client = signed_in(owner)
    page = client.get(_change_url(site_settings))
    assert 'name="email_test_redirect_address"' in page.content.decode()

    response = client.post(
        _change_url(site_settings), _filled_in(page, email_test_redirect_address=TEST_ADDRESS)
    )

    assert response.status_code == 302
    assert SiteSettings.objects.get(pk=site_settings.pk).email_test_redirect_address == TEST_ADDRESS


def test_a_settings_import_never_sets_the_test_redirect(site_settings):
    from migration.sync.serializers.site_settings import SiteSettingsSerializer

    SiteSettingsSerializer().import_data(
        {"items": {"email_test_redirect_address": TEST_ADDRESS, "site_tagline": "Imported"}}
    )

    site_settings.refresh_from_db()
    assert site_settings.site_tagline == "Imported"
    assert site_settings.email_test_redirect_address == ""
