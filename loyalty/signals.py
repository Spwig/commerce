"""
Loyalty Program Signal Handlers

Listens to order and user events to automatically award loyalty points.
"""

import logging

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from loyalty.models import LoyaltyMember
from loyalty.services.badge_awarding_service import BadgeAwardingService
from loyalty.services.points_engine import points_engine
from orders.models import Order, OrderPlacement
from orders.services.placement import order_placed

User = get_user_model()
logger = logging.getLogger(__name__)
badge_service = BadgeAwardingService()


@receiver(post_save, sender=Order)
def award_points_when_order_is_paid(sender, instance, created, raw=False, **kwargs):
    """
    Award an order's points when it becomes paid in full, once that is committed.

    Not when it is placed or accepted, and not while it is part paid: till sales and orders
    left part paid used to earn on money nobody had paid. After the commit, so that the
    order's lines exist (the till writes them after the order) and a payment that is rolled
    back earns nothing. The points engine makes sure that an order earns only once.
    """
    if raw or instance.payment_status != "paid" or not instance.user_id:
        return
    if not created and getattr(instance, "_payment_status_before_save", None) == "paid":
        return

    order_pk = instance.pk
    transaction.on_commit(lambda: _award_points_for_paid_order(order_pk))


def _award_points_for_paid_order(order_pk):
    """Award the points of a paid order. Never raises: the payment is committed already."""
    from loyalty.services import award_order_points

    try:
        order = Order.objects.get(pk=order_pk)
        earned = award_order_points(order)
        if earned:
            logger.info(f"Order {order.order_number} earned {earned.points} points")
    except Exception:
        logger.exception(f"Error awarding points for order {order_pk}")


@receiver(post_save, sender=Order)
def check_badges_on_order(sender, instance, created, **kwargs):
    """Check the order badges of a customer whose order is being processed or delivered."""
    order = instance

    if order.status not in ["processing", "delivered"]:
        return

    # Guest orders have no user
    if not order.user:
        return

    try:
        member = LoyaltyMember.objects.get(customer=order.user, is_active=True)
    except LoyaltyMember.DoesNotExist:
        logger.debug(f"User {order.user.id} is not a loyalty member")
        return

    try:
        criteria_to_check = [
            "first_purchase",
            "order_count",
            "total_spend",
            "early_morning_orders",
            "late_night_orders",
            "weekend_orders",
            "quick_return",
            "single_order_value",
            "items_per_order",
            "orders_per_month",
        ]
        newly_awarded = badge_service.check_and_award_badges(member, criteria_to_check)
        if newly_awarded:
            logger.info(
                f"Auto-awarded {len(newly_awarded)} badges to member {member.id} after order"
            )
    except Exception as e:
        logger.error(f"Error checking badges for order {order.order_number}: {e}", exc_info=True)


@receiver(pre_save, sender=Order)
def revoke_points_on_cancellation(sender, instance, **kwargs):
    """
    Revoke loyalty points when an order is cancelled or refunded.
    """
    if not instance.pk:
        return  # New order, nothing to revoke

    try:
        old_order = Order.objects.get(pk=instance.pk)
    except Order.DoesNotExist:
        return

    # Check if status changed to cancelled or refunded
    # Watch BOTH status and payment_status.
    #
    # RefundService writes only payment_status (refunded / partially_refunded)
    # and never touches status, so gating on status alone meant a refunded order
    # clawed back nothing — the customer kept every point earned on money that
    # was given back.
    status_changed = old_order.status != instance.status
    payment_changed = old_order.payment_status != instance.payment_status
    if not (status_changed or payment_changed):
        return

    # Claw back only on a FULL refund or cancellation, not a partial refund.
    #
    # create_reversal reverses the whole earn transaction and refuses a second
    # reversal, so firing it on "partially_refunded" reverses ALL the points for
    # even a $0.01 refund. Proper proration would need cumulative partial
    # reversals in the ledger service — deferred. Until then, a partial refund
    # leaves the points in place (a bounded under-claw, customer-favourable),
    # and the full clawback still fires if the order later becomes fully
    # refunded.
    is_reversal = instance.status in ["cancelled", "refunded"] or (
        instance.payment_status == "refunded"
    )
    if not is_reversal:
        return

    # Check if customer is a loyalty member
    try:
        member = LoyaltyMember.objects.get(customer=instance.user, is_active=True)
    except LoyaltyMember.DoesNotExist:
        return

    # Find original earn transaction
    from loyalty.models import LoyaltyTransaction

    original_txn = LoyaltyTransaction.objects.filter(
        member=member,
        related_object_type="order",
        related_object_id=str(instance.id),
        transaction_type=LoyaltyTransaction.TYPE_EARN,
    ).first()

    if not original_txn:
        logger.debug(f"No points transaction found for order {instance.order_number}")
        return

    # Check if already revoked
    existing_revoke = LoyaltyTransaction.objects.filter(
        reversal_of=original_txn,
    ).exists()

    if existing_revoke:
        logger.debug(f"Points already revoked for order {instance.order_number}")
        return

    # Create reversal transaction
    try:
        from loyalty.services.ledger_service import ledger_service

        ledger_service.create_reversal(
            original_transaction=original_txn,
            reason=f"Order {instance.order_number} {instance.status}",
            admin_user=None,
        )
        logger.info(f"Revoked {original_txn.points} points for order {instance.order_number}")
    except Exception as e:
        logger.error(f"Error revoking points for order {instance.order_number}: {e}", exc_info=True)


@receiver(post_save, sender=User)
def create_loyalty_member_on_signup(sender, instance, created, **kwargs):
    """
    Automatically enroll new users in loyalty program and award signup bonus.
    """
    if not created:
        return  # Only for new users

    user = instance

    # Skip staff/superuser accounts
    if user.is_staff or user.is_superuser:
        return

    # Create loyalty member
    try:
        member, member_created = LoyaltyMember.objects.get_or_create(
            customer=user, defaults={"is_active": True}
        )

        if member_created:
            logger.info(f"Created loyalty member for user {user.id}")

            # Award signup bonus
            try:
                bonus = points_engine.award_action_points(
                    member=member,
                    action_type="signup",
                    metadata={
                        "description": "Welcome to our loyalty program!",
                        "object_type": "user",
                        "object_id": str(user.id),
                    },
                )
                if bonus:
                    logger.info(f"Awarded signup bonus of {bonus.points} points to user {user.id}")
            except Exception as e:
                logger.error(f"Error awarding signup bonus for user {user.id}: {e}", exc_info=True)

            # Check and award program join badges
            try:
                newly_awarded = badge_service.check_and_award_badges(member, ["program_join"])
                if newly_awarded:
                    logger.info(
                        f"Auto-awarded {len(newly_awarded)} signup badges to member {member.id}"
                    )
            except Exception as e:
                logger.error(
                    f"Error checking badges for new member {member.id}: {e}", exc_info=True
                )

    except Exception as e:
        logger.error(f"Error creating loyalty member for user {user.id}: {e}", exc_info=True)


# ============================================================================
# CAMPAIGN TRIGGER HANDLERS
# ============================================================================


@receiver(order_placed, dispatch_uid="loyalty_campaigns_order_placed")
def trigger_campaigns_on_order_placed(sender, order, **kwargs):
    """Trigger order_placed campaigns, once for each order."""
    from loyalty.models import LoyaltyCampaign

    _trigger_order_campaigns(LoyaltyCampaign.EVENT_ORDER_PLACED, order)


@receiver(pre_save, sender=Order)
def remember_order_status(sender, instance, **kwargs):
    """
    Remember the saved status and payment status of an order.

    So that only a change of status triggers campaigns, and only becoming paid earns points.
    """
    saved = (
        Order.objects.filter(pk=instance.pk).values_list("status", "payment_status").first()
        if instance.pk
        else None
    )
    instance._status_before_save, instance._payment_status_before_save = saved or (None, None)


@receiver(post_save, sender=Order)
def trigger_campaigns_on_order_status(sender, instance, created, **kwargs):
    """
    Trigger order_cancelled and order_refunded campaigns when an order gets that status.

    An order that was never placed is an attempt to pay that the customer gave up or
    replaced. They did not order anything, so nothing is cancelled for them either.
    """
    from loyalty.models import LoyaltyCampaign

    events = {
        "cancelled": LoyaltyCampaign.EVENT_ORDER_CANCELLED,
        "refunded": LoyaltyCampaign.EVENT_ORDER_REFUNDED,
    }
    if created or instance.status not in events:
        return
    if instance._status_before_save == instance.status:
        return
    if not OrderPlacement.objects.filter(order=instance).exists():
        return
    _trigger_order_campaigns(events[instance.status], instance)


def _trigger_order_campaigns(event, order):
    """Trigger the campaigns of an event for the customer of an order."""
    from loyalty.services.campaign_orchestrator import CampaignOrchestrator

    # Guest orders have no user - skip campaign triggers
    if not order.user:
        logger.debug(f"Order {order.order_number} is a guest order, skipping campaigns")
        return

    # Get loyalty member
    try:
        member = LoyaltyMember.objects.select_related("customer", "balance", "current_tier").get(
            customer=order.user, is_active=True
        )
    except LoyaltyMember.DoesNotExist:
        logger.debug(f"User {order.user.id} is not a loyalty member")
        return

    orchestrator = CampaignOrchestrator()

    # Build context
    context = {
        "order_id": order.id,
        "order_number": order.order_number,
        "order_total": float(order.total_amount.amount),
        "order_count": Order.objects.filter(user=order.user, status="completed").count(),
    }

    # Add order items context
    try:
        items = order.items.select_related("product", "product__category")
        context["product_ids"] = list(items.values_list("product_id", flat=True))
        context["category_ids"] = list(
            items.filter(product__category__isnull=False)
            .values_list("product__category_id", flat=True)
            .distinct()
        )
    except Exception as e:
        logger.warning(f"Could not extract order items data: {e}")

    # Trigger campaigns
    try:
        result = orchestrator.trigger_event(event, member, context)
        logger.info(
            f"Triggered {result['triggered']} campaigns for event '{event}' on order {order.order_number}"
        )
    except Exception as e:
        logger.error(
            f"Error triggering campaigns for order {order.order_number}: {e}", exc_info=True
        )


@receiver(post_save, sender=User)
def trigger_campaigns_on_signup(sender, instance, created, **kwargs):
    """
    Trigger customer_signup campaigns when new user is created.
    """
    if not created:
        return

    from loyalty.models import LoyaltyCampaign
    from loyalty.services.campaign_orchestrator import CampaignOrchestrator

    user = instance

    # Skip staff/superuser accounts
    if user.is_staff or user.is_superuser:
        return

    # Get loyalty member (should be created by create_loyalty_member_on_signup)
    try:
        member = LoyaltyMember.objects.select_related("customer", "balance").get(
            customer=user, is_active=True
        )
    except LoyaltyMember.DoesNotExist:
        logger.debug(f"User {user.id} is not yet a loyalty member")
        return

    orchestrator = CampaignOrchestrator()

    context = {
        "user_id": user.id,
        "username": user.username,
        "email": user.email,
    }

    try:
        result = orchestrator.trigger_event(LoyaltyCampaign.EVENT_CUSTOMER_SIGNUP, member, context)
        logger.info(f"Triggered {result['triggered']} customer_signup campaigns for user {user.id}")
    except Exception as e:
        logger.error(f"Error triggering signup campaigns for user {user.id}: {e}", exc_info=True)


@receiver(post_save, sender="loyalty.LoyaltyMember")
def trigger_campaigns_on_tier_change(sender, instance, created, **kwargs):
    """
    Trigger tier promotion/demotion campaigns when member's tier changes.
    """
    if created:
        return  # New member, not a tier change

    from loyalty.models import LoyaltyCampaign
    from loyalty.services.campaign_orchestrator import CampaignOrchestrator

    member = instance

    # Check if tier actually changed
    if not hasattr(member, "_old_tier_id"):
        # Store current tier for next save
        try:
            current_member = LoyaltyMember.objects.get(pk=member.pk)
            member._old_tier_id = current_member.current_tier_id
        except LoyaltyMember.DoesNotExist:
            pass
        return

    old_tier_id = getattr(member, "_old_tier_id", None)
    new_tier_id = member.current_tier_id

    if old_tier_id == new_tier_id:
        return  # Tier didn't change

    # Determine if promotion or demotion
    from loyalty.models import LoyaltyTier

    try:
        old_tier = LoyaltyTier.objects.get(id=old_tier_id) if old_tier_id else None
        new_tier = member.current_tier

        # Lower rank = higher tier
        if old_tier and new_tier:
            if new_tier.rank < old_tier.rank:
                event = LoyaltyCampaign.EVENT_TIER_PROMOTED
            else:
                event = LoyaltyCampaign.EVENT_TIER_DEMOTED
        elif new_tier and not old_tier:
            event = LoyaltyCampaign.EVENT_TIER_PROMOTED
        else:
            return  # No tier to no tier, or new tier removed

        orchestrator = CampaignOrchestrator()

        context = {
            "old_tier_id": old_tier_id,
            "old_tier_name": old_tier.name if old_tier else None,
            "new_tier_id": new_tier_id,
            "new_tier_name": new_tier.name if new_tier else None,
        }

        result = orchestrator.trigger_event(event, member, context)
        logger.info(f"Triggered {result['triggered']} {event} campaigns for member {member.id}")

    except Exception as e:
        logger.error(
            f"Error triggering tier change campaigns for member {member.id}: {e}", exc_info=True
        )


# Store tier ID before save for tier change detection
@receiver(pre_save, sender="loyalty.LoyaltyMember")
def store_previous_tier(sender, instance, **kwargs):
    """Store previous tier ID for comparison after save"""
    if instance.pk:
        try:
            old_member = LoyaltyMember.objects.get(pk=instance.pk)
            instance._old_tier_id = old_member.current_tier_id
        except LoyaltyMember.DoesNotExist:
            pass


# ============================================================================
# BADGE AWARDING TRIGGERS
# ============================================================================


@receiver(post_save, sender="catalog.ProductReview")
def check_review_badges(sender, instance, created, **kwargs):
    """
    Check and award review-based badges when a review is created or approved.
    """
    review = instance

    # Only check when review is approved
    if not review.is_approved:
        return

    # Get loyalty member
    try:
        member = LoyaltyMember.objects.get(customer=review.user, is_active=True)
    except LoyaltyMember.DoesNotExist:
        logger.debug(f"User {review.user.id} is not a loyalty member")
        return

    # Check and award eligible review badges
    try:
        criteria_to_check = ["review_count"]
        newly_awarded = badge_service.check_and_award_badges(member, criteria_to_check)
        if newly_awarded:
            logger.info(f"Auto-awarded {len(newly_awarded)} review badges to member {member.id}")
    except Exception as e:
        logger.error(f"Error checking review badges for member {member.id}: {e}", exc_info=True)


@receiver(post_save, sender="cart.WishlistItem")
def check_wishlist_badges(sender, instance, created, **kwargs):
    """
    Check and award wishlist-based badges when items are added to wishlist.
    """
    wishlist_item = instance

    # Only check on creation
    if not created:
        return

    # Get user from wishlist
    user = wishlist_item.wishlist.user

    # Get loyalty member
    try:
        member = LoyaltyMember.objects.get(customer=user, is_active=True)
    except LoyaltyMember.DoesNotExist:
        logger.debug(f"User {user.id} is not a loyalty member")
        return

    # Check and award eligible wishlist badges
    try:
        criteria_to_check = ["wishlist_items"]
        newly_awarded = badge_service.check_and_award_badges(member, criteria_to_check)
        if newly_awarded:
            logger.info(f"Auto-awarded {len(newly_awarded)} wishlist badges to member {member.id}")
    except Exception as e:
        logger.error(f"Error checking wishlist badges for member {member.id}: {e}", exc_info=True)
