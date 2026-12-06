"""
Membership signal handlers.

Keeps paid-membership grants in step with their subscription without polling:
every ``CustomerSubscription`` save reconciles the linked membership (grant on
active/trial, expire on cancel/expire). Reconciling on ``post_save`` — rather
than on the subscription *event* signal alone — catches immediate customer/admin
cancels, which set the status directly without emitting an event.
"""

import logging

from django.db.models.signals import post_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)


@receiver(post_save, sender="subscriptions.CustomerSubscription")
def _sync_membership_on_subscription_save(sender, instance, **kwargs):
    """Reconcile the customer's membership grant with the subscription's status."""
    from membership.services.membership_service import sync_membership_from_subscription

    try:
        sync_membership_from_subscription(instance)
    except Exception:  # pragma: no cover - sync must never break a subscription save
        logger.exception(
            "Failed to sync membership from subscription %s", getattr(instance, "pk", "?")
        )
