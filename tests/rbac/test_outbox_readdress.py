"""Staff can't readdress an email in the outbox and send it again to themselves.

Staff other than the owner read a newsletter in the outbox with the token of its
unsubscribe and preference links hidden. They could still change who it goes to, its
copies, its type and its status, and queue it again to their own address, where the
links come with their tokens. Who an email goes to, its type, its status and the account
it goes through are the owner's to change now, on every email of the outbox.
"""

import pytest
from django.urls import reverse

from email_system.admin import EmailOutboxAdmin
from tests.factories import EmailAccountFactory, EmailOutboxFactory
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

READER = "jane@customer.test.invalid"
STAFF_INBOX = "mail-full@staff.test.invalid"


@pytest.fixture
def sent_newsletter():
    account = EmailAccountFactory()
    return EmailOutboxFactory(
        account=account,
        template_type="newsletter",
        to_email=READER,
        status="sent",
        html_body='<a href="https://shop.test/marketing/unsubscribe/tok-1a2b3c/">Unsubscribe</a>',
    )


def _change_url(message):
    return reverse("admin:email_system_emailoutbox_change", args=[message.pk])


def test_email_staff_cannot_readdress_a_newsletter_and_queue_it_again(
    signed_in, staff_with_role, sent_newsletter
):
    client = signed_in(staff_with_role("mail-full", {"email": "full"}))
    page = client.get(_change_url(sent_newsletter))
    assert page.status_code == 200
    form_fields = page.context["adminform"].form.fields
    for field in EmailOutboxAdmin.OWNER_ONLY_FIELDS:
        assert field not in form_fields, field

    client.post(
        _change_url(sent_newsletter),
        _filled_in(
            page,
            to_email=STAFF_INBOX,
            cc=f'["{STAFF_INBOX}"]',
            bcc=f'["{STAFF_INBOX}"]',
            status="queued",
            template_type="order_note_notification",
        ),
    )

    sent_newsletter.refresh_from_db()
    assert sent_newsletter.to_email == READER
    assert sent_newsletter.status == "sent"
    assert sent_newsletter.template_type == "newsletter"
    assert STAFF_INBOX not in str(sent_newsletter.cc) + str(sent_newsletter.bcc)


def test_the_owner_may_readdress_an_outbox_email(signed_in, owner, sent_newsletter):
    client = signed_in(owner)
    page = client.get(_change_url(sent_newsletter))

    response = client.post(
        _change_url(sent_newsletter), _filled_in(page, to_email="other@customer.test.invalid")
    )

    assert response.status_code == 302
    sent_newsletter.refresh_from_db()
    assert sent_newsletter.to_email == "other@customer.test.invalid"
