"""A newsletter signup sends nothing to an address that complained, bounced or is blocked.

Anyone can submit any address, so the form must not become a way to mail addresses the
store may not write to. The visitor sees the answer any other address would get, so the
form tells nobody which addresses are blocked.
"""

from unittest import mock

from django.core.cache import cache
from django.test import Client
from django.urls import reverse

from email_marketing.models import Subscriber, SuppressionEntry
from email_marketing.services import suppression
from email_marketing.tasks import send_subscription_confirmation

from .base import MarketingTestCase

JSON = {"content_type": "application/json", "HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


class BlockedSignupTests(MarketingTestCase):
    def setUp(self):
        super().setUp()
        cache.clear()  # the signup form is rate limited per address
        self.client = Client()
        patcher = mock.patch("email_marketing.services.subscriptions._queue_confirmation")
        self.sent_confirmation = patcher.start()
        self.addCleanup(patcher.stop)

    def submit(self, email):
        response = self.client.post(
            reverse("newsletter:subscribe"), data=f'{{"email": "{email}"}}', **JSON
        )
        return response.status_code, response.json()

    def subscriber(self, email, status, **fields):
        return Subscriber.objects.create(
            site=self.site, email=email, status=status, marketing_opt_in=False, **fields
        )

    def test_a_blocked_new_address_gets_no_email_and_the_usual_answer(self):
        for double_opt_in in (True, False):
            with self.subTest(double_opt_in=double_opt_in):
                self.set_double_opt_in(double_opt_in)
                blocked = f"blocked-{double_opt_in}@example.com".lower()
                suppression.suppress(self.site, blocked, SuppressionEntry.REASON_HARD_BOUNCE)
                self.sent_confirmation.reset_mock()

                answer = self.submit(blocked)
                usual = self.submit(f"fresh-{double_opt_in}@example.com".lower())

                self.assertEqual(answer, usual)
                self.assertFalse(Subscriber.objects.filter(email=blocked).exists())
                calls = self.sent_confirmation.call_args_list
                self.assertEqual(len(calls), 1 if double_opt_in else 0, "only the fresh address")

    def test_a_subscriber_who_complained_or_bounced_gets_no_email_and_the_usual_answer(self):
        self.set_double_opt_in(True)
        left = self.subscriber("left@example.com", Subscriber.STATUS_UNSUBSCRIBED)
        for status in (Subscriber.STATUS_COMPLAINED, Subscriber.STATUS_BOUNCED):
            with self.subTest(status=status):
                sub = self.subscriber(f"{status}@example.com", status)
                self.sent_confirmation.reset_mock()

                answer = self.submit(sub.email)

                self.sent_confirmation.assert_not_called()
                sub.refresh_from_db()
                self.assertEqual(sub.verification_token, "")
                self.assertEqual(sub.status, status)
                self.assertEqual(answer, self.submit(f"other-{status}@example.com"))
        # Someone who only unsubscribed is sent a link to confirm
        self.sent_confirmation.reset_mock()
        self.submit(left.email)
        self.sent_confirmation.assert_called_once_with(left.pk)

    def test_a_pending_signup_blocked_since_is_not_sent_its_link_again(self):
        self.set_double_opt_in(True)
        self.submit("waiting@example.com")
        suppression.suppress(self.site, "waiting@example.com", SuppressionEntry.REASON_COMPLAINT)
        self.sent_confirmation.reset_mock()

        self.submit("waiting@example.com")

        self.sent_confirmation.assert_not_called()

    def test_the_confirmation_is_not_sent_to_an_address_blocked_after_it_was_queued(self):
        sub = self.subscriber(
            "queued@example.com", Subscriber.STATUS_PENDING, verification_token="1.token"
        )
        suppression.suppress(self.site, sub.email, SuppressionEntry.REASON_MANUAL, reflect=False)

        with mock.patch(
            "email_system.services.email_sender.EmailSendingService.send_template_email"
        ) as send:
            result = send_subscription_confirmation(str(sub.pk))

        send.assert_not_called()
        self.assertEqual(result, {"sent": 0, "reason": "blocked"})

    def test_the_confirmation_still_goes_to_an_address_that_is_not_blocked(self):
        sub = self.subscriber(
            "ok@example.com", Subscriber.STATUS_PENDING, verification_token="1.token"
        )

        with mock.patch(
            "email_system.services.email_sender.EmailSendingService.send_template_email"
        ) as send:
            result = send_subscription_confirmation(str(sub.pk))

        send.assert_called_once()
        self.assertEqual(result, {"sent": 1})
