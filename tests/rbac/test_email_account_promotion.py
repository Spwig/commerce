"""An account staff set up doesn't start sending password resets without the owner's say.

Staff with full Email access may set up marketing accounts, pointing them at a server of
their own. Until now the owner could then change the account's purpose to transactional
with one click, and the staffer's server received every reset link. Spwig records who set
each account's transport last; promoting an account a non-owner set up needs the owner to
enter its credentials again, or to confirm the person by name.
"""

import pytest
from django.core.exceptions import PermissionDenied

from email_system.models import EmailAccount
from email_system.utils.encryption import encrypt_credentials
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
def staff_marketing(email_staff):
    EmailAccountFactory(default=True, purpose=EmailAccount.PURPOSE_BOTH)
    account = EmailAccountFactory(purpose=EmailAccount.PURPOSE_MARKETING)
    account.changed_by = email_staff
    account.from_email = "news@shop.test.invalid"
    account.save()
    return EmailAccount.objects.get(pk=account.pk)


def test_the_last_person_to_set_an_accounts_transport_is_recorded(staff_marketing, email_staff):
    assert staff_marketing.transport_set_by == email_staff


def test_an_unrelated_save_does_not_change_who_set_the_transport(staff_marketing, owner):
    staff_marketing.changed_by = owner
    staff_marketing.name = "Renamed"
    staff_marketing.save()

    assert EmailAccount.objects.get(pk=staff_marketing.pk).transport_set_by != owner


def test_the_owner_cannot_promote_an_account_staff_set_up_without_confirming(
    staff_marketing, owner
):
    staff_marketing.changed_by = owner
    staff_marketing.purpose = EmailAccount.PURPOSE_BOTH

    with pytest.raises(PermissionDenied):
        staff_marketing.save()

    assert EmailAccount.objects.get(pk=staff_marketing.pk).purpose == EmailAccount.PURPOSE_MARKETING


def test_the_owner_may_promote_it_after_confirming_the_person(staff_marketing, owner):
    staff_marketing.changed_by = owner
    staff_marketing.purpose = EmailAccount.PURPOSE_BOTH
    staff_marketing.confirmed_setter_id = staff_marketing.transport_set_by_id

    staff_marketing.save()

    assert EmailAccount.objects.get(pk=staff_marketing.pk).purpose == EmailAccount.PURPOSE_BOTH


def test_the_owner_may_promote_it_after_entering_the_credentials_again(staff_marketing, owner):
    staff_marketing.changed_by = owner
    staff_marketing.purpose = EmailAccount.PURPOSE_BOTH
    staff_marketing.credentials = encrypt_credentials(
        {"host": "relay.shop.test.invalid", "port": 587, "username": "o", "password": "p"}
    )

    staff_marketing.save()

    assert EmailAccount.objects.get(pk=staff_marketing.pk).purpose == EmailAccount.PURPOSE_BOTH


def test_an_account_the_owner_set_up_is_promoted_without_confirmation(owner):
    account = EmailAccountFactory(purpose=EmailAccount.PURPOSE_MARKETING)
    account.changed_by = owner
    account.from_email = "news@shop.test.invalid"
    account.save()
    account.purpose = EmailAccount.PURPOSE_BOTH

    account.save()

    assert EmailAccount.objects.get(pk=account.pk).purpose == EmailAccount.PURPOSE_BOTH


def test_the_admin_asks_the_owner_to_confirm_who_set_the_account_up(
    signed_in, owner, staff_marketing, email_staff
):
    from django.urls import reverse

    from tests.rbac.test_users_role_limits import _filled_in

    url = reverse("admin:email_system_emailaccount_change", args=[staff_marketing.pk])
    client = signed_in(owner)
    page = client.get(url)
    assert "confirm_setter" in page.context["adminform"].form.fields

    client.post(url, _filled_in(page, purpose=EmailAccount.PURPOSE_BOTH))
    assert EmailAccount.objects.get(pk=staff_marketing.pk).purpose == EmailAccount.PURPOSE_MARKETING

    client.post(url, _filled_in(page, purpose=EmailAccount.PURPOSE_BOTH, confirm_setter="on"))
    assert EmailAccount.objects.get(pk=staff_marketing.pk).purpose == EmailAccount.PURPOSE_BOTH


def test_a_setters_name_is_escaped_in_the_confirmation_help_text(
    signed_in, owner, staff_marketing, email_staff
):
    from django.urls import reverse

    email_staff.first_name = "<a href=x>Eve</a>"
    email_staff.save()
    url = reverse("admin:email_system_emailaccount_change", args=[staff_marketing.pk])

    page = signed_in(owner).get(url)

    help_text = str(page.context["adminform"].form.fields["confirm_setter"].help_text)
    assert "<a href=x>" not in help_text
    assert "&lt;a href=x&gt;" in help_text
