"""Confirming a newsletter subscription takes a click, and a signup form can't undo leaving.

Opening the emailed link shows a page with a button and changes nothing, so a mail scanner
that fetches the link subscribes no one; only the button (a POST) confirms. Someone who
unsubscribed, complained or bounced stays that way when somebody submits their address
again: only a new link is sent, whatever the double opt-in setting, and its confirmation
is recorded as their consent.
"""

from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

from django.core.cache import cache
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import CommunicationPreference, PreferenceChangeLog
from accounts.services.email_ownership import confirm_email
from email_marketing.models import Subscriber, SuppressionEntry
from email_marketing.services import suppression
from tests.factories import UserFactory

from .base import MarketingTestCase

CONFIRM_BUTTON = "Confirm subscription"
SUCCESS = "Subscription confirmed"
INVALID = "This confirmation link is invalid or has already been used."

CONSENT_FIELDS = (
    "status",
    "marketing_opt_in",
    "marketing_verified",
    "consent_source",
    "consent_ip",
    "consent_user_agent",
    "consent_timestamp",
)


class NewsletterTestCase(MarketingTestCase):
    def setUp(self):
        super().setUp()
        cache.clear()  # the signup form is rate limited per address
        self.set_double_opt_in(True)
        self.client = Client()
        patcher = mock.patch("email_marketing.services.subscriptions._queue_confirmation")
        self.sent_confirmation = patcher.start()
        self.addCleanup(patcher.stop)

    def sign_up(self, email, *, ip="198.51.100.10", agent="First browser"):
        """Submit the storefront signup form, as a visitor at ``ip`` would."""
        response = self.client.post(
            reverse("newsletter:subscribe"),
            {"email": email},
            REMOTE_ADDR=ip,
            HTTP_USER_AGENT=agent,
        )
        self.assertEqual(response.status_code, 200)
        return Subscriber.objects.get(email=email)

    def open_link(self, token):
        return self.client.get(reverse("newsletter:confirm", args=[token]))

    def press_button(self, token, *, ip="192.0.2.44", agent="Confirming browser"):
        return self.client.post(
            reverse("newsletter:confirm", args=[token]), REMOTE_ADDR=ip, HTTP_USER_AGENT=agent
        )

    def consent(self, sub):
        return Subscriber.objects.filter(pk=sub.pk).values(*CONSENT_FIELDS).get()

    def subscribed(self, email, **kwargs):
        """A subscriber who signed up and confirmed."""
        sub = self.sign_up(email, **kwargs)
        self.assertContains(self.press_button(sub.verification_token), SUCCESS)
        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscriber.STATUS_ACTIVE)
        return sub

    def unsubscribe(self, sub):
        self.client.post(reverse("email_marketing:unsubscribe", args=[sub.unsubscribe_token]))
        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscriber.STATUS_UNSUBSCRIBED)


# ---------------------------------------------------------------------------
# The link opens a page; the button confirms
# ---------------------------------------------------------------------------


class ConfirmPageTests(NewsletterTestCase):
    def test_opening_the_link_shows_a_confirm_button_and_changes_nothing(self):
        sub = self.sign_up("reader@example.com")
        before = self.consent(sub)

        for _scanner_visit in range(3):
            response = self.open_link(sub.verification_token)
            self.assertContains(response, CONFIRM_BUTTON)
            self.assertContains(response, "<form method='post'>", html=False)

        self.assertEqual(self.consent(sub), before)
        self.assertEqual(before["status"], Subscriber.STATUS_PENDING)

    def test_pressing_the_button_confirms(self):
        sub = self.sign_up("reader@example.com")

        self.assertContains(self.press_button(sub.verification_token), SUCCESS)

        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscriber.STATUS_ACTIVE)
        self.assertTrue(sub.marketing_verified)

    def test_opening_a_confirmed_link_shows_success_without_a_button(self):
        sub = self.subscribed("reader@example.com")

        response = self.open_link(sub.verification_token)

        self.assertContains(response, SUCCESS)
        self.assertNotContains(response, CONFIRM_BUTTON)

    def test_opening_an_unusable_link_shows_the_invalid_page_without_a_button(self):
        sub = self.sign_up("late@example.com")
        Subscriber.objects.filter(pk=sub.pk).update(
            consent_timestamp=timezone.now() - timedelta(days=31)
        )

        for token in (sub.verification_token, "no-such-token"):
            response = self.open_link(token)
            self.assertContains(response, INVALID, status_code=404)
            self.assertNotContains(response, CONFIRM_BUTTON, status_code=404)

    def test_confirming_turns_on_marketing_but_not_email_the_customer_turned_off(self):
        user = UserFactory(email="member@example.com")
        confirm_email(user)  # only an account that confirmed the address is linked
        prefs, _ = CommunicationPreference.get_or_create_for_user(user)
        CommunicationPreference.objects.filter(pk=prefs.pk).update(
            email_enabled=False, email_marketing=False, email_verified=False
        )
        sub = self.sign_up("member@example.com")
        self.open_link(sub.verification_token)
        prefs.refresh_from_db()
        self.assertFalse(prefs.email_marketing, "opening the link changes nothing")

        self.press_button(sub.verification_token)

        prefs.refresh_from_db()
        self.assertTrue(prefs.email_marketing)
        self.assertTrue(prefs.email_verified)
        self.assertFalse(prefs.email_enabled)


# ---------------------------------------------------------------------------
# A signup form can't undo leaving
# ---------------------------------------------------------------------------


class SignupAfterLeavingTests(NewsletterTestCase):
    def leave(self, sub, how):
        if how == "unsubscribe":
            self.unsubscribe(sub)
        else:
            suppression.suppress(self.site, sub.email, how)
            sub.refresh_from_db()
            self.assertNotEqual(sub.status, Subscriber.STATUS_ACTIVE)

    def test_an_anonymous_signup_leaves_the_choice_and_its_consent_as_they_were(self):
        hows = (
            "unsubscribe",
            SuppressionEntry.REASON_COMPLAINT,
            SuppressionEntry.REASON_HARD_BOUNCE,
        )
        for double_opt_in in (True, False):
            for how in hows:
                with self.subTest(how=how, double_opt_in=double_opt_in):
                    self.set_double_opt_in(True)
                    sub = self.subscribed(f"{how}-{double_opt_in}@example.com".lower())
                    self.leave(sub, how)
                    before = self.consent(sub)
                    self.set_double_opt_in(double_opt_in)
                    self.sent_confirmation.reset_mock()

                    self.sign_up(sub.email, ip="203.0.113.66", agent="Someone else")

                    self.assertEqual(self.consent(sub), before)
                    sub.refresh_from_db()
                    self.assertFalse(sub.is_emailable())
                    if how == "unsubscribe":
                        # Only a link to confirm is sent, whatever the double opt-in setting
                        self.sent_confirmation.assert_called_once_with(sub.pk)
                    else:
                        # Nothing at all goes to an address that complained or bounced
                        self.sent_confirmation.assert_not_called()

    def test_confirming_the_new_link_subscribes_again_and_records_that_click(self):
        sub = self.subscribed("again@example.com")
        first = self.consent(sub)
        self.unsubscribe(sub)
        sub = self.sign_up(sub.email, ip="203.0.113.66", agent="Someone else")

        self.assertContains(
            self.press_button(sub.verification_token, ip="192.0.2.44", agent="Confirming browser"),
            SUCCESS,
        )

        after = self.consent(sub)
        self.assertEqual(after["status"], Subscriber.STATUS_ACTIVE)
        self.assertTrue(after["marketing_opt_in"])
        self.assertEqual(after["consent_ip"], "192.0.2.44")
        self.assertEqual(after["consent_user_agent"], "Confirming browser")
        self.assertGreater(after["consent_timestamp"], first["consent_timestamp"])

    def test_after_a_complaint_or_bounce_a_signup_sends_nothing_even_once_the_block_is_lifted(
        self,
    ):
        """Re-activating someone who complained or bounced stays the merchant's decision."""
        for reason in (SuppressionEntry.REASON_COMPLAINT, SuppressionEntry.REASON_HARD_BOUNCE):
            with self.subTest(reason=reason):
                sub = self.subscribed(f"blocked-{reason}@example.com")
                self.leave(sub, reason)
                before = self.consent(sub)

                for lifted in (False, True):
                    if lifted:
                        suppression.release(self.site, sub.email)
                    self.sent_confirmation.reset_mock()
                    sub = self.sign_up(sub.email, ip="203.0.113.66")

                    self.sent_confirmation.assert_not_called()
                    self.assertEqual(sub.verification_token, "")
                    self.assertEqual(self.consent(sub), before)

    def test_a_link_from_before_the_unsubscribe_cannot_confirm(self):
        pending = self.sign_up("never-confirmed@example.com")
        old_token = pending.verification_token
        self.unsubscribe(pending)
        new = self.sign_up(pending.email, ip="203.0.113.66")
        self.assertNotEqual(new.verification_token, old_token)
        before = self.consent(new)

        for response in (self.open_link(old_token), self.press_button(old_token)):
            self.assertContains(response, INVALID, status_code=404)
        self.assertEqual(self.consent(new), before)
        self.assertContains(self.press_button(new.verification_token), SUCCESS)

    def test_a_link_kept_after_staff_marked_someone_unsubscribed_cannot_confirm(self):
        """Staff changing the status leaves the token; it is not a link to come back."""
        sub = self.sign_up("marked@example.com")
        Subscriber.objects.filter(pk=sub.pk).update(
            status=Subscriber.STATUS_UNSUBSCRIBED, marketing_opt_in=False
        )
        before = self.consent(sub)

        for response in (
            self.open_link(sub.verification_token),
            self.press_button(sub.verification_token),
        ):
            self.assertContains(response, INVALID, status_code=404)
        self.assertEqual(self.consent(sub), before)

    def test_the_new_link_for_someone_who_left_expires_after_30_days(self):
        sub = self.subscribed("slow@example.com")
        self.unsubscribe(sub)
        issued = (timezone.now() - timedelta(days=31)).timestamp()
        # The link is issued as if 31 days ago
        with mock.patch("core.confirmation_tokens.time", SimpleNamespace(time=lambda: issued)):
            sub = self.sign_up(sub.email, ip="203.0.113.66")
        before = self.consent(sub)

        response = self.press_button(sub.verification_token)

        self.assertContains(response, INVALID, status_code=404)
        self.assertEqual(self.consent(sub), before)

    def test_a_linked_customer_who_unsubscribed_keeps_marketing_off_until_confirming(self):
        user = UserFactory(email="customer@example.com")
        confirm_email(user)  # only an account that confirmed the address is linked
        sub = self.subscribed("customer@example.com")
        self.unsubscribe(sub)
        prefs = CommunicationPreference.objects.get(user=user)
        self.assertFalse(prefs.email_marketing)
        logs = PreferenceChangeLog.objects.filter(user=user).count()

        sub = self.sign_up(sub.email, ip="203.0.113.66")
        self.open_link(sub.verification_token)

        prefs.refresh_from_db()
        self.assertFalse(prefs.email_marketing)
        self.assertEqual(PreferenceChangeLog.objects.filter(user=user).count(), logs)
