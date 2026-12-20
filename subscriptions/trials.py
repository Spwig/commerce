"""
Trials bought through checkout.

A plan with a trial period costs its trial price at checkout: nothing, unless the plan
sets a reduced trial price. The saved card is charged the first full cycle when the
trial ends, by the billing engine, and not before.

Up to 1.9.1 checkout charged a full cycle for a trial plan and the engine charged it again
when the trial ended. What decides is what the order charged: a subscription line priced
at a full cycle starts without a trial (its first period is paid), one priced for the trial
starts in it. So no cart priced before an update, and no other path that prices a line,
can make the customer pay twice.

Each subscription on a plan with a trial period gets the trial. The store has no rule
limiting a customer to one trial per plan or tier.
"""

import logging
from decimal import Decimal

from djmoney.money import Money

logger = logging.getLogger(__name__)


def trial_days_for(plan) -> int:
    """Return the number of trial days a new subscription to ``plan`` gets (0 for none)."""
    days = getattr(plan, "trial_period_days", 0) or 0
    return days if days > 0 else 0


def trial_unit_price(plan, currency) -> Money:
    """Return what one unit of ``plan`` costs during its trial, in ``currency``.

    Nothing, unless the plan sets a reduced trial price. Raises if that price can't be
    converted to ``currency``.
    """
    currency = str(currency)
    price = plan.trial_price
    if price is None or price.amount is None or price.amount <= 0:
        return Money(Decimal("0.00"), currency)
    if str(price.currency) == currency:
        return Money(price.amount, currency)
    from exchange_rates.services.exchange_service import ExchangeRateService

    converted = ExchangeRateService().convert(price.amount, str(price.currency), currency)
    return Money(Decimal(converted).quantize(Decimal("0.01")), currency)


def checkout_unit_price(plan, cycle_unit_price: Money) -> Money:
    """Return what one unit of a subscription line costs at checkout.

    The trial price while the plan has a trial, never more than a full cycle; otherwise
    the full cycle (``cycle_unit_price``). A trial price that can't be converted to the
    cart's currency is not guessed: the line costs a full cycle, and the subscription
    then starts without a trial (see ``line_priced_for_trial``).
    """
    if not trial_days_for(plan):
        return cycle_unit_price
    try:
        trial = trial_unit_price(plan, cycle_unit_price.currency)
    except Exception:
        logger.warning(
            "Trial price of plan %s could not be converted to %s; charged as a full cycle",
            plan.pk,
            cycle_unit_price.currency,
            exc_info=True,
        )
        return cycle_unit_price
    return trial if trial.amount < cycle_unit_price.amount else cycle_unit_price


def line_priced_for_trial(line) -> bool:
    """Whether a subscription cart line is priced for its plan's trial.

    It is when its plan has a trial and the line costs no more than the trial price. A
    line priced at a full cycle (a cart priced before 1.9.2, for one) is not: its first
    period is paid at checkout and nothing is due until it ends.
    """
    plan = line.subscription_plan
    if plan is None or not trial_days_for(plan) or line.unit_price is None:
        return False
    try:
        trial = trial_unit_price(plan, line.unit_price.currency)
    except Exception:
        return False
    return line.unit_price.amount <= trial.amount


def checkout_trial_days(line) -> int:
    """Return the trial days a subscription started from cart ``line`` gets (0 for none)."""
    return trial_days_for(line.subscription_plan) if line_priced_for_trial(line) else 0


def recurring_unit_price(line) -> Money:
    """Return the price of one unit of a subscription line for each full billing cycle.

    The line's own price, unless it is priced for a trial: then the item's price for the
    customer, in the line's currency, less the tier's subscribe-and-save discount, as
    ``CartService.add_item`` prices a line without a trial.
    """
    if not line_priced_for_trial(line):
        return line.unit_price
    from membership.pricing import resolve_access_context

    currency = str(line.unit_price.currency)
    access = resolve_access_context(line.cart.user if line.cart_id else None)
    item = line.variant or line.product
    if currency != str(line.product.price.currency):
        price = item.get_member_price_in_currency(currency, access)
    else:
        price = item.get_member_price(access)
    cycle = cycle_unit_price(price, line.pricing_tier)
    return Money(cycle.amount.quantize(Decimal("0.01")), cycle.currency)


def cycle_unit_price(unit_price: Money, pricing_tier) -> Money:
    """Return one unit's price for a full billing cycle: ``unit_price`` less the
    pricing tier's subscribe-and-save discount."""
    if pricing_tier is None or not pricing_tier.discount_percentage:
        return unit_price
    multiplier = Decimal("1.00") - (pricing_tier.discount_percentage / Decimal("100"))
    return Money(unit_price.amount * multiplier, unit_price.currency)


# --- subscriptions charged at checkout for a trial (up to 1.9.1) --------------------------------

CHARGED_TWICE = "charged_twice"  # charged at checkout, and again when the trial ended
TRIAL_RUNNING = "trial_running"  # charged at checkout, the trial not over: due again at its end


def _checkout_line(order, subscription):
    """The order line the subscription was bought with, or None."""
    lines = list(
        order.items.filter(
            product_id=subscription.product_id,
            variant_id=subscription.variant_id,
            parent_bundle__isnull=True,
        ).order_by("pk")
    )
    same_quantity = [line for line in lines if line.quantity == subscription.quantity]
    return (same_quantity or lines or [None])[0]


def _priced_for_trial_at_checkout(order, subscription) -> bool:
    """Whether the order noted that it charged the trial price for this subscription."""
    from subscriptions.order_subscriptions import ORDERED, TRIAL_DAYS

    for noted in (order.metadata or {}).get(ORDERED, []):
        if noted.get("result") == str(subscription.subscription_id):
            return (noted.get(TRIAL_DAYS) or 0) > 0
    return False


def list_trials_charged_at_checkout() -> list[dict]:
    """List trial subscriptions whose checkout charged a full cycle. Changes nothing.

    Up to 1.9.1 checkout charged the first cycle of a plan with a trial, and billing charged
    it again when the trial ended. Each row is one subscription: ``state`` is
    CHARGED_TWICE once the trial-end charge went through, TRIAL_RUNNING while that charge
    is still to come. Orders refunded in full are left out.
    """
    from subscriptions.models import CustomerSubscription

    rows = []
    subscriptions = (
        CustomerSubscription.objects.filter(
            trial_end_date__isnull=False,
            originating_order__isnull=False,
            originating_order__payment_status__in=("paid", "partially_refunded"),
        )
        .select_related("user", "plan", "product", "originating_order")
        .order_by("created_at", "pk")
    )
    for subscription in subscriptions:
        order = subscription.originating_order
        if _priced_for_trial_at_checkout(order, subscription):
            continue  # since 1.9.2: the checkout charged the trial price only
        line = _checkout_line(order, subscription)
        if line is None or line.total_price is None or line.total_price.amount <= 0:
            continue
        again = (
            subscription.billing_logs.filter(status="successful")
            .select_related("order")
            .order_by("cycle_number", "billing_date")
            .first()
        )
        if again is not None:
            state = CHARGED_TWICE
        elif subscription.status == "trial" and subscription.cancellation_type == "none":
            state = TRIAL_RUNNING
        else:
            continue  # ended before its trial did: charged once
        rows.append(
            {
                "state": state,
                "subscription_id": str(subscription.subscription_id),
                "customer_email": subscription.user.email,
                "plan": subscription.plan.name,
                "product": line.product_name,
                "order_number": order.order_number,
                "order_payment_status": order.payment_status,
                "checkout_amount": line.total_price,
                "checkout_paid_at": order.paid_at or order.created_at,
                "trial_end": subscription.trial_end_date,
                "trial_end_amount": again.total_amount if again else None,
                "trial_end_charged_at": again.billing_date if again else None,
                "trial_end_order_number": (
                    again.order.order_number if again and again.order else ""
                ),
            }
        )
    return rows
