"""Phase 2: price-list pricing, the three gates, and server-side enforcement."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from djmoney.money import Money

from membership import pricing
from membership.models import (
    MemberProductPrice,
    MembershipTier,
    ProductMembershipPolicy,
)
from membership.services import GrantService

User = get_user_model()


@pytest.fixture
def price_list_tier(db):
    return MembershipTier.objects.create(
        name="Trade", slug="trade", pricing_mode=MembershipTier.PRICING_PRICE_LIST
    )


@pytest.fixture
def member(db):
    def _make(tier):
        user = User.objects.create_user(username=f"m{tier.pk}", email=f"m{tier.pk}@e.com")
        GrantService.convert_customer(user, tier)
        return user

    return _make


@pytest.fixture
def product_100(db):
    from tests.factories import ProductFactory

    return ProductFactory(price=Decimal("100.00"), price_currency="USD")


# --- price_list pricing ---------------------------------------------------


@pytest.mark.django_db
def test_price_list_member_pays_explicit_price(price_list_tier, member, product_100):
    MemberProductPrice.objects.create(
        tier=price_list_tier, product=product_100, member_price=Money(Decimal("70.00"), "USD")
    )
    ctx = pricing.resolve_access_context(member(price_list_tier))
    assert product_100.get_member_price(ctx).amount == Decimal("70.00")


@pytest.mark.django_db
def test_price_list_takes_min_of_sale_and_member(price_list_tier, member):
    from tests.factories import ProductFactory

    # Regular 100, sale 50% -> effective 50. Member price list says 70.
    # min(50, 70) = 50 (public sale wins).
    product = ProductFactory(
        price=Decimal("100.00"),
        price_currency="USD",
        sale_type="percentage_off",
        sale_value=Decimal("50"),
    )
    MemberProductPrice.objects.create(
        tier=price_list_tier, product=product, member_price=Money(Decimal("70.00"), "USD")
    )
    ctx = pricing.resolve_access_context(member(price_list_tier))
    assert product.get_member_price(ctx).amount == Decimal("50.00")


@pytest.mark.django_db
def test_price_list_without_row_keeps_public_price(price_list_tier, member, product_100):
    ctx = pricing.resolve_access_context(member(price_list_tier))
    assert product_100.get_member_price(ctx).amount == Decimal("100.00")


@pytest.mark.django_db
def test_with_member_price_price_list_annotation_matches(price_list_tier, member, product_100):
    from catalog.models import Product

    MemberProductPrice.objects.create(
        tier=price_list_tier, product=product_100, member_price=Money(Decimal("70.00"), "USD")
    )
    ctx = pricing.resolve_access_context(member(price_list_tier))
    row = Product.objects.filter(pk=product_100.pk).with_member_price(ctx).first()
    assert Decimal(row.member_price_amount) == Decimal("70.00")


# --- resolve_gates --------------------------------------------------------


@pytest.fixture
def gated_product(db, product_100):
    def _make(mode, required_tier=None):
        ProductMembershipPolicy.objects.create(
            product=product_100, members_only_mode=mode, required_tier=required_tier
        )
        return product_100

    return _make


@pytest.mark.django_db
def test_gates_open_for_everyone_when_mode_off(product_100):
    gates = pricing.resolve_gates(product_100, pricing.PUBLIC_CONTEXT)
    assert (gates.visible, gates.price_visible, gates.purchasable) == (True, True, True)


@pytest.mark.django_db
def test_price_hidden_gate_for_non_member(gated_product):
    product = gated_product(ProductMembershipPolicy.MODE_PRICE_HIDDEN)
    gates = pricing.resolve_gates(product, pricing.PUBLIC_CONTEXT)
    assert (gates.visible, gates.price_visible, gates.purchasable) == (True, False, False)


@pytest.mark.django_db
def test_purchase_blocked_gate_for_non_member(gated_product):
    product = gated_product(ProductMembershipPolicy.MODE_PURCHASE_BLOCKED)
    gates = pricing.resolve_gates(product, pricing.PUBLIC_CONTEXT)
    assert (gates.visible, gates.price_visible, gates.purchasable) == (True, True, False)


@pytest.mark.django_db
def test_view_blocked_gate_for_non_member(gated_product):
    product = gated_product(ProductMembershipPolicy.MODE_VIEW_BLOCKED)
    gates = pricing.resolve_gates(product, pricing.PUBLIC_CONTEXT)
    assert (gates.visible, gates.price_visible, gates.purchasable) == (False, False, False)


@pytest.mark.django_db
def test_qualifying_member_gets_open_gates(price_list_tier, member, gated_product):
    product = gated_product(ProductMembershipPolicy.MODE_VIEW_BLOCKED)
    ctx = pricing.resolve_access_context(member(price_list_tier))
    gates = pricing.resolve_gates(product, ctx)
    assert gates.visible and gates.price_visible and gates.purchasable


@pytest.mark.django_db
def test_required_tier_blocks_member_of_other_tier(member, gated_product):
    required = MembershipTier.objects.create(name="Gold", slug="gold")
    other = MembershipTier.objects.create(name="Silver", slug="silver")
    product = gated_product(ProductMembershipPolicy.MODE_PURCHASE_BLOCKED, required_tier=required)
    ctx = pricing.resolve_access_context(member(other))
    assert pricing.resolve_gates(product, ctx).purchasable is False


# --- server-side enforcement ---------------------------------------------


@pytest.mark.django_db
def test_add_item_blocked_for_non_member_on_members_only_product(gated_product):
    from cart.services.cart_service import CartService

    product = gated_product(ProductMembershipPolicy.MODE_PURCHASE_BLOCKED)
    anon = User.objects.create_user(username="anon", email="a@e.com")
    cart = CartService.get_or_create_cart(user=anon)
    success, msg, item = CartService.add_item(cart, product.id, quantity=1)
    assert success is False and item is None


@pytest.mark.django_db
def test_add_item_allowed_for_member(price_list_tier, member, gated_product):
    from cart.services.cart_service import CartService

    product = gated_product(ProductMembershipPolicy.MODE_PURCHASE_BLOCKED)
    user = member(price_list_tier)
    cart = CartService.get_or_create_cart(user=user)
    success, _msg, item = CartService.add_item(cart, product.id, quantity=1)
    assert success is True and item is not None


@pytest.mark.django_db
def test_visible_to_excludes_view_blocked_for_non_member(gated_product):
    from catalog.models import Product

    product = gated_product(ProductMembershipPolicy.MODE_VIEW_BLOCKED)
    visible_ids = set(
        Product.objects.filter(pk=product.pk)
        .visible_to(pricing.PUBLIC_CONTEXT)
        .values_list("pk", flat=True)
    )
    assert product.pk not in visible_ids


@pytest.mark.django_db
def test_visible_to_includes_view_blocked_for_member(price_list_tier, member, gated_product):
    from catalog.models import Product

    product = gated_product(ProductMembershipPolicy.MODE_VIEW_BLOCKED)
    ctx = pricing.resolve_access_context(member(price_list_tier))
    visible_ids = set(
        Product.objects.filter(pk=product.pk).visible_to(ctx).values_list("pk", flat=True)
    )
    assert product.pk in visible_ids


@pytest.mark.django_db
def test_store_wide_default_gates_products_without_policy(product_100):
    from core.models import SiteSettings

    settings = SiteSettings.get_settings()
    settings.membership_default_mode = ProductMembershipPolicy.MODE_PURCHASE_BLOCKED
    settings.save(update_fields=["membership_default_mode"])

    gates = pricing.resolve_gates(product_100, pricing.PUBLIC_CONTEXT)
    assert gates.purchasable is False
