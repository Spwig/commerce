"""
Signal Handler Tests

Tests for automatic referral tracking via Django signals:
- User signup tracking
- Order completion and attribution
- Attribution approval handling
- Reward issuance notifications
- Order cancellation/refund handling
- Full refunds recorded on payment_status only (RefundService / allocator)
"""

from datetime import timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.test import RequestFactory, TestCase
from django.utils import timezone
from djmoney.money import Money

from orders.models import Order

from ..models import ReferralAttribution, ReferralEvent, ReferralReward
from .factories import (
    create_order,
    create_referral_attribution,
    create_referral_identity,
    create_referral_program,
    create_referral_reward,
    create_user,
)


class UserSignupSignalTest(TestCase):
    """Tests for user signup tracking signal."""

    def setUp(self):
        self.program = create_referral_program()
        self.factory = RequestFactory()

    @patch("referrals.signals.get_current_request")
    @patch("referrals.signals.track_signup")
    def test_track_user_signup_success(self, mock_track_signup, mock_get_request):
        """Test successful signup tracking."""
        # Create referrer first (before setting up mocks)
        referrer = create_user(email="referrer@example.com")
        identity = create_referral_identity(customer=referrer)

        # Now setup mocks for the new user creation
        request = self.factory.get("/")
        request.COOKIES = {"ref_token": identity.token}
        mock_get_request.return_value = request

        # Mock track_signup to return success
        mock_track_signup.return_value = (True, identity, "Signup tracked")

        # Create new user (triggers signal)
        user = create_user(email="newuser@example.com")

        # Verify track_signup was called with the new user
        mock_track_signup.assert_called_with(user, request)

    @patch("referrals.signals.get_current_request")
    def test_track_user_signup_no_request(self, mock_get_request):
        """Test signup tracking with no request context."""
        # No request available
        mock_get_request.return_value = None

        # Create user (triggers signal)
        user = create_user(email="newuser@example.com")

        # Should not crash, just skip tracking
        self.assertIsNotNone(user)

    def test_track_user_signup_staff_user(self):
        """Test that staff users are not tracked."""
        # Create staff user
        user = create_user(email="staff@example.com", is_staff=True)

        # Should not create any events
        self.assertEqual(ReferralEvent.objects.count(), 0)

    @patch("referrals.signals.get_current_request")
    @patch("referrals.signals.track_signup")
    def test_track_user_signup_inactive_program(self, mock_track_signup, mock_get_request):
        """Test signup tracking when program is inactive."""
        # Deactivate program
        self.program.status = "paused"
        self.program.save()

        # Setup mock request
        request = self.factory.get("/")
        mock_get_request.return_value = request

        # Create user
        user = create_user(email="newuser@example.com")

        # track_signup should not be called
        mock_track_signup.assert_not_called()


class OrderCompletionSignalTest(TestCase):
    """Tests for order completion and attribution signals."""

    def setUp(self):
        self.program = create_referral_program()
        self.factory = RequestFactory()

    @patch("referrals.signals.get_current_request")
    def test_order_completion_creates_attribution(self, mock_get_request):
        """Test that delivered order creates attribution."""
        # Setup referrer and referee
        referrer = create_user(email="referrer@example.com")
        referee = create_user(email="referee@example.com")
        identity = create_referral_identity(customer=referrer)

        # Setup mock request with referral cookie
        request = self.factory.get("/")
        request.COOKIES = {"ref_token": identity.token}
        mock_get_request.return_value = request

        # Create pending order
        order = create_order(user=referee, status="pending")

        # Change status to delivered (triggers signal)
        order.status = "delivered"
        order.save()

        # Verify attribution was created
        self.assertEqual(ReferralAttribution.objects.count(), 1)
        attribution = ReferralAttribution.objects.first()
        self.assertEqual(attribution.referrer_identity, identity)
        self.assertEqual(attribution.referee_customer, referee)
        self.assertEqual(attribution.first_order, order)

    @patch("referrals.signals.get_current_request")
    def test_order_completion_self_referral_blocked(self, mock_get_request):
        """Test that self-referrals are blocked."""
        # Setup self-referral
        user = create_user(email="user@example.com")
        identity = create_referral_identity(customer=user)

        # Setup mock request with own referral cookie
        request = self.factory.get("/")
        request.COOKIES = {"ref_token": identity.token}
        mock_get_request.return_value = request

        # Create order
        order = create_order(user=user, status="pending")
        order.status = "delivered"
        order.save()

        # Should NOT create attribution (self-referral)
        self.assertEqual(ReferralAttribution.objects.count(), 0)

    @patch("referrals.signals.get_current_request")
    def test_order_completion_no_cookie(self, mock_get_request):
        """Test order completion without referral cookie."""
        # Setup mock request without cookie
        request = self.factory.get("/")
        mock_get_request.return_value = request

        # Create order
        user = create_user()
        order = create_order(user=user, status="pending")
        order.status = "delivered"
        order.save()

        # Should not create attribution
        self.assertEqual(ReferralAttribution.objects.count(), 0)

    @patch("referrals.signals.get_current_request")
    def test_order_completion_not_first_order(self, mock_get_request):
        """Test that only first order creates attribution."""
        # Setup referrer and referee
        referrer = create_user(email="referrer@example.com")
        referee = create_user(email="referee@example.com")
        identity = create_referral_identity(customer=referrer)

        # Create first order (already delivered)
        first_order = create_order(user=referee, status="delivered")

        # Setup mock request with referral cookie
        request = self.factory.get("/")
        request.COOKIES = {"ref_token": identity.token}
        mock_get_request.return_value = request

        # Create second order
        second_order = create_order(user=referee, status="pending")
        second_order.status = "delivered"
        second_order.save()

        # Should not create attribution (not first order)
        self.assertEqual(ReferralAttribution.objects.count(), 0)

    @patch("referrals.signals.get_current_request")
    @patch("referrals.signals.create_and_issue_rewards")
    def test_order_completion_auto_approval(self, mock_create_rewards, mock_get_request):
        """Test auto-approval of low-risk attribution."""
        # Setup referrer and referee
        referrer = create_user(email="referrer@example.com")
        referee = create_user(email="referee@example.com")
        identity = create_referral_identity(customer=referrer)

        # Setup mock request
        request = self.factory.get("/")
        request.COOKIES = {"ref_token": identity.token}
        mock_get_request.return_value = request

        # Create and deliver order
        order = create_order(user=referee, status="pending")
        order.status = "delivered"
        order.save()

        # Verify attribution was auto-approved
        attribution = ReferralAttribution.objects.first()
        self.assertEqual(attribution.status, "approved")
        self.assertIsNotNone(attribution.approved_at)

        # Verify rewards were created
        mock_create_rewards.assert_called_once_with(attribution)

    def test_track_order_status_change(self):
        """Test that order status is tracked before save."""
        # Create order
        order = create_order(status="pending")

        # Change status
        order.status = "delivered"
        order.save()

        # Verify previous status was tracked
        self.assertTrue(hasattr(order, "_previous_status"))


class AttributionApprovalSignalTest(TestCase):
    """Tests for attribution approval signal."""

    def setUp(self):
        self.program = create_referral_program()

    @patch("referrals.signals.create_and_issue_rewards")
    def test_manual_approval_creates_rewards(self, mock_create_rewards):
        """Test that manual approval creates rewards."""
        # Create pending attribution
        attribution = create_referral_attribution(status="pending")

        # Create admin user to simulate manual review
        admin = create_user(email="admin@example.com", is_staff=True)

        # Manually approve with reviewer
        attribution.status = "approved"
        attribution.reviewed_by = admin
        attribution.save()

        # Verify rewards were created
        mock_create_rewards.assert_called_once_with(attribution)

    @patch("referrals.signals.create_and_issue_rewards")
    def test_rejection_does_not_create_rewards(self, mock_create_rewards):
        """Test that rejection doesn't create rewards."""
        # Create pending attribution
        attribution = create_referral_attribution(status="pending")

        # Reject
        attribution.status = "rejected"
        attribution.rejection_reason = "fraud_risk"
        attribution.save()

        # Should not create rewards
        mock_create_rewards.assert_not_called()

    def test_track_attribution_status_change(self):
        """Test that attribution status is tracked."""
        # Create attribution
        attribution = create_referral_attribution(status="pending")

        # Change status
        attribution.status = "approved"
        attribution.save()

        # Verify previous status was tracked
        self.assertTrue(hasattr(attribution, "_previous_status"))


class RewardIssuanceSignalTest(TestCase):
    """Tests for reward issuance signal."""

    def setUp(self):
        self.program = create_referral_program()

    @patch("referrals.signals.send_referral_reward_email")
    def test_reward_issuance_sends_email(self, mock_send_email):
        """Test that reward issuance sends email."""
        # Create pending reward
        reward = create_referral_reward(status="pending", recipient_type="referrer")

        # Mock email success
        mock_send_email.return_value = True

        # Issue reward
        reward.status = "issued"
        reward.save()

        # Verify email was sent
        mock_send_email.assert_called_once_with(reward, "referrer")

    @patch("referrals.signals.send_referral_reward_email")
    def test_reward_redemption_no_email(self, mock_send_email):
        """Test that reward redemption doesn't send email."""
        # Create issued reward
        reward = create_referral_reward(status="issued")

        # Redeem reward
        reward.status = "redeemed"
        reward.save()

        # Should not send email
        mock_send_email.assert_not_called()

    def test_track_reward_status_change(self):
        """Test that reward status is tracked."""
        # Create reward
        reward = create_referral_reward(status="pending")

        # Change status
        reward.status = "issued"
        reward.save()

        # Verify previous status was tracked
        self.assertTrue(hasattr(reward, "_previous_status"))


class OrderCancellationSignalTest(TestCase):
    """Tests for order cancellation/refund signal."""

    def setUp(self):
        self.program = create_referral_program()

    def test_order_cancellation_rejects_attribution(self):
        """Test that order cancellation rejects attribution."""
        # Create approved attribution with delivered order
        attribution = create_referral_attribution(status="approved")
        order = attribution.first_order
        order.status = "delivered"
        order.save()

        # Cancel order
        order.status = "cancelled"
        order.save()

        # Verify attribution was rejected
        attribution.refresh_from_db()
        self.assertEqual(attribution.status, "rejected")
        self.assertEqual(attribution.rejection_reason, "order_cancelled")

    def test_order_refund_rejects_attribution(self):
        """Test that order refund rejects attribution."""
        # Create approved attribution with delivered order
        attribution = create_referral_attribution(status="approved")
        order = attribution.first_order
        order.status = "delivered"
        order.save()

        # Refund order
        order.status = "refunded"
        order.save()

        # Verify attribution was rejected
        attribution.refresh_from_db()
        self.assertEqual(attribution.status, "rejected")
        self.assertEqual(attribution.rejection_reason, "order_refunded")

    @patch("referrals.services.rewards.revoke_reward")
    def test_order_cancellation_revokes_rewards(self, mock_revoke_reward):
        """Test that order cancellation revokes issued rewards."""
        # Create approved attribution with rewards
        attribution = create_referral_attribution(status="approved")
        reward = create_referral_reward(attribution=attribution, status="issued")

        # Mock revoke_reward success
        mock_revoke_reward.return_value = True

        # Get order and mark as delivered
        order = attribution.first_order
        order.status = "delivered"
        order.save()

        # Cancel order
        order.status = "cancelled"
        order.save()

        # Verify reward was revoked
        mock_revoke_reward.assert_called_once()
        call_args = mock_revoke_reward.call_args
        self.assertEqual(call_args[0][0], reward)
        self.assertIn("cancelled", call_args[1]["reason"])

    def test_already_rejected_attribution_not_processed(self):
        """Test that already rejected attribution is not re-processed."""
        # Create rejected attribution
        attribution = create_referral_attribution(status="rejected")
        order = attribution.first_order
        order.status = "delivered"
        order.save()

        # Store initial rejection reason
        initial_reason = attribution.rejection_reason

        # Cancel order
        order.status = "cancelled"
        order.save()

        # Verify attribution status unchanged
        attribution.refresh_from_db()
        self.assertEqual(attribution.status, "rejected")
        self.assertEqual(attribution.rejection_reason, initial_reason)


# =====================================================================
# FULL REFUNDS RECORDED ON payment_status ONLY
# =====================================================================
#
# RefundService (payment_providers/services/refund_service.py) and
# TenderRefundAllocator._recompute_amount_refunded record a refund by writing
# payment_status (+ amount_refunded) and never touch Order.status. Gating the
# reversal on Order.status alone left a referral reward spendable on an order
# whose money had been returned in full.


def _email_patch():
    """Stub the outbound email boundary used by the revocation notice.

    ``send_reward_revoked_email`` imports EmailSendingService lazily inside the
    function body, so it has to be patched on the class itself.
    """
    from email_system.services.email_sender import EmailSendingService

    return patch.object(
        EmailSendingService, "send_template_email", return_value=MagicMock(status="queued")
    )


def _record_refund_like_refund_service(order_pk, payment_status, amount_refunded):
    """
    Persist a refund exactly the way RefundService does.

    Fresh instance (RefundService reads ``original_transaction.order``),
    ``payment_status`` + ``amount_refunded`` only, ``Order.status`` untouched.
    """
    order = Order.objects.get(pk=order_pk)
    order.amount_refunded = Money(Decimal(amount_refunded), "USD")
    order.payment_status = payment_status
    order.save(update_fields=["amount_refunded", "payment_status"])
    return order


class OrderPaymentRefundSignalTest(TestCase):
    """Rewards are reversed when the order's payment is fully refunded."""

    def setUp(self):
        self.program = create_referral_program()
        self.referrer = create_user(email="referrer@example.com")
        self.referee = create_user(email="referee@example.com")
        self.identity = create_referral_identity(customer=self.referrer)
        self.order = create_order(
            user=self.referee,
            status="delivered",
            payment_status="paid",
            total_amount=Decimal("50.00"),
            amount_paid=Decimal("50.00"),
            amount_paid_currency="USD",
        )
        self.attribution = create_referral_attribution(
            referrer_identity=self.identity,
            referee_customer=self.referee,
            first_order=self.order,
            program=self.program,
            status="approved",
        )
        email_patcher = _email_patch()
        self.mock_send_email = email_patcher.start()
        self.addCleanup(email_patcher.stop)

    def _reward(self, **kwargs):
        defaults = {
            "attribution": self.attribution,
            "customer": self.referrer,
            "program": self.program,
            "status": "issued",
        }
        defaults.update(kwargs)
        return create_referral_reward(**defaults)

    def _fully_refund(self):
        return _record_refund_like_refund_service(self.order.pk, "refunded", "50.00")

    # -- full refund via payment_status ---------------------------------

    def test_attribution_is_rejected_when_order_payment_is_fully_refunded(self):
        self._fully_refund()

        self.attribution.refresh_from_db()
        self.assertEqual(self.attribution.status, "rejected")
        self.assertEqual(self.attribution.rejection_reason, "order_refunded")
        self.assertIn("refunded", self.attribution.rejection_notes)
        self.assertNotIn("delivered", self.attribution.rejection_notes)
        # The payment-only path: Order.status really was left alone.
        self.assertEqual(Order.objects.get(pk=self.order.pk).status, "delivered")

    def test_reward_is_revoked_when_order_payment_is_fully_refunded(self):
        """Real revoke_reward (not mocked): the reward row ends up revoked."""
        reward = self._reward(kind="credit", status="issued")

        self._fully_refund()

        reward.refresh_from_db()
        self.assertEqual(reward.status, "revoked")
        self.assertIsNotNone(reward.revoked_at)
        self.assertEqual(reward.revocation_reason, "Order refunded")

    def test_referrer_wallet_credit_is_reversed_when_order_payment_is_fully_refunded(self):
        """The money is taken back, not just the reward row relabelled."""
        from wallet.models import WalletTransaction
        from wallet.services import WalletService

        from ..services.rewards import create_wallet_credit

        reward = self._reward(kind="credit", status="issued")
        create_wallet_credit(reward)
        reward.refresh_from_db()
        self.assertIsNotNone(reward.wallet_transaction_id)
        self.assertEqual(WalletService.get_balance(self.referrer).amount, Decimal("10.00"))

        self._fully_refund()

        reward.refresh_from_db()
        self.assertEqual(reward.status, "revoked")
        credit_txn = WalletTransaction.objects.get(pk=reward.wallet_transaction_id)
        self.assertEqual(credit_txn.status, WalletTransaction.STATUS_REVERSED)
        self.assertEqual(WalletService.get_balance(self.referrer).amount, Decimal("0.00"))

    def test_referee_coupon_is_disabled_when_order_payment_is_fully_refunded(self):
        from vouchers.models import VoucherCode

        from ..services.rewards import create_coupon_code

        reward = self._reward(
            customer=self.referee, recipient_type="referee", kind="coupon", status="issued"
        )
        create_coupon_code(reward)
        reward.refresh_from_db()
        voucher = VoucherCode.objects.get(pk=reward.voucher_code_id)
        self.assertTrue(voucher.is_active)

        self._fully_refund()

        reward.refresh_from_db()
        voucher.refresh_from_db()
        self.assertEqual(reward.status, "revoked")
        self.assertFalse(voucher.is_active)

    def test_pending_reward_is_revoked_when_order_payment_is_fully_refunded(self):
        """A pending reward must not survive to be issued manually later."""
        reward = self._reward(status="pending")

        self._fully_refund()

        reward.refresh_from_db()
        self.assertEqual(reward.status, "revoked")

    # -- partial refunds keep the reward --------------------------------

    @patch("referrals.services.rewards.revoke_reward")
    def test_reward_is_kept_when_order_payment_is_partially_refunded(self, mock_revoke):
        reward = self._reward(status="issued")

        _record_refund_like_refund_service(self.order.pk, "partially_refunded", "20.00")

        mock_revoke.assert_not_called()
        self.attribution.refresh_from_db()
        reward.refresh_from_db()
        self.assertEqual(self.attribution.status, "approved")
        self.assertEqual(self.attribution.rejection_reason, "")
        self.assertEqual(reward.status, "issued")

    def test_reward_is_revoked_when_partial_refund_becomes_full_refund(self):
        reward = self._reward(status="issued")

        _record_refund_like_refund_service(self.order.pk, "partially_refunded", "20.00")
        reward.refresh_from_db()
        self.attribution.refresh_from_db()
        self.assertEqual(reward.status, "issued")
        self.assertEqual(self.attribution.status, "approved")

        _record_refund_like_refund_service(self.order.pk, "refunded", "50.00")
        reward.refresh_from_db()
        self.attribution.refresh_from_db()
        self.assertEqual(reward.status, "revoked")
        self.assertEqual(self.attribution.status, "rejected")
        self.assertEqual(self.attribution.rejection_reason, "order_refunded")

    # -- idempotency / transition-only ----------------------------------

    @patch("referrals.services.rewards.revoke_reward", return_value=True)
    def test_reward_revocation_runs_once_when_refunded_order_is_saved_again(self, mock_revoke):
        reward = self._reward(status="issued")

        self._fully_refund()
        self.assertEqual(mock_revoke.call_count, 1)
        self.assertEqual(mock_revoke.call_args[0][0], reward)

        # A second write with payment_status already "refunded".
        _record_refund_like_refund_service(self.order.pk, "refunded", "50.00")

        self.assertEqual(mock_revoke.call_count, 1)

    @patch("referrals.services.rewards.revoke_reward", return_value=True)
    def test_reinstated_attribution_survives_resave_of_already_refunded_order(self, mock_revoke):
        """
        Reversal fires on the transition INTO "refunded", not on every save of
        a refunded order. Without this the "already rejected" guard would be the
        only thing preventing repeat revocation, and a merchant who reinstates
        the referral would see it silently re-rejected on the next order edit.
        """
        self._reward(status="issued")
        self._fully_refund()
        self.assertEqual(mock_revoke.call_count, 1)

        # Merchant reinstates the referral (bypassing signals so no rewards
        # are minted) and a fresh reward is issued.
        ReferralAttribution.objects.filter(pk=self.attribution.pk).update(
            status="approved", rejection_reason=""
        )
        self._reward(status="issued")

        # Unrelated edit to the still-refunded order.
        order = Order.objects.get(pk=self.order.pk)
        order.notes = "Customer called about tracking"
        order.save()

        self.assertEqual(mock_revoke.call_count, 1)
        self.attribution.refresh_from_db()
        self.assertEqual(self.attribution.status, "approved")

    # -- what the customer is told --------------------------------------

    @patch("referrals.services.rewards.revoke_reward", return_value=True)
    def test_revoke_reason_names_the_refund_not_the_order_status(self, mock_revoke):
        """On the payment path Order.status is still "delivered"."""
        self._reward(status="issued")

        self._fully_refund()

        mock_revoke.assert_called_once()
        reason = mock_revoke.call_args.kwargs["reason"]
        self.assertIn("refunded", reason)
        self.assertNotIn("delivered", reason)

    def test_revocation_email_states_the_order_was_refunded(self):
        """The revoke reason is rendered into the customer's revocation email."""
        self._reward(status="issued")

        self._fully_refund()

        revoked_calls = [
            c
            for c in self.mock_send_email.call_args_list
            if c.kwargs.get("template_type") == "referral_reward_revoked"
        ]
        self.assertEqual(len(revoked_calls), 1)
        context = revoked_calls[0].kwargs["context"]
        self.assertEqual(context["revocation_reason"], "Order refunded")
        self.assertEqual(revoked_calls[0].kwargs["to_email"], self.referrer.email)

    def test_cancellation_with_simultaneous_full_refund_is_recorded_as_cancelled(self):
        reward = self._reward(status="issued")

        order = Order.objects.get(pk=self.order.pk)
        order.status = "cancelled"
        order.payment_status = "refunded"
        order.amount_refunded = Money(Decimal("50.00"), "USD")
        order.save()

        self.attribution.refresh_from_db()
        reward.refresh_from_db()
        self.assertEqual(self.attribution.rejection_reason, "order_cancelled")
        self.assertEqual(reward.revocation_reason, "Order cancelled")

    # -- one failed revocation must not strand the others ---------------

    def test_remaining_rewards_are_revoked_when_one_revocation_fails(self):
        """
        The referrer already spent their wallet credit, so reversing it raises
        InsufficientBalance. That must neither abort the order save nor stop
        the referee's reward on the same attribution from being revoked --
        nothing retries later, because the attribution is already rejected.
        """
        from vouchers.models import VoucherCode
        from wallet.models import WalletTransaction
        from wallet.services import WalletService

        from ..services import rewards as rewards_service

        # Referrer: credit issued then spent -> reversal raises InsufficientBalance.
        spent_credit = self._reward(kind="credit", status="issued")
        rewards_service.create_wallet_credit(spent_credit)
        WalletService.debit(
            user=self.referrer,
            amount=Decimal("10.00"),
            currency="USD",
            source="order",
            description="Spent on another order",
        )
        # Referee: an unredeemed coupon.
        coupon = self._reward(
            customer=self.referee, recipient_type="referee", kind="coupon", status="issued"
        )
        rewards_service.create_coupon_code(coupon)
        coupon.refresh_from_db()

        # ReferralReward orders by -created_at: make the failing reward the
        # FIRST one the handler iterates, or this proves nothing.
        now = timezone.now()
        ReferralReward.objects.filter(pk=spent_credit.pk).update(created_at=now)
        ReferralReward.objects.filter(pk=coupon.pk).update(created_at=now - timedelta(minutes=5))

        with patch(
            "referrals.services.rewards.revoke_reward", wraps=rewards_service.revoke_reward
        ) as spy:
            self._fully_refund()  # must not raise

        attempted = [c.args[0].pk for c in spy.call_args_list]
        self.assertEqual(attempted, [spent_credit.pk, coupon.pk])

        self.attribution.refresh_from_db()
        self.assertEqual(self.attribution.status, "rejected")

        coupon.refresh_from_db()
        self.assertEqual(coupon.status, "revoked")
        self.assertFalse(VoucherCode.objects.get(pk=coupon.voucher_code_id).is_active)

        # The spent credit is left for a human: still issued, not reversed.
        spent_credit.refresh_from_db()
        self.assertEqual(spent_credit.status, "issued")
        self.assertEqual(
            WalletTransaction.objects.get(pk=spent_credit.wallet_transaction_id).status,
            WalletTransaction.STATUS_COMPLETED,
        )
        # The refund's own write landed and the connection is still usable.
        self.assertEqual(Order.objects.get(pk=self.order.pk).payment_status, "refunded")

    # -- controls: the status path still works --------------------------

    def test_reward_is_revoked_when_order_status_is_set_to_refunded(self):
        reward = self._reward(status="issued")

        order = Order.objects.get(pk=self.order.pk)
        order.status = "refunded"
        order.save()

        self.attribution.refresh_from_db()
        reward.refresh_from_db()
        self.assertEqual(self.attribution.status, "rejected")
        self.assertEqual(self.attribution.rejection_reason, "order_refunded")
        self.assertEqual(reward.status, "revoked")

    def test_pending_reward_is_revoked_when_order_is_cancelled(self):
        reward = self._reward(status="pending")

        order = Order.objects.get(pk=self.order.pk)
        order.status = "cancelled"
        order.save()

        reward.refresh_from_db()
        self.assertEqual(reward.status, "revoked")
        self.assertEqual(reward.revocation_reason, "Order cancelled")


class RefundBeforeDeliverySignalTest(TestCase):
    """An order fully refunded before it is marked delivered earns no reward."""

    def setUp(self):
        self.program = create_referral_program()
        self.factory = RequestFactory()
        self.referrer = create_user(email="referrer@example.com")
        self.referee = create_user(email="referee@example.com")
        self.identity = create_referral_identity(customer=self.referrer)

    def _request_with_ref_cookie(self):
        request = self.factory.get("/")
        request.COOKIES = {"ref_token": self.identity.token}
        return request

    @patch("referrals.signals.create_and_issue_rewards")
    @patch("referrals.signals.get_current_request")
    def test_no_attribution_when_fully_refunded_order_is_marked_delivered(
        self, mock_get_request, mock_create_rewards
    ):
        mock_get_request.return_value = self._request_with_ref_cookie()
        order = create_order(user=self.referee, status="pending", payment_status="refunded")

        order.status = "delivered"
        order.save()

        self.assertEqual(ReferralAttribution.objects.count(), 0)
        mock_create_rewards.assert_not_called()

    @patch("referrals.signals.create_and_issue_rewards")
    @patch("referrals.signals.get_current_request")
    def test_attribution_is_created_when_partially_refunded_order_is_marked_delivered(
        self, mock_get_request, mock_create_rewards
    ):
        """Control: the same setup with a partial refund still attributes."""
        mock_get_request.return_value = self._request_with_ref_cookie()
        order = create_order(
            user=self.referee, status="pending", payment_status="partially_refunded"
        )

        order.status = "delivered"
        order.save()

        attribution = ReferralAttribution.objects.get()
        self.assertEqual(attribution.first_order, order)
        self.assertEqual(attribution.referrer_identity, self.identity)
        mock_create_rewards.assert_called_once_with(attribution)


class RealRefundPathSignalTest(TestCase):
    """
    Drive the production refund writers end to end rather than hand-setting
    payment_status. Only the PSP boundary is stubbed.
    """

    PROVIDER_FACTORY = "payment_providers.models.PaymentProviderAccount.get_provider_instance"

    def setUp(self):
        from wallet.services import WalletService

        from ..services.rewards import create_wallet_credit

        self.program = create_referral_program()
        self.referrer = create_user(email="referrer@example.com")
        self.referee = create_user(email="referee@example.com")
        self.identity = create_referral_identity(customer=self.referrer)
        self.order = create_order(
            user=self.referee,
            status="delivered",
            payment_status="paid",
            total_amount=Decimal("50.00"),
            amount_paid=Decimal("50.00"),
            amount_paid_currency="USD",
        )
        self.attribution = create_referral_attribution(
            referrer_identity=self.identity,
            referee_customer=self.referee,
            first_order=self.order,
            program=self.program,
            status="approved",
        )
        self.reward = create_referral_reward(
            attribution=self.attribution,
            customer=self.referrer,
            program=self.program,
            kind="credit",
            status="issued",
        )
        create_wallet_credit(self.reward)
        self.assertEqual(WalletService.get_balance(self.referrer).amount, Decimal("10.00"))

        email_patcher = _email_patch()
        email_patcher.start()
        self.addCleanup(email_patcher.stop)

    def _gateway_charge(self):
        from payment_providers.models import PaymentTransaction
        from tests.factories import PaymentProviderAccountFactory

        return PaymentTransaction.objects.create(
            transaction_id=f"chg-referral-refund-{self.order.pk}",
            order=self.order,
            provider_account=PaymentProviderAccountFactory(),
            tender_type=PaymentTransaction.TENDER_GATEWAY,
            transaction_type="charge",
            status="completed",
            amount=Money(Decimal("50.00"), "USD"),
            settlement_amount=Money(Decimal("50.00"), "USD"),
            provider_transaction_id="ch_stub_referral_refund",
        )

    def _stub_psp(self):
        provider = MagicMock()
        provider.refund.return_value = {"success": True, "provider_refund_id": "re_stub"}
        return patch(self.PROVIDER_FACTORY, return_value=provider)

    def _assert_reward_reversed(self):
        from wallet.services import WalletService

        order = Order.objects.get(pk=self.order.pk)
        self.assertEqual(order.payment_status, "refunded")
        self.assertEqual(order.status, "delivered")  # status never written
        self.attribution.refresh_from_db()
        self.reward.refresh_from_db()
        self.assertEqual(self.attribution.status, "rejected")
        self.assertEqual(self.attribution.rejection_reason, "order_refunded")
        self.assertEqual(self.reward.status, "revoked")
        self.assertEqual(WalletService.get_balance(self.referrer).amount, Decimal("0.00"))

    def test_reward_is_revoked_when_refund_service_fully_refunds_order(self):
        from payment_providers.services.refund_service import RefundService

        charge = self._gateway_charge()
        with self._stub_psp():
            ok, _txn, message = RefundService.create_refund(charge, refund_amount=None)
        self.assertTrue(ok, message)

        self._assert_reward_reversed()

    def test_reward_is_revoked_only_once_refund_service_refunds_the_full_amount(self):
        from payment_providers.services.refund_service import RefundService

        charge = self._gateway_charge()
        with self._stub_psp():
            ok, _txn, message = RefundService.create_refund(charge, refund_amount=Decimal("20.00"))
        self.assertTrue(ok, message)

        self.assertEqual(Order.objects.get(pk=self.order.pk).payment_status, "partially_refunded")
        self.attribution.refresh_from_db()
        self.reward.refresh_from_db()
        self.assertEqual(self.attribution.status, "approved")
        self.assertEqual(self.reward.status, "issued")

        with self._stub_psp():
            ok, _txn, message = RefundService.create_refund(charge, refund_amount=Decimal("30.00"))
        self.assertTrue(ok, message)

        self._assert_reward_reversed()

    def test_reward_is_revoked_when_tender_refund_allocator_fully_refunds_order(self):
        """Refund.execute -> TenderRefundAllocator -> _recompute_amount_refunded."""
        from catalog.models import GiftCard
        from orders.models import Refund
        from payment_providers.models import PaymentTransaction
        from tests.factories import ProductFactory

        card = GiftCard.objects.create(
            product=ProductFactory(product_type="gift_card", status="published"),
            initial_value=Money(Decimal("50.00"), "USD"),
            recipient_email="recipient@test.spwig.com",
            is_active=True,
        )
        PaymentTransaction.objects.create(
            transaction_id=f"cap-giftcard-referral-{self.order.pk}",
            order=self.order,
            tender_type=PaymentTransaction.TENDER_GIFT_CARD,
            transaction_type="capture",
            status="completed",
            gift_card=card,
            amount=Money(Decimal("50.00"), "USD"),
            settlement_amount=Money(Decimal("50.00"), "USD"),
            provider_account=None,
        )
        card.current_balance = Money(Decimal("0.00"), "USD")
        card.save(update_fields=["current_balance"])

        refund = Refund.objects.create(
            order=Order.objects.get(pk=self.order.pk),
            refund_type="full",
            reason="customer_request",
            status="processing",
            total_amount=Money(Decimal("50.00"), "USD"),
        )
        refund.execute()

        refund.refresh_from_db()
        self.assertEqual(refund.status, "completed")
        self._assert_reward_reversed()
