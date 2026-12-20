"""
Starting the subscriptions that a customer has ordered.

They are noted on the order when it is placed, and start when it is paid: by an online
payment, a gift card that covers everything, or staff who record a bank transfer. Not
before, because anyone can place an order and never pay for it. The cart does not matter
any more by then. It may have changed, or be gone.
"""

import logging
from collections import Counter

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.translation import gettext as _

logger = logging.getLogger(__name__)

# Where an order's metadata lists its subscriptions
ORDERED = "ordered_subscriptions"

# The trial days each one gets. Noted since 1.9.2: an order noted before charged a full
# cycle at checkout for every subscription, trial or not, so those start without a trial.
TRIAL_DAYS = "trial_days"

_FIELDS = (
    "product_id",
    "variant_id",
    "subscription_plan_id",
    "pricing_tier_id",
    "payment_token_id",
)


class SubscriptionNotStarted(Exception):
    """A paid subscription could not be started. Says why, for staff."""


def record_subscriptions(order, cart) -> None:
    """Note on an unpaid order which subscriptions of ``cart`` it is for.

    With each, the trial days it gets: those of its plan when the order charges the
    trial price for it, none when it charges a full cycle (subscriptions.trials).
    """
    from subscriptions.trials import checkout_trial_days

    ordered = Counter()
    for line in cart.items.filter(is_subscription=True).order_by("pk"):
        ids = tuple(getattr(line, field) for field in _FIELDS) + (checkout_trial_days(line),)
        ordered[tuple(i if i is None or isinstance(i, int) else str(i) for i in ids)] += (
            line.quantity
        )
    if not ordered and ORDERED not in (order.metadata or {}):
        return
    _save(
        order,
        [
            {**dict(zip((*_FIELDS, TRIAL_DAYS), ids, strict=True)), "quantity": quantity}
            for ids, quantity in ordered.items()
        ],
    )


def _save(order, subscriptions: list[dict]) -> None:
    """Change the note, in the database and in the caller's copy, and nothing else."""
    from orders.models import Order

    with transaction.atomic():
        current = Order.objects.select_for_update().only("metadata").get(pk=order.pk)
        metadata = {**(current.metadata or {}), ORDERED: subscriptions}
        Order.objects.filter(pk=order.pk).update(metadata=metadata)
    order.metadata = {**(order.metadata or {}), ORDERED: subscriptions}


def _waiting(order) -> list[dict]:
    """Return the subscriptions of an order that nobody has tried to start."""
    return [s for s in (order.metadata or {}).get(ORDERED, []) if "result" not in s]


@receiver(post_save, sender="orders.Order", dispatch_uid="subscriptions_start_when_paid")
def start_subscriptions_when_paid(sender, instance, raw=False, **kwargs):
    """Start an order's subscriptions as soon as it is paid, whoever records that."""
    if raw or instance.payment_status != "paid" or not _waiting(instance):
        return
    try:
        start_subscriptions(instance)
    except Exception:
        # The order stays paid
        logger.exception(f"Could not start the subscriptions of order {instance.order_number}")


@transaction.atomic
def start_subscriptions(order) -> None:
    """
    Start the subscriptions of an order that is paid and not cancelled. Each of them once.

    One that cannot be started, for instance because the customer has deleted the saved
    card, does not stop the others. Staff get a note about it.
    """
    from orders.models import Order, OrderNote

    current = Order.objects.select_for_update().get(pk=order.pk)
    if current.payment_status != "paid" or current.status == "cancelled":
        return
    for subscription in _waiting(current):
        try:
            with transaction.atomic():
                subscription["result"] = _start(current, subscription)
        except Exception as e:
            logger.critical(
                f"Order {current.order_number}: subscription not started: {e}", exc_info=True
            )
            subscription["result"] = "failed"
            reason = str(e) if isinstance(e, SubscriptionNotStarted) else _("Unexpected error")
            OrderNote.objects.create(
                order=current,
                note=_(
                    "The subscription for %(product)s is paid, but could not be started: "
                    "%(reason)s. Contact the customer, or refund it."
                )
                % {"product": _product_name(current, subscription), "reason": reason},
            )
    _save(order, current.metadata.get(ORDERED, []))


def _product_name(order, subscription: dict) -> str:
    item = order.items.filter(product=subscription["product_id"]).first()
    return item.product_name if item else str(subscription["product_id"])


def _start(order, subscription: dict) -> str:
    """Start one subscription and return its ID."""
    from cart.models import CartItem
    from subscriptions.models import PaymentToken

    token = PaymentToken.objects.filter(pk=subscription["payment_token_id"]).first()
    if token is None or not token.is_active:
        raise SubscriptionNotStarted(_("the customer's saved payment method is gone"))
    line = CartItem(
        is_subscription=True,
        quantity=subscription["quantity"],
        **{field: subscription[field] for field in _FIELDS},
    )
    return start_subscription(order, line, token, trial_days=subscription.get(TRIAL_DAYS) or 0)


def start_subscription(order, line, token, *, trial_days: int) -> str:
    """
    Start the subscription that a cart line asks for, and return its ID.

    ``trial_days`` is the trial the order paid for: the plan's when it charged the trial
    price, 0 when it charged a full cycle (then nothing is due until that period ends).

    Raises:
        SubscriptionNotStarted: If its plan is incomplete
    """
    from subscriptions.manager import SubscriptionManager

    if not line.subscription_plan or not token:
        raise SubscriptionNotStarted(_("the plan or the payment method is missing"))
    pricing_tier = line.pricing_tier or line.subscription_plan.get_default_tier()
    if not pricing_tier:
        raise SubscriptionNotStarted(_("its plan has no prices"))
    subscription = SubscriptionManager(token.provider_account).create_subscription(
        user=order.user,
        plan=line.subscription_plan,
        pricing_tier=pricing_tier,
        payment_token=token,
        product=line.product,
        variant=line.variant,
        quantity=line.quantity,
        trial_override_days=trial_days,
        originating_order=order,
    )
    logger.info(
        f"Created subscription {subscription.subscription_id} for order {order.order_number}"
    )
    return str(subscription.subscription_id)
