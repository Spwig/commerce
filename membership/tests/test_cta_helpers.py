"""CTA polish: storefront helpers that drive the members-only call-to-action.

``purchase_block_context`` powers the product-detail buy-box CTA; ``members_only_ids``
powers the listing cards. Both are display-only and fail open.
"""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from membership import pricing
from membership.models import MembershipTier, ProductMembershipPolicy
from membership.services import GrantService

User = get_user_model()


@pytest.fixture
def product_100(db):
    from tests.factories import ProductFactory

    return ProductFactory(price=Decimal("100.00"), price_currency="USD")


@pytest.fixture
def tier(db):
    return MembershipTier.objects.create(name="Club", slug="club")


def _member(tier):
    user = User.objects.create_user(username=f"m{tier.pk}", email=f"m{tier.pk}@e.com")
    GrantService.convert_customer(user, tier)
    return user


# --- purchase_block_context (detail buy-box CTA) --------------------------


@pytest.mark.django_db
def test_block_context_is_none_for_open_product(product_100):
    """An ungated product renders the normal buy box (no CTA)."""
    assert pricing.purchase_block_context(product_100, pricing.PUBLIC_CONTEXT) is None


@pytest.mark.django_db
def test_block_context_for_purchase_blocked_non_member(product_100):
    ProductMembershipPolicy.objects.create(
        product=product_100, members_only_mode=ProductMembershipPolicy.MODE_PURCHASE_BLOCKED
    )
    cta = pricing.purchase_block_context(product_100, pricing.PUBLIC_CONTEXT)
    assert cta is not None
    # No required tier configured -> blank (the CTA says "Members only", no tier name).
    assert cta["required_tier_name"] == ""


@pytest.mark.django_db
def test_block_context_returned_for_price_hidden(product_100):
    # Price hiding itself is handled by the product_price_display tag; the buy box
    # still swaps to the members-only CTA, so a block context is returned.
    ProductMembershipPolicy.objects.create(
        product=product_100, members_only_mode=ProductMembershipPolicy.MODE_PRICE_HIDDEN
    )
    assert pricing.purchase_block_context(product_100, pricing.PUBLIC_CONTEXT) is not None


@pytest.mark.django_db
def test_block_context_names_required_tier(product_100):
    required = MembershipTier.objects.create(name="Gold", slug="gold")
    ProductMembershipPolicy.objects.create(
        product=product_100,
        members_only_mode=ProductMembershipPolicy.MODE_PURCHASE_BLOCKED,
        required_tier=required,
    )
    cta = pricing.purchase_block_context(product_100, pricing.PUBLIC_CONTEXT)
    assert cta["required_tier_name"] == "Gold"


@pytest.mark.django_db
def test_block_context_is_none_for_qualifying_member(product_100, tier):
    ProductMembershipPolicy.objects.create(
        product=product_100, members_only_mode=ProductMembershipPolicy.MODE_PURCHASE_BLOCKED
    )
    ctx = pricing.resolve_access_context(_member(tier))
    assert pricing.purchase_block_context(product_100, ctx) is None


# --- members_only_ids (listing cards) -------------------------------------


@pytest.mark.django_db
def test_members_only_ids_flags_gated_product_for_non_member(product_100):
    from tests.factories import ProductFactory

    open_product = ProductFactory(price=Decimal("10.00"), price_currency="USD")
    ProductMembershipPolicy.objects.create(
        product=product_100, members_only_mode=ProductMembershipPolicy.MODE_PURCHASE_BLOCKED
    )
    blocked = pricing.members_only_ids([product_100, open_product], pricing.PUBLIC_CONTEXT)
    assert product_100.id in blocked
    assert open_product.id not in blocked


@pytest.mark.django_db
def test_members_only_ids_empty_for_qualifying_member(product_100, tier):
    ProductMembershipPolicy.objects.create(
        product=product_100, members_only_mode=ProductMembershipPolicy.MODE_PURCHASE_BLOCKED
    )
    ctx = pricing.resolve_access_context(_member(tier))
    assert pricing.members_only_ids([product_100], ctx) == set()


@pytest.mark.django_db
def test_members_only_ids_honours_store_wide_default(product_100):
    from core.models import SiteSettings

    settings = SiteSettings.get_settings()
    settings.membership_default_mode = ProductMembershipPolicy.MODE_PURCHASE_BLOCKED
    settings.save(update_fields=["membership_default_mode"])
    blocked = pricing.members_only_ids([product_100], pricing.PUBLIC_CONTEXT)
    assert product_100.id in blocked


@pytest.mark.django_db
def test_members_only_ids_accepts_ids(product_100):
    ProductMembershipPolicy.objects.create(
        product=product_100, members_only_mode=ProductMembershipPolicy.MODE_PURCHASE_BLOCKED
    )
    blocked = pricing.members_only_ids([product_100.id], pricing.PUBLIC_CONTEXT)
    assert product_100.id in blocked


@pytest.mark.django_db
def test_members_only_ids_empty_for_empty_input():
    assert pricing.members_only_ids([], pricing.PUBLIC_CONTEXT) == set()
