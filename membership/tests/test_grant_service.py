"""Behaviour tests for the membership grant lifecycle (Phase 0)."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from membership.models import Membership, MembershipTier
from membership.services import GrantService

User = get_user_model()


class GrantStateMachineTests(TestCase):
    def setUp(self):
        self.tier = MembershipTier.objects.create(name="Trade", slug="trade", rank=10)
        self.customer = User.objects.create_user(username="shopper", email="s@example.com")

    def test_grant_state_machine_free_pending_active_expired(self):
        """A grant walks free -> active and can be expired, deriving status correctly."""
        membership = GrantService.convert_customer(self.customer, self.tier)
        self.assertEqual(membership.status, Membership.STATUS_ACTIVE)
        self.assertIsNotNone(membership.activated_at)
        self.assertTrue(membership.is_active_member)

        GrantService.expire(membership)
        membership.refresh_from_db()
        self.assertEqual(membership.status, Membership.STATUS_EXPIRED)
        self.assertFalse(membership.is_active_member)

    def test_convert_with_approval_lands_pending_not_active(self):
        membership = GrantService.convert_customer(self.customer, self.tier, require_approval=True)
        self.assertEqual(membership.status, Membership.STATUS_PENDING)
        self.assertFalse(membership.is_active_member)

        GrantService.activate(membership)
        membership.refresh_from_db()
        self.assertTrue(membership.is_active_member)

    def test_is_active_member_is_derived_from_expiry_not_a_flag(self):
        """An active grant past its expiry is not an active member — derived, never cached."""
        membership = GrantService.convert_customer(
            self.customer, self.tier, expires_at=timezone.now() + timedelta(days=1)
        )
        self.assertTrue(membership.is_active_member)

        membership.expires_at = timezone.now() - timedelta(seconds=1)
        membership.save(update_fields=["expires_at"])
        # Status is still 'active' in the DB, but the derived property respects expiry.
        self.assertEqual(membership.status, Membership.STATUS_ACTIVE)
        self.assertFalse(membership.is_active_member)

    def test_convert_is_idempotent_and_additive_on_existing_grant(self):
        """Re-converting an existing member upgrades the tier without a revoked intermediate state."""
        first = GrantService.convert_customer(self.customer, self.tier)
        gold = MembershipTier.objects.create(name="Gold", slug="gold", rank=20)
        second = GrantService.convert_customer(self.customer, gold)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(second.tier, gold)
        self.assertEqual(second.status, Membership.STATUS_ACTIVE)
        self.assertEqual(Membership.objects.filter(customer=self.customer).count(), 1)

    def test_cancel_sets_cancelled_state(self):
        membership = GrantService.convert_customer(self.customer, self.tier)
        GrantService.cancel(membership)
        membership.refresh_from_db()
        self.assertEqual(membership.status, Membership.STATUS_CANCELLED)
        self.assertIsNotNone(membership.cancelled_at)
        self.assertFalse(membership.is_active_member)

    def test_pending_grant_preserves_expiry_through_activation(self):
        """A time-limited grant created as pending must keep its deadline when activated."""
        deadline = timezone.now() + timedelta(days=30)
        membership = GrantService.convert_customer(
            self.customer, self.tier, require_approval=True, expires_at=deadline
        )
        self.assertEqual(membership.expires_at, deadline)

        GrantService.activate(membership)
        membership.refresh_from_db()
        self.assertEqual(membership.expires_at, deadline)
        self.assertTrue(membership.is_active_member)

    def test_sweep_guard_does_not_expire_a_renewed_grant(self):
        """expire(only_if_lapsed=True) must leave a grant renewed past 'now' untouched."""
        membership = GrantService.convert_customer(
            self.customer, self.tier, expires_at=timezone.now() + timedelta(days=1)
        )
        result = GrantService.expire(membership, only_if_lapsed=True)
        self.assertEqual(result.status, Membership.STATUS_ACTIVE)
        self.assertTrue(result.is_active_member)

    def test_sweep_guard_expires_a_genuinely_lapsed_grant(self):
        membership = GrantService.convert_customer(
            self.customer, self.tier, expires_at=timezone.now() + timedelta(days=1)
        )
        # Grant has since lapsed.
        membership.expires_at = timezone.now() - timedelta(seconds=1)
        membership.save(update_fields=["expires_at"])
        result = GrantService.expire(membership, only_if_lapsed=True)
        self.assertEqual(result.status, Membership.STATUS_EXPIRED)
