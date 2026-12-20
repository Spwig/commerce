"""
POS Sync API views.

Data synchronization endpoints for offline POS support.
Includes product delta sync, customer sync, offline transaction upload,
and sync status.
All endpoints require staff authentication and a valid POS license.
"""

import logging
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ObjectDoesNotExist
from django.db import connection, transaction
from django.db.models import F, Prefetch, Q
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext_lazy as _
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from admin_api.authentication import MobileTokenAuthentication
from core.api.api_descriptions import AUTH_REQUIRED, INVALID_REQUEST, POS_LICENSE_REQUIRED
from pos_api.permissions import IsStaffUser

logger = logging.getLogger(__name__)

# POS API version info - increment data_schema_version when IndexedDB structure changes
POS_API_VERSION = "1.0.0"
POS_DATA_SCHEMA_VERSION = 1

from pos_api.serializers.product import POSProductListSerializer
from pos_api.serializers.sync import (
    POSOfflineStockAdjustmentUploadSerializer,
    POSOfflineUploadSerializer,
    POSOrderSyncSerializer,
    POSSyncStatusSerializer,
)
from pos_api.views.catalog import _get_terminal_context, _serialize_product


def _get_pos_order_language():
    """Get language for POS orders (uses site default since POS is merchant-facing)."""
    try:
        from core.models import SiteSettings

        return SiteSettings.get_settings().default_language or "en"
    except Exception:
        return "en"


def _get_pagination_params(request):
    """Parse and validate the ``page`` / ``page_size`` query parameters.

    Both must be positive integers; ``page_size`` is capped at 200. Invalid or
    non-numeric values raise a DRF ValidationError (HTTP 400) instead of
    crashing the endpoint (e.g. divide-by-zero or ValueError).
    """
    try:
        page = int(request.query_params.get("page", 1))
        page_size = int(request.query_params.get("page_size", 100))
    except (TypeError, ValueError) as exc:
        raise ValidationError({"detail": _("page and page_size must be integers.")}) from exc
    if page < 1 or page_size < 1:
        raise ValidationError({"detail": _("page and page_size must be positive integers.")})
    return page, min(page_size, 200)


def _advisory_xact_lock(key):
    """Serialise concurrent transactions that share an idempotency key.

    Takes a transaction-scoped Postgres advisory lock derived from ``key`` so a
    check-then-create idempotency guard cannot be raced by a second upload of
    the same key; the lock is released automatically when the surrounding
    transaction ends. Must be called inside an open ``transaction.atomic()``
    block.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [key])


class _SaleRefused(Exception):
    """An offline sale that can't be recorded, with what the till is told."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


# How far ahead of the server's clock a till's may run
CLOCK_SKEW = timedelta(minutes=10)


def _assigned_to(user, terminal) -> bool:
    """Whether ``user`` may use ``terminal``: anyone, unless it has assigned staff."""
    assigned = set(terminal.assigned_users.values_list("pk", flat=True))
    return not assigned or user.pk in assigned


def _cashier_refusal(cashier, cashier_id, uploader, terminal):
    """
    Why an offline sale can't be recorded under ``cashier``, or None.

    The till records who made each sale and uploads it under them, also when another
    cashier is signed in by then. Any of them may upload it, as long as the cashier who
    made it is a user who may sell at this till: active staff with a role that has
    till access, and assigned to the terminal when it has assigned staff (as at till
    sign-in). One answer for all, so that it does not tell which user ids exist.
    """
    from staff_roles.services import can_access_pos

    if cashier is None:
        return "The cashier of this sale may not sell at this till."
    if cashier.pk == uploader.pk:
        return None
    if not (cashier.is_active and cashier.is_staff and can_access_pos(cashier)):
        return "The cashier of this sale may not sell at this till."
    if not _assigned_to(cashier, terminal):
        return "The cashier of this sale may not sell at this till."
    return None


def _shift_of_sale(terminal, cashier, sold_at):
    """
    The cashier's shift on this till that the sale was made in, or None.

    Its payments count towards that shift, whoever uploads it later.
    """
    from django.db.models import Q

    from pos_app.models import POSShift

    return (
        POSShift.objects.filter(terminal=terminal, cashier=cashier, started_at__lte=sold_at)
        .filter(Q(ended_at__isnull=True) | Q(ended_at__gte=sold_at))
        .order_by("-started_at")
        .first()
    )


def _nearest_shift_of_sale(terminal, cashier, sold_at):
    """
    The shift to book a sale to when none covers its time, or None.

    The cashier's latest shift on this till that began before the sale, else their latest
    shift on it.
    """
    from pos_app.models import POSShift

    shifts = POSShift.objects.filter(terminal=terminal, cashier=cashier).order_by("-started_at")
    return shifts.filter(started_at__lte=sold_at).first() or shifts.first()


def _note_sale_time_adjusted(order, till_time):
    """Tell staff a sale's time was ahead of the server's clock and was set to the server's."""
    from orders.models import OrderNote

    note = str(
        _(
            "This sale was made while the till was offline. The till's clock was ahead of the "
            "shop's, so the sale is recorded at the time it reached the shop. The till said it "
            "was made at %(till_time)s. Check the till's clock."
        )
        % {"till_time": till_time.isoformat()}
    )
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {
        "local_id": order.external_id,
        "order_number": order.order_number,
        "code": "SALE_TIME_ADJUSTED",
        "message": note,
    }


def _note_sale_shift_unverified(order, shift):
    """Tell staff no shift of the cashier covered a sale's time, and which it was booked to."""
    from orders.models import OrderNote

    if shift is None:
        booked = _("The sale is not booked to any shift.")
    else:
        booked = _("The sale is booked to the shift that began at %(start)s.") % {
            "start": shift.started_at.isoformat()
        }
    note = str(
        _(
            "This sale was made while the till was offline, and no shift of its cashier on "
            "this till covers the time the till gave. %(booked)s Check the shift's cash."
        )
        % {"booked": booked}
    )
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {
        "local_id": order.external_id,
        "order_number": order.order_number,
        "code": "SALE_SHIFT_UNVERIFIED",
        "message": note,
    }


def _note_sale_reference_changed(order, code, text):
    """Tell staff what about a paid offline sale could no longer be checked, and keep the sale."""
    from orders.models import OrderNote

    note = str(text)
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {
        "local_id": order.external_id,
        "order_number": order.order_number,
        "code": code,
        "message": note,
    }


def _gift_card_codes(payments):
    """The codes an offline sale's gift card payments name, as typed and in capitals."""
    codes = set()
    for pmt in payments:
        if pmt["method"] == "gift_card":
            code = (pmt.get("gift_card_code") or "").strip()
            codes.update({code, code.upper()})
    return codes


def _take_gift_card_payments(payments, currency, local_id, limit):
    """
    Debit the gift cards an offline sale was paid with, as far as they still cover it.

    The till could not check them while it was offline. The sale is not refused for it:
    the goods are gone, and a refused upload would be sent again and again. What a card
    no longer covers is left owing instead.

    A gift card can't buy another gift card, as at checkout and online at the till. The
    cards may pay at most ``limit``: the sale less its gift card lines, which the other
    payments are taken to have covered. Whatever they were put down for beyond that is
    owed too.

    Returns:
        dict: index of each gift card payment -> (taken, owed, ledger entry or None, problem)
    """
    from djmoney.money import Money

    from catalog.services.gift_card_service import GiftCardService
    from payment_providers.services.tender_holds import lock_gift_cards

    legs = {i: pmt for i, pmt in enumerate(payments) if pmt["method"] == "gift_card"}
    if not legs:
        return {}
    # All the sale's cards are locked at once and in one order, so that two uploads
    # using the same cards cannot deadlock.
    lock_gift_cards(_gift_card_codes(payments))

    taken = {}
    allowance = max(limit, Decimal("0"))
    for i, pmt in legs.items():
        asked = Decimal(str(pmt["amount"]))
        if asked <= 0:
            taken[i] = (Decimal("0"), Decimal("0"), None, "")
            continue
        allowed = min(asked, allowance)
        paid, ledger, problems = Decimal("0"), None, []
        if allowed > 0:
            money, ledger, problem = GiftCardService.deduct_up_to(
                pmt.get("gift_card_code") or "",
                Money(allowed, currency),
                notes=f"POS sale made offline ({local_id})",
            )
            paid = money.amount
            if problem:
                problems.append(str(problem))
        # By what was taken: what a card could not pay, the next card may
        allowance -= paid
        if allowed < asked:
            problems.append(
                str(
                    _("%(amount)s of it was for gift cards, which a gift card can't pay for.")
                    % {"amount": Money(asked - allowed, currency)}
                )
            )
        taken[i] = (paid, asked - paid, ledger, " ".join(problems))
    return taken


def _note_gift_card_shortfall(order, payments, taken, owed, currency):
    """Tell staff what an offline sale's gift cards did not pay. Returns the till's warning."""
    from djmoney.money import Money

    from orders.models import OrderNote

    cards = " ".join(
        str(
            _("Gift card %(code)s paid %(paid)s of %(asked)s. %(problem)s")
            % {
                # A gift card code is money to whoever reads it: the last four will do
                "code": "\u2022\u2022\u2022\u2022"
                + (payments[i].get("gift_card_code") or "").strip()[-4:],
                "paid": Money(paid, currency),
                "asked": Money(paid + short, currency),
                "problem": problem,
            }
        )
        for i, (paid, short, _ledger, problem) in taken.items()
        if short
    )
    note = str(
        _(
            "This sale was made while the till was offline, and its gift cards were charged "
            "when it reached the shop. %(cards)s %(owed)s is still owed: collect it from the "
            "customer or write it off."
        )
        % {"cards": cards, "owed": Money(owed, currency)}
    )
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {
        "local_id": order.external_id,
        "order_number": order.order_number,
        "code": "GIFT_CARD_SHORTFALL",
        "message": note,
        "amount_owed": str(owed),
    }


# What an offline sale's payments may differ from the price worked out here by, before
# the difference counts as owed or overpaid: the till rounds tax its own way.
PRICE_TOLERANCE = Decimal("0.05")


def _offline_manual_discount(given, base, cashier, scope, approvals=None):
    """
    How much of a manual discount given offline stands, as the online till allows it.

    The cashier's own limits (POSStaffDiscount), or an approval by an active manager. An
    approval is the till's word: offline, the manager's PIN can't be checked here.

    Args:
        given: {"amount", "percent", "approved_by_id"} from the till, or None
        base: What it was taken off
        cashier: Who gave it
        scope: "item" or "cart"
        approvals: A list that gets {"approved_by_id", "scope"} when a manager's approval,
            which can't be verified offline, is what let the discount stand

    Returns:
        (amount that stands, problem or "")
    """
    from django.contrib.auth import get_user_model

    from pos_api.views.cart import _get_staff_discount_limits, _validate_discount
    from pos_app.models import POSStaffDiscount
    from pos_app.services.till_pricing import manual_discount_amount

    if not given:
        return Decimal("0"), ""
    percent = given.get("percent")
    if percent is not None:
        kind, value = "percentage", Decimal(str(percent))
    else:
        kind, value = "fixed", Decimal(str(given.get("amount") or 0))
    amount = manual_discount_amount(kind, value, base)
    if not amount:
        return Decimal("0"), ""

    limits = _get_staff_discount_limits(cashier)
    allowed_here = limits is not None and (
        limits.can_apply_item_discounts if scope == "item" else limits.can_apply_cart_discounts
    )
    if allowed_here:
        can_apply, _needs_approval, _max, _error = _validate_discount(cashier, kind, value, base)
        if can_apply:
            return amount, ""
    approver = (
        get_user_model().objects.filter(pk=given.get("approved_by_id"), is_active=True).first()
        if given.get("approved_by_id")
        else None
    )
    if approver is not None and (
        approver.is_superuser
        or POSStaffDiscount.objects.filter(user=approver, is_manager=True).exists()
    ):
        if approvals is not None:
            approvals.append({"approved_by_id": approver.pk, "scope": scope})
        return amount, ""
    return Decimal("0"), str(
        _(
            "A manual discount of %(amount)s is beyond what the cashier may give, and no "
            "manager approved it."
        )
        % {"amount": amount}
    )


def _price_offline_sale(order_items_data, txn, terminal, currency, customer, cashier, sold_at):
    """
    Price an offline sale as the till prices a sale online (see till_pricing).

    The lines at the till's prices; less the manual discounts the cashier may give or a
    manager approved, and the vouchers under the same rules and limits as online; plus
    tax. A voucher or discount that does not stand is not taken off, so it is owed.

    Returns:
        dict: "sale" (OfflineSale), "vouchers" (see price_offline_vouchers),
        "discount_problems", and "discount", "tax" and "total" as Decimals.
    """
    from pos_app.services.till_pricing import TillLine, price_till_sale
    from pos_app.services.voucher_usage import OfflineLine, OfflineSale, price_offline_vouchers

    sale = OfflineSale(
        [
            OfflineLine(item["product"], item["quantity"], item["unit_price"], currency)
            for item in order_items_data
        ],
        currency,
    )
    vouchers = price_offline_vouchers(
        txn.get("voucher_codes") or [],
        sale,
        customer,
        [p["method"] for p in txn["payments"]],
        sold_at,
    )
    from staff_roles.services import get_pos_permission

    may_override = get_pos_permission(cashier, "pos_price_override")
    problems, price_problems, lines, approvals = [], [], [], []
    for item in order_items_data:
        # The till's price is kept: the customer paid it. One that differs from the
        # catalogue's is flagged, unless the cashier set it and may change prices.
        listed = _catalogue_price(item["product"], item["variant"], currency)
        if (
            listed is not None
            and abs(item["unit_price"] - listed) > PRICE_TOLERANCE
            and not (item.get("price_overridden") and may_override)
        ):
            price_problems.append((item["product_name"], item["unit_price"], listed))
        line = TillLine(item["product"], item["quantity"], item["unit_price"])
        line.manual_discount, problem = _offline_manual_discount(
            item.get("manual_discount"), line.gross, cashier, "item", approvals
        )
        if problem:
            problems.append(f"{item['product_name']}: {problem}")
        lines.append(line)
    lines_net = sum((line.net for line in lines), Decimal("0"))
    sale_discount, problem = _offline_manual_discount(
        txn.get("manual_discount"), lines_net, cashier, "cart", approvals
    )
    if problem:
        problems.append(problem)
    price = price_till_sale(
        lines,
        "fixed",
        sale_discount,
        sum((v[2].amount for v in vouchers), Decimal("0")),
        terminal,
    )
    return {
        "sale": sale,
        "vouchers": vouchers,
        "discount_problems": problems,
        "price_problems": price_problems,
        "approvals": approvals,
        "subtotal": price.subtotal,
        "discount": price.discount,
        "tax": price.tax,
        "total": price.total,
    }


def _catalogue_price(product, variant, currency):
    """What the till's catalogue asks for this product now, in the till's currency, or None."""
    try:
        price = variant.get_effective_price() if variant is not None else None
        price = price or (product.get_effective_price() if product.price else None)
        if price is None:
            return None
        if str(price.currency) != str(currency):
            price = product.get_price_in_currency(currency)
        return Decimal(price.amount).quantize(Decimal("0.01"))
    except Exception:
        return None


# How long after the store moved to 1.9.2 an older till's sales are still taken at its word
OLD_FORMAT_GRACE = timedelta(days=30)


def offline_format_2_since():
    """
    When the store moved to 1.9.2: when the migration recording upload formats was applied.

    None on a database that has not recorded it, which no old-format discount survives.
    """
    from django.db.migrations.recorder import MigrationRecorder

    return (
        MigrationRecorder.Migration.objects.filter(
            app="pos_app", name="0002_terminal_offline_format"
        )
        .values_list("applied", flat=True)
        .first()
    )


def _old_discount_acceptable(sold_at, discount, price, cashier) -> bool:
    """
    Whether an older till's unrecorded discount may count as given.

    Only for a sale made before the store moved to 1.9.2 and uploaded within 30 days of
    it, and only up to the share of the price the cashier may take off
    (pos_discount_max_percent). Anything else waits for a manager.
    """
    from staff_roles.services import get_pos_permission

    since = offline_format_2_since()
    if since is None or not (sold_at < since and timezone.now() <= since + OLD_FORMAT_GRACE):
        return False
    if price <= 0:
        return False
    limit = Decimal(str(get_pos_permission(cashier, "pos_discount_max_percent") or 0))
    return discount * 100 <= price * limit


def _note_unrecorded_discount(order, discount, currency, accepted=True):
    """Tell staff an older till's offline sale had a discount it did not record."""
    from djmoney.money import Money

    from orders.models import OrderNote

    if accepted:
        text = _(
            "Discount applied at the till before 1.9.2; voucher not recorded. This sale was "
            "made offline on an older till, which took %(discount)s off without saying "
            "why. The sale counts as paid at what the customer paid."
        )
    else:
        text = _(
            "Discount applied at the till before 1.9.2; voucher not recorded. This sale was "
            "made offline on an older till, which took %(discount)s off without saying "
            "why. It is too large, too late or too recent to accept by itself, so the sale is "
            "partly paid: a manager should accept the discount or collect it."
        )
    note = str(text % {"discount": Money(discount, currency)})
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {
        "local_id": order.external_id,
        "order_number": order.order_number,
        "code": "UNRECORDED_DISCOUNT",
        "message": note,
    }


def _note_price_differences(order, pricing, paid, currency, total=None):
    """
    Tell staff where an offline sale's payments differ from its price, and why.

    A voucher that was not honoured; payments short of the price for no reason the
    upload knows; or payments over it, to refund. A gift card that fell short has its
    own note. Returns the till's warnings.
    """
    from djmoney.money import Money

    from orders.models import OrderNote

    warnings = []
    total = pricing["total"] if total is None else total

    def tell(code, text):
        note = str(text)
        OrderNote.objects.create(order=order, note=note, is_customer_note=False)
        warnings.append(
            {
                "local_id": order.external_id,
                "order_number": order.order_number,
                "code": code,
                "message": note,
            }
        )

    short = total - paid
    refused = [v for v in pricing["vouchers"] if v[3]]
    for name, sold_at_price, listed in pricing.get("price_problems", []):
        tell(
            "UNAPPROVED_PRICE",
            _(
                "This sale was made while the till was offline. %(product)s was sold at "
                "%(sold)s, but the shop's price is %(listed)s, and the cashier did not set it "
                "with permission to change prices. The sale stands at the price the customer "
                "paid: check it."
            )
            % {
                "product": name,
                "sold": Money(sold_at_price, currency),
                "listed": Money(listed, currency),
            },
        )
    for approval in pricing.get("approvals", []):
        tell(
            "OFFLINE_APPROVAL_UNVERIFIED",
            _(
                "This sale was made while the till was offline, with a discount a manager "
                "(user %(approver)s) is said to have approved. The approval could not be "
                "checked offline and is recorded on the order: confirm it with them."
            )
            % {"approver": approval["approved_by_id"]},
        )
    if pricing.get("named_by"):
        tell(
            "OFFLINE_CASHIER_NAMED",
            _(
                "This sale was made while the till was offline and uploaded by %(uploader)s "
                "under another cashier's name. It is priced under that cashier's price and "
                "discount limits, which could not be checked against who really made it: "
                "confirm it with them."
            )
            % {"uploader": pricing["named_by"]},
        )
    for problem in pricing.get("discount_problems", []):
        tell(
            "DISCOUNT_NOT_ALLOWED",
            _(
                "This sale was made while the till was offline. %(problem)s The sale is "
                "priced without it, at %(total)s."
            )
            % {"problem": problem, "total": Money(total, currency)},
        )
    for _voucher, code, _discount, kind, problem in refused:
        tell(
            kind,
            _(
                "This sale was made while the till was offline with the voucher %(code)s. "
                "When it reached the shop, the voucher could not be honoured: %(problem)s "
                "The sale is priced without it, at %(total)s."
            )
            % {"code": code, "problem": problem, "total": Money(total, currency)},
        )
    if short > PRICE_TOLERANCE:
        if refused:
            reason = _("the voucher above was not honoured")
        elif pricing.get("unrecorded_discount"):
            reason = _("the older till's unrecorded discount above was not accepted")
        elif pricing.get("discount_problems"):
            reason = _("the manual discount above was not allowed")
        else:
            reason = _("the till priced it differently while it was offline")
        tell(
            "PAYMENT_SHORTFALL",
            _(
                "The payments for this offline sale come to %(paid)s, %(short)s less than "
                "its price of %(total)s: %(reason)s. Collect it from the customer or write "
                "it off."
            )
            % {
                "paid": Money(paid, currency),
                "short": Money(short, currency),
                "total": Money(total, currency),
                "reason": reason,
            },
        )
    elif -short > PRICE_TOLERANCE:
        tell(
            "OVERPAYMENT",
            _(
                "The payments for this offline sale come to %(paid)s, %(over)s more than its "
                "price of %(total)s. Refund the difference to the customer."
            )
            % {
                "paid": Money(paid, currency),
                "over": Money(-short, currency),
                "total": Money(total, currency),
            },
        )
    return warnings


def _note_gift_cards_not_issued(order, lines, payments, unrecorded_discount, currency):
    """
    Tell staff an offline sale sold gift cards that can't be issued by themselves.

    The till records no recipient for a gift card sold offline, and a card is issued
    to its recipient, so the customer paid and gets none until staff issue it by hand.
    The note says what each card line came to and how the sale was paid, and whether the
    order is fully paid, so a card is not issued for money that never came in.
    Returns the till's warning, GIFT_CARD_NOT_ISSUED.
    """
    from djmoney.money import Money

    from orders.models import OrderNote

    cards = ", ".join(f"{name} ({Money(amount, currency)})" for name, amount in lines)
    tenders = ", ".join(
        f"{payment['method']} {Money(payment['amount'], currency)}" for payment in payments
    )
    caveats = []
    if order.payment_status != "paid":
        caveats.append(
            str(_("The order is only partly paid: issue the cards only once it is paid."))
        )
    if unrecorded_discount:
        caveats.append(
            str(
                _("The older till took %(discount)s off this sale without saying why.")
                % {"discount": Money(unrecorded_discount, currency)}
            )
        )
    note = str(
        _(
            "This sale was made while the till was offline and includes gift cards: %(cards)s. "
            "It was paid with: %(tenders)s. The till recorded no recipient, so no card was "
            "issued. Issue them by hand from the gift card admin and give the codes to the "
            "customer. %(caveats)s"
        )
        % {"cards": cards, "tenders": tenders, "caveats": " ".join(caveats)}
    ).strip()
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {
        "local_id": order.external_id,
        "order_number": order.order_number,
        "code": "GIFT_CARD_NOT_ISSUED",
        "message": note,
    }


def _note_unavailable_products(order, names):
    """
    Tell staff that an offline sale sold products the till may no longer sell.

    The till checks that before every sale it makes online. Offline it works from its own
    copy of the catalogue, and the sale has happened: the goods are gone and the money is
    in the till. Refusing the upload would lose the sale's record and stock change, and
    the till would send it again and again. So it is accepted, and staff are told.

    Returns the till's warning.
    """
    from orders.models import OrderNote

    note = str(
        _(
            "This sale was made while the till was offline. When it reached the shop, these "
            "products were no longer sold in store (unpublished, deleted, online only or a "
            "variant switched off): %(products)s. Check the sale."
        )
        % {"products": ", ".join(names)}
    )
    OrderNote.objects.create(order=order, note=note, is_customer_note=False)
    return {
        "local_id": order.external_id,
        "order_number": order.order_number,
        "code": "PRODUCT_UNAVAILABLE",
        "message": note,
    }


@extend_schema(
    summary=_("Sync products since timestamp"),
    description=_(
        "Returns products that have been created or updated since the given timestamp. "
        "Used for incremental product sync to the POS terminal's local database. "
        "Returns a sync_token for the next sync request. "
        "Requires staff authentication and valid POS license."
    ),
    parameters=[
        OpenApiParameter(
            "since",
            OpenApiTypes.DATETIME,
            description=_("ISO timestamp to fetch changes since. Omit for full sync."),
        ),
        OpenApiParameter("page", OpenApiTypes.INT, description=_("Page number (default: 1)")),
        OpenApiParameter(
            "page_size", OpenApiTypes.INT, description=_("Items per page (default: 100, max: 200)")
        ),
    ],
    responses={
        200: POSProductListSerializer(many=True),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
    },
    tags=["POS - Sync"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def product_delta_sync(request):
    """Sync products that changed since a given timestamp."""
    from catalog.models import Product, ProductImage, ProductVariant

    warehouse_id, currency, error = _get_terminal_context(request)
    if error:
        return error

    since_str = request.query_params.get("since")
    since = None
    if since_str:
        since = parse_datetime(since_str)

    products = (
        Product.objects.filter(
            status="published",
            sales_channel__in=["all", "pos_only"],
            is_deleted=False,  # Exclude soft-deleted products from POS sync
        )
        .select_related("category", "brand")
        .prefetch_related(
            Prefetch(
                "images",
                queryset=ProductImage.objects.select_related("media_asset").order_by(
                    "-is_primary", "position"
                ),
            ),
            Prefetch(
                "variants",
                queryset=ProductVariant.objects.filter(is_active=True).prefetch_related(
                    "selected_attributes__attribute"
                ),
            ),
        )
    )

    if since:
        products = products.filter(updated_at__gte=since)

    products = products.order_by("updated_at")

    # Pagination
    page, page_size = _get_pagination_params(request)
    start = (page - 1) * page_size
    end = start + page_size

    total = products.count()
    products_page = products[start:end]

    results = [_serialize_product(p, warehouse_id, currency) for p in products_page]

    return Response(
        {
            "success": True,
            "results": results,
            "count": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
            "sync_token": timezone.now().isoformat(),
        }
    )


@extend_schema(
    summary=_("Sync customers since timestamp"),
    description=_(
        "Returns customers that have been created, or whose profile changed (including "
        "confirming their email), since the given timestamp. Used for offline customer "
        "lookup. Accounts that can "
        "sign in but have not confirmed their email are left out, as in the online search. "
        "Requires staff authentication and valid POS license."
    ),
    parameters=[
        OpenApiParameter(
            "since",
            OpenApiTypes.DATETIME,
            description=_("ISO timestamp to fetch changes since. Omit for full sync."),
        ),
        OpenApiParameter("page", OpenApiTypes.INT, description=_("Page number (default: 1)")),
        OpenApiParameter(
            "page_size", OpenApiTypes.INT, description=_("Items per page (default: 100, max: 200)")
        ),
    ],
    responses={
        200: OpenApiResponse(description=_("Customer sync data")),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
    },
    tags=["POS - Sync"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def customer_sync(request):
    """Sync customer data since a given timestamp."""
    from django.contrib.auth import get_user_model

    User = get_user_model()

    since_str = request.query_params.get("since")
    since = None
    if since_str:
        since = parse_datetime(since_str)

    # Accounts that can sign in but never confirmed their email are left out, as in
    # the online search: they may belong to a stranger who registered the address.
    from accounts.services.guest_accounts import without_unconfirmed_accounts

    users = without_unconfirmed_accounts(User.objects.filter(is_active=True, is_staff=False))
    if since:
        # New customers, and customers whose profile changed: confirming an email moves
        # the profile's updated_at, so an account left out while unconfirmed arrives here
        # once confirmed (accounts.services.email_ownership.note_email_confirmed).
        users = users.filter(Q(date_joined__gte=since) | Q(profile__updated_at__gte=since))

    users = users.order_by("date_joined")

    # Pagination
    page, page_size = _get_pagination_params(request)
    start = (page - 1) * page_size
    end = start + page_size

    total = users.count()
    users_page = users[start:end]

    results = []
    for u in users_page:
        results.append(
            {
                "id": u.id,
                "email": u.email or "",
                "first_name": u.first_name,
                "last_name": u.last_name,
                "full_name": u.get_full_name(),
            }
        )

    return Response(
        {
            "success": True,
            "results": results,
            "count": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
            "sync_token": timezone.now().isoformat(),
        }
    )


@extend_schema(
    summary=_("Upload offline transactions"),
    description=_(
        "Batch upload transactions that were processed while the terminal was "
        "offline. Each transaction creates an Order with items and payments. "
        "Uses local_id for idempotency -- duplicate uploads are detected and skipped. "
        "A customer_id naming an account that can sign in but has not confirmed its email "
        "does not get the sale: it goes to the store's own record for that email (its "
        "checkout guest or a walk-in), since the payment has already been taken. "
        "Requires staff authentication and valid POS license."
    ),
    request=POSOfflineUploadSerializer,
    responses={
        200: OpenApiResponse(description=_("Upload results with success/failure per transaction")),
        400: OpenApiResponse(description=INVALID_REQUEST),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
    },
    tags=["POS - Sync"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def upload_offline_transactions(request):
    """Upload offline transactions for processing."""
    from djmoney.money import Money

    from catalog.models import GiftCardTransaction, Product, ProductVariant
    from orders.models import Order, OrderItem
    from pos_app.models import POSPayment, POSShift, POSTerminal
    from pos_app.services.voucher_usage import record_offline_voucher_uses

    serializer = POSOfflineUploadSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    transactions = serializer.validated_data["transactions"]

    processed = 0
    failed = 0
    errors = []
    warnings = []
    already_recorded = []
    conflicts = False

    for txn in transactions:
        local_id = txn["local_id"]
        txn_warnings = []

        try:
            with transaction.atomic():
                # Claim the idempotency key atomically: the advisory lock stops a
                # concurrent upload of the same local_id from also passing this
                # check and creating a duplicate paid order (external_id is not
                # unique — it is shared with imports/migrations).
                # local_id is the till's own: scoped to the till that sent it.
                _advisory_xact_lock(f"pos_offline_order:{txn['terminal_uuid']}:{local_id}")
                recorded = (
                    Order.objects.filter(external_id=local_id, channel="pos")
                    .select_related("pos_terminal")
                    .first()
                )
                if recorded is not None and (
                    recorded.pos_terminal is None
                    or str(recorded.pos_terminal.uuid) != str(txn["terminal_uuid"])
                ):
                    # Another till's sale under the same id: not this one, nor its warnings
                    raise _SaleRefused(
                        "LOCAL_ID_CONFLICT", "Another till has recorded a sale under this id."
                    )
                if recorded is not None:
                    # Sent again (a till that lost track of what it uploaded): the sale
                    # is recorded already, which counts as accepted. Its warnings are
                    # given again, for a till that never saw the first answer.
                    processed += 1
                    already_recorded.append(local_id)
                    warnings.extend((recorded.metadata or {}).get("offline_warnings", []))
                    continue

                # Resolve terminal and its currency
                # A till switched off since the sale still has its paid sales recorded, flagged
                terminal = POSTerminal.objects.get(uuid=txn["terminal_uuid"])
                currency = terminal.effective_currency

                # Format 2 says which vouchers and manual discounts the till gave. A till
                # that sends it can't send a sale made after that in the old format, whose
                # discounts go untold.
                upload_format = txn.get("format")
                old_format = upload_format is None and not (
                    {"voucher_codes", "manual_discount"} & set(txn)
                )
                if (
                    old_format
                    and terminal.offline_format == 2
                    and terminal.offline_format_since is not None
                    and txn["created_at"] >= terminal.offline_format_since
                ):
                    raise _SaleRefused(
                        "OLD_FORMAT_REFUSED",
                        "This till uploads its sales in the new format; one in the old "
                        "format made since then is refused.",
                    )
                # Whoever uploads must be allowed on this till
                if not _assigned_to(request.user, terminal):
                    raise _SaleRefused(
                        "TERMINAL_NOT_AUTHORIZED", "You are not authorized to use this till."
                    )
                # A sale can't be made later than now, give or take the till's clock. It
                # is paid for all the same, so it is recorded at the server's time and
                # flagged, with the till's time kept.
                till_time = None
                if txn["created_at"] > timezone.now() + CLOCK_SKEW:
                    till_time = txn["created_at"]
                    txn = {**txn, "created_at": timezone.now()}
                if upload_format == 2 and terminal.offline_format != 2:
                    POSTerminal.objects.filter(pk=terminal.pk).update(
                        offline_format=2, offline_format_since=timezone.now()
                    )

                # Calculate totals
                order_total = Decimal("0")
                gift_card_lines = Decimal("0")
                gift_cards_sold = []
                order_items_data = []
                unavailable = []
                variant_gone = []
                for item_data in txn["items"]:
                    unit_price = Decimal(str(item_data["unit_price"]))
                    line_total = unit_price * item_data["quantity"]
                    order_total += line_total

                    # Use all_objects to allow orders for soft-deleted products (offline txns)
                    product = Product.all_objects.get(id=item_data["product_id"])
                    if product.product_type == "gift_card":
                        gift_card_lines += line_total
                        gift_cards_sold.append((str(product.name), line_total))
                    variant = None
                    if item_data.get("variant_id"):
                        # A variant deleted since the sale is recorded without it, flagged
                        variant = ProductVariant.objects.filter(
                            id=item_data["variant_id"], product=product
                        ).first()
                        if variant is None:
                            variant_gone.append(str(product.name))
                    # Accepted anyway, see _note_unavailable_products
                    if not product.sellable_on("pos"):
                        unavailable.append(str(product.name))
                    elif variant is not None and not variant.is_active:
                        unavailable.append(f"{product.name} - {variant.name}")

                    order_items_data.append(
                        {
                            "product": product,
                            "variant": variant,
                            "product_name": str(product.name),
                            "variant_name": variant.name if variant else "",
                            "sku": (variant.sku if variant and variant.sku else product.sku) or "",
                            "quantity": item_data["quantity"],
                            "unit_price": unit_price,
                            "total_price": line_total,
                            "manual_discount": item_data.get("manual_discount"),
                            "price_overridden": bool(item_data.get("price_overridden")),
                        }
                    )

                # The cashier who made the sale. The till uploads it under them even
                # when someone else is signed in by then, after a change of shift.
                from django.contrib.auth import get_user_model

                User = get_user_model()
                cashier_id = txn["cashier_id"]
                cashier = User.objects.filter(id=cashier_id).first()
                # The sale is paid and the goods gone: a cashier deactivated or taken off the
                # till since is recorded under them all the same, flagged, and priced under
                # the uploader's limits instead of theirs.
                cashier_unverified = bool(
                    _cashier_refusal(cashier, cashier_id, request.user, terminal)
                )
                limits_of = cashier
                cashier_known = cashier is not None
                if cashier_unverified:
                    limits_of = request.user
                    cashier = cashier or request.user
                # The shift the sale was made in: its payments count there. A sale no
                # shift of its cashier's on this till covers was not made at this till.
                # A cashier who no longer exists had no shift: the uploader's shift is not
                # theirs, so the sale is booked to none.
                shift = (
                    _shift_of_sale(terminal, cashier, txn["created_at"]) if cashier_known else None
                )
                shift_unverified = shift is None
                if shift_unverified and cashier_known:
                    shift = _nearest_shift_of_sale(terminal, cashier, txn["created_at"])
                order_user = cashier
                customer = None
                if txn.get("customer_id"):
                    from pos_api.views.customer import customer_for_sale

                    try:
                        # Never an account that only claims the customer's email
                        order_user = customer = customer_for_sale(
                            User.objects.get(id=txn["customer_id"])
                        )
                    except User.DoesNotExist:
                        pass

                # The sale's gift cards are locked before its vouchers (in pricing), the
                # order the online till takes them in.
                from payment_providers.services.tender_holds import lock_gift_cards

                lock_gift_cards(_gift_card_codes(txn["payments"]))

                # Priced as the till prices a sale online: the lines, less the vouchers
                # under their rules and limits, plus tax as the store computes it for the
                # till. The payments are held against that, never refused for it.
                pricing = _price_offline_sale(
                    order_items_data,
                    txn,
                    terminal,
                    currency,
                    customer,
                    limits_of,
                    sold_at=txn["created_at"],
                )
                if request.user.pk != cashier.pk:
                    pricing["named_by"] = (
                        request.user.get_full_name() or request.user.get_username()
                    )
                total = pricing["total"]
                paid = sum((Decimal(str(p["amount"])) for p in txn["payments"]), Decimal("0"))
                # A sale an older till recorded has no format, voucher_codes or
                # manual_discount. Its payments take off a discount it never told: within
                # bounds that is a discount given, not money owed (see
                # _old_discount_acceptable); beyond them a manager decides.
                unrecorded_discount = Decimal("0")
                unrecorded_accepted = False
                if old_format and total - paid > PRICE_TOLERANCE:
                    unrecorded_discount = total - paid
                    unrecorded_accepted = _old_discount_acceptable(
                        txn["created_at"], unrecorded_discount, total, limits_of
                    )
                    if unrecorded_accepted:
                        total = paid
                    else:
                        pricing["unrecorded_discount"] = unrecorded_discount

                # Gift cards are charged now, inside this transaction and its lock on
                # local_id, so that an upload sent twice cannot charge twice. Before
                # the order is written, so that it says what was really paid.
                gift_cards = _take_gift_card_payments(
                    txn["payments"], currency, local_id, limit=total - gift_card_lines
                )
                owed = sum((leg[1] for leg in gift_cards.values()), Decimal("0"))
                amount_paid = paid - owed
                # Rounding by the till is not money owed
                fully_paid = amount_paid >= total - PRICE_TOLERANCE
                metadata = {}
                if pricing["approvals"]:
                    # Who the till says approved a discount: unverified offline
                    metadata["offline_approvals"] = pricing["approvals"]
                if till_time is not None:
                    metadata["till_time"] = till_time.isoformat()
                if owed:
                    metadata["offline_gift_card_owed"] = str(owed)
                if not fully_paid:
                    metadata["offline_owed"] = str(total - amount_paid)
                # Who uploaded it, when that is not the cashier who made it
                if request.user.pk != cashier.pk:
                    metadata["uploaded_by"] = {
                        "id": request.user.pk,
                        "username": request.user.get_username(),
                    }

                # Create order
                from core.license import is_sandbox_mode

                order = Order(
                    user=order_user,
                    email=order_user.email or cashier.email,
                    external_id=local_id,
                    status="processing",
                    channel="pos",
                    pos_terminal=terminal,
                    cashier=cashier,
                    subtotal=Money(pricing["subtotal"], currency),
                    tax_amount=Money(pricing["tax"], currency),
                    shipping_cost=Money(0, currency),
                    discount_amount=Money(
                        pricing["discount"] + (unrecorded_discount if unrecorded_accepted else 0),
                        currency,
                    ),
                    total_amount=Money(total, currency),
                    # Part paid when the payments fell short: staff collect the rest
                    payment_status="paid" if fully_paid else "partially_paid",
                    paid_at=txn.get("created_at", timezone.now()) if fully_paid else None,
                    amount_paid=Money(amount_paid, currency),
                    shipping_name=order_user.get_full_name() or "Walk-in Customer",
                    shipping_address1="In-store purchase (offline)",
                    shipping_city="",
                    shipping_state="",
                    shipping_postal_code="",
                    shipping_country="",
                    is_test_order=is_sandbox_mode(),
                    language=_get_pos_order_language(),
                    metadata=metadata,
                )
                order.save()
                record_offline_voucher_uses(pricing["vouchers"], order, customer, pricing["sale"])
                if request.user.pk != cashier.pk:
                    from orders.models import OrderNote

                    OrderNote.objects.create(
                        order=order,
                        note=str(
                            _(
                                "This sale was made offline by %(cashier)s and uploaded by "
                                "%(uploader)s."
                            )
                            % {
                                "cashier": cashier.get_full_name() or cashier.get_username(),
                                "uploader": request.user.get_full_name()
                                or request.user.get_username(),
                            }
                        ),
                        is_customer_note=False,
                    )

                ledger = [leg[2].pk for leg in gift_cards.values() if leg[2] is not None]
                if ledger:
                    GiftCardTransaction.objects.filter(pk__in=ledger).update(order=order)

                # Create order items
                for oi_data in order_items_data:
                    OrderItem.objects.create(
                        order=order,
                        product=oi_data["product"],
                        variant=oi_data["variant"],
                        product_name=oi_data["product_name"],
                        variant_name=oi_data["variant_name"],
                        sku=oi_data["sku"],
                        quantity=oi_data["quantity"],
                        unit_price=Money(oi_data["unit_price"], currency),
                        total_price=Money(oi_data["total_price"], currency),
                    )

                # Create payments
                for index, pmt in enumerate(txn["payments"]):
                    pmt_kwargs = {
                        "order": order,
                        "shift": shift,
                        "method": pmt["method"],
                        "amount": Decimal(str(pmt["amount"])),
                    }
                    if index in gift_cards:
                        # What the card really paid. A refund to it cannot give back more.
                        pmt_kwargs["amount"] = gift_cards[index][0]
                    if pmt["method"] == "cash" and pmt.get("amount_tendered"):
                        pmt_kwargs["amount_tendered"] = Decimal(str(pmt["amount_tendered"]))
                    if pmt.get("card_last_four"):
                        pmt_kwargs["card_last_four"] = pmt["card_last_four"]
                    if pmt.get("card_reference"):
                        pmt_kwargs["card_reference"] = pmt["card_reference"]
                    if pmt.get("gift_card_code"):
                        pmt_kwargs["gift_card_code"] = pmt["gift_card_code"]

                    POSPayment.objects.create(**pmt_kwargs)

                # Update shift totals atomically with F() expressions so two
                # concurrent uploads for the same shift cannot read the same
                # totals and overwrite one another (lost sales/transactions).
                if shift:
                    POSShift.objects.filter(pk=shift.pk).update(
                        total_sales=F("total_sales") + total,
                        total_transactions=F("total_transactions") + 1,
                    )

                if till_time is not None:
                    txn_warnings.append(_note_sale_time_adjusted(order, till_time))
                if shift_unverified:
                    txn_warnings.append(_note_sale_shift_unverified(order, shift))
                if cashier_unverified:
                    txn_warnings.append(
                        _note_sale_reference_changed(
                            order,
                            "OFFLINE_CASHIER_UNVERIFIED",
                            _(
                                "This sale was made while the till was offline. Its cashier may "
                                "no longer sell at this till (deactivated, or taken off it), "
                                "so it is priced under the uploader's limits. Check who made it."
                            ),
                        )
                    )
                if not terminal.is_active:
                    txn_warnings.append(
                        _note_sale_reference_changed(
                            order,
                            "OFFLINE_TERMINAL_INACTIVE",
                            _(
                                "This sale was made while the till was offline, and the till "
                                "has been deactivated since. Check that the sale is genuine."
                            ),
                        )
                    )
                if variant_gone:
                    txn_warnings.append(
                        _note_sale_reference_changed(
                            order,
                            "OFFLINE_VARIANT_DELETED",
                            _(
                                "This sale was made while the till was offline. A variant of "
                                "%(products)s has been deleted since, so the line is recorded "
                                "without it."
                            )
                            % {"products": ", ".join(variant_gone)},
                        )
                    )
                if owed:
                    txn_warnings.append(
                        _note_gift_card_shortfall(
                            order, txn["payments"], gift_cards, owed, currency
                        )
                    )
                txn_warnings += _note_price_differences(order, pricing, paid, currency, total)
                if unrecorded_discount:
                    txn_warnings.append(
                        _note_unrecorded_discount(
                            order, unrecorded_discount, currency, unrecorded_accepted
                        )
                    )
                if unavailable:
                    txn_warnings.append(_note_unavailable_products(order, unavailable))
                if gift_cards_sold:
                    txn_warnings.append(
                        _note_gift_cards_not_issued(
                            order, gift_cards_sold, txn["payments"], unrecorded_discount, currency
                        )
                    )
                if txn_warnings:
                    # Kept for a repeated upload. update(), not save(): nothing about
                    # the order's payment changed, and saving would wake its receivers.
                    Order.objects.filter(pk=order.pk).update(
                        metadata={**(order.metadata or {}), "offline_warnings": txn_warnings}
                    )

                processed += 1
            warnings.extend(txn_warnings)

        except _SaleRefused as refused:
            failed += 1
            conflicts = conflicts or refused.code == "LOCAL_ID_CONFLICT"
            errors.append({"local_id": local_id, "code": refused.code, "error": refused.message})
        except ObjectDoesNotExist:
            failed += 1
            errors.append(
                {
                    "local_id": local_id,
                    "code": "UNKNOWN_REFERENCE",
                    "error": "The sale names a till, product or variant the shop does not know.",
                }
            )
        except Exception:
            # Not told to the till: it is ours to look into
            logger.exception(f"Could not record offline sale {local_id}")
            failed += 1
            errors.append(
                {
                    "local_id": local_id,
                    "code": "NOT_RECORDED",
                    "error": "Could not record this sale.",
                }
            )

    return Response(
        status=status.HTTP_409_CONFLICT if conflicts else status.HTTP_200_OK,
        data={
            "success": not conflicts,
            "processed": processed,
            "failed": failed,
            "errors": errors,
            # Sales taken that staff should look at: a gift card did not pay all it was
            # put down for, or a product is no longer sold in store
            "warnings": warnings,
            # local_ids recorded by an earlier upload: accepted, nothing done again
            "already_recorded": already_recorded,
        },
    )


@extend_schema(
    summary=_("Get sync status"),
    description=_(
        "Returns the current server time and database counts for sync planning. "
        "Requires staff authentication and valid POS license."
    ),
    responses={
        200: POSSyncStatusSerializer,
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
    },
    tags=["POS - Sync"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def sync_status(request):
    """Get sync status with server time and counts."""
    from django.contrib.auth import get_user_model

    from catalog.models import Product

    User = get_user_model()

    total_products = Product.objects.filter(
        status="published",
        sales_channel__in=["all", "pos_only"],
        is_deleted=False,  # Exclude soft-deleted products from POS sync
    ).count()

    total_customers = User.objects.filter(
        is_active=True,
        is_staff=False,
    ).count()

    return Response(
        {
            "success": True,
            "server_time": timezone.now().isoformat(),
            "total_products": total_products,
            "total_customers": total_customers,
        }
    )


@extend_schema(
    summary=_("Get sync version info"),
    description=_(
        "Returns API version and data schema version for client compatibility checks. "
        "Clients should clear and resync when schema version increases."
    ),
    responses={
        200: OpenApiResponse(description=_("Version information")),
    },
    tags=["POS - Sync"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def sync_version(request):
    """Return version info for sync compatibility."""
    return Response(
        {
            "success": True,
            "api_version": POS_API_VERSION,
            "data_schema_version": POS_DATA_SCHEMA_VERSION,
            "server_time": timezone.now().isoformat(),
        }
    )


@extend_schema(
    summary=_("Upload offline stock adjustments"),
    description=_(
        "Batch upload stock adjustments that were queued while the terminal was "
        "offline. Each adjustment uses an idempotency key to prevent duplicates. "
        "Requires staff authentication, valid POS license, and stock adjustment permission."
    ),
    request=POSOfflineStockAdjustmentUploadSerializer,
    responses={
        200: OpenApiResponse(description=_("Upload results with success/failure per adjustment")),
        400: OpenApiResponse(description=INVALID_REQUEST),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=_("POS license or permission required")),
    },
    tags=["POS - Sync"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def upload_offline_stock_adjustments(request):
    """Upload offline stock adjustments for processing."""
    from django.db.models import F

    from catalog.models import Product, ProductVariant, StockItem, StockMovement
    from pos_api.permissions import check_pos_permission
    from pos_app.models import POSTerminal

    err = check_pos_permission(request, "pos_stock_adjustment")
    if err:
        return err

    serializer = POSOfflineStockAdjustmentUploadSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    adjustments = serializer.validated_data["adjustments"]

    # Resolve terminal warehouse. A valid, active terminal is required so every
    # adjustment targets an explicit warehouse and never mutates an arbitrary
    # matching stock item when a product is stocked in multiple warehouses.
    terminal_uuid = request.headers.get("X-Terminal-UUID")
    if not terminal_uuid:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "TERMINAL_REQUIRED",
                    "message": _("A valid X-Terminal-UUID header is required."),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        terminal = POSTerminal.objects.select_related("warehouse").get(
            uuid=terminal_uuid, is_active=True
        )
    except POSTerminal.DoesNotExist:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "TERMINAL_NOT_FOUND",
                    "message": _("No active terminal matches the provided X-Terminal-UUID."),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    warehouse_id = terminal.warehouse_id
    if not warehouse_id:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "TERMINAL_WAREHOUSE_MISSING",
                    "message": _("The terminal has no warehouse configured."),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    TYPE_MAP = {
        "receive": "adjustment",
        "damage": "damage",
        "recount": "recount",
        "return": "return",
    }

    processed = 0
    skipped = 0
    failed = 0
    errors = []

    for adj in adjustments:
        idem_key = adj["idempotency_key"]

        try:
            with transaction.atomic():
                # Claim the idempotency key atomically: the advisory lock stops a
                # concurrent upload of the same key from also passing this check
                # and applying the adjustment twice (reference_key is not unique
                # — it is shared across the two legs of a stock transfer).
                _advisory_xact_lock(f"pos_offline_stock:{idem_key}")
                if StockMovement.objects.filter(reference_key=idem_key).exists():
                    skipped += 1
                    processed += 1
                    continue

                # Use all_objects to allow adjustments for soft-deleted products (offline adjustments)
                product = Product.all_objects.get(id=adj["product_id"])
                variant = None
                if adj.get("variant_id"):
                    variant = ProductVariant.objects.get(id=adj["variant_id"], product=product)

                stock_filter = {
                    "product": product,
                    "variant": variant,
                    "warehouse_id": warehouse_id,
                }

                stock_item = StockItem.objects.select_for_update().filter(**stock_filter).first()

                adj_type = adj["adjustment_type"]
                qty = adj["quantity"]

                if adj_type == "receive" and not stock_item:
                    from catalog.models import Warehouse

                    wh = Warehouse.objects.get(id=warehouse_id)
                    stock_item = StockItem.objects.create(
                        product=product,
                        variant=variant,
                        warehouse=wh,
                        on_hand=0,
                        allocated=0,
                        low_stock_threshold=5,
                    )

                if not stock_item:
                    raise ValueError(f"No stock item found for product {adj['product_id']}")

                old_on_hand = stock_item.on_hand

                if adj_type in ("receive", "return"):
                    delta = qty
                elif adj_type == "damage":
                    delta = -min(qty, old_on_hand)
                elif adj_type == "recount":
                    delta = qty - old_on_hand
                else:
                    delta = 0

                if delta != 0:
                    StockItem.objects.filter(pk=stock_item.pk).update(on_hand=F("on_hand") + delta)

                StockMovement.objects.create(
                    stock_item=stock_item,
                    movement_type=TYPE_MAP.get(adj_type, "adjustment"),
                    quantity=delta,
                    previous_quantity=old_on_hand,
                    new_quantity=old_on_hand + delta,
                    reason=adj.get("reason", ""),
                    user=request.user,
                    reference_key=idem_key,
                )

                processed += 1

        except Exception as e:
            failed += 1
            errors.append({"idempotency_key": idem_key, "error": str(e)})

    return Response(
        {
            "success": True,
            "processed": processed,
            "skipped": skipped,
            "failed": failed,
            "errors": errors,
        }
    )


def _serialize_sync_order(order, currency):
    """Build a lightweight order dict for offline sync cache."""
    items = []
    for item in order.items.all():
        items.append(
            {
                "id": item.id,
                "product_id": item.product_id,
                "product_name": item.product_name,
                "variant_name": item.variant_name or "",
                "sku": item.sku or "",
                "quantity": item.quantity,
                "unit_price": str(item.unit_price.amount),
                "line_total": str(item.total_price.amount),
            }
        )

    payments = []
    for p in order.pos_payments.all():
        payments.append(
            {
                "method": p.method,
                "method_display": p.get_method_display(),
                "amount": str(p.amount.amount) if hasattr(p.amount, "amount") else str(p.amount),
                "amount_tendered": str(p.amount_tendered)
                if p.amount_tendered is not None
                else None,
                "change_given": str(p.change_given) if p.change_given is not None else None,
                "card_last_four": p.card_last_four or "",
            }
        )

    # For web orders, include web payment info
    if order.channel == "web":
        from payment_providers.models import PaymentTransaction

        txns = PaymentTransaction.objects.filter(
            order=order, transaction_type="charge", status="completed"
        ).select_related("provider_account__component")
        for t in txns:
            payments.append(
                {
                    "method": "card",
                    "method_display": t.provider_account.display_name or "Card",
                    "amount": str(t.amount.amount)
                    if hasattr(t.amount, "amount")
                    else str(t.amount),
                    "amount_tendered": None,
                    "change_given": None,
                    "card_last_four": t.payment_method_last4 or "",
                }
            )

    payment_methods = list({p["method_display"] for p in payments})

    return {
        "id": order.id,
        "order_number": order.order_number,
        "status": order.status,
        "channel": order.channel,
        "items": items,
        "payments": payments,
        "subtotal": str(order.subtotal.amount),
        "tax_amount": str(order.tax_amount.amount),
        "discount_amount": str(order.discount_amount.amount),
        "total": str(order.total_amount.amount),
        "currency": currency,
        "customer_name": order.user.get_full_name() if order.user else None,
        "customer_email": order.email or None,
        "cashier_name": order.cashier.get_full_name() if order.cashier else None,
        "terminal_name": order.pos_terminal.name if order.pos_terminal else None,
        "item_count": len(items),
        "payment_methods": payment_methods,
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
    }


@extend_schema(
    summary=_("Sync orders for offline cache"),
    description=_(
        "Returns orders for offline caching on the POS terminal. "
        "POS orders are prioritised over web orders up to the terminal's sync limit. "
        "Supports delta sync via the 'since' parameter. "
        "Requires staff authentication and valid POS license."
    ),
    parameters=[
        OpenApiParameter(
            "since",
            OpenApiTypes.DATETIME,
            description=_("ISO timestamp for delta sync. Omit for full sync."),
        ),
        OpenApiParameter("page", OpenApiTypes.INT, description=_("Page number (default: 1)")),
        OpenApiParameter(
            "page_size", OpenApiTypes.INT, description=_("Items per page (default: 100, max: 200)")
        ),
    ],
    responses={
        200: POSOrderSyncSerializer(many=True),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
    },
    tags=["POS - Sync"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def order_sync(request):
    """Sync orders for offline cache with POS-priority ordering."""
    from datetime import timedelta

    from orders.models import Order
    from pos_app.models import POSTerminal

    # Resolve terminal config
    terminal_uuid = request.headers.get("X-Terminal-UUID")
    sync_days = 14
    sync_limit = 500
    if terminal_uuid:
        try:
            terminal = POSTerminal.objects.get(uuid=terminal_uuid, is_active=True)
            sync_days = terminal.order_sync_days
            sync_limit = terminal.order_sync_limit
        except POSTerminal.DoesNotExist:
            pass

    since_str = request.query_params.get("since")
    since = parse_datetime(since_str) if since_str else None
    cutoff = timezone.now() - timedelta(days=sync_days)

    page, page_size = _get_pagination_params(request)

    base_qs = (
        Order.objects.filter(
            created_at__gte=cutoff,
            status__in=["processing", "completed", "refunded", "partially_refunded"],
        )
        .select_related(
            "user",
            "cashier",
            "pos_terminal",
        )
        .prefetch_related(
            "items",
            "pos_payments",
        )
    )

    if since:
        # Delta sync: return all changed orders regardless of channel
        orders = base_qs.filter(updated_at__gt=since).order_by("-updated_at")
        total = orders.count()
    else:
        # Full sync: POS orders are always included in full, then web orders
        # fill only the remaining capacity below the terminal's sync_limit.
        # sync_limit caps web orders, never POS orders, so an offline terminal
        # always caches its own sales even when they exceed the limit.
        pos_ids = list(
            base_qs.filter(channel="pos").order_by("-created_at").values_list("id", flat=True)
        )
        remaining = max(0, sync_limit - len(pos_ids))
        web_ids = (
            list(
                base_qs.filter(channel="web")
                .order_by("-created_at")
                .values_list("id", flat=True)[:remaining]
            )
            if remaining > 0
            else []
        )
        all_ids = pos_ids + web_ids
        total = len(all_ids)

        # Paginate the ID list, then fetch in that order
        start = (page - 1) * page_size
        end = start + page_size
        page_ids = all_ids[start:end]

        # Preserve priority ordering
        id_order = {oid: idx for idx, oid in enumerate(page_ids)}
        orders = list(base_qs.filter(id__in=page_ids))
        orders.sort(key=lambda o: id_order.get(o.id, 0))

        results = [_serialize_sync_order(o, str(o.total_amount.currency)) for o in orders]

        return Response(
            {
                "success": True,
                "results": results,
                "count": total,
                "page": page,
                "page_size": page_size,
                "total_pages": max(1, (total + page_size - 1) // page_size),
                "sync_token": timezone.now().isoformat(),
                "config": {
                    "sync_days": sync_days,
                    "sync_limit": sync_limit,
                },
            }
        )

    # Delta sync pagination
    start = (page - 1) * page_size
    end = start + page_size
    orders_page = orders[start:end]

    results = [_serialize_sync_order(o, str(o.total_amount.currency)) for o in orders_page]

    return Response(
        {
            "success": True,
            "results": results,
            "count": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
            "sync_token": timezone.now().isoformat(),
            "config": {
                "sync_days": sync_days,
                "sync_limit": sync_limit,
            },
        }
    )
