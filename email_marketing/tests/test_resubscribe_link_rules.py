"""A link to subscribe again: cancelled by unsubscribing, refused once blocked, and mirrored.

Someone who unsubscribed and asks again stays unsubscribed while the new link waits.
Unsubscribing again cancels that link. If the address complains, bounces or is put on the
do-not-mail list in the meantime, the link can't lift that. Confirming it links the
customer account that has confirmed the address, so their marketing consent follows.
"""

from unittest import mock

from django.core.cache import cache
from django.test import Client
from django.urls import reverse

from accounts.models import CommunicationPreference
from accounts.services.email_ownership import confirm_email
from email_marketing.models import Subscriber, SuppressionEntry
from email_marketing.services import suppression
from email_marketing.services.subscriptions import subscribe_email
from tests.factories import UserFactory

from .base import MarketingTestCase

SUCCESS = "Subscription confirmed"
INVALID = "This confirmation link is invalid or has already been used."


class ResubscribeLinkTests(MarketingTestCase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.set_double_opt_in(True)
        self.client = Client()
        patcher = mock.patch("email_marketing.services.subscriptions._queue_confirmation")
        patcher.start()
        self.addCleanup(patcher.stop)

    def press_button(self, token):
        return self.client.post(reverse("newsletter:confirm", args=[token]))

    def unsubscribe(self, sub):
        self.client.post(reverse("email_marketing:unsubscribe", args=[sub.unsubscribe_token]))
        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscriber.STATUS_UNSUBSCRIBED)

    def left_and_asked_again(self, email):
        """A subscriber who confirmed, unsubscribed, and whose address was submitted again."""
        subscribe_email(email)
        sub = Subscriber.objects.get(email=email)
        self.assertContains(self.press_button(sub.verification_token), SUCCESS)
        self.unsubscribe(sub)
        subscribe_email(email)
        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscriber.STATUS_UNSUBSCRIBED)
        self.assertTrue(sub.verification_token)
        return sub

    def test_unsubscribing_again_cancels_a_link_asked_for_since(self):
        sub = self.left_and_asked_again("again@example.com")
        token = sub.verification_token

        self.unsubscribe(sub)

        self.assertEqual(sub.verification_token, "")
        self.assertContains(self.press_button(token), INVALID, status_code=404)
        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscriber.STATUS_UNSUBSCRIBED)

    def test_a_link_asked_for_before_a_complaint_or_bounce_cannot_lift_it(self):
        for status in (Subscriber.STATUS_COMPLAINED, Subscriber.STATUS_BOUNCED):
            with self.subTest(status=status):
                sub = self.left_and_asked_again(f"{status}@example.com")
                # Staff mark the address, leaving the waiting link in place
                Subscriber.objects.filter(pk=sub.pk).update(status=status)

                response = self.press_button(sub.verification_token)

                self.assertContains(response, INVALID, status_code=404)
                sub.refresh_from_db()
                self.assertEqual(sub.status, status)
                self.assertFalse(sub.marketing_opt_in)

    def test_a_link_asked_for_before_the_address_was_blocked_cannot_lift_it(self):
        sub = self.left_and_asked_again("blocked-later@example.com")
        suppression.suppress(self.site, sub.email, SuppressionEntry.REASON_MANUAL, reflect=False)

        response = self.press_button(sub.verification_token)

        self.assertContains(response, INVALID, status_code=404)
        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscriber.STATUS_UNSUBSCRIBED)

    def test_confirming_links_the_customer_who_owns_the_address_and_mirrors_consent(self):
        sub = self.left_and_asked_again("customer@example.com")
        self.assertIsNone(sub.user_id)
        customer = UserFactory(email="customer@example.com")
        confirm_email(customer)
        prefs, _ = CommunicationPreference.get_or_create_for_user(customer)
        prefs.email_marketing = False
        prefs.save(update_fields=["email_marketing"])

        self.assertContains(self.press_button(sub.verification_token), SUCCESS)

        sub.refresh_from_db()
        self.assertEqual(sub.user, customer)
        prefs.refresh_from_db()
        self.assertTrue(prefs.email_marketing)

    def test_an_account_that_has_not_confirmed_the_address_is_not_linked(self):
        sub = self.left_and_asked_again("claimed@example.com")
        someone = UserFactory(email="claimed@example.com")
        prefs, _ = CommunicationPreference.get_or_create_for_user(someone)
        prefs.email_marketing = False
        prefs.save(update_fields=["email_marketing"])

        self.assertContains(self.press_button(sub.verification_token), SUCCESS)

        sub.refresh_from_db()
        self.assertIsNone(sub.user_id)
        prefs.refresh_from_db()
        self.assertFalse(prefs.email_marketing)
