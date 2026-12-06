"""
End-to-end regression: paid-membership activation through checkout.

Two halves of this chain are covered separately elsewhere — checkout turning a
subscription cart line into a ``CustomerSubscription``
(``cart/tests/test_checkout_creates_subscription.py``) and a subscription's
status driving membership (``membership/tests/test_lifecycle_phase3.py``). This
module locks in the WHOLE chain in-process, with no live payment provider:

    cart checkout (CheckoutService) → CustomerSubscription row (status active,
    payment token attached) → post_save signal (membership/signals.py) →
    sync_membership_from_subscription → Membership active.

Driven at the checkout-SERVICE layer via ``CheckoutService._create_subscriptions``
— the exact subscription-creation step ``create_order`` runs, and the level the
sibling checkout test drives. The full ``create_order`` needs a validated
``CheckoutSession`` (shipping method, payment, stock allocation) that is
orthogonal to this chain and would add flakiness without exercising anything new
about activation. The FAKE fallback subscription provider registered in
``tests/factories.py`` stands in for a PSP, so no network or real gateway runs.
"""

import pytest

from cart.services import CheckoutService
from membership.models import Membership, MembershipTier
from subscriptions.models import CustomerSubscription
from tests.factories import (
    CartFactory,
    CartItemFactory,
    OrderFactory,
    PaymentProviderAccountFactory,
    PaymentTokenFactory,
    PlanPricingTierFactory,
    ProductFactory,
    SubscriptionPlanFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _paid_tier_for(plan):
    """A paid MembershipTier backed by ``plan`` (one plan ↔ one paid tier)."""
    return MembershipTier.objects.create(
        name="Gold", slug="gold", is_paid=True, subscription_plan=plan
    )


def _subscription_cart(user, plan):
    """A cart owned by ``user`` holding one fully-specified subscription line
    for ``plan`` — plan + matching pricing tier + reusable payment token, using
    the fake fallback provider account so billing resolves internally."""
    cart = CartFactory(user=user)
    tier = PlanPricingTierFactory(plan=plan)
    account = PaymentProviderAccountFactory(subscribable=True)
    token = PaymentTokenFactory(user=user, provider_account=account)
    product = ProductFactory(is_subscription_enabled=True, subscription_plans=[plan])
    item = CartItemFactory(
        cart=cart,
        product=product,
        is_subscription=True,
        subscription_plan=plan,
        pricing_tier=tier,
        payment_token=token,
    )
    return cart, item, product


def test_checkout_of_subscription_product_activates_paid_membership():
    """The whole chain: a subscription-product checkout grants the paid tier.

    Proves that running the real checkout subscription step over a cart line
    whose plan backs a paid MembershipTier creates an active CustomerSubscription
    (with its payment token) and — via the post_save signal — leaves the shopper
    an active member of that tier, sourced from the subscription and FK-linked
    back to it.
    """
    user = UserFactory()
    plan = SubscriptionPlanFactory()
    paid_tier = _paid_tier_for(plan)
    cart, _item, product = _subscription_cart(user, plan)
    order = OrderFactory(user=user)

    # No membership should exist before checkout.
    assert not Membership.objects.filter(customer=user).exists()

    created = CheckoutService._create_subscriptions(cart, order)

    # 1 + 2: checkout produced an active, tokenised subscription row.
    assert len(created) == 1
    subscription = CustomerSubscription.objects.get(originating_order=order)
    assert subscription.user == user
    assert subscription.product == product
    assert subscription.plan == plan
    assert subscription.status in {"active", "trial"}
    assert subscription.payment_token_id is not None

    # 3: the post_save signal reconciled the membership into an active grant.
    membership = Membership.objects.get(customer=user)
    assert membership.is_active_member
    assert membership.status == Membership.STATUS_ACTIVE
    assert membership.tier_id == paid_tier.id
    assert membership.source == Membership.SOURCE_SUBSCRIPTION
    assert membership.subscription_id == subscription.id


def test_tokenless_subscription_does_not_grant_membership():
    """Defence-in-depth guard (membership_service.py:62): an active subscription
    with no payment instrument on file must NOT confer paid benefits.

    ``CustomerSubscription.payment_token`` is a non-nullable PROTECT FK, so a
    tokenless row cannot be persisted and the guard is unreachable through the
    normal checkout path (which itself refuses a line with no token). It exists
    for a transient/in-memory subscription reaching 'active' without money ever
    being captured — exactly the instance the post_save receiver would hand the
    service — so we exercise it with such an instance and confirm the plan DOES
    map to a paid tier (proving the missing token is the sole reason no grant is
    made).
    """
    from membership.services.membership_service import (
        sync_membership_from_subscription,
        tier_for_subscription,
    )

    user = UserFactory()
    plan = SubscriptionPlanFactory()
    paid_tier = _paid_tier_for(plan)

    # Active, tier-resolving, but tokenless — the only thing missing is money.
    tokenless = CustomerSubscription(user=user, plan=plan, status="active", payment_token=None)
    assert tier_for_subscription(tokenless) == paid_tier
    assert tokenless.payment_token_id is None

    sync_membership_from_subscription(tokenless)

    # The guard returned early: no active membership was granted.
    assert not Membership.objects.filter(customer=user, status=Membership.STATUS_ACTIVE).exists()
