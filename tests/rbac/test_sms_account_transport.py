"""Only the owner changes how the store's verification codes are sent.

Sign-in and verification codes go out through the default SMS account (and the default
WhatsApp account). Staff with full Communications access could change that account's
provider or API credentials, which hold the number it sends from, or make an account of
their own the default, and so read every code, the owner's included. Now only the owner
may; other staff keep the accounts that aren't a default. Every change to how the store's
texts are sent is written to the audit log and the owner is told by email.
"""

import pytest
from django.core.exceptions import PermissionDenied
from django.urls import reverse

from admin_api.models import AdminAPIAuditLog
from email_system.models import EmailOutbox
from sms_system.models import SMSProviderAccount
from tests.factories import EmailAccountFactory
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]

STORE_KEYS = {"account_sid": "AC-store", "auth_token": "store-token", "from_number": "+6500000001"}
STAFF_KEYS = {"account_sid": "AC-staff", "auth_token": "staff-token", "from_number": "+6500000999"}


def _account(name, keys, **flags):
    account = SMSProviderAccount(provider_key="twilio_sms", display_name=name, **flags)
    account.set_credentials(keys)
    account.save()
    return account


@pytest.fixture
def mail_staff(staff_with_role):
    return staff_with_role("comms-full", {"email": "full"})


@pytest.fixture
def default_sms():
    return _account("Store texts", STORE_KEYS, is_default_sms=True)


@pytest.fixture
def other_sms(default_sms):
    return _account("Promotions", STAFF_KEYS)


@pytest.fixture
def email_account():
    """Owner notices go out by email."""
    return EmailAccountFactory(default=True)


def _change_url(account):
    return reverse("admin:sms_system_smsprovideraccount_change", args=[account.pk])


# --- Staff other than the owner ---


def test_comms_staff_cannot_swap_the_credentials_of_the_default_sms_account(
    mail_staff, default_sms
):
    default_sms.set_credentials(STAFF_KEYS)
    default_sms.changed_by = mail_staff

    with pytest.raises(PermissionDenied):
        default_sms.save()

    default_sms.refresh_from_db()
    assert default_sms.get_credentials() == STORE_KEYS


def test_comms_staff_cannot_change_the_default_sms_account_in_the_admin(
    signed_in, mail_staff, default_sms
):
    client = signed_in(mail_staff)
    page = client.get(_change_url(default_sms))
    assert page.status_code == 200
    form_fields = page.context["adminform"].form.fields
    for field in ("provider_key", "is_default_sms", "is_default_whatsapp"):
        assert field not in form_fields, field
    assert not [name for name in form_fields if name.startswith("cred_")]

    response = client.post(
        _change_url(default_sms),
        _filled_in(
            page,
            display_name="Store texts (renamed)",
            provider_key="aws_sns",
            cred_account_sid="AC-staff",
            cred_from_number="+6500000999",
            is_default_sms="",
        ),
    )

    assert response.status_code == 302
    default_sms.refresh_from_db()
    assert default_sms.display_name == "Store texts (renamed)", "other fields still save"
    assert default_sms.provider_key == "twilio_sms"
    assert default_sms.is_default_sms
    assert default_sms.get_credentials() == STORE_KEYS


def test_comms_staff_cannot_make_their_account_the_default(signed_in, mail_staff, other_sms):
    other_sms.is_default_sms = True
    other_sms.changed_by = mail_staff
    with pytest.raises(PermissionDenied):
        other_sms.save()

    client = signed_in(mail_staff)
    page = client.get(_change_url(other_sms))
    assert "is_default_sms" not in page.context["adminform"].form.fields
    client.post(_change_url(other_sms), _filled_in(page, is_default_sms="on"))

    other_sms.refresh_from_db()
    assert not other_sms.is_default_sms
    assert SMSProviderAccount.get_default_sms_account().display_name == "Store texts"


def test_comms_staff_cannot_add_a_default_account(mail_staff, default_sms):
    account = SMSProviderAccount(
        provider_key="twilio_sms", display_name="Relay", is_default_whatsapp=True
    )
    account.set_credentials(STAFF_KEYS)
    account.changed_by = mail_staff

    with pytest.raises(PermissionDenied):
        account.save()

    assert not SMSProviderAccount.objects.filter(display_name="Relay").exists()


def test_the_setup_wizard_does_not_make_a_staff_account_the_default(
    signed_in, mail_staff, default_sms
):
    client = signed_in(mail_staff)
    session = client.session
    session["sms_wizard_data"] = {
        "provider_key": "twilio_sms",
        "display_name": "Relay",
        "credentials": STAFF_KEYS,
        "test_result": {"success": True},
    }
    session.save()

    client.post(reverse("sms_system:wizard_step4"), {"is_default_sms": "on"})

    relay = SMSProviderAccount.objects.get(display_name="Relay")
    assert not relay.is_default_sms
    assert SMSProviderAccount.get_default_sms_account() == default_sms


def test_comms_staff_keep_the_other_accounts(mail_staff, other_sms):
    other_sms.set_credentials({**STAFF_KEYS, "from_number": "+6500000777"})
    other_sms.changed_by = mail_staff

    other_sms.save()

    other_sms.refresh_from_db()
    assert other_sms.get_credentials()["from_number"] == "+6500000777"


# --- The owner, and the record of each change ---


def test_the_owner_changes_the_default_sms_account_and_it_is_recorded(
    owner, default_sms, email_account, django_capture_on_commit_callbacks
):
    default_sms.set_credentials({**STORE_KEYS, "from_number": "+6500000002"})
    default_sms.changed_by = owner

    with django_capture_on_commit_callbacks(execute=True):
        default_sms.save()

    entry = AdminAPIAuditLog.objects.get(action="sms_account.transport")
    assert entry.user == owner
    assert entry.resource_id == str(default_sms.pk)
    assert "+6500000002" not in str(entry.new_value) + str(entry.old_value)
    assert "store-token" not in str(entry.new_value)

    notice = EmailOutbox.objects.get(to_email=owner.email)
    assert "verification codes are sent" in notice.text_body
    assert "credentials" in notice.text_body
    assert "store-token" not in notice.html_body


def test_making_another_account_the_default_is_recorded(
    owner, other_sms, email_account, django_capture_on_commit_callbacks
):
    other_sms.is_default_sms = True
    other_sms.changed_by = owner

    with django_capture_on_commit_callbacks(execute=True):
        other_sms.save()

    entry = AdminAPIAuditLog.objects.get(action="sms_account.transport")
    assert entry.new_value["is_default_sms"] is True
    assert EmailOutbox.objects.filter(to_email=owner.email).exists()


def test_a_change_to_an_account_that_is_not_a_default_is_not_reported(
    owner, other_sms, email_account, django_capture_on_commit_callbacks
):
    other_sms.set_credentials({**STAFF_KEYS, "from_number": "+6500000777"})

    with django_capture_on_commit_callbacks(execute=True):
        other_sms.save()

    assert not AdminAPIAuditLog.objects.filter(action__startswith="sms_account").exists()
    assert not EmailOutbox.objects.filter(to_email=owner.email).exists()
