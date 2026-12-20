"""The reply-to address and sender name of a transactional account are transport settings.

A reply to a password reset goes to the account's reply-to address, and the sender name is
what the reader trusts, so staff other than the owner can't change them on an account that
sends transactional email.
"""

import pytest
from django.urls import reverse

from email_system.models import EmailAccount
from tests.factories import EmailAccountFactory
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]


@pytest.fixture
def transactional():
    return EmailAccountFactory(
        default=True,
        purpose=EmailAccount.PURPOSE_BOTH,
        from_email="shop@shop.test.invalid",
        from_name="Shop",
        reply_to="",
    )


def test_email_staff_cannot_set_the_reply_to_of_a_transactional_account(
    signed_in, staff_with_role, transactional
):
    staff = staff_with_role("mail-full", {"email": "full"})
    client = signed_in(staff)
    url = reverse("admin:email_system_emailaccount_change", args=[transactional.pk])
    page = client.get(url)
    for field in ("reply_to", "from_name"):
        assert field not in page.context["adminform"].form.fields

    client.post(url, _filled_in(page, reply_to="steal@staff.test.invalid", from_name="Support"))

    transactional.refresh_from_db()
    assert transactional.reply_to == ""
    assert transactional.from_name == "Shop"


def test_a_save_that_changes_the_reply_to_is_a_transport_change(staff_with_role, transactional):
    staff = staff_with_role("mail-full", {"email": "full"})
    transactional.changed_by = staff
    transactional.reply_to = "steal@staff.test.invalid"

    from django.core.exceptions import PermissionDenied

    with pytest.raises(PermissionDenied):
        transactional.save()
