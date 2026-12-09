"""Gift card and store credit holds: what they were counted for, and when they end."""

from datetime import timedelta
from decimal import Decimal

from django.db.models import Exists, OuterRef, Q, Sum
from django.utils import timezone

from payment_providers.models import PaymentIntent, PaymentTransaction

# How long after it expires a payment in progress can still arrive (bank debits)
SLOWEST_PAYMENT = timedelta(days=14)


def live_holds(**filters):
    """Return the holds that still reserve money, narrowed by ``filters``."""
    return PaymentTransaction.objects.filter(
        transaction_type="authorize", status="authorized", **filters
    )


def abandoned_holds(tender_type: str, hold_minutes: int):
    """
    Return old holds of ``tender_type`` that reserve a customer's money for nothing.

    Before an order exists, that is every hold older than ``hold_minutes``. Once an
    order is waiting for an online payment, its holds count towards it until all of its
    payments are over: paying can take longer than that, and without the hold the order
    would come out part paid. An order without an online payment (cash, bank transfer)
    keeps its holds until it is paid or cancelled.
    """
    payments = PaymentIntent.objects.filter(order=OuterRef("order"))
    now = timezone.now()
    still_payable = payments.filter(
        Q(status__in=["processing", "authorized"], expires_at__gt=now - SLOWEST_PAYMENT)
        | (Q(expires_at__gt=now) & ~Q(status__in=["canceled", "failed"]))
    )
    return live_holds(
        tender_type=tender_type,
        created_at__lt=now - timedelta(minutes=hold_minutes),
    ).filter(
        Q(order__isnull=True)
        | (
            ~Q(order__payment_status="paid")
            & (Q(order__status="cancelled") | (Q(Exists(payments)) & ~Q(Exists(still_payable))))
        )
    )


def counted_tenders(intent) -> Decimal:
    """
    Return how much gift card and store credit a payment was reduced by.

    Payments started before this was recorded are worked out from their amount, as far
    as there have been holds on their order. The total alone does not say: it can differ
    from the amount for other reasons.
    """
    recorded = (intent.metadata or {}).get("tendered_amount")
    if recorded is not None:
        return Decimal(str(recorded))
    holds = PaymentTransaction.objects.filter(
        order_id=intent.order_id, transaction_type="authorize"
    ).aggregate(total=Sum("settlement_amount"))["total"] or Decimal("0")
    deducted = (intent.order.total_amount - intent.amount).amount
    return min(max(deducted, Decimal("0")), holds)


def detach_holds(holds) -> None:
    """Take ``holds`` off their orders, whose payments keep what they were counted for."""
    order_ids = set(holds.values_list("order_id", flat=True))
    for intent in PaymentIntent.objects.filter(order_id__in=order_ids).select_related("order"):
        if "tendered_amount" not in (intent.metadata or {}):
            intent.merge_metadata(tendered_amount=str(counted_tenders(intent)))
    holds.update(order=None)


def release_holds_of_order(order) -> None:
    """
    Give up an order's holds, for instance because it was cancelled.

    A checkout that is still open gets them back, so that the customer can go on with
    the same gift card. Others are released.
    """
    holds = live_holds(order=order)
    holds.filter(checkout_session__isnull=True).update(status="voided")
    detach_holds(holds)
