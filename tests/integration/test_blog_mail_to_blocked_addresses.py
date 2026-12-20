"""Blog notifications and digests skip an address on the store's do-not-mail list.

An address that complained or bounced is put on that list. A reader blocked after they
subscribed gets no more post notifications or digests, whether they subscribed to the blog
directly or through their account's communication preferences.
"""

import uuid
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.contrib.sites.models import Site
from django.utils import timezone

from accounts.models import CommunicationPreference
from blog.models import BlogCategory, BlogPost, BlogSettings, BlogSubscriber
from blog.tasks import notify_subscribers_of_new_post, send_monthly_digest, send_weekly_digest
from email_marketing.models import SuppressionEntry
from email_marketing.services import suppression
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

QUEUE = "email_system.services.email_sender.EmailSendingService.queue_email"


@pytest.fixture
def post(db):
    category = BlogCategory.objects.create(name="News", slug="news", is_active=True)
    return BlogPost.objects.create(
        title="Spring news",
        slug="spring-news",
        simple_content="Fresh stock.",
        status="published",
        category=category,
        published_at=timezone.now() - timedelta(days=1),
    )


def reader(email, frequency="immediate"):
    return BlogSubscriber.objects.create(
        email=email,
        notification_frequency=frequency,
        verification_status="verified",
        unsubscribe_token=uuid.uuid4().hex,
    )


def account_reader(email, frequency="immediate"):
    user = UserFactory(email=email)
    prefs, _ = CommunicationPreference.get_or_create_for_user(user)
    prefs.email_enabled = True
    prefs.email_marketing = True
    prefs.email_verified = True
    prefs.app_preferences.setdefault("blog", {})
    prefs.app_preferences["blog"]["enabled"] = True
    prefs.app_preferences["blog"]["frequency"] = frequency
    prefs.save()
    return user


def block(email, reason=SuppressionEntry.REASON_COMPLAINT):
    suppression.suppress(Site.objects.get(pk=1), email, reason)


def recipients(mock_queue):
    return sorted(call.kwargs["to_email"] for call in mock_queue.call_args_list)


def test_a_post_notification_skips_a_blocked_reader(post):
    reader("blocked@example.com")
    reader("ok@example.com")
    block("blocked@example.com")

    with patch(QUEUE) as queue:
        sent = notify_subscribers_of_new_post(post.pk)

    assert recipients(queue) == ["ok@example.com"]
    assert sent == 1


def test_a_post_notification_skips_a_blocked_account_reader(post):
    account_reader("member-blocked@example.com")
    account_reader("member-ok@example.com")
    block("member-blocked@example.com", SuppressionEntry.REASON_HARD_BOUNCE)

    with patch(QUEUE) as queue:
        notify_subscribers_of_new_post(post.pk)

    assert recipients(queue) == ["member-ok@example.com"]


@pytest.mark.parametrize(
    ("frequency", "task"), [("weekly", send_weekly_digest), ("monthly", send_monthly_digest)]
)
def test_a_digest_skips_a_blocked_reader_and_leaves_their_last_digest_as_it_was(
    post, frequency, task
):
    blocked = reader("blocked@example.com", frequency)
    reader("ok@example.com", frequency)
    account_reader("member-blocked@example.com", frequency)
    block("blocked@example.com")
    block("member-blocked@example.com")
    # The digest is due now
    now = timezone.now()
    settings = BlogSettings.get_settings()
    settings.weekly_digest_day = int(now.strftime("%w"))
    settings.weekly_digest_hour = settings.monthly_digest_hour = now.hour
    settings.monthly_digest_day = now.day
    settings.save()

    with patch(QUEUE) as queue, patch("django.utils.timezone.now", return_value=now):
        sent = task()

    assert recipients(queue) == ["ok@example.com"]
    assert sent == 1
    blocked.refresh_from_db()
    assert blocked.last_digest_sent_at is None
