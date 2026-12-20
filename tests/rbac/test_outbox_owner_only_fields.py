"""Staff other than the owner can't readdress an outbox email, or queue it to go again.

A newsletter in the outbox carries its reader's unsubscribe and preference links, with
the tokens the outbox hides from staff. Staff with full Email access could change who it
goes to, its copies, type, status and account, queue it again, and so receive those links
themselves. Here an Email staffer posts the outbox page of an email in each state, as a
browser does, with those fields added by hand; the email stays as it was, and when the
store sends what is queued nothing reaches the staffer. The owner still can.
"""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from email_system.admin import EmailOutboxAdmin
from email_system.confidential import BODY_VISIBLE_TEMPLATE_TYPES
from email_system.models import EmailAccount, EmailOutbox
from email_system.services.email_sender import EmailSendingService
from tests.factories import EmailAccountFactory, EmailOutboxFactory
from tests.rbac.browser_form import browser_post_data, posted_names
from tests.rbac.owner_mail import deliver, make_live_store, providers_recorded

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "live_store"),
]

READER = "jane@customer.test.invalid"
STAFF_INBOX = "mail-full@staff.test.invalid"
FORM_ID = "emailoutbox_form"
UNSUBSCRIBE = "https://shop.test.invalid/marketing/unsubscribe/tok-1a2b3c4d5e/"
STATUSES = ["queued", "held", "logged", "sent", "failed", "bounced", "skipped"]


@pytest.fixture
def live_store(monkeypatch, settings, site_settings):
    return make_live_store(monkeypatch, settings, site_settings)


@pytest.fixture
def store_account(live_store):
    return EmailAccountFactory(default=True, purpose=EmailAccount.PURPOSE_BOTH)


@pytest.fixture
def staff_account(store_account):
    return EmailAccountFactory(purpose=EmailAccount.PURPOSE_MARKETING)


@pytest.fixture
def email_staff(staff_with_role):
    return staff_with_role("mail-full", {"email": "full"})


def _message(account, template_type, status, **fields):
    return EmailOutboxFactory(
        account=account,
        template_type=template_type,
        status=status,
        to_email=READER,
        cc=[],
        bcc=[],
        html_body=f'<p>Spring sale</p><a href="{UNSUBSCRIBE}">Unsubscribe</a>',
        **fields,
    )


def _change_url(message):
    return reverse("admin:email_system_emailoutbox_change", args=[message.pk])


def _readdress(client, message, staff_account):
    """Post the outbox page of ``message`` with its recipients, state and account changed."""
    page = client.get(_change_url(message))
    assert page.status_code == 200
    html = page.content.decode()
    response = client.post(
        _change_url(message),
        browser_post_data(
            html,
            FORM_ID,
            to_email=STAFF_INBOX,
            cc=f'["{STAFF_INBOX}"]',
            bcc=f'["{STAFF_INBOX}"]',
            status="queued",
            template_type="order_note_notification",
            account=str(staff_account.pk),
            subject="Spring sale (resent)",
        ),
    )
    return html, response


def _send_everything_queued():
    """Hand each queued email to its provider, as the store's sending does."""
    return [deliver(message) for message in EmailOutbox.objects.filter(status="queued")]


@pytest.mark.parametrize("status", STATUSES)
@pytest.mark.parametrize("template_type", sorted(BODY_VISIBLE_TEMPLATE_TYPES))
def test_email_staffer_cannot_readdress_or_requeue_an_outbox_email(
    signed_in, email_staff, store_account, staff_account, template_type, status
):
    message = _message(store_account, template_type, status)

    html, response = _readdress(signed_in(email_staff), message, staff_account)

    assert not set(EmailOutboxAdmin.OWNER_ONLY_FIELDS) & posted_names(html, FORM_ID)
    assert response.status_code == 302, response.context["adminform"].form.errors
    message.refresh_from_db()
    assert message.subject == "Spring sale (resent)", "the rest of the page saved"
    assert message.to_email == READER
    assert message.cc == [] and message.bcc == []
    assert message.status == status
    assert message.template_type == template_type
    assert message.account_id == store_account.pk
    for handed in _send_everything_queued():
        assert STAFF_INBOX not in handed["to"] + handed["cc"] + handed["bcc"]
        assert handed["account"].pk == store_account.pk


@pytest.mark.parametrize(
    "template_type", ["password_reset", "staff_invitation", "order_confirmation"]
)
def test_email_staffer_cannot_open_a_confidential_outbox_email_to_change_it(
    signed_in, email_staff, store_account, staff_account, template_type
):
    message = _message(store_account, template_type, "sent")
    client = signed_in(email_staff)

    page = client.get(_change_url(message))
    response = client.post(
        _change_url(message), {"to_email": STAFF_INBOX, "status": "queued", "cc": "[]"}
    )

    assert "to_email" not in posted_names(page.content.decode(), FORM_ID)
    assert response.status_code == 403
    message.refresh_from_db()
    assert (message.to_email, message.status) == (READER, "sent")
    assert _send_everything_queued() == []


@pytest.mark.xfail(
    strict=True,
    reason=(
        "1.9.2 WP27: retry_count and max_retries stay editable for staff other than the "
        "owner, so they can send a failed email again (to its own recipient)"
    ),
)
def test_email_staffer_cannot_requeue_a_failed_email_by_resetting_its_retries(
    signed_in, email_staff, store_account
):
    """A failed email that used its tries stays failed: the retry sweep doesn't take it."""
    message = _message(
        store_account,
        "back_in_stock",
        "failed",
        retry_count=3,
        max_retries=3,
        failed_at=timezone.now() - timedelta(hours=2),
    )
    client = signed_in(email_staff)
    page = client.get(_change_url(message))

    client.post(
        _change_url(message),
        browser_post_data(page.content.decode(), FORM_ID, retry_count="0", max_retries="9"),
    )
    with providers_recorded() as handed:
        swept = EmailSendingService.retry_failed_emails()

    message.refresh_from_db()
    assert swept["attempted"] == 0 and handed == [], "the sweep sent it again"
    assert (message.retry_count, message.max_retries, message.status) == (3, 3, "failed")


def test_releasing_held_email_requeues_only_held_rows(signed_in, email_staff, store_account):
    held = _message(store_account, "newsletter", "held")
    sent = _message(store_account, "newsletter", "sent")
    failed = _message(store_account, "back_in_stock", "failed")

    response = signed_in(email_staff).post(
        reverse("admin:email_system_emailoutbox_changelist"),
        {
            "action": "release_held_emails_action",
            "_selected_action": [str(held.pk), str(sent.pk), str(failed.pk)],
        },
    )

    assert response.status_code == 302
    statuses = {
        m.pk: m.status for m in EmailOutbox.objects.filter(pk__in=[held.pk, sent.pk, failed.pk])
    }
    assert statuses == {held.pk: "queued", sent.pk: "sent", failed.pk: "failed"}
    [handed] = _send_everything_queued()
    assert handed["to"] == [READER], "a released email goes to its own reader"


def test_the_owner_may_readdress_and_requeue_an_outbox_email(
    signed_in, owner, store_account, staff_account
):
    message = _message(store_account, "newsletter", "sent")

    _html, response = _readdress(signed_in(owner), message, staff_account)

    assert response.status_code == 302, response.context["adminform"].form.errors
    message.refresh_from_db()
    assert (message.to_email, message.status) == (STAFF_INBOX, "queued")
    [handed] = _send_everything_queued()
    assert handed["to"] == [STAFF_INBOX]
