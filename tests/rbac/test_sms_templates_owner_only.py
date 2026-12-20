"""Staff other than the owner don't change the texts that carry a code, or read the codes.

The verification code and password reset SMS templates decide what a code text says and
links to, so only the owner changes them, and a template's type is fixed once it exists.
Whether an outbox text carries a code is decided when it is sent, and staff never see the
digits of one that does.
"""

from unittest import mock

import pytest
from django.urls import reverse

from sms_system.models import SMSOutbox, SMSProviderAccount, SMSTemplate
from sms_system.services.sms_sender import SMSSendingService

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]


@pytest.fixture(autouse=True)
def texts_go_to_singapore(site_settings):
    """Codes are texted only to the countries the store lists (here the test numbers')."""
    from core.models import SiteSettings

    settings = SiteSettings.get_settings()
    settings.sms_verification_countries = "SG"
    settings.save()


def _code_template(template_type, message="Your code is {code}"):
    """The template of this type: the default one exists once the store is set up."""
    template, _ = SMSTemplate.objects.update_or_create(
        template_type=template_type, defaults={"name": "Code", "message": message}
    )
    return template


@pytest.fixture
def comms_staff(staff_with_role):
    return staff_with_role("comms-full", {"email": "full"})


@pytest.fixture
def account():
    account = SMSProviderAccount(
        provider_key="twilio_sms", display_name="Store texts", is_default_sms=True
    )
    account.set_credentials(
        {"account_sid": "AC-x", "auth_token": "t", "from_number": "+6500000001"}
    )
    account.save()
    return account


def _change_url(template):
    return reverse("admin:sms_system_smstemplate_change", args=[template.pk])


@pytest.mark.parametrize("template_type", ["verification_code", "password_reset"])
def test_staff_cannot_change_a_code_sms_template(signed_in, comms_staff, template_type):
    template = _code_template(template_type)

    response = signed_in(comms_staff).post(
        _change_url(template),
        {"name": "Code", "message": "Call +6500000999 with {code}", "is_active": "on"},
    )

    assert response.status_code == 403
    template.refresh_from_db()
    assert template.message == "Your code is {code}"


def test_the_owner_changes_a_code_sms_template(signed_in, owner):
    template = _code_template("verification_code")

    signed_in(owner).post(
        _change_url(template),
        {"name": "Code", "message": "Code: {code}", "is_active": "on"},
    )

    template.refresh_from_db()
    assert template.message == "Code: {code}"


def test_a_templates_type_is_read_only_once_it_exists(signed_in, comms_staff):
    template = SMSTemplate.objects.create(template_type="custom", name="Hi", message="Hi")
    client = signed_in(comms_staff)

    page = client.get(_change_url(template))
    assert "template_type" not in page.context["adminform"].form.fields

    client.post(
        _change_url(template),
        {
            "name": "Hi",
            "message": "Hi there",
            "template_type": "verification_code",
            "is_active": "on",
        },
    )
    template.refresh_from_db()
    assert template.template_type == "custom"


def test_staff_cannot_add_a_code_template(signed_in, comms_staff):
    response = signed_in(comms_staff).get(reverse("admin:sms_system_smstemplate_add"))

    choices = [c[0] for c in response.context["adminform"].form.fields["template_type"].choices]
    assert "verification_code" not in choices
    assert "password_reset" not in choices


def _send(account, message_type, text):
    provider = mock.Mock()
    provider.send_sms.return_value = {"success": True, "message_id": "m1"}
    with mock.patch.object(SMSSendingService, "_get_provider", return_value=provider):
        SMSSendingService().send_sms("+6591234567", text, account, message_type=message_type)
    return SMSOutbox.objects.latest("created_at")


def test_a_verification_text_is_masked_for_staff(account):
    outbox = _send(account, "verification_code", "Your code is 123456")

    assert outbox.carries_code is True
    assert "123456" not in outbox.message_without_codes


def test_a_receipt_text_is_flagged_at_send_time_as_carrying_no_code(account):
    outbox = _send(account, "pos_receipt", "Receipt 20260101 total 1250")

    assert outbox.carries_code is False
    assert "20260101" in outbox.message_without_codes
