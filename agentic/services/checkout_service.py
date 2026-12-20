"""
UCP checkout sessions, mapped onto the store's existing checkout machinery.

The cardinal rule (per the plan's "what NOT to build"): this holds **no** totals,
addresses, line items, shipping method, or payment state of its own. All of that
lives in `cart.CheckoutSession`, which the storefront, POS and now agents share.
This module is a thin translator + orchestrator:

- a UCP checkout session id maps 1:1 to an anonymous `Cart` via its
  `session_key` (`agentic:<id>`), and that cart's `CheckoutSession` IS the
  state;
- pricing, tax, shipping and validation all go through `CartService` /
  `CheckoutService` — never reimplemented here;
- ownership is enforced: a session created by one agent identity cannot be read
  or mutated by another.

Completion (`complete_checkout_session`) drives the shared
`PaymentOrchestrationService` — it creates no order and no payment logic of its
own, it only sequences the existing calls (place_order via the drift gate →
create intent for `amount_due` → confirm with the agent's credential). The REST
binding stays a thin HTTP shell over these functions.
"""

from __future__ import annotations

import logging
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from agentic.services import catalog_service
from agentic.services.catalog_service import money_to_ucp

logger = logging.getLogger(__name__)

SESSION_KEY_PREFIX = "agentic:"

# Marks a session an agent has explicitly canceled. Cancellation is recorded on
# the shared CheckoutSession's metadata (it has no status column of its own), so
# a subsequent read reports `canceled` rather than silently reverting to
# not-ready — and update/complete refuse to act on it.
CANCELED_METADATA_KEY = "agentic_canceled_at"

# The placing agent's trust state when the order was placed (None: no
# signature). The store-wide cap counts an order by this, not by the agent's
# trust now, so promoting or demoting an assistant later in the day doesn't
# move its earlier orders in or out of the day's total.
AGENT_TRUST_METADATA_KEY = "agent_trust_state"

# UCP checkout session statuses (the subset the store can be in).
STATUS_NOT_READY = "not_ready_for_payment"
STATUS_READY = "ready_for_payment"
STATUS_COMPLETED = "completed"
STATUS_CANCELED = "canceled"


class CheckoutError(Exception):
    """A checkout operation the store refuses (bad product, add failure, …)."""

    def __init__(self, code: str, message: str, *, status: int = 400):
        self.code = code
        self.message = message
        self.http_status = status
        self.messages: list[str] = []
        super().__init__(message)

    def with_messages(self, messages) -> CheckoutError:
        """Attach human-readable validation messages (e.g. from validate_checkout)."""
        self.messages = list(messages or [])
        return self


def _session_key(checkout_id: str) -> str:
    return f"{SESSION_KEY_PREFIX}{checkout_id}"


def _agent_id(agent) -> str | None:
    return str(agent.id) if agent is not None else None


def _is_canceled(session) -> bool:
    """Whether the agent has canceled this session (recorded in its metadata)."""
    return bool((session.metadata or {}).get(CANCELED_METADATA_KEY))


# Per-checkout mutex shared by completion and cancellation so the two can never
# interleave (a cancel racing an in-flight charge, or two concurrent completes).
COMPLETE_LOCK_TTL = 120  # seconds


def _complete_lock_key(checkout_id: str) -> str:
    return f"agentic:complete-lock:{checkout_id}"


# --------------------------------------------------------------------------- #
# Loading / ownership
# --------------------------------------------------------------------------- #


def load_session(checkout_id: str, agent):
    """
    Return the `CheckoutSession` for a UCP checkout id, or None.

    Enforces ownership: a session stamped with a different agent identity is
    treated as not found (never a 403 that would confirm its existence). That
    includes moving between signed and unsigned in either direction: a session
    opened without a signature belongs to unsigned callers only.
    """
    from cart.models import Cart

    try:
        cart = Cart.objects.select_related("checkout_session").get(
            session_key=_session_key(checkout_id), user__isnull=True
        )
    except Cart.DoesNotExist:
        return None
    session = getattr(cart, "checkout_session", None)
    if session is None:
        return None
    # If the session is owned by a specific agent, ONLY that agent may touch it —
    # including when the caller is anonymous (allow_unverified_checkout). Skipping
    # this for agent=None would turn the checkout id into an unscoped bearer token
    # for someone else's money-moving session. And a session opened WITHOUT a
    # signature stays unsigned: a signed agent completing it would be checked
    # against its own limits while the order is stamped unsigned, so the order
    # would count against neither that agent's daily cap nor the unsigned one.
    owner = (session.metadata or {}).get("agent_identity_id")
    if owner != _agent_id(agent):
        return None
    return session


# --------------------------------------------------------------------------- #
# Buyer / fulfillment application (all through CheckoutService)
# --------------------------------------------------------------------------- #


def _apply_buyer(session, buyer: dict) -> None:
    """Set shipping/billing address + contact from a UCP buyer block."""
    from cart.services.checkout_service import CheckoutService

    email = buyer.get("email") or ""
    name = buyer.get("name") or ""
    shipping = buyer.get("shipping_address")
    billing = buyer.get("billing_address")

    if session.cart.requires_shipping:
        if not shipping:
            raise CheckoutError("shipping_address_required", "A shipping address is required.")
        ok, msg = CheckoutService.set_shipping_address(
            session, address_data=shipping, email=email, phone=shipping.get("phone", "")
        )
        if not ok:
            raise CheckoutError("invalid_shipping_address", msg)

    if billing:
        ok, msg = CheckoutService.set_billing_address(
            session,
            same_as_shipping=False,
            address_data=billing,
            contact_name=name,
            email=email,
        )
    elif session.cart.requires_shipping:
        ok, msg = CheckoutService.set_billing_address(
            session, same_as_shipping=True, contact_name=name, email=email
        )
    else:
        # Digital-only cart with no billing block: the shipping block, if any,
        # doubles as billing; otherwise validation will surface the gap.
        if not shipping:
            raise CheckoutError("billing_address_required", "A billing address is required.")
        ok, msg = CheckoutService.set_billing_address(
            session,
            same_as_shipping=False,
            address_data=shipping,
            contact_name=name,
            email=email,
        )
    if not ok:
        raise CheckoutError("invalid_billing_address", msg)


def _autoselect_provider(session) -> None:
    """
    Pick a gateway for the session when one is needed and not yet set.

    Agent orders are gateway-only (no customer gift-card/wallet tenders), so the
    provider is simply the store's first available connected gateway for the
    destination. If none is available the session just stays not-ready.
    """
    from cart.services.checkout_service import CheckoutService

    if session.amount_due.amount <= 0 or session.payment_provider_id:
        return
    providers = CheckoutService.get_available_payment_providers(session)
    if providers:
        CheckoutService.set_payment_method(session, str(providers[0].id))


# --------------------------------------------------------------------------- #
# Agent policy (caps, digital goods)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class _Limits:
    """The spending limits one checkout is held to (a None cap means no cap)."""

    max_order: Any
    daily_cap: Any
    allow_digital_goods: bool
    # Shared by every non-verified assistant and unsigned checkout (AgenticSettings).
    store_daily_cap: Any = None


# Serialises completions whose daily cap is counted across more than one agent
# identity (orders placed without a signature, counted together, and the
# store-wide cap for all assistants). A Postgres
# advisory lock rather than a row lock on AgenticSettings: that row is the
# AgentEvent chain mutex every signed request appends through, and this lock is
# held while the payment provider creates the intent.
_STORE_AGENT_SPEND_LOCK = "agentic:store-agent-spend"


# How long a completion waits for the lock of a spending cap it shares with
# another completion, which may be waiting on its payment provider meanwhile.
# Past this it is refused with a 409 to retry, rather than hanging.
CAP_LOCK_WAIT = "10s"


def _is_lock_timeout(exc) -> bool:
    """Whether a database error is Postgres giving up on a lock (lock_not_available)."""
    cause = exc.__cause__
    return "55P03" in (getattr(cause, "sqlstate", None), getattr(cause, "pgcode", None))


@contextmanager
def _bounded_lock_wait():
    """
    Wait at most CAP_LOCK_WAIT for the locks taken inside; refuse with a 409 past it.

    Sets Postgres' lock_timeout for the statements inside only, then puts back
    what it was, so the order placement that follows waits as it always has.
    It is put back on the way out whatever happened, unless a database error
    has failed the transaction: then nothing more can run in it, and the
    setting (local to the transaction) ends with its rollback.
    """
    from django.db import DatabaseError, OperationalError, connection

    with connection.cursor() as cursor:
        cursor.execute("SELECT current_setting('lock_timeout')")
        previous = cursor.fetchone()[0]
        cursor.execute("SELECT set_config('lock_timeout', %s, true)", [CAP_LOCK_WAIT])
    transaction_failed = False
    try:
        yield
    except DatabaseError as exc:
        transaction_failed = True
        if isinstance(exc, OperationalError) and _is_lock_timeout(exc):
            raise CheckoutError(
                "limit_busy",
                "Another order is being placed under the same spending limit; "
                "try again in a moment.",
                status=409,
            ) from exc
        raise
    finally:
        if not transaction_failed:
            with connection.cursor() as cursor:
                cursor.execute("SELECT set_config('lock_timeout', %s, true)", [previous])


def _lock_store_agent_spend() -> None:
    """Take the store-wide agent-spend lock until the current transaction ends."""
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [_STORE_AGENT_SPEND_LOCK])


def _own_or_default(own, default):
    """An assistant's own cap, or the store's default when its own is blank."""
    return own if own is not None else default


def _limits_for(agent, *, lock: bool = False) -> _Limits | None:
    """
    The limits this caller's checkout is held to, or None for a verified agent.

    A signed agent is held to its own AgentPolicy, where a blank cap means the
    store's default cap as it is now. A caller without a signature, possible
    only when the merchant allows unverified checkout, is held to the store's
    defaults, so leaving the signature off never gets round them. A verified
    agent's promotion is the merchant's deliberate removal of limits.

    Every non-verified caller is also held to the store-wide daily cap for all
    assistants, if the merchant set one.

    With `lock`, completions that share a daily cap are serialised until the
    transaction ends (the agent's policy row first, then, when a cap counts
    orders store-wide, the store-wide agent-spend lock), so the caller must be
    inside `transaction.atomic()`.
    """
    from agentic.models import AgenticSettings, AgentIdentity, AgentPolicy

    if agent is not None and agent.trust_state == AgentIdentity.TRUST_VERIFIED:
        return None
    store = AgenticSettings.get_settings()
    if agent is None:
        limits = _Limits(
            max_order=store.default_max_order_amount,
            daily_cap=store.default_daily_spend_cap,
            allow_digital_goods=store.default_allow_digital_goods,
            store_daily_cap=store.store_daily_spend_cap,
        )
        counted_store_wide = limits.daily_cap is not None or limits.store_daily_cap is not None
    else:
        policy = AgentPolicy.for_agent(agent)
        if lock:
            # Serialise this agent's completions; read the caps as they are now.
            policy = AgentPolicy.objects.select_for_update().get(pk=policy.pk)
        limits = _Limits(
            max_order=_own_or_default(policy.max_order_amount, store.default_max_order_amount),
            daily_cap=_own_or_default(policy.daily_spend_cap, store.default_daily_spend_cap),
            allow_digital_goods=policy.allow_digital_goods,
            store_daily_cap=store.store_daily_spend_cap,
        )
        counted_store_wide = limits.store_daily_cap is not None
    if lock and counted_store_wide:
        _lock_store_agent_spend()
    return limits


def _digital_goods_refused() -> CheckoutError:
    return CheckoutError(
        "digital_goods_not_allowed",
        "This assistant is not allowed to buy digital products from this store.",
        status=403,
    )


def _requests_digital_goods(line_items: list) -> bool:
    """
    Whether any requested sellable product is digital or is a bundle holding one.

    Only products an agent may see are looked at, so a hidden or draft product
    is answered "not available" (404) by the line-item checks, never "not
    allowed" (403), which would tell the agent it exists.
    """
    from django.db.models import Q

    product_ids = set()
    for li in line_items:
        try:
            product_ids.add(int(li["product_id"]))
        except (KeyError, TypeError, ValueError):
            continue  # the line-item loop reports a malformed line
    if not product_ids:
        return False
    return (
        catalog_service.sellable_products()
        .filter(pk__in=product_ids)
        .filter(Q(is_digital=True) | Q(bundle_items__component_product__is_digital=True))
        .exists()
    )


def _start_of_store_day():
    """Midnight today in the store's time zone (SiteSettings.default_timezone)."""
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    from django.utils import timezone

    from core.utils import get_site_settings

    try:
        tz = ZoneInfo(get_site_settings().default_timezone or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        tz = ZoneInfo("UTC")
    return timezone.now().astimezone(tz).replace(hour=0, minute=0, second=0, microsecond=0)


def _currency_mismatch(agent, detail: str) -> CheckoutError:
    # Fail closed: comparing amounts in two currencies would need an exchange
    # rate, and a stale or marked-up rate could let an order through a cap.
    logger.warning("Agent %s refused: %s", agent.pk if agent else "(unsigned)", detail)
    return CheckoutError(
        "limit_currency_mismatch",
        "This assistant's spending limit is set in another currency, so the store "
        "can't check this order against it.",
        status=403,
    )


# PaymentIntent statuses in which a payment is still under way: a provider can
# still turn it into money.
_OPEN_INTENT_STATUSES = (
    "created",
    "requires_payment_method",
    "requires_confirmation",
    "requires_action",
    "processing",
)


def _orders_using_allowance(orders):
    """
    Narrow agent orders to those that use up spending allowance: all but cancelled ones.

    A cancelled order still counts while its provider may collect a payment for
    it: a payment still under way, or one the provider could not close (marked
    `still_payable`). Payment status "failed" is no way out: such an order is
    awaiting payment and can still be paid.
    """
    from django.db.models import Exists, OuterRef, Q

    from payment_providers.models import PaymentIntent

    collectable = PaymentIntent.objects.filter(order=OuterRef("pk")).filter(
        Q(status__in=_OPEN_INTENT_STATUSES) | Q(metadata__still_payable=True)
    )
    return orders.exclude(Q(status="cancelled") & ~Exists(collectable))


def _close_declined_attempt(order, session) -> bool:
    """
    Cancel the order of a declined agent payment once its provider has closed the payment.

    A decline does not end a payment everywhere: a Stripe payment goes back to
    waiting for another card, and a PayPal approval stays valid for hours. So
    the payment is closed at the provider first, as for a customer who pays
    again. Only if the provider confirms is the order cancelled, its stock
    going back to the checkout's cart, which the agent may complete again.
    Otherwise the order stays and keeps counting against the spending caps.
    Returns whether the order was cancelled.
    """
    from django.db import transaction

    from payment_providers.services.checkout_attempts import (
        Closing,
        cancel_unpaid_order,
        close_order_payments,
        lock_checkout_of,
    )

    with transaction.atomic():
        lock_checkout_of(order)
        if close_order_payments(order) is not Closing.CLOSED:
            return False
        return cancel_unpaid_order(order, payment_closed=True, cart=session.cart)


def _todays_agent_orders(*, checkout_id: str, placed_order_id=None):
    """
    Agent orders placed today that use up allowance, the one being checked left out.

    Today is since midnight in the store's time zone. Cancelled orders are left
    out (see `_orders_using_allowance`). Once this completion has placed its
    order (`placed_order_id`), only that order is left out: it is the amount
    being checked. Before then, this checkout's orders that aren't cancelled
    are left out, as this completion reuses or closes them; a cancelled one it
    could not close (still collectable) counts.
    """
    from django.db.models import Q

    from orders.models import Order

    orders = _orders_using_allowance(
        Order.objects.filter(channel="agent", created_at__gte=_start_of_store_day())
    )
    if placed_order_id is not None:
        return orders.exclude(pk=placed_order_id)
    return orders.filter(
        Q(metadata__ucp_checkout_id__isnull=True)
        | ~Q(metadata__ucp_checkout_id=checkout_id)
        | Q(status="cancelled")
    )


def _sum_in_currency(orders, currency: str) -> Decimal | None:
    """The orders' totals added up in the database, or None if any is in another currency."""
    from django.db.models import Sum

    if orders.exclude(total_amount_currency=currency).exists():
        return None
    total = orders.aggregate(total=Sum("total_amount"))["total"]
    return Decimal(getattr(total, "amount", total) or 0)


def _today_agent_spend(
    agent, *, currency: str, checkout_id: str, placed_order_id=None
) -> Decimal | None:
    """
    What the agent's orders placed today add up to, or None if any is in another currency.

    Counts every agent order stamped with this agent's id, paid or not yet
    paid (see `_todays_agent_orders` for which). For `agent=None` it counts
    every agent order placed without a signature, together, store-wide.
    """
    from django.db.models import Q

    orders = _todays_agent_orders(checkout_id=checkout_id, placed_order_id=placed_order_id)
    if agent is not None:
        orders = orders.filter(metadata__agent_identity_id=_agent_id(agent))
    else:
        orders = orders.filter(
            Q(metadata__agent_identity_id=None) | Q(metadata__agent_identity_id__isnull=True)
        )
    return _sum_in_currency(orders, currency)


def _today_store_agent_spend(
    *, currency: str, checkout_id: str, placed_order_id=None
) -> Decimal | None:
    """
    What all agent orders today add up to, verified assistants' left out; None if mixed currency.

    The orders counted under the store-wide cap for all assistants: every agent
    order except those placed by an assistant that was verified when it placed
    them (recorded on the order, see AGENT_TRUST_METADATA_KEY). An order with
    no recorded trust, placed before it was recorded, counts. Same day and
    exclusions as `_todays_agent_orders`.
    """
    from django.db.models import Q

    from agentic.models import AgentIdentity

    orders = _todays_agent_orders(checkout_id=checkout_id, placed_order_id=placed_order_id).filter(
        Q(**{f"metadata__{AGENT_TRUST_METADATA_KEY}__isnull": True})
        | ~Q(**{f"metadata__{AGENT_TRUST_METADATA_KEY}": AgentIdentity.TRUST_VERIFIED})
    )
    return _sum_in_currency(orders, currency)


def _check_spend(limits: _Limits, agent, amount, *, checkout_id: str, placed_order_id=None) -> None:
    """
    Refuse `amount` (Money) if it breaks the max order value or a daily cap.

    `placed_order_id` is the order `amount` is the total of, once placed (see
    `_todays_agent_orders` for what that changes).
    """
    currency = str(amount.currency)

    cap = limits.max_order
    if cap is not None:
        if str(cap.currency) != currency:
            raise _currency_mismatch(
                agent, f"its max order value is in {cap.currency}, the order in {currency}"
            )
        if amount.amount > cap.amount:
            raise CheckoutError(
                "order_limit_exceeded",
                "This order is above the largest order this assistant may place.",
                status=403,
            )

    daily = limits.daily_cap
    if daily is not None:
        if str(daily.currency) != currency:
            raise _currency_mismatch(
                agent, f"its daily spend cap is in {daily.currency}, the order in {currency}"
            )
        spent = _today_agent_spend(
            agent, currency=currency, checkout_id=checkout_id, placed_order_id=placed_order_id
        )
        if spent is None:
            raise _currency_mismatch(
                agent, f"it has orders today in a currency other than {currency}"
            )
        if spent + amount.amount > daily.amount:
            raise CheckoutError(
                "daily_limit_exceeded",
                "This order would take this assistant over its daily spending limit.",
                status=403,
            )

    store_cap = limits.store_daily_cap
    if store_cap is not None:
        if str(store_cap.currency) != currency:
            raise _currency_mismatch(
                agent,
                f"the daily cap for all assistants is in {store_cap.currency}, "
                f"the order in {currency}",
            )
        spent = _today_store_agent_spend(
            currency=currency, checkout_id=checkout_id, placed_order_id=placed_order_id
        )
        if spent is None:
            raise _currency_mismatch(
                agent, f"assistants have orders today in a currency other than {currency}"
            )
        if spent + amount.amount > store_cap.amount:
            raise CheckoutError(
                "store_daily_limit_exceeded",
                "This order would take AI assistant orders over this store's daily limit.",
                status=403,
            )


def _enforce_agent_policy(agent, session, *, checkout_id: str) -> _Limits | None:
    """
    Refuse a checkout the caller's limits do not allow; raises CheckoutError (403).

    Checks digital goods, the single-order cap, the daily spend cap and the
    store-wide daily cap for all assistants (see `_limits_for` for whose limits
    apply). It locks what the daily caps are counted under, so the caller must
    be inside `transaction.atomic()` and keep it open until the order has been
    placed: a second completion counted under the same cap then waits here and
    counts this order. A cap in a currency
    other than the order's refuses the order. Waiting for that lock is bounded
    (409 `limit_busy` past CAP_LOCK_WAIT). Returns the limits applied, or None
    for a verified agent.
    """
    with _bounded_lock_wait():
        limits = _limits_for(agent, lock=True)
    if limits is None:
        return None
    if (
        not limits.allow_digital_goods
        and session.cart.items.filter(product__is_digital=True).exists()
    ):
        raise _digital_goods_refused()
    _check_spend(limits, agent, session.total_amount, checkout_id=checkout_id)
    return limits


# --------------------------------------------------------------------------- #
# Create / update
# --------------------------------------------------------------------------- #


def create_checkout_session(*, agent, line_items: list[dict], buyer: dict | None = None) -> str:
    """
    Create a UCP checkout session from line items and return its id.

    `line_items` is `[{"product_id": int, "quantity": int, "variant_id"?: int}]`.
    Only agent-visible/sellable products are accepted (via catalog_service).
    Digital products are refused (403) when the caller's limits don't allow them
    (an agent's policy, or the store defaults for a caller without a signature).
    """
    from cart.services.cart_service import CartService
    from cart.services.checkout_service import CheckoutService

    if not isinstance(line_items, list) or not line_items:
        raise CheckoutError("empty_cart", "A non-empty line_items list is required.")
    if buyer is not None and not isinstance(buyer, dict):
        raise CheckoutError("invalid_buyer", "buyer must be an object.")

    # Refuse digital goods the agent may not buy before anything is put in a
    # cart (adding reserves stock). Completion checks the cart again.
    limits = _limits_for(agent)
    if limits is not None and not limits.allow_digital_goods:
        if _requests_digital_goods(line_items):
            raise _digital_goods_refused()

    checkout_id = uuid.uuid4().hex
    cart = CartService.get_or_create_cart(session_key=_session_key(checkout_id))

    for li in line_items:
        try:
            product_id = int(li["product_id"])
            quantity = int(li.get("quantity", 1))
        except (KeyError, TypeError, ValueError) as exc:
            raise CheckoutError("invalid_line_item", "Malformed line item.") from exc
        if quantity < 1:
            raise CheckoutError("invalid_quantity", "Quantity must be at least 1.")
        # get_product only returns sellable, agent-visible products — this is
        # the visibility gate: a hidden product simply doesn't exist to an agent.
        if catalog_service.get_product(product_id) is None:
            raise CheckoutError(
                "unknown_product", f"Product {product_id} is not available.", status=404
            )
        # A variant must be an ACTIVE variant of that product. CartService only
        # checks the variant belongs to the product, not that it is active, so an
        # inactive/hidden variant (never exposed by the catalog) could otherwise
        # be ordered — possibly at a stale price. Gate it here.
        variant_id = li.get("variant_id")
        if variant_id is not None:
            from catalog.models import ProductVariant

            if not ProductVariant.objects.filter(
                id=variant_id, product_id=product_id, is_active=True
            ).exists():
                raise CheckoutError(
                    "unknown_variant", f"Variant {variant_id} is not available.", status=404
                )
        ok, msg, _item = CartService.add_item(
            cart, product_id=product_id, quantity=quantity, variant_id=variant_id
        )
        if not ok:
            raise CheckoutError("add_item_failed", msg)

    session = CheckoutService.get_or_create_session(cart)
    session.metadata = {
        **(session.metadata or {}),
        "channel": "agent",
        "ucp_checkout_id": checkout_id,
        "agent_identity_id": _agent_id(agent),
    }
    session.save(update_fields=["metadata"])

    if buyer:
        _apply_buyer(session, buyer)
    session.recalculate_totals()
    session.refresh_from_db()
    _autoselect_provider(session)
    return checkout_id


def update_checkout_session(
    checkout_id: str,
    agent,
    *,
    buyer: dict | None = None,
    fulfillment_option_id: int | None = None,
):
    """Apply buyer/fulfillment changes to an existing session. Returns the model."""
    from cart.services.checkout_service import CheckoutService

    session = load_session(checkout_id, agent)
    if session is None:
        raise CheckoutError("not_found", "No such checkout session.", status=404)
    if _is_canceled(session):
        raise CheckoutError("checkout_canceled", "This checkout has been canceled.", status=409)

    if buyer is not None and not isinstance(buyer, dict):
        raise CheckoutError("invalid_buyer", "buyer must be an object.")
    if buyer:
        _apply_buyer(session, buyer)
    if fulfillment_option_id is not None:
        try:
            method_id = int(fulfillment_option_id)
        except (TypeError, ValueError) as exc:
            raise CheckoutError("invalid_fulfillment_option", "Bad option id.") from exc
        ok, msg = CheckoutService.set_shipping_method(session, method_id)
        if not ok:
            raise CheckoutError("invalid_fulfillment_option", msg)

    session.recalculate_totals()
    session.refresh_from_db()
    _autoselect_provider(session)
    return session


def cancel_checkout_session(checkout_id: str, agent) -> dict[str, Any]:
    """
    Cancel an agent's in-progress checkout session so it can no longer be paid.

    Cancel acts only on a PRE-ORDER session — a session whose completion has not
    yet produced an order — so it is a pure state transition with no stock to
    release. It records the cancellation on the session and returns it in UCP
    shape with a `canceled` status. Idempotent — canceling an already-canceled
    session repeats the canceled view without error.

    It refuses (409) rather than mislead in three cases: a completion is in flight
    (`completion_in_progress` — it shares completion's lock); a payment could still
    settle out-of-band (`payment_in_progress`); or a completion attempt already
    produced an order — paid (`already_completed`) or unpaid/retryable
    (`order_pending`, whose held stock allocation is the order lifecycle's to
    release, not this path's). An unknown id is 404, kept distinct from a paid
    order so an agent is never told its own order does not exist.
    """
    from django.core.cache import cache
    from django.utils import timezone

    lock_key = _complete_lock_key(checkout_id)
    if not cache.add(lock_key, "1", COMPLETE_LOCK_TTL):
        raise CheckoutError(
            "completion_in_progress",
            "This checkout is being completed and can't be canceled.",
            status=409,
        )
    try:
        session = load_session(checkout_id, agent)
        if session is None:
            order = find_completed_order(checkout_id, agent)
            if order is not None:
                raise CheckoutError(
                    "already_completed",
                    "This checkout is already completed and cannot be canceled.",
                    status=409,
                )
            raise CheckoutError("not_found", "No such checkout session.", status=404)

        if not _is_canceled(session):
            # Cancel only ever acts on a PRE-ORDER session. Refuse if a payment
            # attempt could still settle out-of-band — a 3DS redirect
            # (`requires_action`) or async `processing` intent can be completed by
            # the provider/webhook even after we mark the session canceled, which
            # would pay an order we reported as canceled.
            if _has_settleable_intent(session):
                raise CheckoutError(
                    "payment_in_progress",
                    "A payment is in progress; wait for it to finish before canceling.",
                    status=409,
                )
            # And refuse if a completion attempt has already produced an order:
            # a paid one is `already_completed`; an unpaid one (a failed/retryable
            # attempt) holds a stock allocation and belongs to the order lifecycle,
            # not a checkout-session metadata stamp — stamping `canceled` here would
            # both mislead and strand that allocation. The agent manages the order.
            # A cancelled order (a declined payment closed at its provider) holds
            # nothing and stands in no one's way.
            existing_order = find_completed_order(checkout_id, agent)
            if existing_order is not None and existing_order.status != "cancelled":
                if getattr(existing_order, "payment_status", "") == "paid":
                    raise CheckoutError(
                        "already_completed",
                        "This checkout is already completed and cannot be canceled.",
                        status=409,
                    )
                raise CheckoutError(
                    "order_pending",
                    "This checkout has a pending order from a payment attempt; "
                    "resolve that order rather than canceling the checkout.",
                    status=409,
                )
            session.metadata = {
                **(session.metadata or {}),
                CANCELED_METADATA_KEY: timezone.now().isoformat(),
            }
            session.save(update_fields=["metadata"])

        return build_ucp_checkout_session(session, checkout_id)
    finally:
        cache.delete(lock_key)


# Payment-intent statuses that a provider/webhook can still turn into a paid
# order after the fact — cancellation must not race these.
_SETTLEABLE_INTENT_STATUSES = ("requires_action", "processing")


def _has_settleable_intent(session) -> bool:
    """Whether this session has a payment intent that could still settle."""
    try:
        return session.payment_intents.filter(status__in=_SETTLEABLE_INTENT_STATUSES).exists()
    except Exception:
        # No related manager / query error → be safe and treat as none in flight;
        # the shared completion lock is the primary guard against a live charge.
        return False


# --------------------------------------------------------------------------- #
# UCP projection
# --------------------------------------------------------------------------- #


def _derive_status(session, order=None) -> tuple[str, list[str]]:
    from cart.services.checkout_service import CheckoutService

    if order is not None and getattr(order, "payment_status", "") == "paid":
        return STATUS_COMPLETED, []
    valid, errors = CheckoutService.validate_checkout(session)
    return (STATUS_READY if valid else STATUS_NOT_READY), list(errors or [])


def _line_items(session) -> list[dict]:
    # Top-level items only — bundle children are priced into their parent and
    # must not appear as separate lines (the same rule as the tax fix).
    items = session.cart.items.filter(parent_bundle__isnull=True).select_related(
        "product", "variant"
    )
    out = []
    for it in items:
        out.append(
            {
                "id": str(it.id),
                "product_id": str(it.product_id),
                "variant_id": str(it.variant_id) if it.variant_id else None,
                "title": it.product.name if it.product else "",
                "quantity": it.quantity,
                "unit_price": money_to_ucp(it.unit_price),
                "total": money_to_ucp(it.total_price),
            }
        )
    return out


def _fulfillment(session) -> dict | None:
    if not session.cart.requires_shipping:
        return None
    options = []
    for m in session.get_available_shipping_methods():
        from djmoney.money import Money

        price = Money(str(m.get("final_cost", 0)), m.get("currency", "USD"))
        options.append(
            {
                "id": str(m.get("id")),
                "label": m.get("name", ""),
                "description": m.get("description", ""),
                "price": money_to_ucp(price),
                "estimated_delivery": m.get("estimated_delivery"),
                "min_days": m.get("min_delivery_days"),
                "max_days": m.get("max_delivery_days"),
            }
        )
    return {
        "selected_option_id": (
            str(session.selected_shipping_method_id)
            if session.selected_shipping_method_id
            else None
        ),
        "options": options,
    }


def build_ucp_checkout_session(
    session, checkout_id: str, *, order=None, continue_url: str | None = None
) -> dict[str, Any]:
    """Project a store CheckoutSession (+ optional Order) into UCP shape."""
    if _is_canceled(session):
        status, messages = STATUS_CANCELED, []
    else:
        status, messages = _derive_status(session, order)
    if status == STATUS_CANCELED:
        payment_status = "canceled"
    elif status == STATUS_COMPLETED:
        payment_status = "completed"
    else:
        payment_status = "requires_payment"
    payment = {
        "status": payment_status,
        # Escalation: a human can finish this in the storefront if the agent
        # cannot complete it headlessly. Best-effort; may be None. A canceled
        # session offers no continue_url — there is nothing left to finish.
        "continue_url": None if status == STATUS_CANCELED else continue_url,
    }
    body: dict[str, Any] = {
        "id": checkout_id,
        "status": status,
        "currency": str(session.total_amount.currency),
        "line_items": _line_items(session),
        "buyer": _buyer_view(session),
        "fulfillment": _fulfillment(session),
        "totals": {
            "subtotal": money_to_ucp(session.subtotal),
            "shipping": money_to_ucp(session.shipping_cost),
            "tax": money_to_ucp(session.tax_amount),
            "discount": money_to_ucp(session.discount_amount),
            "total": money_to_ucp(session.total_amount),
            "amount_due": money_to_ucp(session.amount_due),
        },
        "payment": payment,
        "messages": messages,
    }
    if order is not None:
        body["order"] = {
            "id": str(order.id),
            "number": getattr(order, "order_number", "") or str(order.id),
            "status": getattr(order, "payment_status", ""),
        }
    return body


def _buyer_view(session) -> dict | None:
    email = (session.metadata or {}).get("email")
    name = (session.metadata or {}).get("contact_name")
    if not (email or name):
        return None
    return {"email": email, "name": name}


# --------------------------------------------------------------------------- #
# Completion (drives PaymentOrchestrationService — moves money)
# --------------------------------------------------------------------------- #


def find_completed_order(checkout_id: str, agent):
    """
    The Order a UCP checkout produced, if it has been paid.

    After a successful charge the CheckoutSession is deleted, so a later GET
    resolves through the Order instead (matched on the ucp_checkout_id stamped
    into its metadata, scoped to the owning agent, or to unsigned callers for an
    order placed without a signature, as in `load_session`).
    """
    from orders.models import Order

    order = (
        Order.objects.filter(channel="agent", metadata__ucp_checkout_id=checkout_id)
        .order_by("-created_at")
        .first()
    )
    if order is None:
        return None
    owner = (order.metadata or {}).get("agent_identity_id")
    if owner != _agent_id(agent):
        return None
    return order


def _order_view(checkout_id: str, order) -> dict[str, Any]:
    """A completed UCP checkout session projected from a paid Order."""
    return {
        "id": checkout_id,
        "status": STATUS_COMPLETED,
        "currency": str(order.total_amount.currency),
        "line_items": [
            {
                "id": str(oi.id),
                "product_id": str(oi.product_id) if oi.product_id else None,
                "title": oi.product_name,
                "quantity": oi.quantity,
                "unit_price": money_to_ucp(oi.unit_price),
                "total": money_to_ucp(oi.total_price),
            }
            for oi in order.items.all()
        ],
        "buyer": {"email": order.email, "name": order.billing_name or order.shipping_name},
        "fulfillment": None,
        "totals": {
            "subtotal": money_to_ucp(order.subtotal),
            "shipping": money_to_ucp(order.shipping_cost),
            "tax": money_to_ucp(order.tax_amount),
            "discount": money_to_ucp(order.discount_amount),
            "total": money_to_ucp(order.total_amount),
            "amount_due": money_to_ucp(order.total_amount * 0),
        },
        "payment": {"status": "completed", "continue_url": None},
        "messages": [],
        "order": {
            "id": str(order.id),
            "number": getattr(order, "order_number", "") or str(order.id),
            "status": getattr(order, "payment_status", ""),
        },
        "mandate": _mandate_view(checkout_id),
        "payment_mandate": _payment_mandate_view(checkout_id),
    }


def _payment_method_label(session) -> str:
    """
    A non-identifying label for the paying gateway for the payment mandate.

    Built from the provider's display name / component name only — deliberately
    NOT ``str(provider)``, whose ``__str__`` appends the merchant's admin
    username. The mandate's claims are cleartext-readable and handed to the
    calling agent and the payment network, so the label must carry no operator
    identity and no credential/PAN.
    """
    provider = getattr(session, "payment_provider", None)
    if provider is None:
        return ""
    try:
        return provider.display_name or provider.component.name
    except Exception:
        return ""


def _mandate_view(checkout_id: str) -> dict | None:
    """The AP2 checkout mandate for this checkout, if one was issued."""
    from agentic.services import mandate_service

    mandate = mandate_service.checkout_mandate_for_checkout(checkout_id)
    if mandate is None:
        return None
    return {
        "format": "ap2-checkout-mandate+sd-jwt",
        "alg": mandate.alg,
        "kid": mandate.kid,
        "value": mandate.sd_jwt,
    }


def _payment_mandate_view(checkout_id: str) -> dict | None:
    """The AP2 payment mandate for this checkout, if one was issued."""
    from agentic.services import mandate_service

    mandate = mandate_service.payment_mandate_for_checkout(checkout_id)
    if mandate is None:
        return None
    return {
        "format": "ap2-payment-mandate+sd-jwt",
        "alg": mandate.alg,
        "kid": mandate.kid,
        "value": mandate.sd_jwt,
    }


def get_mandate(checkout_id: str, agent) -> dict | None:
    """
    The AP2 mandate for a completed checkout, scoped to the owning agent.

    Returns None when the checkout isn't the agent's, isn't completed, or no
    mandate was issued (e.g. the store has no AP2 key) — the binding maps that
    to 404 either way, never confirming another agent's checkout.
    """
    order = find_completed_order(checkout_id, agent)
    if order is None:
        return None
    return _mandate_view(checkout_id)


def get_checkout_view(checkout_id: str, agent, *, continue_url: str | None = None) -> dict | None:
    """Retrieve a UCP checkout session by id — live session first, else its order."""
    session = load_session(checkout_id, agent)
    if session is not None:
        return build_ucp_checkout_session(session, checkout_id, continue_url=continue_url)
    order = find_completed_order(checkout_id, agent)
    if order is not None:
        return _order_view(checkout_id, order)
    return None


def complete_checkout_session(
    checkout_id: str,
    agent,
    *,
    payment: dict,
    attested_total: dict | None = None,
    return_url: str = "",
    cancel_url: str = "",
    continue_url: str | None = None,
) -> dict[str, Any]:
    """
    Charge and place an agent's checkout.

    `payment` is the agent's payment credential passed straight to the provider.
    In production this should be a DELEGATED PAYMENT TOKEN (an agent network
    token), NOT a raw PAN — accepting raw card numbers here would pull the
    merchant's server into PCI DSS scope. Raw card data (`{"card": {...}}`) is
    the Test Gateway sandbox path only. The credential is never logged or stored
    in order/intent metadata.
    `attested_total`, if given, is the UCP money the agent asserts it is paying;
    a mismatch against the freshly-priced total refuses with `price_changed`
    (the agent must re-read and re-confirm) — this is the checkout-time price
    lock. The drift gate inside place_order remains the deeper backstop.
    Unless the agent is verified, its limits (its AgentPolicy, or the store's
    defaults for a caller without a signature) are enforced before any order
    is placed: digital goods, the max order value and the daily spend cap
    (403 `digital_goods_not_allowed` / `order_limit_exceeded` /
    `daily_limit_exceeded` / `store_daily_limit_exceeded` /
    `limit_currency_mismatch`). The caps are checked
    again against the placed order's own total in the same transaction, and
    the order is rolled back if it breaks them.

    Returns a UCP checkout-session body. Raises CheckoutError on refusal.
    """
    from django.core.cache import cache
    from django.db import transaction
    from djmoney.money import Money

    from cart.services.checkout_service import CheckoutService
    from commerce.errors import QuoteDriftError
    from payment_providers.services.payment_orchestration_service import (
        PaymentOrchestrationService,
    )

    # Serialise completion per checkout: two concurrent completes (e.g. distinct
    # Idempotency-Keys) could otherwise both pass the pre-checks and each raise a
    # gateway intent before the first deletes the session — a double charge. A
    # short cache lock lets only one completion run at a time; the loser is told
    # to retry (by which point the winner has finished and it replays the order).
    lock_key = _complete_lock_key(checkout_id)
    if not cache.add(lock_key, "1", COMPLETE_LOCK_TTL):
        raise CheckoutError(
            "completion_in_progress", "This checkout is already being completed.", status=409
        )
    try:
        session = load_session(checkout_id, agent)
        if session is None:
            # Idempotent replay after a successful completion: return the order.
            order = find_completed_order(checkout_id, agent)
            if order is not None:
                return _order_view(checkout_id, order)
            raise CheckoutError("not_found", "No such checkout session.", status=404)
        if _is_canceled(session):
            raise CheckoutError("checkout_canceled", "This checkout has been canceled.", status=409)

        session.recalculate_totals()
        session.refresh_from_db()

        valid, errors = CheckoutService.validate_checkout(session)
        if not valid:
            raise CheckoutError(
                "not_ready", "Checkout is not ready for payment.", status=409
            ).with_messages(errors)

        # Fast-fail price check for a clear message. NOT the authoritative lock —
        # that is `expected_total` below, enforced inside the placement's row lock,
        # which closes the window between this check and the charge.
        expected_total = None
        if attested_total is not None:
            if money_to_ucp(session.total_amount) != attested_total:
                raise CheckoutError(
                    "price_changed",
                    "The price changed since it was quoted; re-read and confirm.",
                    status=409,
                )
            try:
                minor = int(attested_total["amount"])
                currency = str(attested_total["currency"])
                sub_unit = getattr(session.total_amount.currency, "sub_unit", 100) or 100
                expected_total = Money(Decimal(minor) / sub_unit, currency)
            except (KeyError, TypeError, ValueError) as exc:
                raise CheckoutError(
                    "invalid_attested_total", "Malformed attested_total.", status=400
                ) from exc

        _autoselect_provider(session)
        if not session.payment_provider_id:
            raise CheckoutError(
                "no_payment_provider", "No payment method is available.", status=409
            )

        try:
            # One transaction around the policy check and the order placement:
            # the check locks the agent's policy row, and the lock is released
            # only when the order it allowed is committed, so the agent's next
            # completion counts it against the daily cap. create_payment_intent
            # is itself atomic; inside this block it runs as a savepoint, so its
            # own rollbacks on failure behave as before.
            with transaction.atomic():
                limits = _enforce_agent_policy(agent, session, checkout_id=checkout_id)
                ok, intent, msg = PaymentOrchestrationService.create_payment_intent(
                    checkout_session=session,
                    provider_account=session.payment_provider,
                    return_url=return_url or continue_url or "",
                    cancel_url=cancel_url or continue_url or "",
                    metadata={
                        "channel": "agent",
                        "ucp_checkout_id": checkout_id,
                        AGENT_TRUST_METADATA_KEY: agent.trust_state if agent else None,
                    },
                    expected_total=expected_total,
                )
                if limits is not None and ok and intent is not None and intent.order is not None:
                    # Placing the order prices the cart again. Hold the caps to
                    # what the order itself costs; a refusal here rolls the order
                    # and its intent back before anything is charged (the
                    # provider-side intent is left unconfirmed and expires).
                    _check_spend(
                        limits,
                        agent,
                        intent.order.total_amount,
                        checkout_id=checkout_id,
                        placed_order_id=intent.order.pk,
                    )
        except QuoteDriftError as exc:
            # The attested price no longer matches the freshly-priced cart.
            raise CheckoutError(
                "price_changed",
                "The price changed since it was quoted; re-read and confirm.",
                status=409,
            ) from exc
        if not ok or intent is None:
            raise CheckoutError(
                "payment_init_failed", msg or "Could not start payment.", status=502
            )

        ok, msg = PaymentOrchestrationService.confirm_payment_intent(
            intent, confirmation_data=payment
        )
        if not ok:
            intent.refresh_from_db()
            if intent.status == "failed" and intent.order_id:
                # A definite decline: close it at the provider, so that the
                # order can stop counting against the caps (see the function).
                _close_declined_attempt(intent.order, session)
    finally:
        cache.delete(lock_key)
    intent.refresh_from_db()
    order = intent.order
    if order is not None:
        order.refresh_from_db()

    if order is not None and getattr(order, "payment_status", "") == "paid":
        # Issue the AP2 mandates (once each) attesting the paid order: the
        # Checkout Mandate (what was authorised to buy) and the Payment Mandate
        # (the payment leg, for the network/issuer). Both are no-ops when the
        # store has no AP2 key, and neither ever blocks the paid order.
        from agentic.services import mandate_service

        if mandate_service.checkout_mandate_for_checkout(checkout_id) is None:
            mandate_service.issue_checkout_mandate(order, ucp_checkout_id=checkout_id, agent=agent)
        if mandate_service.payment_mandate_for_checkout(checkout_id) is None:
            mandate_service.issue_payment_mandate(
                order,
                ucp_checkout_id=checkout_id,
                agent=agent,
                payment_method_label=_payment_method_label(session),
            )
        return _order_view(checkout_id, order)

    # Not paid yet. 3DS / redirect flows escalate to a human via continue_url.
    if getattr(intent, "status", "") in ("requires_action", "processing"):
        body = build_ucp_checkout_session(
            session, checkout_id, order=order, continue_url=intent.checkout_url or continue_url
        )
        body["status"] = STATUS_READY
        body["payment"]["status"] = "requires_action"
        return body

    raise CheckoutError("payment_failed", msg or "Payment was declined.", status=402)
