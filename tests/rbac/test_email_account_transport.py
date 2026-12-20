"""Only the owner changes how the store's transactional email is sent.

Password resets, verifications and invitations go out through the email accounts that
send transactional email. Staff with full Email access could change such an account's
SMTP server, user, password, API key, provider or sender, or make an account of their own
send transactional email, and so read every reset link, the owner's included. Now only the
owner may; other staff keep the accounts that send marketing email only. Every change to
how transactional email is sent is written to the audit log and the owner is told by email.
"""

import pytest
from django.core.exceptions import PermissionDenied
from django.urls import reverse

from admin_api.models import AdminAPIAuditLog
from email_system.models import EmailAccount, EmailOutbox
from email_system.utils.encryption import encrypt_credentials
from tests.factories import EmailAccountFactory
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]

RELAY = {"host": "relay.mail-staff.test.invalid", "port": 25, "username": "x", "password": "y"}


@pytest.fixture
def email_staff(staff_with_role):
    return staff_with_role("mail-full", {"email": "full"})


@pytest.fixture
def transactional():
    return EmailAccountFactory(
        default=True, purpose=EmailAccount.PURPOSE_BOTH, from_email="shop@shop.test.invalid"
    )


@pytest.fixture
def marketing(transactional):
    return EmailAccountFactory(
        purpose=EmailAccount.PURPOSE_MARKETING, from_email="news@shop.test.invalid"
    )


def _change(client, account, **changes):
    url = reverse("admin:email_system_emailaccount_change", args=[account.pk])
    page = client.get(url)
    assert page.status_code == 200
    return page, client.post(url, _filled_in(page, **changes))


# --- Staff other than the owner ---


def test_email_staff_cannot_repoint_the_transactional_account(
    signed_in, email_staff, transactional
):
    page, _response = _change(
        signed_in(email_staff),
        transactional,
        from_email="staff@mail-staff.test.invalid",
        purpose=EmailAccount.PURPOSE_MARKETING,
        settings='{"host": "relay.mail-staff.test.invalid"}',
    )

    form_fields = page.context["adminform"].form.fields
    for field in ("component", "from_email", "purpose", "settings"):
        assert field not in form_fields, field
    transactional.refresh_from_db()
    assert transactional.from_email == "shop@shop.test.invalid"
    assert transactional.purpose == EmailAccount.PURPOSE_BOTH
    assert transactional.settings == {}


def test_email_staff_cannot_swap_the_credentials_of_the_transactional_account(
    email_staff, transactional
):
    transactional.credentials = encrypt_credentials(RELAY)
    transactional.changed_by = email_staff

    with pytest.raises(PermissionDenied):
        transactional.save()

    transactional.refresh_from_db()
    assert transactional.get_credentials()["host"] == "smtp.test.com"


def test_email_staff_cannot_make_their_account_send_transactional_email(
    signed_in, email_staff, marketing
):
    page, response = _change(signed_in(email_staff), marketing, purpose=EmailAccount.PURPOSE_BOTH)

    choices = [value for value, _label in page.context["adminform"].form.fields["purpose"].choices]
    assert choices == [EmailAccount.PURPOSE_MARKETING]
    assert response.status_code == 200, "the form comes back with an error"
    marketing.refresh_from_db()
    assert marketing.purpose == EmailAccount.PURPOSE_MARKETING


def test_email_staff_cannot_add_an_account_that_sends_transactional_email(
    email_staff, transactional
):
    account = EmailAccountFactory.build(purpose=EmailAccount.PURPOSE_TRANSACTIONAL)
    account.changed_by = email_staff

    with pytest.raises(PermissionDenied):
        account.save()

    assert not EmailAccount.objects.filter(pk=account.pk).exists()


def test_email_staff_keep_the_marketing_accounts(signed_in, email_staff, marketing):
    _page, response = _change(
        signed_in(email_staff), marketing, from_email="promo@shop.test.invalid"
    )

    assert response.status_code == 302
    marketing.refresh_from_db()
    assert marketing.from_email == "promo@shop.test.invalid"


def test_the_setup_wizard_gives_email_staff_a_marketing_only_account(
    signed_in, email_staff, transactional
):
    client = signed_in(email_staff)
    session = client.session
    session["email_wizard_data"] = {
        "component_id": "spwig_hosted_mail",
        "account_name": "Staff relay",
        "from_email": "staff@mail-staff.test.invalid",
        "from_name": "Staff",
        "credentials": RELAY,
    }
    session.save()

    client.post(reverse("email_system:wizard_step6"), {"make_default": "on"})

    account = EmailAccount.objects.get(name="Staff relay")
    assert account.purpose == EmailAccount.PURPOSE_MARKETING
    # Transactional email still goes through the owner's account
    from email_system.services.email_sender import EmailSendingService

    assert EmailSendingService.get_account_for(site=transactional.site) == transactional


def test_the_setup_wizard_leaves_the_first_transactional_account_to_the_owner(
    signed_in, email_staff
):
    client = signed_in(email_staff)
    session = client.session
    session["email_wizard_data"] = {
        "component_id": "spwig_hosted_mail",
        "account_name": "Staff relay",
        "from_email": "staff@mail-staff.test.invalid",
        "from_name": "Staff",
        "credentials": RELAY,
    }
    session.save()

    client.post(reverse("email_system:wizard_step6"))

    assert not EmailAccount.objects.filter(name="Staff relay").exists()


# --- The owner, and the record of each change ---


def test_the_owner_repoints_the_transactional_account_and_it_is_recorded(
    signed_in, owner, transactional, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        _page, response = _change(
            signed_in(owner), transactional, from_email="mail@shop.test.invalid"
        )

    assert response.status_code == 302
    transactional.refresh_from_db()
    assert transactional.from_email == "mail@shop.test.invalid"

    entry = AdminAPIAuditLog.objects.get(action="email_account.transport")
    assert entry.user == owner
    assert entry.resource_id == str(transactional.pk)
    assert entry.new_value["changed"] == ["from address"]
    assert entry.old_value["from_email"] == "shop@shop.test.invalid"

    notice = EmailOutbox.objects.get(to_email=owner.email)
    assert "changed how your store's transactional email is sent" in notice.text_body
    assert "transactional email is sent" in notice.html_body
    assert "from address" in notice.text_body


def test_a_change_of_credentials_is_recorded_without_them(
    owner, transactional, django_capture_on_commit_callbacks
):
    transactional.credentials = encrypt_credentials(RELAY)

    with django_capture_on_commit_callbacks(execute=True):
        transactional.save()

    entry = AdminAPIAuditLog.objects.get(action="email_account.transport")
    assert entry.user is None
    assert "relay.mail-staff" not in str(entry.new_value) + str(entry.old_value)
    notice = EmailOutbox.objects.get(to_email=owner.email)
    assert "credentials" in notice.text_body
    assert "relay.mail-staff" not in notice.html_body


def test_saving_the_same_credentials_again_records_nothing(
    owner, transactional, django_capture_on_commit_callbacks
):
    transactional.credentials = encrypt_credentials(transactional.get_credentials())

    with django_capture_on_commit_callbacks(execute=True):
        transactional.save()

    assert not AdminAPIAuditLog.objects.filter(action__startswith="email_account").exists()


def test_a_change_to_a_marketing_account_is_not_reported(
    owner, marketing, django_capture_on_commit_callbacks
):
    marketing.from_email = "promo@shop.test.invalid"

    with django_capture_on_commit_callbacks(execute=True):
        marketing.save()

    assert not AdminAPIAuditLog.objects.filter(action__startswith="email_account").exists()
    assert not EmailOutbox.objects.filter(to_email=owner.email).exists()
