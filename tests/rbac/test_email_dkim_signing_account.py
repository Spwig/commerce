"""Rotating a DKIM key is a transport change, and the key that signs is the sender's.

The "Regenerate DKIM keys" action saved the account without saying who did it, so staff
with full Email access could rotate the key of an account that sends password resets
without the owner-only check or the audit entry. The built-in server also signed every
message with the first built-in account, whatever account was sending.
"""

import pytest
from django.urls import reverse

from admin_api.models import AdminAPIAuditLog
from email_system.models import EmailAccount
from email_system.smtp_server.server import BuiltinSMTPHandler
from email_system.utils.encryption import decrypt_credentials
from tests.factories import EmailAccountFactory

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]


@pytest.fixture
def email_staff(staff_with_role):
    return staff_with_role("mail-full", {"email": "full"})


@pytest.fixture
def transactional():
    return EmailAccountFactory(
        default=True, purpose=EmailAccount.PURPOSE_BOTH, from_email="shop@shop.test.invalid"
    )


def _regenerate(client, account):
    return client.post(
        reverse("admin:email_system_emailaccount_changelist"),
        {"action": "regenerate_dkim_keys", "_selected_action": [str(account.pk)]},
        follow=True,
    )


def _key(account):
    account.refresh_from_db()
    return decrypt_credentials(account.credentials).get("dkim_private_key")


def test_email_staff_cannot_regenerate_the_dkim_key_of_a_transactional_account(
    signed_in, email_staff, transactional
):
    before = _key(transactional)

    _regenerate(signed_in(email_staff), transactional)

    assert _key(transactional) == before


def test_the_owner_regenerating_a_dkim_key_is_recorded(
    signed_in, owner, transactional, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        _regenerate(signed_in(owner), transactional)

    assert _key(transactional)
    assert AdminAPIAuditLog.objects.filter(action="email_account.transport", user=owner).exists()


def test_email_staff_may_regenerate_the_dkim_key_of_a_marketing_account(
    signed_in, email_staff, transactional
):
    marketing = EmailAccountFactory(
        purpose=EmailAccount.PURPOSE_MARKETING, from_email="news@shop.test.invalid"
    )

    _regenerate(signed_in(email_staff), marketing)

    assert _key(marketing)


def test_a_message_is_signed_with_the_key_of_the_account_that_sends_it():
    first = EmailAccountFactory(default=True, from_email="first@shop.test.invalid")
    second = EmailAccountFactory(from_email="second@shop.test.invalid")

    handler = BuiltinSMTPHandler()

    assert handler._get_builtin_account("second@shop.test.invalid").pk == second.pk
    assert handler._get_builtin_account("first@shop.test.invalid").pk == first.pk
    assert handler._get_builtin_account("other@shop.test.invalid").pk == first.pk


def test_staff_cannot_make_a_builtin_account_the_default_sender(
    signed_in, email_staff, transactional
):
    from email_system.services.account_transport import may_change_transport, stored_transport

    other = EmailAccountFactory(from_email="other@shop.test.invalid")
    before = stored_transport(other)
    other.is_default = True

    assert may_change_transport(email_staff, before, other) is False
