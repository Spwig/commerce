"""Phase 1 member-pricing behaviour: parity, sale stacking, authoritative cart, cache isolation."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from membership import pricing
from membership.models import Membership, MembershipTier
from membership.services import GrantService

User = get_user_model()


@pytest.fixture
def tier_20():
    return MembershipTier.objects.create(
        name="Trade",
        slug="trade",
        pricing_mode=MembershipTier.PRICING_PERCENTAGE,
        discount_percentage=Decimal("20"),
    )


@pytest.fixture
def member(db, tier_20):
    user = User.objects.create_user(username="m", email="m@example.com")
    GrantService.convert_customer(user, tier_20)
    return user


@pytest.fixture
def product_100(db):
    from tests.factories import ProductFactory

    return ProductFactory(price=Decimal("100.00"), price_currency="USD")


@pytest.mark.django_db
def test_member_sees_lower_price_non_member_sees_public(member, product_100):
    member_ctx = pricing.resolve_access_context(member)
    anon_ctx = pricing.PUBLIC_CONTEXT

    assert product_100.get_member_price(member_ctx).amount == Decimal("80.00")
    assert product_100.get_member_price(anon_ctx).amount == Decimal("100.00")


@pytest.mark.django_db
def test_member_price_is_min_of_sale_and_member_discount(member, tier_20):
    """Member % is off REGULAR; shopper pays min(sale, member). No discount-on-discount."""
    from tests.factories import ProductFactory

    # Regular 100, sale 25% off => effective 75. Member tier is 20% off regular => 80.
    # min(75, 80) == 75 — the public sale wins.
    sale_product = ProductFactory(
        price=Decimal("100.00"),
        price_currency="USD",
        sale_type="percentage_off",
        sale_value=Decimal("25"),
    )
    member_ctx = pricing.resolve_access_context(member)
    assert sale_product.get_member_price(member_ctx).amount == Decimal("75.00")

    # Deepen the member discount to 40% => 60. Now min(75, 60) == 60 — member wins.
    tier_20.discount_percentage = Decimal("40")
    tier_20.save(update_fields=["discount_percentage"])
    member_ctx = pricing.resolve_access_context(member)
    assert sale_product.get_member_price(member_ctx).amount == Decimal("60.00")


@pytest.mark.django_db
def test_list_price_matches_detail_price_for_member(member, product_100):
    """with_member_price SQL annotation must equal the per-object member price."""
    from catalog.models import Product

    member_ctx = pricing.resolve_access_context(member)
    annotated = Product.objects.filter(pk=product_100.pk).with_member_price(member_ctx).first()
    detail = product_100.get_member_price(member_ctx).amount
    assert Decimal(annotated.member_price_amount) == detail == Decimal("80.00")


@pytest.mark.django_db
def test_with_member_price_public_equals_effective(product_100):
    """Anonymous annotation is unchanged — member_price_amount == effective_price_amount."""
    from catalog.models import Product

    row = (
        Product.objects.filter(pk=product_100.pk).with_member_price(pricing.PUBLIC_CONTEXT).first()
    )
    assert (
        Decimal(row.member_price_amount) == Decimal(row.effective_price_amount) == Decimal("100.00")
    )


@pytest.mark.django_db
def test_cart_charges_member_price_authoritatively(member, product_100):
    """The charged cart unit price equals the member price (display == charge)."""
    from cart.services.cart_service import CartService

    cart = CartService.get_or_create_cart(user=member)
    success, _msg, item = CartService.add_item(cart, product_100.id, quantity=1)
    assert success
    assert item.unit_price.amount == Decimal("80.00")


@pytest.mark.django_db
def test_non_member_cart_is_unchanged(product_100):
    from cart.services.cart_service import CartService

    anon = User.objects.create_user(username="anon", email="a@example.com")
    cart = CartService.get_or_create_cart(user=anon)
    success, _msg, item = CartService.add_item(cart, product_100.id, quantity=1)
    assert success
    assert item.unit_price.amount == Decimal("100.00")


@pytest.mark.django_db
def test_disabled_tier_resolves_to_public(member, tier_20, product_100):
    tier_20.is_enabled = False
    tier_20.save(update_fields=["is_enabled"])
    ctx = pricing.resolve_access_context(member)
    assert ctx.segment_key == pricing.PUBLIC_SEGMENT
    assert product_100.get_member_price(ctx).amount == Decimal("100.00")


@pytest.mark.django_db
def test_expired_membership_resolves_to_public(tier_20, product_100):
    from datetime import timedelta

    from django.utils import timezone

    user = User.objects.create_user(username="exp", email="e@example.com")
    GrantService.convert_customer(user, tier_20, expires_at=timezone.now() + timedelta(days=1))
    m = Membership.objects.get(customer=user)
    m.expires_at = timezone.now() - timedelta(seconds=1)
    m.save(update_fields=["expires_at"])

    ctx = pricing.resolve_access_context(user)
    assert ctx.segment_key == pricing.PUBLIC_SEGMENT
    assert product_100.get_member_price(ctx).amount == Decimal("100.00")


@pytest.mark.django_db
def test_member_pricing_skips_non_priceable_product_types(member):
    """Bundles/configurable/gift cards are charged via dedicated paths that don't
    apply the member discount, so they must not be member-priced on display either."""
    from tests.factories import ProductFactory

    member_ctx = pricing.resolve_access_context(member)
    for ptype in ("bundle", "configurable", "gift_card"):
        product = ProductFactory(price=Decimal("100.00"), price_currency="USD", product_type=ptype)
        assert product.get_member_price(member_ctx).amount == Decimal("100.00"), ptype


@pytest.mark.django_db
def test_with_member_price_skips_non_priceable_types_for_member(member):
    """The SQL annotation must match: a bundle's member_price_amount stays public."""
    from catalog.models import Product
    from tests.factories import ProductFactory

    bundle = ProductFactory(price=Decimal("100.00"), price_currency="USD", product_type="bundle")
    member_ctx = pricing.resolve_access_context(member)
    row = Product.objects.filter(pk=bundle.pk).with_member_price(member_ctx).first()
    assert Decimal(row.member_price_amount) == Decimal("100.00")


@pytest.mark.django_db
def test_member_price_quantizes_half_up(member):
    """Candidate is rounded to 2dp HALF_UP so display and charge agree on cents."""
    from tests.factories import ProductFactory

    # 9.99 * 0.80 = 7.992 -> 7.99
    product = ProductFactory(price=Decimal("9.99"), price_currency="USD")
    member_ctx = pricing.resolve_access_context(member)
    assert product.get_member_price(member_ctx).amount == Decimal("7.99")


@pytest.mark.django_db
def test_soft_deleted_tier_resolves_to_public(member, tier_20, product_100):
    tier_20.delete()  # soft delete (recycle bin) — sets is_deleted, leaves is_enabled
    ctx = pricing.resolve_access_context(member)
    assert ctx.segment_key == pricing.PUBLIC_SEGMENT
    assert product_100.get_member_price(ctx).amount == Decimal("100.00")


@pytest.mark.django_db
def test_page_cache_key_isolates_member_from_public(member):
    """The page cache key must differ by membership segment so prices can't leak."""
    from types import SimpleNamespace

    from page_builder.views import PageView

    page = SimpleNamespace(id=7)
    member_request = SimpleNamespace(
        user=member, market_slug=None, LANGUAGE_CODE="en", currency="USD", GET=_EmptyGET()
    )
    anon_request = SimpleNamespace(
        user=SimpleNamespace(is_authenticated=False),
        market_slug=None,
        LANGUAGE_CODE="en",
        currency="USD",
        GET=_EmptyGET(),
    )
    member_key = PageView._page_cache_key_prefix(member_request, page)
    anon_key = PageView._page_cache_key_prefix(anon_request, page)
    assert member_key != anon_key
    assert "public" in anon_key


class _EmptyGET:
    def urlencode(self):
        return ""
