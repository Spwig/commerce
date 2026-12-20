"""An anonymous signup can't rewrite an active subscriber's record or link a stranger's account.

A customer's row that a journey created is active but not opted in. A signup for that
address used to turn it pending and overwrite its consent record with the visitor's, so
the customer quietly dropped out of campaigns. It now stores only a marked link; the
record changes when the link is confirmed, and that confirmation is the consent.

A signup links the subscriber only to an account that has confirmed the address, and a
confirmation is mirrored only to such an account: anyone can open an account with any
address.
"""

import time
from types import SimpleNamespace
from unittest import mock

from django.core.cache import cache
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import CommunicationPreference
from accounts.services.email_ownership import confirm_email
from core.confirmation_tokens import is_token_to_subscribe_again
from email_marketing.models import Subscriber
from email_marketing.services.subscriptions import subscribe_email
from tests.factories import UserFactory

from .base import MarketingTestCase

SUCCESS = "Subscription confirmed"
INVALID = "This confirmation link is invalid or has already been used."
RECORD = (
    "status",
    "marketing_opt_in",
    "marketing_verified",
    "consent_source",
    "consent_ip",
    "consent_user_agent",
    "consent_timestamp",
    "user_id",
)


class SignupKeepsRecordsTests(MarketingTestCase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.client = Client()
        patcher = mock.patch("email_marketing.services.subscriptions._queue_confirmation")
        self.sent_confirmation = patcher.start()
        self.addCleanup(patcher.stop)

    def record(self, sub):
        return Subscriber.objects.filter(pk=sub.pk).values(*RECORD).get()

    def customer(self, email, *, confirmed=True, marketing=False):
        user = UserFactory(email=email)
        if confirmed:
            confirm_email(user)
        prefs, _ = CommunicationPreference.get_or_create_for_user(user)
        prefs.email_marketing = marketing
        prefs.save(update_fields=["email_marketing"])
        return user

    def journey_row(self, email, user=None):
        """An active row not opted in, as a journey creates for a customer."""
        return Subscriber.objects.create(
            site=self.site,
            email=email,
            user=user,
            status=Subscriber.STATUS_ACTIVE,
            marketing_opt_in=False,
            consent_source="journey",
            consent_ip="198.51.100.1",
            consent_user_agent="Customer's browser",
            consent_timestamp=timezone.now() - timezone.timedelta(days=90),
        )

    def submit(self, email, ip="203.0.113.66", agent="Someone else"):
        response = self.client.post(
            reverse("newsletter:subscribe"), {"email": email}, REMOTE_ADDR=ip, HTTP_USER_AGENT=agent
        )
        self.assertEqual(response.status_code, 200)

    def press_button(self, token, ip="192.0.2.44", agent="Confirming browser"):
        return self.client.post(
            reverse("newsletter:confirm", args=[token]), REMOTE_ADDR=ip, HTTP_USER_AGENT=agent
        )

    def test_a_signup_leaves_an_active_row_that_is_not_opted_in_as_it_was(self):
        for double_opt_in in (True, False):
            with self.subTest(double_opt_in=double_opt_in):
                self.set_double_opt_in(double_opt_in)
                email = f"customer-{double_opt_in}@example.com".lower()
                sub = self.journey_row(email, user=self.customer(email))
                before = self.record(sub)
                self.sent_confirmation.reset_mock()

                self.submit(email)

                self.assertEqual(self.record(sub), before)
                sub.refresh_from_db()
                self.assertTrue(is_token_to_subscribe_again(sub.verification_token))
                self.sent_confirmation.assert_called_once_with(sub.pk)

    def test_scripting_signups_for_a_list_of_customers_changes_none_of_them(self):
        self.set_double_opt_in(True)
        rows = []
        for n in range(3):
            email = f"list-{n}@example.com"
            rows.append(self.journey_row(email, user=self.customer(email)))
        before = [self.record(sub) for sub in rows]

        for sub in rows:
            self.submit(sub.email)
            self.submit(sub.email)

        self.assertEqual([self.record(sub) for sub in rows], before)
        self.assertEqual(self.sent_confirmation.call_count, 3, "one link each, not one per submit")

    def test_confirming_the_link_opts_them_in_and_records_that_confirmation(self):
        self.set_double_opt_in(True)
        user = self.customer("confirming@example.com")
        sub = self.journey_row("confirming@example.com", user=user)
        self.submit(sub.email)
        sub.refresh_from_db()

        self.assertContains(self.press_button(sub.verification_token), SUCCESS)

        after = self.record(sub)
        self.assertEqual(after["status"], Subscriber.STATUS_ACTIVE)
        self.assertTrue(after["marketing_opt_in"])
        self.assertTrue(after["marketing_verified"])
        self.assertEqual(after["consent_ip"], "192.0.2.44")
        self.assertEqual(after["consent_user_agent"], "Confirming browser")
        prefs = CommunicationPreference.objects.get(user=user)
        self.assertTrue(prefs.email_marketing)

    def test_opening_the_link_again_after_confirming_changes_nothing(self):
        self.set_double_opt_in(True)
        sub = self.journey_row("twice@example.com", user=self.customer("twice@example.com"))
        self.submit(sub.email)
        sub.refresh_from_db()
        self.press_button(sub.verification_token)
        confirmed = self.record(sub)

        self.assertContains(self.press_button(sub.verification_token, ip="192.0.2.99"), SUCCESS)

        self.assertEqual(self.record(sub), confirmed)

    def test_a_signup_links_only_an_account_that_has_confirmed_the_address(self):
        self.set_double_opt_in(True)
        stranger = self.customer("claimed@example.com", confirmed=False)
        owner = self.customer("owned@example.com")

        subscribe_email("claimed@example.com")
        subscribe_email("owned@example.com")

        self.assertIsNone(Subscriber.objects.get(email="claimed@example.com").user_id)
        self.assertEqual(Subscriber.objects.get(email="owned@example.com").user, owner)
        self.assertIsNotNone(stranger)

    def test_a_confirmation_is_not_mirrored_to_an_account_that_has_not_confirmed_its_address(
        self,
    ):
        self.set_double_opt_in(True)
        stranger = self.customer("linked-earlier@example.com", confirmed=False)
        subscribe_email("linked-earlier@example.com")
        sub = Subscriber.objects.get(email="linked-earlier@example.com")
        # A link made before accounts had to confirm the address
        Subscriber.objects.filter(pk=sub.pk).update(user=stranger)

        self.assertContains(self.press_button(sub.verification_token), SUCCESS)

        self.assertFalse(CommunicationPreference.objects.get(user=stranger).email_marketing)

    def test_an_expired_link_to_opt_in_shows_the_invalid_page_not_success(self):
        self.set_double_opt_in(True)
        sub = self.journey_row("late@example.com", user=self.customer("late@example.com"))
        then = time.time() - 31 * 86400
        with mock.patch("core.confirmation_tokens.time", SimpleNamespace(time=lambda: then)):
            self.submit(sub.email)
        sub.refresh_from_db()
        before = self.record(sub)

        for response in (
            self.client.get(reverse("newsletter:confirm", args=[sub.verification_token])),
            self.press_button(sub.verification_token),
        ):
            self.assertContains(response, INVALID, status_code=404)
            self.assertNotContains(response, SUCCESS, status_code=404)
        self.assertEqual(self.record(sub), before)

    def test_an_unmarked_link_on_a_row_that_is_not_opted_in_shows_the_invalid_page(self):
        sub = self.journey_row("unmarked@example.com")
        Subscriber.objects.filter(pk=sub.pk).update(verification_token="1.plain-token")

        self.assertContains(self.press_button("1.plain-token"), INVALID, status_code=404)

    def test_a_really_confirmed_link_still_shows_success(self):
        self.set_double_opt_in(True)
        subscribe_email("done@example.com")
        sub = Subscriber.objects.get(email="done@example.com")
        self.assertContains(self.press_button(sub.verification_token), SUCCESS)

        response = self.client.get(reverse("newsletter:confirm", args=[sub.verification_token]))

        self.assertContains(response, SUCCESS)
