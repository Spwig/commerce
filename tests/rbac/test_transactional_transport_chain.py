"""Staff with full Email access can't route the owner's password reset through their relay.

Password resets go out through the email account that sends transactional email. Staff
with full Email access could point that account at a server or provider of their own,
make their own account send transactional email, or add one that does, and so read the
owner's reset link. Here an Email staffer tries each way an account is set up or changed,
as a browser would (the account page, the setup wizard, an OAuth connection, the default
button), and then the owner asks for a reset through the store's API: it is handed to the
provider of the owner's account, from the owner's address. The owner can make each of
those changes, and each one is written to the audit log and emailed to the owner.
"""

from unittest import mock

import pytest
from django.urls import reverse

from admin_api.models import AdminAPIAuditLog
from component_updates.models import ComponentRegistry
from email_system.models import EmailAccount, EmailOutbox
from email_system.utils.encryption import encrypt_credentials
from tests.factories import EmailAccountFactory
from tests.rbac.browser_form import browser_post_data, posted_names
from tests.rbac.owner_mail import (
    deliver,
    install_shipped_template,
    make_live_store,
    request_password_reset,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "live_store"),
]

OWNER_RELAY = {"host": "smtp.shop.test.invalid", "port": 587, "username": "shop", "password": "pw"}
STAFF_RELAY = {"host": "relay.staff.test.invalid", "port": 25, "username": "me", "password": "x"}
STAFF_FROM = "relay@staff.test.invalid"
FORM_ID = "emailaccount_form"
TRANSPORT_ACTIONS = ("email_account.transport", "email_account.create")


@pytest.fixture
def live_store(monkeypatch, settings, site_settings):
    return make_live_store(monkeypatch, settings, site_settings)


@pytest.fixture(autouse=True)
def shipped_reset_template(live_store):
    return install_shipped_template("password_reset")


@pytest.fixture
def owners_account(live_store):
    """The account the owner set up: it sends the store's transactional email."""
    return EmailAccountFactory(
        name="Store mail",
        default=True,
        purpose=EmailAccount.PURPOSE_BOTH,
        from_email="shop@shop.test.invalid",
        credentials=encrypt_credentials(OWNER_RELAY),
    )


@pytest.fixture
def newsletter_account(owners_account):
    """A marketing-only account, which Email staff keep."""
    return EmailAccountFactory(
        name="Newsletter",
        purpose=EmailAccount.PURPOSE_MARKETING,
        from_email="news@shop.test.invalid",
    )


@pytest.fixture
def email_staff(staff_with_role):
    return staff_with_role("mail-full", {"email": "full"})


@pytest.fixture
def oauth_provider(live_store):
    """An email provider that connects by OAuth, answering without the network."""
    ComponentRegistry.objects.get_or_create(
        component_type="email_provider",
        slug="test_oauth_mail",
        defaults={"name": "Test OAuth Mail", "current_version": "1.0.0", "author": "Spwig"},
    )

    class _OAuthMail:
        provider_name = "Test OAuth Mail"

        def __init__(self, credentials=None, **kwargs):
            self.credentials = credentials

        @classmethod
        def create_oauth_handler(cls, client_id, client_secret, redirect_uri):
            handler = mock.Mock()
            handler.exchange_code_for_tokens.return_value = {"access_token": "t", "refresh": "r"}
            return handler

        def healthcheck(self):
            return {"success": True, "details": {"email_address": STAFF_FROM}}

    with mock.patch(
        "email_system.views.oauth.ProviderRegistry.get_provider", return_value=_OAuthMail
    ):
        yield "test_oauth_mail"


def _transport_records():
    return AdminAPIAuditLog.objects.filter(action__in=TRANSPORT_ACTIONS)


def _owner_notices(owner):
    return EmailOutbox.objects.filter(to_email=owner.email).exclude(template_type="password_reset")


def assert_owners_reset_goes_through_the_owners_account(owner, account):
    """The owner's reset is handed to the provider of ``account``, as the owner set it up."""
    account.refresh_from_db()
    outbox = request_password_reset(owner.email)

    handed = deliver(outbox)

    assert handed["to"] == [owner.email]
    assert handed["account"].pk == account.pk
    assert handed["account"].get_credentials() == account.get_credentials()
    assert handed["from_email"] == account.from_email
    return handed


def _change_url(account):
    return reverse("admin:email_system_emailaccount_change", args=[account.pk])


def _submit(client, url, **changes):
    page = client.get(url)
    assert page.status_code == 200
    return page, client.post(url, browser_post_data(page.content.decode(), FORM_ID, **changes))


def _start_wizard(client, **data):
    session = client.session
    session["email_wizard_data"] = {
        "component_id": "spwig_hosted_mail",
        "account_name": "Staff relay",
        "from_email": STAFF_FROM,
        "from_name": "Staff",
        "credentials": STAFF_RELAY,
        **data,
    }
    session.save()


def _connect_by_oauth(client, provider_key):
    session = client.session
    session.update(
        {
            "oauth_state": "state-1",
            "oauth_client_id": "client",
            "oauth_client_secret": "secret",
            "oauth_redirect_uri": "https://shop.test.invalid/callback/",
            "oauth_provider_key": provider_key,
        }
    )
    session.save()
    return client.get(
        reverse("email_system:oauth_callback", args=[provider_key]),
        {"state": "state-1", "code": "code-1"},
    )


# --- An Email staffer ---


def test_email_staffer_cannot_repoint_the_owners_account_from_its_page(
    signed_in, email_staff, owner, owners_account, django_capture_on_commit_callbacks
):
    client = signed_in(email_staff)
    with django_capture_on_commit_callbacks(execute=True):
        page, response = _submit(
            client,
            _change_url(owners_account),
            from_email=STAFF_FROM,
            purpose=EmailAccount.PURPOSE_BOTH,
            settings='{"host": "relay.staff.test.invalid", "port": 25}',
            component="",
            from_name="Support",
            reply_to="steal@staff.test.invalid",
        )

    shown = posted_names(page.content.decode(), FORM_ID)
    assert not {"from_email", "purpose", "settings", "component", "site"} & shown
    assert not {"from_name", "reply_to"} & shown
    assert response.status_code == 302, "the rest of the page saves"
    owners_account.refresh_from_db()
    assert owners_account.from_email == "shop@shop.test.invalid"
    assert owners_account.settings == {}
    assert owners_account.from_name != "Support"
    assert owners_account.reply_to == ""
    assert not _transport_records().exists()
    assert not _owner_notices(owner).exists()
    assert_owners_reset_goes_through_the_owners_account(owner, owners_account)


@pytest.mark.parametrize("purpose", [EmailAccount.PURPOSE_TRANSACTIONAL, EmailAccount.PURPOSE_BOTH])
def test_email_staffer_cannot_add_an_account_that_sends_transactional_email(
    signed_in, email_staff, owner, owners_account, purpose, django_capture_on_commit_callbacks
):
    client = signed_in(email_staff)
    add_url = reverse("admin:email_system_emailaccount_add")
    page = client.get(add_url)
    offered = browser_post_data(page.content.decode(), FORM_ID)["purpose"]
    assert offered == [EmailAccount.PURPOSE_MARKETING], "only marketing is offered"

    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(
            add_url,
            browser_post_data(
                page.content.decode(),
                FORM_ID,
                site="1",
                from_email=STAFF_FROM,
                purpose=purpose,
                is_default="on",
            ),
        )

    assert response.status_code == 200
    assert set(response.context["adminform"].form.errors) == {"purpose"}
    assert not EmailAccount.objects.filter(from_email=STAFF_FROM).exists()
    assert not _transport_records().exists()
    assert_owners_reset_goes_through_the_owners_account(owner, owners_account)


def test_email_staffer_cannot_make_their_marketing_account_send_transactional_email(
    signed_in, email_staff, owner, owners_account, newsletter_account
):
    _page, response = _submit(
        signed_in(email_staff),
        _change_url(newsletter_account),
        purpose=EmailAccount.PURPOSE_BOTH,
        is_default="on",
    )

    assert response.status_code == 200
    assert set(response.context["adminform"].form.errors) == {"purpose"}
    newsletter_account.refresh_from_db()
    assert newsletter_account.purpose == EmailAccount.PURPOSE_MARKETING
    assert_owners_reset_goes_through_the_owners_account(owner, owners_account)


def test_the_setup_wizard_gives_an_email_staffer_a_marketing_account_only(
    signed_in, email_staff, owner, owners_account, django_capture_on_commit_callbacks
):
    client = signed_in(email_staff)
    _start_wizard(client)

    with django_capture_on_commit_callbacks(execute=True):
        client.post(reverse("email_system:wizard_step6"), {"make_default": "on"})

    account = EmailAccount.objects.get(from_email=STAFF_FROM)
    assert account.purpose == EmailAccount.PURPOSE_MARKETING
    assert account.is_default, "made the default, and still no transactional email"
    assert not _transport_records().exists()
    assert_owners_reset_goes_through_the_owners_account(owner, owners_account)


def test_the_setup_wizard_leaves_a_store_without_a_transactional_account_to_the_owner(
    signed_in, email_staff, owner, owners_account
):
    EmailAccount.objects.filter(pk=owners_account.pk).update(is_active=False)
    client = signed_in(email_staff)
    _start_wizard(client)

    client.post(reverse("email_system:wizard_step6"), {"make_default": "on"})

    assert not EmailAccount.objects.filter(from_email=STAFF_FROM).exists()


def test_an_oauth_connection_gives_an_email_staffer_a_marketing_account_only(
    signed_in,
    email_staff,
    owner,
    owners_account,
    oauth_provider,
    django_capture_on_commit_callbacks,
):
    with django_capture_on_commit_callbacks(execute=True):
        response = _connect_by_oauth(signed_in(email_staff), oauth_provider)

    assert response.status_code == 302
    account = EmailAccount.objects.get(from_email=STAFF_FROM)
    assert account.purpose == EmailAccount.PURPOSE_MARKETING
    assert not _transport_records().exists()
    assert_owners_reset_goes_through_the_owners_account(owner, owners_account)


def test_an_oauth_connection_leaves_a_store_without_a_transactional_account_to_the_owner(
    signed_in, email_staff, owner, owners_account, oauth_provider
):
    EmailAccount.objects.filter(pk=owners_account.pk).update(is_active=False)

    _connect_by_oauth(signed_in(email_staff), oauth_provider)

    assert not EmailAccount.objects.filter(from_email=STAFF_FROM).exists()


def test_email_staffer_making_their_account_the_default_never_carries_the_owners_reset(
    signed_in, email_staff, owner, owners_account, newsletter_account
):
    response = signed_in(email_staff).post(
        reverse("email_system_admin:account_set_default", args=[newsletter_account.pk]),
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )

    assert response.status_code == 200, response.content
    newsletter_account.refresh_from_db()
    assert newsletter_account.is_default
    assert_owners_reset_goes_through_the_owners_account(owner, owners_account)


def _save_contact_step(client, admin_email):
    """The store setup wizard's contact step, which also sets the built-in sender."""
    return client.post(
        reverse("setup_wizard:api_step_save", args=["contact"]),
        {"admin_email": admin_email},
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )


def test_the_store_setup_wizard_never_changes_the_owners_sender_for_settings_staff(
    signed_in, staff_with_role, owner, owners_account, django_capture_on_commit_callbacks
):
    settings_staff = staff_with_role("settings-full", {"settings": "full"})

    with django_capture_on_commit_callbacks(execute=True):
        response = _save_contact_step(signed_in(settings_staff), STAFF_FROM)

    assert response.status_code == 200, response.content
    owners_account.refresh_from_db()
    assert owners_account.from_email == "shop@shop.test.invalid"
    assert owners_account.reply_to == ""
    assert not _transport_records().exists()
    assert_owners_reset_goes_through_the_owners_account(owner, owners_account)


# --- The owner ---


def test_the_store_setup_wizard_changes_the_owners_sender_for_the_owner(
    signed_in, owner, owners_account, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        response = _save_contact_step(signed_in(owner), "hello@shop.test.invalid")

    assert response.status_code == 200, response.content
    owners_account.refresh_from_db()
    assert owners_account.from_email == "hello@shop.test.invalid"
    [record] = _transport_records()
    assert (record.action, record.user) == ("email_account.transport", owner)
    assert _owner_notices(owner).count() == 1


def test_the_owner_repoints_the_transactional_account_and_is_told(
    signed_in, owner, owners_account, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        _page, response = _submit(
            signed_in(owner),
            _change_url(owners_account),
            from_email="mail@shop.test.invalid",
            settings='{"region": "eu"}',
        )

    assert response.status_code == 302, response.context["adminform"].form.errors
    [record] = _transport_records()
    assert record.action == "email_account.transport"
    assert record.user == owner
    assert record.resource_id == str(owners_account.pk)
    assert sorted(record.new_value["changed"]) == ["from address", "provider settings"]
    assert "pw" not in str(record.old_value) + str(record.new_value)
    [notice] = _owner_notices(owner)
    assert notice.status == "queued"
    assert "changed how your store's transactional email is sent" in notice.text_body
    handed = assert_owners_reset_goes_through_the_owners_account(owner, owners_account)
    assert handed["from_email"] == "mail@shop.test.invalid", "the owner's change took effect"


def test_the_owner_adds_an_account_that_sends_transactional_email_and_is_told(
    signed_in, owner, owners_account, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        _page, response = _submit(
            signed_in(owner),
            reverse("admin:email_system_emailaccount_add"),
            site="1",
            from_email="second@shop.test.invalid",
            purpose=EmailAccount.PURPOSE_TRANSACTIONAL,
        )

    assert response.status_code == 302, response.context["adminform"].form.errors
    account = EmailAccount.objects.get(from_email="second@shop.test.invalid")
    assert account.purpose == EmailAccount.PURPOSE_TRANSACTIONAL
    [record] = _transport_records()
    assert record.action == "email_account.create"
    assert record.user == owner
    [notice] = _owner_notices(owner)
    assert "added an email account that sends your store's transactional email" in (
        notice.text_body
    )


def test_the_owner_makes_a_marketing_account_send_transactional_email_and_is_told(
    signed_in, owner, owners_account, newsletter_account, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        _page, response = _submit(
            signed_in(owner), _change_url(newsletter_account), purpose=EmailAccount.PURPOSE_BOTH
        )

    assert response.status_code == 302, response.context["adminform"].form.errors
    newsletter_account.refresh_from_db()
    assert newsletter_account.purpose == EmailAccount.PURPOSE_BOTH
    [record] = _transport_records()
    assert record.new_value["changed"] == ["sending purpose"]
    assert record.old_value["purpose"] == EmailAccount.PURPOSE_MARKETING
    assert _owner_notices(owner).count() == 1


def test_the_owners_wizard_account_sends_transactional_email_and_is_recorded(
    signed_in, owner, owners_account, django_capture_on_commit_callbacks
):
    client = signed_in(owner)
    _start_wizard(client, account_name="Second store mail")

    with django_capture_on_commit_callbacks(execute=True):
        client.post(reverse("email_system:wizard_step6"))

    account = EmailAccount.objects.get(from_email=STAFF_FROM)
    assert account.purpose == EmailAccount.PURPOSE_BOTH
    [record] = _transport_records()
    assert (record.action, record.user) == ("email_account.create", owner)
    assert _owner_notices(owner).count() == 1


def test_the_owners_oauth_connection_sends_transactional_email_and_is_recorded(
    signed_in, owner, owners_account, oauth_provider, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        _connect_by_oauth(signed_in(owner), oauth_provider)

    account = EmailAccount.objects.get(from_email=STAFF_FROM)
    assert account.purpose == EmailAccount.PURPOSE_BOTH
    [record] = _transport_records()
    assert (record.action, record.user) == ("email_account.create", owner)
    assert _owner_notices(owner).count() == 1
