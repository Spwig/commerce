"""The double opt-in confirmation link confirms a signup that is waiting, and nothing else.

An old link used to make the subscriber active again from any state: after an
unsubscribe, a bounce or a complaint, and it turned marketing back on for a linked
customer. Now it confirms only a pending subscriber within 30 days of the signup. Opening
it again once confirmed shows success and changes nothing; mail scanners often open it
first. Once the person has left or the address is suppressed, it shows the invalid page.
"""

from datetime import timedelta
from unittest import mock

from django.test import Client
from django.urls import reverse
from django.utils import timezone

from accounts.models import CommunicationPreference, PreferenceChangeLog
from accounts.services.email_ownership import confirm_email
from email_marketing.models import Subscriber, SuppressionEntry
from email_marketing.services import suppression
from email_marketing.services.subscriptions import subscribe_email
from tests.factories import UserFactory

from .base import MarketingTestCase

SUCCESS_HEADING = "Subscription confirmed"
INVALID_TEXT = "This confirmation link is invalid or has already been used."

SUBSCRIBER_FIELDS = (
    "status",
    "marketing_opt_in",
    "marketing_verified",
    "consent_timestamp",
    "consent_source",
    "updated_at",
)
PREFERENCE_FIELDS = (
    "email_enabled",
    "email_marketing",
    "email_verified",
    "email_verified_at",
    "updated_at",
)

SUPPRESSION_REASONS = (
    SuppressionEntry.REASON_HARD_BOUNCE,
    SuppressionEntry.REASON_SOFT_BOUNCE,
    SuppressionEntry.REASON_COMPLAINT,
    SuppressionEntry.REASON_MANUAL,
)


class ConfirmationLinkTestCase(MarketingTestCase):
    def setUp(self):
        super().setUp()
        self.set_double_opt_in(True)
        self.client = Client()
        # The confirmation email itself is not under test; record that one was sent
        patcher = mock.patch("email_marketing.services.subscriptions._queue_confirmation")
        self.sent_confirmation = patcher.start()
        self.addCleanup(patcher.stop)

    # --- helpers ---------------------------------------------------------------

    def sign_up(self, email, *, customer=False):
        """A storefront signup waiting for confirmation, optionally of a customer account."""
        email = email.lower()  # as the signup stores it
        user = None
        if customer:
            user = UserFactory(email=email)
            confirm_email(user)  # only an account that confirmed the address is linked
            prefs, _ = CommunicationPreference.get_or_create_for_user(user)
            prefs.email_marketing = False
            prefs.email_verified = False
            prefs.save(update_fields=["email_marketing", "email_verified"])
        subscribe_email(email)
        sub = Subscriber.objects.get(email=email)
        self.assertEqual(sub.status, Subscriber.STATUS_PENDING)
        self.assertEqual(sub.user, user)
        return sub

    def age_signup(self, sub, days):
        Subscriber.objects.filter(pk=sub.pk).update(
            consent_timestamp=timezone.now() - timedelta(days=days)
        )

    def open_link(self, token):
        """Open the emailed link and press the button on its page (the POST it sends)."""
        return self.client.post(reverse("newsletter:confirm", args=[token]))

    def assertShowsSuccess(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, SUCCESS_HEADING)

    def assertShowsInvalid(self, response):
        self.assertContains(response, INVALID_TEXT, status_code=404)
        self.assertNotContains(response, SUCCESS_HEADING, status_code=404)

    def state(self, sub):
        """Everything a click could change: the subscriber, and a linked customer's consent."""
        row = Subscriber.objects.filter(pk=sub.pk).values(*SUBSCRIBER_FIELDS).get()
        if not sub.user_id:
            return row, None, None
        prefs = (
            CommunicationPreference.objects.filter(user_id=sub.user_id)
            .values(*PREFERENCE_FIELDS)
            .first()
        )
        return row, prefs, PreferenceChangeLog.objects.filter(user_id=sub.user_id).count()

    def customer_marketing(self, sub):
        return CommunicationPreference.objects.get(user_id=sub.user_id).email_marketing


class PendingSignupTests(ConfirmationLinkTestCase):
    def test_a_link_under_30_days_old_confirms_a_pending_signup(self):
        sub = self.sign_up("recent@example.com")
        self.age_signup(sub, 29)

        self.assertShowsSuccess(self.open_link(sub.verification_token))

        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscriber.STATUS_ACTIVE)
        self.assertTrue(sub.marketing_opt_in)
        self.assertTrue(sub.marketing_verified)
        self.assertTrue(sub.is_emailable())

    def test_a_link_under_30_days_old_turns_on_a_linked_customers_marketing(self):
        sub = self.sign_up("customer@example.com", customer=True)

        self.assertShowsSuccess(self.open_link(sub.verification_token))

        prefs = CommunicationPreference.objects.get(user_id=sub.user_id)
        self.assertTrue(prefs.email_marketing)
        self.assertTrue(prefs.email_verified)

    def test_a_link_over_30_days_old_shows_the_invalid_page_and_confirms_nothing(self):
        for customer in (False, True):
            with self.subTest(customer=customer):
                sub = self.sign_up(f"late-{customer}@example.com", customer=customer)
                self.age_signup(sub, 31)
                before = self.state(sub)

                self.assertShowsInvalid(self.open_link(sub.verification_token))

                self.assertEqual(self.state(sub), before)
                self.assertEqual(before[0]["status"], Subscriber.STATUS_PENDING)
                if customer:
                    self.assertFalse(self.customer_marketing(sub))

    def test_signing_up_again_after_the_link_expired_sends_a_new_working_link(self):
        sub = self.sign_up("again@example.com")
        old_token = sub.verification_token
        self.age_signup(sub, 31)
        self.sent_confirmation.reset_mock()

        subscribe_email("again@example.com")

        sub.refresh_from_db()
        self.assertNotEqual(sub.verification_token, old_token)
        self.sent_confirmation.assert_called_once_with(sub.pk)
        self.assertShowsInvalid(self.open_link(old_token))
        self.assertShowsSuccess(self.open_link(sub.verification_token))
        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscriber.STATUS_ACTIVE)

    def test_signing_up_again_while_the_link_works_sends_no_second_email(self):
        sub = self.sign_up("waiting@example.com")
        self.age_signup(sub, 29)
        self.sent_confirmation.reset_mock()

        subscribe_email("waiting@example.com")

        self.sent_confirmation.assert_not_called()
        self.assertEqual(
            Subscriber.objects.get(pk=sub.pk).verification_token, sub.verification_token
        )

    def test_a_subscriber_who_is_no_longer_pending_is_not_confirmed_by_their_link(self):
        """Even while the subscriber still holds the token, e.g. after staff changed the status."""
        for status in (
            Subscriber.STATUS_UNSUBSCRIBED,
            Subscriber.STATUS_BOUNCED,
            Subscriber.STATUS_COMPLAINED,
        ):
            with self.subTest(status=status):
                sub = self.sign_up(f"{status}@example.com", customer=True)
                Subscriber.objects.filter(pk=sub.pk).update(status=status, marketing_opt_in=False)
                before = self.state(sub)

                self.assertShowsInvalid(self.open_link(sub.verification_token))

                self.assertEqual(self.state(sub), before)
                self.assertFalse(self.customer_marketing(sub))


class SecondClickTests(ConfirmationLinkTestCase):
    def test_opening_the_link_again_shows_success_and_changes_nothing(self):
        sub = self.sign_up("twice@example.com")
        self.assertShowsSuccess(self.open_link(sub.verification_token))
        confirmed = self.state(sub)

        self.assertShowsSuccess(self.open_link(sub.verification_token))

        self.assertEqual(self.state(sub), confirmed)
        self.assertEqual(confirmed[0]["status"], Subscriber.STATUS_ACTIVE)

    def test_opening_the_link_again_writes_no_consent_for_a_linked_customer(self):
        """Not even when the customer has since turned marketing off in their account."""
        sub = self.sign_up("member@example.com", customer=True)
        self.assertShowsSuccess(self.open_link(sub.verification_token))
        CommunicationPreference.objects.filter(user_id=sub.user_id).update(email_marketing=False)
        before = self.state(sub)

        self.assertShowsSuccess(self.open_link(sub.verification_token))

        self.assertEqual(self.state(sub), before)
        self.assertFalse(self.customer_marketing(sub))

    def test_opening_the_link_again_after_30_days_still_changes_nothing(self):
        sub = self.sign_up("later@example.com")
        self.assertShowsSuccess(self.open_link(sub.verification_token))
        self.age_signup(sub, 45)
        before = self.state(sub)

        self.assertShowsSuccess(self.open_link(sub.verification_token))

        self.assertEqual(self.state(sub), before)


class AfterLeavingTests(ConfirmationLinkTestCase):
    """The old link of someone who has left never brings them back."""

    def unsubscribe(self, sub):
        response = self.client.post(
            reverse("email_marketing:unsubscribe", args=[sub.unsubscribe_token])
        )
        self.assertEqual(response.status_code, 200)

    def assertOldLinkIsDead(self, sub, token):
        before = self.state(sub)
        self.assertNotEqual(before[0]["status"], Subscriber.STATUS_PENDING)

        self.assertShowsInvalid(self.open_link(token))

        self.assertEqual(self.state(sub), before)

    def subscribers_in_each_state(self, label):
        """A pending signup whose link was never used, and one confirmed with it."""
        for confirmed in (False, True):
            sub = self.sign_up(f"{label}-{confirmed}@example.com", customer=True)
            token = sub.verification_token
            if confirmed:
                self.assertShowsSuccess(self.open_link(token))
            yield confirmed, sub, token

    def test_after_unsubscribing_the_old_link_keeps_them_unsubscribed(self):
        for confirmed, sub, token in self.subscribers_in_each_state("unsubscribed"):
            with self.subTest(confirmed=confirmed):
                self.unsubscribe(sub)
                self.assertOldLinkIsDead(sub, token)

                sub.refresh_from_db()
                self.assertEqual(sub.status, Subscriber.STATUS_UNSUBSCRIBED)
                self.assertFalse(sub.marketing_opt_in)
                self.assertFalse(self.customer_marketing(sub))

    def test_after_a_complaint_the_old_link_keeps_marketing_off(self):
        for confirmed, sub, token in self.subscribers_in_each_state("complained"):
            with self.subTest(confirmed=confirmed):
                suppression.suppress(self.site, sub.email, SuppressionEntry.REASON_COMPLAINT)
                self.assertOldLinkIsDead(sub, token)

                sub.refresh_from_db()
                self.assertEqual(sub.status, Subscriber.STATUS_COMPLAINED)
                self.assertFalse(sub.marketing_opt_in)
                self.assertFalse(self.customer_marketing(sub))

    def test_after_a_bounce_the_old_link_does_not_reactivate(self):
        for reason in (SuppressionEntry.REASON_HARD_BOUNCE, SuppressionEntry.REASON_SOFT_BOUNCE):
            for confirmed, sub, token in self.subscribers_in_each_state(reason):
                with self.subTest(reason=reason, confirmed=confirmed):
                    customer_marketing_before = self.customer_marketing(sub)
                    suppression.suppress(self.site, sub.email, reason)
                    sub.refresh_from_db()
                    if sub.status == Subscriber.STATUS_PENDING:
                        # A bounce relabels only an active subscriber
                        before = self.state(sub)
                        self.assertShowsInvalid(self.open_link(token))
                        self.assertEqual(self.state(sub), before)
                    else:
                        self.assertEqual(sub.status, Subscriber.STATUS_BOUNCED)
                        self.assertOldLinkIsDead(sub, token)

                    sub.refresh_from_db()
                    self.assertNotEqual(sub.status, Subscriber.STATUS_ACTIVE)
                    self.assertEqual(self.customer_marketing(sub), customer_marketing_before)

    def test_after_any_suppression_a_link_never_used_confirms_nothing(self):
        for reason in SUPPRESSION_REASONS:
            with self.subTest(reason=reason):
                sub = self.sign_up(f"never-used-{reason}@example.com", customer=True)
                token = sub.verification_token
                suppression.suppress(self.site, sub.email, reason)
                before = self.state(sub)

                self.assertShowsInvalid(self.open_link(token))

                self.assertEqual(self.state(sub), before)
                sub.refresh_from_db()
                self.assertNotEqual(sub.status, Subscriber.STATUS_ACTIVE)
                self.assertFalse(sub.marketing_verified)
                self.assertFalse(self.customer_marketing(sub))

    def test_after_a_manual_block_the_used_link_shows_the_invalid_page(self):
        """A manual block keeps the subscriber's status; the link still stops working."""
        sub = self.sign_up("blocked@example.com", customer=True)
        token = sub.verification_token
        self.assertShowsSuccess(self.open_link(token))

        suppression.suppress(self.site, sub.email, SuppressionEntry.REASON_MANUAL)
        before = self.state(sub)

        self.assertShowsInvalid(self.open_link(token))

        self.assertEqual(self.state(sub), before)
        self.assertTrue(suppression.is_suppressed(self.site, sub.email))


class DoNotMailListTests(ConfirmationLinkTestCase):
    """An address on the do-not-mail list is never confirmed, however it got there."""

    def block_without_touching_the_subscriber(self, sub, reason):
        """As the mail gateway records an address with no send trail on this install."""
        suppression.suppress(
            self.site,
            sub.email,
            reason,
            source=SuppressionEntry.SOURCE_GATEWAY_POLL,
            reflect=False,
        )

    def test_a_pending_link_of_a_blocked_address_shows_the_invalid_page(self):
        for reason in SUPPRESSION_REASONS:
            with self.subTest(reason=reason):
                sub = self.sign_up(f"quiet-{reason}@example.com", customer=True)
                token = sub.verification_token
                self.block_without_touching_the_subscriber(sub, reason)
                before = self.state(sub)
                # The block left the subscriber as it was: pending, with a working-looking link
                self.assertEqual(before[0]["status"], Subscriber.STATUS_PENDING)
                self.assertEqual(Subscriber.objects.get(pk=sub.pk).verification_token, token)

                self.assertShowsInvalid(self.open_link(token))

                self.assertEqual(self.state(sub), before)
                self.assertFalse(self.customer_marketing(sub))

    def test_a_confirmed_link_of_a_blocked_address_no_longer_shows_success(self):
        sub = self.sign_up("quiet-confirmed@example.com", customer=True)
        token = sub.verification_token
        self.assertShowsSuccess(self.open_link(token))
        self.block_without_touching_the_subscriber(sub, SuppressionEntry.REASON_HARD_BOUNCE)
        before = self.state(sub)

        self.assertShowsInvalid(self.open_link(token))

        self.assertEqual(self.state(sub), before)
