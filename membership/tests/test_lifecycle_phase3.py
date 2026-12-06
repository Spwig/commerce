"""Phase 3: subscription↔membership lifecycle sync and self-serve enrolment."""

import pytest
from django.contrib.auth import get_user_model

from membership.models import Membership, MembershipTier
from membership.services import enroll_free, tier_for_subscription

User = get_user_model()


@pytest.fixture
def paid_tier_plan(db):
    from tests.factories import SubscriptionPlanFactory

    plan = SubscriptionPlanFactory()
    tier = MembershipTier.objects.create(
        name="Gold", slug="gold", is_paid=True, subscription_plan=plan
    )
    return tier, plan


# --- subscription lifecycle sync (post_save signal) -----------------------


@pytest.mark.django_db
def test_tier_for_subscription_resolves_paid_tier(paid_tier_plan):
    from tests.factories import CustomerSubscriptionFactory

    tier, plan = paid_tier_plan
    sub = CustomerSubscriptionFactory(plan=plan)
    assert tier_for_subscription(sub) == tier


@pytest.mark.django_db
def test_active_subscription_grants_membership(paid_tier_plan):
    from tests.factories import CustomerSubscriptionFactory

    tier, plan = paid_tier_plan
    sub = CustomerSubscriptionFactory(plan=plan, status="active")

    membership = Membership.objects.filter(customer=sub.user).first()
    assert membership is not None
    assert membership.is_active_member
    assert membership.tier_id == tier.id
    assert membership.subscription_id == sub.id
    assert membership.source == Membership.SOURCE_SUBSCRIPTION


@pytest.mark.django_db
def test_cancelled_subscription_expires_membership(paid_tier_plan):
    from tests.factories import CustomerSubscriptionFactory

    _tier, plan = paid_tier_plan
    sub = CustomerSubscriptionFactory(plan=plan, status="active")
    assert Membership.objects.get(customer=sub.user).is_active_member

    sub.status = "canceled"
    sub.save()
    assert not Membership.objects.get(customer=sub.user).is_active_member


@pytest.mark.django_db
def test_expired_subscription_expires_membership(paid_tier_plan):
    from tests.factories import CustomerSubscriptionFactory

    _tier, plan = paid_tier_plan
    sub = CustomerSubscriptionFactory(plan=plan, status="active")
    sub.status = "expired"
    sub.save()
    assert not Membership.objects.get(customer=sub.user).is_active_member


@pytest.mark.django_db
def test_paused_subscription_revokes_membership(paid_tier_plan):
    from tests.factories import CustomerSubscriptionFactory

    _tier, plan = paid_tier_plan
    sub = CustomerSubscriptionFactory(plan=plan, status="active")
    assert Membership.objects.get(customer=sub.user).is_active_member
    sub.status = "paused"
    sub.save()
    assert not Membership.objects.get(customer=sub.user).is_active_member


@pytest.mark.django_db
def test_two_paid_tiers_cannot_share_a_plan(paid_tier_plan):
    from django.core.exceptions import ValidationError

    _tier, plan = paid_tier_plan
    dupe = MembershipTier(name="Platinum", slug="platinum", is_paid=True, subscription_plan=plan)
    with pytest.raises(ValidationError):
        dupe.full_clean()


@pytest.mark.django_db
def test_non_membership_subscription_grants_nothing(db):
    from tests.factories import CustomerSubscriptionFactory

    sub = CustomerSubscriptionFactory(status="active")  # plan not linked to any tier
    assert not Membership.objects.filter(customer=sub.user).exists()


@pytest.mark.django_db
def test_sync_is_idempotent_no_duplicate_grants(paid_tier_plan):
    from tests.factories import CustomerSubscriptionFactory

    _tier, plan = paid_tier_plan
    sub = CustomerSubscriptionFactory(plan=plan, status="active")
    sub.save()  # a second billing-cycle-style save
    sub.save()
    assert Membership.objects.filter(customer=sub.user).count() == 1


# --- self-serve enrolment -------------------------------------------------


@pytest.mark.django_db
def test_enroll_free_activates_immediately():
    tier = MembershipTier.objects.create(name="Club", slug="club")
    user = User.objects.create_user(username="f", email="f@e.com")
    membership = enroll_free(user, tier)
    assert membership.is_active_member
    assert membership.source == Membership.SOURCE_SELF_SERVE


@pytest.mark.django_db
def test_enroll_free_rejects_a_paid_tier():
    tier = MembershipTier.objects.create(name="Paid", slug="paid", is_paid=True)
    user = User.objects.create_user(username="p", email="p@e.com")
    with pytest.raises(ValueError):
        enroll_free(user, tier)
