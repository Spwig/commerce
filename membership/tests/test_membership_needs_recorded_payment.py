"""
A subscription grants its paid membership only once it has been paid for.

The proof is one of: the order that started it was paid (a partial refund still
counts), a billing cycle was charged, or, for a subscription the provider bills
itself, the provider confirmed a payment by webhook. A status of "active" and a saved
card prove nothing: up to 1.9.1 a customer could have both without paying.

Only new grants wait for that proof. A membership already granted is never taken away
by this rule.
"""

import pytest

from membership.models import Membership, MembershipTier
from membership.services.grant_service import GrantService
from subscriptions.events import SubscriptionEventType
from subscriptions.models import SubscriptionWebhookEvent
from tests.factories import (
    BillingCycleLogFactory,
    CustomerSubscriptionFactory,
    OrderFactory,
    SubscriptionPlanFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db]


@pytest.fixture
def plan(db):
    """A plan that is sold as the paid Gold membership."""
    plan = SubscriptionPlanFactory()
    MembershipTier.objects.create(name="Gold", slug="gold", is_paid=True, subscription_plan=plan)
    return plan


def _member(user):
    membership = Membership.objects.filter(customer=user).first()
    return membership is not None and membership.is_active_member


def _provider_payment(subscription, *, source="webhook", status="processed", event_type=None):
    return SubscriptionWebhookEvent.objects.create(
        event_id=f"evt_{subscription.pk}_{source}_{status}",
        event_type=event_type or SubscriptionEventType.PAYMENT_SUCCEEDED.value,
        source=source,
        subscription=subscription,
        status=status,
    )


# --- no proof, no membership ------------------------------------------------


@pytest.mark.parametrize("status", ["active", "trial"])
def test_saved_card_alone_grants_no_membership(plan, status):
    """What the 1.9.1 API made: a card on file and a status, but no order and no charge."""
    subscription = CustomerSubscriptionFactory(plan=plan, status=status)

    assert subscription.payment_token_id is not None
    assert not subscription.has_recorded_payment()
    assert not Membership.objects.filter(customer=subscription.user).exists()


# --- the first order ----------------------------------------------------------


@pytest.mark.parametrize(
    "payment_status, member",
    [
        ("paid", True),
        ("partially_refunded", True),
        ("refunded", False),
        ("unpaid", False),
        ("pending", False),
        ("partially_paid", False),
        ("failed", False),
    ],
)
def test_first_order_grants_the_membership_only_when_it_was_paid(plan, payment_status, member):
    order = OrderFactory(payment_status=payment_status)

    subscription = CustomerSubscriptionFactory(
        plan=plan, user=order.user, originating_order=order, status="active"
    )

    assert _member(subscription.user) is member


# --- a charged billing cycle -------------------------------------------------


def test_charged_billing_cycle_grants_the_membership(plan):
    subscription = CustomerSubscriptionFactory(plan=plan, status="active")
    assert not _member(subscription.user)

    BillingCycleLogFactory(subscription=subscription, cycle_number=1, status="successful")
    subscription.save()  # as the billing engine does after a charge

    assert _member(subscription.user)


@pytest.mark.parametrize("status", ["failed", "processing", "pending", "retrying"])
def test_billing_cycle_that_was_not_charged_grants_nothing(plan, status):
    subscription = CustomerSubscriptionFactory(plan=plan, status="active")

    BillingCycleLogFactory(subscription=subscription, cycle_number=1, status=status)
    subscription.save()

    assert not _member(subscription.user)


# --- a payment the provider confirmed (native mode) ---------------------------


def test_provider_confirmed_payment_grants_a_native_subscription(plan):
    subscription = CustomerSubscriptionFactory(plan=plan, status="active", provider_mode="native")
    assert not _member(subscription.user)

    _provider_payment(subscription)
    subscription.save()

    assert _member(subscription.user)


@pytest.mark.parametrize(
    "provider_mode, event",
    [
        ("native", {"status": "pending"}),
        ("native", {"status": "failed"}),
        ("native", {"status": "skipped"}),
        # Written by the platform's own engine, not by the provider
        ("native", {"source": "fallback"}),
        ("native", {"event_type": SubscriptionEventType.CREATED.value}),
        ("native", {"event_type": SubscriptionEventType.PAYMENT_FAILED.value}),
        # The platform bills these: its billing cycles are the record
        ("fallback", {}),
    ],
)
def test_provider_event_that_is_not_a_confirmed_native_payment_grants_nothing(
    plan, provider_mode, event
):
    subscription = CustomerSubscriptionFactory(
        plan=plan, status="active", provider_mode=provider_mode
    )

    _provider_payment(subscription, **event)
    subscription.save()

    assert not _member(subscription.user)


def test_payment_for_another_subscription_is_no_proof(plan):
    paid_order = OrderFactory(payment_status="paid")
    paid = CustomerSubscriptionFactory(
        plan=SubscriptionPlanFactory(), user=paid_order.user, originating_order=paid_order
    )
    BillingCycleLogFactory(subscription=paid, cycle_number=1, status="successful")

    unpaid = CustomerSubscriptionFactory(
        plan=plan, user=paid.user, payment_token=paid.payment_token, status="active"
    )

    assert not unpaid.has_recorded_payment()
    assert not _member(unpaid.user)


# --- what is already granted stays ------------------------------------------


def test_membership_is_not_taken_away_when_its_first_order_is_refunded(plan):
    order = OrderFactory(payment_status="paid")
    subscription = CustomerSubscriptionFactory(
        plan=plan, user=order.user, originating_order=order, status="active"
    )
    assert _member(subscription.user)

    type(order).objects.filter(pk=order.pk).update(payment_status="refunded")
    subscription.save()  # a later save, now without a payment on record

    assert not subscription.has_recorded_payment()
    assert _member(subscription.user)


def test_membership_granted_before_the_rule_is_not_taken_away(plan):
    """Granted up to 1.9.1 to a subscription nobody paid for: left as it is."""
    subscription = CustomerSubscriptionFactory(plan=plan, status="active")
    tier = MembershipTier.objects.get(subscription_plan=plan)
    GrantService.convert_customer(
        subscription.user, tier, source=Membership.SOURCE_SUBSCRIPTION, subscription=subscription
    )
    assert _member(subscription.user)

    subscription.save()

    assert _member(subscription.user)


def test_unpaid_subscription_leaves_the_membership_of_a_paid_one_alone(plan):
    order = OrderFactory(payment_status="paid")
    paid = CustomerSubscriptionFactory(
        plan=plan, user=order.user, originating_order=order, status="active"
    )
    granted = Membership.objects.get(customer=paid.user)

    CustomerSubscriptionFactory(
        plan=plan, user=paid.user, payment_token=paid.payment_token, status="active"
    )

    membership = Membership.objects.get(customer=paid.user)
    assert membership.is_active_member
    assert (membership.pk, membership.subscription_id) == (granted.pk, paid.pk)


def test_unpaid_subscription_leaves_a_free_membership_as_it_is(plan):
    user = UserFactory()
    free = MembershipTier.objects.create(name="Club", slug="club")
    GrantService.convert_customer(user, free)

    CustomerSubscriptionFactory(plan=plan, user=user, status="active")

    membership = Membership.objects.get(customer=user)
    assert membership.is_active_member
    assert membership.tier_id == free.pk
    assert membership.subscription_id is None
