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


def lock_what_holds_draw_on(order) -> None:
    """
    Lock the gift cards and wallets that ``order``'s holds draw on, in pk order.

    Call it before locking the holds themselves. Placing a hold locks its card or wallet
    first and its holds after; taking them the other way round can deadlock.
    """
    from catalog.models import GiftCard
    from wallet.models import CustomerWallet

    holds = live_holds(order=order)
    cards = GiftCard.objects.filter(pk__in=holds.values("gift_card_id"))
    list(cards.select_for_update().order_by("pk"))
    wallets = CustomerWallet.objects.filter(pk__in=holds.values("wallet_id"))
    list(wallets.select_for_update().order_by("pk"))


def lock_gift_cards(codes) -> None:
    """
    Lock the gift cards with these codes, in pk order.

    Call it before charging several cards in one transaction. Locking them as they come,
    two sales using the same cards in a different order would deadlock.
    """
    from catalog.models import GiftCard

    codes = {code for code in codes if code}
    if codes:
        list(GiftCard.objects.select_for_update().filter(code__in=codes).order_by("pk"))


class TendersNotCollected(Exception):
    """The gift cards or store credit held for an order could not be debited."""


def failure_reason(error: Exception) -> str:
    """Say in words why a gift card or store credit could not be debited."""
    messages = getattr(error, "messages", None)  # A ValidationError: the card's own refusal
    if messages:
        return " ".join(str(message) for message in messages)
    return str(error) or type(error).__name__


def collect_tenders(order) -> list:
    """
    Debit the gift cards and store credit held for ``order``.

    Gift cards first, store credit second. Each takes at most what the order still owes
    after every completed payment, so they cannot cover the same part twice. Raises when
    one of them cannot be debited: run it in a transaction that is rolled back then, so
    that nothing is taken.

    Returns:
        The captures made now. Those made before are left out.
    """
    from catalog.services.gift_card_tender_service import GiftCardTenderService
    from wallet.tender_service import WalletTenderService

    earlier = set(
        PaymentTransaction.objects.filter(
            order=order,
            tender_type__in=PaymentTransaction.INTERNAL_TENDERS,
            transaction_type="capture",
        ).values_list("pk", flat=True)
    )
    captures = list(GiftCardTenderService.capture_for_order(order))
    captures += list(WalletTenderService.capture_for_order(order))
    return [capture for capture in captures if capture.pk not in earlier]


def collected_amount(captures) -> Decimal:
    """Add up what ``captures`` took, in the order's currency."""
    return sum(
        (c.settlement_amount.amount for c in captures if c.settlement_amount is not None),
        Decimal("0"),
    )


def flag_not_collected(order, error: Exception) -> None:
    """Mark ``order`` for staff: its gift cards or store credit could not be charged. Not saved."""
    order.metadata = {
        **(order.metadata or {}),
        "tender_capture_failed": True,
        "tender_capture_error": failure_reason(error)[:500],
    }


def not_collected_note(order, error: Exception) -> str:
    """Tell staff that a part-paid order's gift cards or store credit could not be charged."""
    from django.utils.translation import gettext as _
    from djmoney.money import Money

    owed = Money(order.total_amount.amount - order.amount_paid.amount, order.total_amount.currency)
    return _(
        "The gift card or store credit counted towards this order could not be charged "
        "(%(reason)s), so nothing was taken from it. The order is only partly paid: "
        "%(amount)s is still owed. Collect the rest, or refund what was paid."
    ) % {"reason": failure_reason(error), "amount": owed}
