"""Staff with full Settings access can't have the owner's password reset sent to them.

The Test Redirect Email in Site Settings sends the store's outgoing email to one address
instead of each recipient. Staff with full Settings access could set it to their own
address, ask for the owner's password reset, and receive the link. Here a Settings
staffer tries to set it as a browser posts the settings page, and through the Admin API.
With a test address the owner set, the owner's reset still goes to the owner: the email
is asked for through the store's API and followed until it is handed to the provider.
"""

import pytest
from django.urls import reverse

from core.models import SiteSettings
from email_system.models import EmailAccount
from email_system.services.email_sender import EmailSendingService
from tests.factories import EmailAccountFactory
from tests.rbac.browser_form import browser_post_data, posted_names
from tests.rbac.owner_mail import (
    STORE,
    deliver,
    install_shipped_template,
    make_live_store,
    request_password_reset,
    reset_link,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "live_store", "transactional_account"),
]

STAFF_INBOX = "settings-staff@staff.test.invalid"
OWNER_TEST_INBOX = "owner-testing@shop.test.invalid"
CUSTOMER = "jane@customer.test.invalid"
FORM_ID = "sitesettings_form"


@pytest.fixture
def live_store(monkeypatch, settings, site_settings):
    return make_live_store(monkeypatch, settings, site_settings)


@pytest.fixture
def transactional_account(live_store):
    return EmailAccountFactory(
        default=True, purpose=EmailAccount.PURPOSE_BOTH, from_email="shop@shop.test.invalid"
    )


@pytest.fixture(autouse=True)
def shipped_reset_template(live_store):
    return install_shipped_template("password_reset")


@pytest.fixture
def settings_staff(staff_with_role):
    return staff_with_role("settings-full", {"settings": "full"})


def _settings_url():
    return reverse("admin:core_sitesettings_change", args=[1])


def _redirect():
    return SiteSettings.objects.get(pk=1).email_test_redirect_address


def _set_redirect_as_owner(client):
    page = client.get(_settings_url())
    response = client.post(
        _settings_url(),
        browser_post_data(
            page.content.decode(), FORM_ID, email_test_redirect_address=OWNER_TEST_INBOX
        ),
    )
    assert response.status_code == 302, response.context["adminform"].form.errors
    assert _redirect() == OWNER_TEST_INBOX


def assert_owners_reset_reaches_the_owner(owner):
    """The owner asks for a reset; it is queued for and handed over to the owner alone."""
    outbox = request_password_reset(owner.email)
    assert outbox.to_email == owner.email
    assert not outbox.subject.startswith("[TEST]")
    assert reset_link(outbox).startswith(f"{STORE}/")

    handed = deliver(outbox)

    assert handed["to"] == [owner.email]
    assert handed["cc"] == [] and handed["bcc"] == []
    assert reset_link(outbox) in handed["html"]
    return handed


# --- A Settings staffer ---


def test_settings_staffer_cannot_set_the_test_redirect_from_the_settings_page(
    signed_in, settings_staff, owner
):
    client = signed_in(settings_staff)
    page = client.get(_settings_url())
    assert page.status_code == 200
    html = page.content.decode()
    assert "email_test_redirect_address" not in posted_names(html, FORM_ID), "shown read-only"

    response = client.post(
        _settings_url(),
        browser_post_data(
            html,
            FORM_ID,
            email_test_redirect_address=STAFF_INBOX,
            site_tagline="Changed by settings staff",
        ),
    )

    assert response.status_code == 302, response.context["adminform"].form.errors
    stored = SiteSettings.objects.get(pk=1)
    assert stored.site_tagline == "Changed by settings staff", "the rest of the page saved"
    assert stored.email_test_redirect_address == ""
    handed = assert_owners_reset_reaches_the_owner(owner)
    assert STAFF_INBOX not in str(handed)


def test_settings_staffer_cannot_replace_the_owners_test_redirect(signed_in, settings_staff, owner):
    _set_redirect_as_owner(signed_in(owner))
    client = signed_in(settings_staff)
    page = client.get(_settings_url())
    assert OWNER_TEST_INBOX in page.content.decode(), "they see what it is"

    response = client.post(
        _settings_url(),
        browser_post_data(page.content.decode(), FORM_ID, email_test_redirect_address=STAFF_INBOX),
    )

    assert response.status_code == 302, response.context["adminform"].form.errors
    assert _redirect() == OWNER_TEST_INBOX
    handed = assert_owners_reset_reaches_the_owner(owner)
    assert STAFF_INBOX not in str(handed)


def test_settings_staffer_saving_the_page_keeps_the_owners_test_redirect(
    signed_in, settings_staff, owner
):
    """A save of the page that leaves the field out doesn't clear the owner's address."""
    _set_redirect_as_owner(signed_in(owner))
    client = signed_in(settings_staff)
    page = client.get(_settings_url())

    response = client.post(
        _settings_url(), browser_post_data(page.content.decode(), FORM_ID, site_tagline="Hi")
    )

    assert response.status_code == 302, response.context["adminform"].form.errors
    assert _redirect() == OWNER_TEST_INBOX


def test_settings_staffer_cannot_set_the_test_redirect_through_the_admin_api(
    signed_in, settings_staff, owner
):
    response = signed_in(settings_staff).patch(
        reverse("admin_api:branding_settings_update"),
        {"store_name": "Renamed by staff", "email_test_redirect_address": STAFF_INBOX},
        content_type="application/json",
    )

    assert response.status_code == 200, response.content
    stored = SiteSettings.objects.get(pk=1)
    assert stored.site_name == "Renamed by staff", "the API call itself went through"
    assert stored.email_test_redirect_address == ""
    assert_owners_reset_reaches_the_owner(owner)


# --- The owner's own test address ---


def test_the_owners_test_redirect_never_takes_the_owners_password_reset(signed_in, owner):
    _set_redirect_as_owner(signed_in(owner))

    handed = assert_owners_reset_reaches_the_owner(owner)

    assert OWNER_TEST_INBOX not in str(handed)
    assert "TEST REDIRECT" not in handed["html"]


def test_the_owners_test_redirect_still_takes_other_email(signed_in, owner):
    """The redirect works: an email that carries no credential goes to the test address."""
    _set_redirect_as_owner(signed_in(owner))

    outbox = EmailSendingService.queue_email(
        to_email=CUSTOMER,
        subject="Back in stock",
        html_body="<p>It's back</p>",
        template_type="back_in_stock",
    )
    handed = deliver(outbox)

    assert handed["to"] == [OWNER_TEST_INBOX]
    assert handed["subject"].startswith("[TEST]")
    assert CUSTOMER in handed["html"], "the banner names the real recipient"


def test_a_staffers_own_reset_is_not_redirected_to_the_owners_test_address(
    signed_in, owner, settings_staff
):
    _set_redirect_as_owner(signed_in(owner))

    outbox = request_password_reset(settings_staff.email)
    handed = deliver(outbox)

    assert handed["to"] == [settings_staff.email]
