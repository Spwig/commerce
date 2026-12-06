"""
The single membership resolver.

Everything that shows or charges a price — product page, cart, checkout, API
serializers, feeds — resolves member pricing and gates through *this* module, so
the displayed price can never diverge from the charged one.

Two hard rules:

* **Fail open.** Any error while resolving degrades to the public price with all
  gates open. A membership bug must never lock the catalog or hide a live price.
* **Derive, never denormalize.** The access context is computed from the grant's
  live state, not a cached flag.

Phase 0 ships the types and a resolver that always returns the public context;
later phases wire tiers, member pricing, and gates into it.
"""

import logging
from dataclasses import dataclass
from decimal import Decimal

logger = logging.getLogger(__name__)

PUBLIC_SEGMENT = "public"

# Product types whose cart charge path uses the member-aware unit price. Bundles,
# configurable products, gift cards and bookings are charged through dedicated
# paths that do not apply the member discount, so they must not be member-priced
# anywhere (display, serializers, SQL) or display would diverge from charge.
MEMBER_PRICEABLE_PRODUCT_TYPES = frozenset({"simple", "variable", "digital"})


@dataclass(frozen=True)
class AccessContext:
    """The resolved membership standing for a request's user.

    ``segment_key`` is the stable token mixed into every price-bearing cache key
    so one tier's price can never be served to another audience. It is
    tier-scoped (``"public"`` or ``"m:<tier_id>"``), not user-scoped, to keep
    cache hit-rates sane while staying leak-safe.
    """

    user: object | None = None
    tier: object | None = None
    is_member: bool = False
    segment_key: str = PUBLIC_SEGMENT


PUBLIC_CONTEXT = AccessContext()


@dataclass(frozen=True)
class Gates:
    """The three orthogonal membership gates for a product.

    Kept as independent booleans so "hide the price", "hide the product", and
    "block the purchase" can never be conflated into one lossy mode.
    """

    visible: bool = True
    price_visible: bool = True
    purchasable: bool = True


PUBLIC_GATES = Gates()


def resolve_access_context(user) -> AccessContext:
    """Resolve a user's live membership standing. Fails open to the public context.

    Derives the tier from the customer's grant via ``Membership.is_active_member``
    (status + expiry) — never a cached flag — and only treats the grant as
    price-affecting when its tier is enabled. Any error degrades to the public
    context so a membership bug can never lock pricing.
    """
    try:
        if user is None or not getattr(user, "is_authenticated", False):
            return PUBLIC_CONTEXT
        from membership.models import Membership

        membership = Membership.objects.select_related("tier").filter(customer=user).first()
        if membership is None or not membership.is_active_member:
            return PUBLIC_CONTEXT
        tier = membership.tier
        # select_related loads the tier via JOIN, bypassing the soft-delete
        # default manager — a recycle-binned tier (is_deleted=True) must not keep
        # granting its discount, so check it explicitly alongside is_enabled.
        if tier is None or not tier.is_enabled or getattr(tier, "is_deleted", False):
            return PUBLIC_CONTEXT
        return AccessContext(user=user, tier=tier, is_member=True, segment_key=f"m:{tier.id}")
    except Exception:  # pragma: no cover - defensive fail-open
        logger.exception("Membership access resolution failed; falling back to public")
        return PUBLIC_CONTEXT


def access_context_for_request(request):
    """Resolve (and memoize on the request) the AccessContext for ``request``.

    One membership lookup per request instead of one per product row/price tag.
    Fails open to the public context.
    """
    if request is None:
        return PUBLIC_CONTEXT
    cached = getattr(request, "_membership_access_context", None)
    if cached is not None:
        return cached
    ctx = resolve_access_context(getattr(request, "user", None))
    try:
        request._membership_access_context = ctx
    except Exception:  # pragma: no cover - request may not accept attributes
        pass
    return ctx


def member_price(product, regular, sale_effective, ctx, variant=None):
    """Resolve the price a member pays, given regular and sale prices in one currency.

    Member discount is computed from the **regular** price (``percentage_off``) or
    an explicit per-product/variant price (``price_list``), and the shopper pays
    ``min(sale_effective, member_candidate)`` — so a member never pays more than
    the public sale price, and the member discount does not stack on top of a
    sale. ``regular`` and ``sale_effective`` must share a currency; a ``price_list``
    amount stored in another currency is converted to match. Returns
    ``sale_effective`` unchanged for the public context, a tier with no member
    pricing, or a product type the cart does not member-price. Fails open
    (returns ``sale_effective``) on any error.

    Member pricing is applied **only** to product types whose cart charge path
    uses this price (:data:`MEMBER_PRICEABLE_PRODUCT_TYPES`). Bundles,
    configurable products, gift cards and bookings are charged through dedicated
    paths that do not apply the member discount, so discounting them here would
    show a member a price the cart would not honour (display ≠ charge). The
    candidate is quantized the same way the money column and the SQL annotation
    round, so the shown and charged cents always agree.
    """
    tier = getattr(ctx, "tier", None)
    if tier is None:
        return sale_effective
    if getattr(product, "product_type", None) not in MEMBER_PRICEABLE_PRODUCT_TYPES:
        return sale_effective
    try:
        from decimal import ROUND_HALF_UP

        from djmoney.money import Money

        from membership.models import MembershipTier

        if tier.pricing_mode == MembershipTier.PRICING_PERCENTAGE and tier.discount_percentage:
            factor = Decimal("1") - (Decimal(tier.discount_percentage) / Decimal("100"))
            candidate_amount = (regular.amount * factor).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if candidate_amount < sale_effective.amount:
                return Money(candidate_amount, regular.currency)
        elif tier.pricing_mode == MembershipTier.PRICING_PRICE_LIST:
            candidate = _price_list_candidate(product, variant, tier, sale_effective.currency)
            if candidate is not None and candidate.amount < sale_effective.amount:
                return candidate
        return sale_effective
    except Exception:  # pragma: no cover - defensive fail-open
        logger.exception("Member price resolution failed; falling back to public price")
        return sale_effective


def _price_list_candidate(product, variant, tier, currency):
    """The explicit member price for a ``price_list`` tier, converted to ``currency``.

    Prefers a variant-specific row, falling back to the product-level row. Returns
    None when no active price-list row exists (caller keeps the public price).
    """
    from membership.models import MemberProductPrice

    rows = MemberProductPrice.objects.filter(tier=tier, product=product, is_active=True)
    row = None
    if variant is not None:
        row = rows.filter(variant=variant).first()
    if row is None:
        row = rows.filter(variant__isnull=True).first()
    if row is None:
        return None
    candidate = row.member_price
    if str(candidate.currency) != str(currency):
        candidate = product._money_in_currency(candidate, str(currency))
    return candidate


def resolve_gates(product, ctx) -> Gates:
    """Resolve the three membership gates (visible / price_visible / purchasable) for a product.

    Precedence: a per-product :class:`ProductMembershipPolicy` whose mode is not
    ``off`` wins; otherwise the store-wide ``SiteSettings`` default applies;
    otherwise the product is open. A viewer who is an active member of the
    required tier (or any tier, when none is required) always gets open gates.
    Fails open to :data:`PUBLIC_GATES` on any error — a membership bug must never
    lock the catalog.
    """
    try:
        return _resolve_gates_raw(product, ctx)
    except Exception:  # pragma: no cover - defensive fail-open for DISPLAY
        logger.exception("Membership gate resolution failed; falling back to open gates")
        return PUBLIC_GATES


def _resolve_gates_raw(product, ctx) -> Gates:
    """Core gate resolution without exception handling — callers choose the fail direction."""
    from membership.models import ProductMembershipPolicy

    mode, required_tier_id = _effective_gate_policy(product)
    if mode == ProductMembershipPolicy.MODE_OFF:
        return PUBLIC_GATES

    tier = getattr(ctx, "tier", None)
    qualifies = bool(getattr(ctx, "is_member", False)) and (
        required_tier_id is None or (tier is not None and tier.id == required_tier_id)
    )
    if qualifies:
        return PUBLIC_GATES

    if mode == ProductMembershipPolicy.MODE_PRICE_HIDDEN:
        return Gates(visible=True, price_visible=False, purchasable=False)
    if mode == ProductMembershipPolicy.MODE_PURCHASE_BLOCKED:
        return Gates(visible=True, price_visible=True, purchasable=False)
    if mode == ProductMembershipPolicy.MODE_VIEW_BLOCKED:
        return Gates(visible=False, price_visible=False, purchasable=False)
    return PUBLIC_GATES


def is_purchasable(product, ctx) -> bool:
    """Whether ``ctx`` may purchase ``product`` — the authoritative purchase gate.

    Unlike :func:`resolve_gates` (which fails *open* so a membership bug never
    hides a public catalog), this fails **closed**: if gate resolution raises we
    cannot prove the product is open, so purchase is denied for this request. A
    transient error therefore blocks a single add-to-cart (retryable) rather than
    leaking a members-only purchase. Used by the cart and checkout gates.
    """
    try:
        return _resolve_gates_raw(product, ctx).purchasable
    except Exception:
        logger.exception("Purchase gate resolution failed; denying purchase (fail-closed)")
        return False


def purchase_block_context(product, ctx):
    """Describe why ``product`` can't be purchased by ``ctx``, or ``None`` if it can.

    Powers the storefront members-only call-to-action: the buy box renders a
    server-side CTA (log in / view membership options) instead of a dead
    add-to-cart button. Display-only and fails *open* — a resolver error yields
    ``None`` (normal buy box); the authoritative block stays in the cart and
    checkout gates (:func:`is_purchasable`). Price hiding is a separate concern
    handled by the ``product_price_display`` tag, so this returns only what the
    CTA renders: the name of the tier that unlocks the product (blank = any tier).
    """
    if resolve_gates(product, ctx).purchasable:
        return None
    tier_name = ""
    try:
        _mode, required_tier_id = _effective_gate_policy(product)
        if required_tier_id:
            from membership.models import MembershipTier

            tier_name = (
                MembershipTier.objects.filter(pk=required_tier_id)
                .values_list("name", flat=True)
                .first()
                or ""
            )
    except Exception:  # pragma: no cover - defensive; CTA still renders without the tier name
        logger.exception("Could not resolve required tier name for members-only CTA")
    return {"required_tier_name": tier_name}


def members_only_ids(products, ctx):
    """IDs among ``products`` whose purchase is gated for ``ctx`` — for listing cards.

    Lets a product grid swap an inline add-to-cart button for a members-only CTA.
    Uses two bounded queries (per-product policies + the cached store default) so a
    grid costs no per-card query. Display-only — fails open (empty set) on error.
    ``products`` may be model instances or ids.
    """
    product_ids = [getattr(p, "id", p) for p in products]
    if not product_ids:
        return set()
    try:
        from core.models import SiteSettings
        from membership.models import ProductMembershipPolicy

        tier = getattr(ctx, "tier", None)
        is_member = bool(getattr(ctx, "is_member", False))

        policies = {
            row.product_id: (row.members_only_mode, row.required_tier_id)
            for row in ProductMembershipPolicy.objects.filter(product_id__in=product_ids).exclude(
                members_only_mode=ProductMembershipPolicy.MODE_OFF
            )
        }
        settings = SiteSettings.get_settings()
        store_default = (
            getattr(settings, "membership_default_mode", "off"),
            getattr(settings, "membership_required_tier_id", None),
        )

        blocked = set()
        for pid in product_ids:
            mode, required_tier_id = policies.get(pid, store_default)
            if not mode or mode == ProductMembershipPolicy.MODE_OFF:
                continue
            qualifies = is_member and (
                required_tier_id is None or (tier is not None and tier.id == required_tier_id)
            )
            if not qualifies:
                blocked.add(pid)
        return blocked
    except Exception:  # pragma: no cover - fail open so a membership bug never hides cards
        logger.exception("members_only_ids failed; leaving product cards open")
        return set()


def _effective_gate_policy(product):
    """Return ``(mode, required_tier_id)`` for a product: per-product policy overrides
    the store-wide default. A product policy with mode ``off`` defers to the store default."""
    from membership.models import ProductMembershipPolicy

    policy = getattr(product, "membership_policy", None)
    if policy is not None and policy.members_only_mode != ProductMembershipPolicy.MODE_OFF:
        return policy.members_only_mode, policy.required_tier_id

    from core.models import SiteSettings

    settings = SiteSettings.get_settings()
    return (
        getattr(settings, "membership_default_mode", "off"),
        getattr(settings, "membership_required_tier_id", None),
    )
