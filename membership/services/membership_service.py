"""
Membership ↔ subscription lifecycle sync and self-serve enrolment.

Paid membership tiers are sold as subscriptions (``MembershipTier.is_paid`` +
``subscription_plan``). Rather than poll, membership status is kept in step with
the subscription by reconciling on every subscription save (see
``membership.signals``): an active/trial subscription that has been paid for grants
the tier; a cancelled/expired one expires the grant. Access is always *derived* from the
grant, so this only persists status — reads never trust a flag.
"""

import logging

from membership.models import Membership, MembershipTier
from membership.services.grant_service import GrantService

logger = logging.getLogger(__name__)

# CustomerSubscription.status values that mean the membership should be active.
_ACTIVE_SUB_STATUSES = frozenset({"active", "trial"})
# ...and those that mean it should be revoked. ``paused`` revokes too: benefits
# track billing, so a paused (non-billing) subscription loses member access until
# it resumes (resume → active → re-granted). ``past_due`` is intentionally NOT
# here — it's the dunning grace window while retries run.
_ENDED_SUB_STATUSES = frozenset({"canceled", "expired", "paused"})


def tier_for_subscription(subscription):
    """The paid MembershipTier a subscription grants, or None.

    Resolves via the subscription's plan — a tier whose ``subscription_plan`` is
    this plan. Only enabled, paid tiers qualify; highest rank wins if several
    share a plan.
    """
    plan = getattr(subscription, "plan", None)
    if plan is None:
        return None
    return (
        MembershipTier.objects.filter(subscription_plan=plan, is_paid=True, is_enabled=True)
        .order_by("-rank")
        .first()
    )


def sync_membership_from_subscription(subscription):
    """Reconcile the customer's membership grant with a subscription's status.

    Idempotent: an active subscription whose grant is already active is a no-op
    (so repeated billing-cycle saves don't churn audit entries). Only acts when
    the subscription's plan maps to a paid tier, and only grants once the
    subscription has a payment on record (``has_recorded_payment``).
    """
    tier = tier_for_subscription(subscription)
    if tier is None:
        return
    user = subscription.user
    status = subscription.status

    if status in _ACTIVE_SUB_STATUSES:
        existing = Membership.objects.filter(customer=user).first()
        if (
            existing is not None
            and existing.is_active_member
            and existing.subscription_id == subscription.id
            and existing.tier_id == tier.id
        ):
            return  # already in sync
        # Paid benefits only once money has been taken: a paid order, a charged billing
        # cycle or a payment the provider confirmed. A status alone proves nothing: up to
        # 1.9.1 a customer could create an active subscription without paying. Only new
        # grants wait for it; a grant already made is left alone.
        if not subscription.has_recorded_payment():
            logger.info(
                "Subscription %s has no payment on record; membership not granted yet",
                getattr(subscription, "pk", None),
            )
            return
        GrantService.convert_customer(
            user, tier, source=Membership.SOURCE_SUBSCRIPTION, subscription=subscription
        )
    elif status in _ENDED_SUB_STATUSES:
        membership = Membership.objects.filter(customer=user, subscription=subscription).first()
        if membership is not None and membership.status == Membership.STATUS_ACTIVE:
            GrantService.expire(membership)


def enroll_free(user, tier, *, source=Membership.SOURCE_SELF_SERVE, actor=None, request=None):
    """Self-serve enrolment into a FREE, open-join tier — activates immediately.

    Paid tiers enrol by subscribing; approval-gated tiers go through a request
    (RequestService), so both are refused here.
    """
    if tier.is_paid:
        raise ValueError("enroll_free cannot be used for a paid tier; subscribe instead.")
    if getattr(tier, "requires_approval", False):
        raise ValueError("This tier requires approval; submit a request instead.")
    return GrantService.convert_customer(user, tier, source=source, actor=actor, request=request)
