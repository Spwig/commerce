"""
What was paid for an order, what was paid back, and what is left.

Refunds are made in the admin, in the merchant app, at the till and in the dashboards of payment
providers. They leave different records: money that went through a provider, a gift card or store
credit is a ``PaymentTransaction``, and what a cashier hands out is only a ``Refund``. Every refund
asks here how much is left, so that none of them forgets the others.
"""

import logging
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal

from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from djmoney.money import Money

from orders.models import Order

logger = logging.getLogger(__name__)

ZERO = Decimal("0")
PAID_STATUSES = ("paid", "partially_refunded", "refunded")


class RefundInProgress(Exception):
    """Someone is refunding this order at the moment."""

    def __str__(self):
        return str(_("This order is being refunded at the moment."))


@dataclass(frozen=True)
class RefundTotals:
    """Amounts in the currency of the order."""

    paid: Decimal
    refunded: Decimal
    # Sent to a payment provider that has not confirmed it yet
    waiting: Decimal = ZERO

    @property
    def left(self) -> Decimal:
        """What can still be refunded."""
        return max(self.paid - self.refunded - self.waiting, ZERO)


def refund_totals(order) -> RefundTotals:
    """
    Add up what was paid for an order and what was paid back, however that was done.

    Call it with the order locked (see ``lock_for_refund``) before money is paid back.
    """
    from payment_providers.models import PaymentTransaction

    rows = list(PaymentTransaction.objects.filter(order=order))
    refunds = [row for row in rows if row.transaction_type == "refund"]
    completed = [row for row in refunds if row.status == "completed"]
    captured = _add_up(
        row
        for row in rows
        if row.transaction_type in ("charge", "capture") and row.status == "completed"
    )
    # The amount on the order can be too high, but nobody pays more than the total. Only the
    # payments themselves can prove that.
    most = max(order.total_amount.amount, captured)
    paid = min(max(order.amount_paid.amount, captured), most)
    payments = [row for row in rows if row.transaction_type != "refund"]
    if not paid and order.payment_status in PAID_STATUSES and not payments:
        # Imported orders, and those of old versions, do not say how much was paid
        paid = order.total_amount.amount
    recorded = _add_up(completed) + sum(
        (max(refund.total_amount.amount, ZERO) for refund in _handed_out(order, completed)), ZERO
    )
    # Old versions wrote only the total on the order when the merchant app refunded it
    return RefundTotals(
        paid=paid,
        refunded=max(recorded, order.amount_refunded.amount),
        waiting=_add_up(row for row in refunds if row.status == "pending"),
    )


def _add_up(transactions) -> Decimal:
    """Add up payment transactions in the currency of their order."""
    return sum((_in_order_currency(row) for row in transactions), ZERO)


def _in_order_currency(transaction) -> Decimal:
    if transaction.settlement_amount is not None:
        return transaction.settlement_amount.amount
    return transaction.amount.amount


def transactions_of(refund):
    """Return the payment transactions that paid out a refund."""
    from payment_providers.models import PaymentTransaction

    return PaymentTransaction.objects.filter(
        order=refund.order_id, transaction_type="refund", transaction_id__endswith=f":{refund.pk}"
    )


def _handed_out(order, transactions) -> list:
    """
    Return the completed refunds that no payment transaction stands for.

    The till makes them, and staff who record a refund that they have paid themselves. Both leave
    ``completed_at`` empty.

    Args:
        order: The order
        transactions: Its completed refund transactions
    """
    ids = [row.transaction_id for row in transactions]
    # Before 1.9.1, transactions of the till did not say to which refund they belong
    unnamed = any(id.startswith("rfnd_") for id in ids)
    handed_out = []
    for refund in order.refunds.filter(status="completed", completed_at=None).exclude(
        refund_method__startswith="provider_"
    ):
        by_transaction = any(id.endswith(f":{refund.pk}") for id in ids) or (
            unnamed and refund.refund_method == "terminal_card"
        )
        if not by_transaction:
            handed_out.append(refund)
    return handed_out


def lock_for_refund(order_id) -> Order:
    """
    Lock an order for a refund, and return it as it is now.

    The payments come first, as everywhere: a message from a payment provider locks its payment
    and then the order. Lock items and stock after this.
    """
    from payment_providers.models import PaymentTransaction

    payments = PaymentTransaction.objects.select_for_update().filter(order=order_id)
    list(payments.order_by("pk").values_list("pk", flat=True))
    return Order.objects.select_for_update().get(pk=order_id)


def record_refunded(order, refunded: Decimal) -> bool:
    """
    Write on a locked order how much of it was paid back in total.

    Returns:
        Whether nothing is left to pay back
    """
    paid = refund_totals(order).paid
    order.amount_refunded = Money(refunded, order.total_amount.currency)
    if refunded:
        order.payment_status = "refunded" if refunded >= paid else "partially_refunded"
    order.save(
        update_fields=[
            "amount_refunded",
            "amount_refunded_currency",
            "payment_status",
            "updated_at",
        ]
    )
    return refunded >= paid


@transaction.atomic
def give_up(refund, problem) -> None:
    """
    Mark a refund as failed, unless it is paid or a provider may still have paid it.

    Raises:
        RefundUnclear: If that is so. The refund stays open.
    """
    from orders.services.tender_refund_allocator import RefundUnclear
    from payment_providers.services.refund_service import RefundService

    lock_for_refund(refund.order_id)
    refund.refresh_from_db()
    if refund.status == "completed":  # Staff have paid it themselves
        return
    waiting = transactions_of(refund).filter(status="pending").first()
    if waiting:
        raise RefundUnclear(RefundService.settle_message(waiting))
    refund.fail(notes=str(problem))


def finish_full_refund(order) -> None:
    """
    Close a locked order that was paid back in full before it was shipped.

    Nobody has to send it any more, and its goods can be sold again. Gift cards that were bought
    with it are not valid any more, unless they were used.
    """
    if order.payment_status != "refunded":
        return
    from catalog.services.gift_card_service import GiftCardService

    GiftCardService.process_gift_card_refund(order)
    waiting = order.status in ("pending", "processing") and order.channel != "pos"
    if waiting:
        order.status = "refunded"
        order.save(update_fields=["status", "updated_at"])


def is_refunding(order_id) -> bool:
    """Whether someone is refunding an order at the moment."""
    return cache.get(f"order-refund:{order_id}") is not None


@contextmanager
def refunding(order_id):
    """
    Refuse to refund an order while that is already being done, here or at a till.

    It covers the call to the payment provider too, which no database lock should wait for.

    Raises:
        RefundInProgress: If it is being done
    """
    # A provider can need minutes: Stripe's library waits 80 seconds, up to three times a call
    key, me = f"order-refund:{order_id}", uuid.uuid4().hex
    if not cache.add(key, me, timeout=900):
        raise RefundInProgress
    try:
        yield
    finally:
        try:
            if cache.get(key) == me:
                cache.delete(key)
        except Exception:  # The money is out, so this must not look like a failure
            logger.exception(f"Could not unlock the refunds of order {order_id}")


@transaction.atomic
def set_payment_status(order, status: str, **fields) -> bool:
    """
    Let staff say whether an order is paid.

    The order is read again before it is saved, so a refund or payment of this moment stays.

    Args:
        order: The order
        status: "paid", "unpaid" or "pending"
        fields: Other fields to set

    Returns:
        False if a part of the order was paid back. Its status is not changed then.
    """
    from payment_providers.models import PaymentTransaction

    totals = refund_totals(lock_for_refund(order.pk))
    if totals.refunded or totals.waiting:
        return False
    order.refresh_from_db()
    order.payment_status = status
    if status == "paid":
        # Gift cards and store credit that are held for the order are collected, and added to the
        # amount, when it is saved
        held = _add_up(
            PaymentTransaction.objects.filter(
                order=order,
                status="authorized",
                transaction_type="authorize",
                tender_type__in=PaymentTransaction.INTERNAL_TENDERS,
            )
        )
        rest = max(order.total_amount.amount - held, ZERO)
        order.paid_at = timezone.now()
        order.amount_paid = Money(rest, order.total_amount.currency)
    elif status == "unpaid":
        # An order can't read "unpaid" while the paid amount is still the total
        order.paid_at, order.amount_paid = None, Money(0, order.total_amount.currency)
    for name, value in fields.items():
        setattr(order, name, value)
    order.save()
    return True


def why_not_record(refund, order) -> str:
    """Return why staff cannot record that they have paid a refund themselves, or nothing."""
    saved = type(refund).objects.filter(pk=refund.pk).first()
    if saved and saved.status == "completed":
        return _("This refund is paid, so it can't be changed.")
    if saved and transactions_of(saved).filter(status__in=("pending", "completed")).exists():
        return _("The payment provider was asked to pay this. Finish it in the list of refunds.")
    if refund.total_amount.amount <= 0:
        return _("The amount must be more than zero.")
    if refund.total_amount.currency != order.total_amount.currency:
        return _("Enter the amount in the currency of the order, %(currency)s.") % {
            "currency": order.total_amount.currency
        }
    left = refund_totals(order).left
    if refund.total_amount.amount > left:
        return _("Only %(left)s of this order is left to refund.") % {"left": left}
    return ""


def record_paid_elsewhere(refund) -> None:
    """
    Save a refund that staff have paid themselves, for example on a card terminal.

    Raises:
        RefundInProgress: If Spwig is paying it, or another refund of the order
        ValueError: If it cannot be recorded
    """
    with refunding(refund.order_id), transaction.atomic():
        _record_paid_elsewhere(refund)


def is_paid(refund_id) -> bool:
    """Whether a refund is paid, so that no provider may be asked for it. Lock its order first."""
    from orders.models import Refund

    return Refund.objects.filter(pk=refund_id, status="completed").exists()


def _record_paid_elsewhere(refund) -> None:
    order = lock_for_refund(refund.order_id)
    problem = why_not_record(refund, order)
    if problem:
        raise ValueError(problem)
    before = refund_totals(order)
    refund.status = "completed"
    refund.processed_at = timezone.now()
    refund.save()
    record_refunded(order, before.refunded + refund.total_amount.amount)
    refund.tell_customer([])
    finish_full_refund(order)


def settle_refund(refund, paid: bool, user) -> None:
    """
    Finish a refund whose provider did not answer, with what staff saw in its dashboard.

    Args:
        refund: The refund
        paid: Whether the provider has paid it
        user: Who says so
    """
    from orders.models import OrderNote
    from payment_providers.services.refund_service import RefundService

    with refunding(refund.order_id):
        for waiting in transactions_of(refund).filter(status="pending"):
            answer = {"success": paid, "message": "Settled by staff"}
            RefundService.record_answer(waiting, answer, by_staff=True)
            said = _("has paid back %(amount)s") if paid else _("has not paid back %(amount)s")
            OrderNote.objects.create(
                order=refund.order,
                author=user,
                note=_("Confirmed: the payment provider %(said)s")
                % {"said": said % {"amount": waiting.amount}},
                is_customer_note=False,
            )
        if not paid and transactions_of(refund).filter(status="completed").exists():
            raise ValueError(_("A part of this refund is paid. Complete it instead."))
        if not paid:
            refund.refresh_from_db()
            refund.fail(notes=f"{user}: the payment provider has not paid")
    if paid:
        refund.execute()
