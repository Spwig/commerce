"""Staff with full Communications access can't route the owner's codes through their number.

Sign-in and verification codes go out through the default SMS account. Staff with full
Communications access could change that account's provider or API keys, which hold the
number it sends from, or make an account of their own the default, and so read the
owner's codes. Here a Communications staffer tries each way, as a browser posts the
account pages and the setup wizard, and then a code is sent to the owner: it is handed to
the provider of the owner's default account, with the owner's keys. The owner can change
the default, and each change is written to the audit log and emailed to the owner.
"""

from unittest import mock

import pytest
from django.urls import reverse

from admin_api.models import AdminAPIAuditLog
from email_system.models import EmailAccount, EmailOutbox
from sms_system.models import SMSProviderAccount, SMSTemplate
from sms_system.services.sms_sender import SMSSendingService
from tests.factories import EmailAccountFactory
from tests.rbac.browser_form import browser_post_data, posted_names
from tests.rbac.owner_mail import make_live_store

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "live_store", "email_account"),
]

OWNER_PHONE = "+6591234567"
STORE_KEYS = {"account_sid": "AC-store", "auth_token": "store-token", "from_number": "+6500000001"}
STAFF_KEYS = {"account_sid": "AC-staff", "auth_token": "staff-token", "from_number": "+6500000999"}
FORM_ID = "smsprovideraccount_form"
TRANSPORT_ACTIONS = ("sms_account.transport", "sms_account.create")


@pytest.fixture
def live_store(monkeypatch, settings, site_settings):
    return make_live_store(monkeypatch, settings, site_settings)


@pytest.fixture
def email_account(live_store):
    """The owner is told of each change by email."""
    return EmailAccountFactory(default=True, purpose=EmailAccount.PURPOSE_BOTH)


@pytest.fixture(autouse=True)
def twilio_installed():
    """The Twilio SMS provider as installed: listed, with its credential fields.

    Provider manifests come with the installed components, which a test run doesn't have.
    """
    from sms_system.providers.twilio_sms import TwilioSMSProvider

    schema = TwilioSMSProvider.credential_schema.fget(None)
    with (
        mock.patch(
            "sms_system.providers.registry.SMSProviderRegistry.list_providers",
            return_value=[{"key": "twilio_sms", "name": "Twilio SMS"}],
        ),
        mock.patch(
            "sms_system.providers.registry.SMSProviderRegistry.get_credential_schema",
            side_effect=lambda key: schema if key == "twilio_sms" else None,
        ),
    ):
        yield


@pytest.fixture(autouse=True)
def texts_go_to_singapore(live_store):
    """Codes are texted only to the countries the store lists (here the owner's)."""
    from core.models import SiteSettings

    settings = SiteSettings.get_settings()
    settings.sms_verification_countries = "SG"
    settings.save()


@pytest.fixture(autouse=True)
def code_template(live_store):
    SMSTemplate.objects.update_or_create(
        template_type="verification_code",
        defaults={"name": "Code", "message": "Your code is {code}", "is_active": True},
    )


def _account(name, keys, **flags):
    account = SMSProviderAccount(provider_key="twilio_sms", display_name=name, **flags)
    account.set_credentials(keys)
    account.save()
    return account


@pytest.fixture
def store_texts():
    """The owner's default account: it sends the store's codes."""
    return _account("Store texts", STORE_KEYS, is_default_sms=True, is_default_whatsapp=True)


@pytest.fixture
def promotions(store_texts):
    """An account that isn't a default, which Communications staff keep."""
    return _account("Promotions", STAFF_KEYS)


@pytest.fixture
def comms_staff(staff_with_role):
    return staff_with_role("comms-full", {"email": "full"})


class _RecordingSMS:
    def __init__(self, account, sent):
        self.account = account
        self.sent = sent

    def send_sms(self, phone, message):
        self.sent.append(
            {"account": self.account, "keys": self.account.get_credentials(), "to": phone}
        )
        return {"success": True, "message_id": "recorded"}


def send_owner_a_code():
    """Send the owner a verification code as the store does; return what was handed over."""
    sent = []
    with mock.patch.object(
        SMSSendingService,
        "_get_provider",
        autospec=True,
        side_effect=lambda service, account: _RecordingSMS(account, sent),
    ):
        result = SMSSendingService().send_template_sms(
            phone=OWNER_PHONE,
            template_type="verification_code",
            context={"code": "482913", "expiry_minutes": 10},
        )
    assert result["success"], result
    [handed] = sent
    assert handed["to"] == OWNER_PHONE
    return handed


def assert_owners_code_goes_through(account, keys):
    handed = send_owner_a_code()
    assert handed["account"].pk == account.pk
    assert {key: value for key, value in handed["keys"].items() if value} == keys


def _transport_records():
    return AdminAPIAuditLog.objects.filter(action__in=TRANSPORT_ACTIONS)


def _owner_notices(owner):
    return EmailOutbox.objects.filter(to_email=owner.email)


def _change_url(account):
    return reverse("admin:sms_system_smsprovideraccount_change", args=[account.pk])


def _submit(client, url, **changes):
    page = client.get(url)
    assert page.status_code == 200
    html = page.content.decode()
    return html, client.post(url, browser_post_data(html, FORM_ID, **changes))


# --- A Communications staffer ---


def test_comms_staffer_cannot_repoint_the_default_account_from_its_page(
    signed_in, comms_staff, owner, store_texts, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        html, response = _submit(
            signed_in(comms_staff),
            _change_url(store_texts),
            display_name="Store texts (renamed)",
            provider_key="twilio_whatsapp",
            cred_account_sid=STAFF_KEYS["account_sid"],
            cred_auth_token=STAFF_KEYS["auth_token"],
            cred_from_number=STAFF_KEYS["from_number"],
        )

    shown = posted_names(html, FORM_ID)
    assert not {"provider_key", "is_default_sms", "is_default_whatsapp"} & shown
    assert not [name for name in shown if name.startswith("cred_")]
    assert STORE_KEYS["account_sid"] not in html, "the default account's keys aren't shown"
    assert response.status_code == 302
    store_texts.refresh_from_db()
    assert store_texts.display_name == "Store texts (renamed)", "the rest of the page saved"
    assert store_texts.provider_key == "twilio_sms"
    assert not _transport_records().exists()
    assert not _owner_notices(owner).exists()
    assert_owners_code_goes_through(store_texts, STORE_KEYS)


def test_comms_staffer_cannot_make_their_account_the_default(
    signed_in, comms_staff, owner, store_texts, promotions, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        html, response = _submit(
            signed_in(comms_staff),
            _change_url(promotions),
            is_default_sms="on",
            is_default_whatsapp="on",
            cred_from_number="+6500000888",
        )

    assert not {"is_default_sms", "is_default_whatsapp"} & posted_names(html, FORM_ID)
    assert response.status_code == 302, response.context["adminform"].form.errors
    promotions.refresh_from_db()
    assert not (promotions.is_default_sms or promotions.is_default_whatsapp)
    assert promotions.get_credentials()["from_number"] == "+6500000888", "they keep this one"
    assert not _transport_records().exists()
    assert_owners_code_goes_through(store_texts, STORE_KEYS)


def test_comms_staffer_cannot_add_a_default_account(
    signed_in, comms_staff, owner, store_texts, django_capture_on_commit_callbacks
):
    add_url = reverse("admin:sms_system_smsprovideraccount_add") + "?provider=twilio_sms"
    with django_capture_on_commit_callbacks(execute=True):
        _html, response = _submit(
            signed_in(comms_staff),
            add_url,
            display_name="Relay",
            provider_key="twilio_sms",
            is_active="on",
            is_default_sms="on",
            is_default_whatsapp="on",
            **{f"cred_{key}": value for key, value in STAFF_KEYS.items()},
        )

    assert response.status_code == 302, response.context["adminform"].form.errors
    relay = SMSProviderAccount.objects.get(display_name="Relay")
    assert not (relay.is_default_sms or relay.is_default_whatsapp)
    assert relay.get_credentials()["from_number"] == STAFF_KEYS["from_number"]
    assert not _transport_records().exists()
    assert_owners_code_goes_through(store_texts, STORE_KEYS)


def test_the_setup_wizard_does_not_make_a_comms_staffers_account_the_default(
    signed_in, comms_staff, owner, store_texts, django_capture_on_commit_callbacks
):
    client = signed_in(comms_staff)
    session = client.session
    session["sms_wizard_data"] = {
        "provider_key": "twilio_sms",
        "display_name": "Relay",
        "credentials": STAFF_KEYS,
        "test_result": {"success": True},
    }
    session.save()

    with django_capture_on_commit_callbacks(execute=True):
        client.post(
            reverse("sms_system:wizard_step4"),
            {"is_default_sms": "on", "is_default_whatsapp": "on"},
        )

    relay = SMSProviderAccount.objects.get(display_name="Relay")
    assert not (relay.is_default_sms or relay.is_default_whatsapp)
    assert not _transport_records().exists()
    assert_owners_code_goes_through(store_texts, STORE_KEYS)


# --- The owner ---


def test_the_owner_makes_another_account_the_default_and_is_told(
    signed_in, owner, store_texts, promotions, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        _html, response = _submit(signed_in(owner), _change_url(promotions), is_default_sms="on")

    assert response.status_code == 302, response.context["adminform"].form.errors
    records = list(_transport_records())
    assert {r.user for r in records} == {owner}
    assert any(r.resource_id == str(promotions.pk) for r in records)
    assert "staff-token" not in str([(r.old_value, r.new_value) for r in records])
    assert _owner_notices(owner).exists()
    assert_owners_code_goes_through(promotions, STAFF_KEYS)


def test_the_owner_changes_the_default_accounts_number_and_is_told(
    signed_in, owner, store_texts, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        _html, response = _submit(
            signed_in(owner),
            _change_url(store_texts),
            cred_from_number="+6500000002",
            cred_auth_token="new-store-token",
        )

    assert response.status_code == 302, response.context["adminform"].form.errors
    [record] = _transport_records()
    assert (record.action, record.user) == ("sms_account.transport", owner)
    assert "new-store-token" not in str(record.new_value) + str(record.old_value)
    [notice] = _owner_notices(owner)
    assert "verification codes are sent" in notice.text_body
    assert "new-store-token" not in notice.html_body
    assert_owners_code_goes_through(
        store_texts,
        {**STORE_KEYS, "from_number": "+6500000002", "auth_token": "new-store-token"},
    )
