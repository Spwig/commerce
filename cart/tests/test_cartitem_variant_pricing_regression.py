"""Regression: CartItem.save must price variants with the sale-aware effective price.

The save-fallback (used when a CartItem is created without a pre-set unit_price)
historically priced variants through the deprecated, non-sale-aware
``ProductVariant.get_price()``. On a product with an active sale that charged the
regular price — higher than what the storefront displayed. The fallback now uses
``get_effective_price()`` to match CartService and the display tags.
"""

from decimal import Decimal

import pytest

from tests.factories import CartFactory, ProductFactory, ProductVariantFactory


@pytest.mark.django_db
def test_cartitem_save_prices_variant_at_sale_price_not_regular():
    from cart.models import CartItem

    # Regular $100, 25% off => effective $75.
    product = ProductFactory(
        price=Decimal("100.00"),
        price_currency="USD",
        product_type="variable",
        sale_type="percentage_off",
        sale_value=Decimal("25"),
    )
    variant = ProductVariantFactory(product=product)  # inherits product pricing

    # Sanity: the deprecated path ignores the sale, the effective path honours it.
    assert variant.get_price().amount == Decimal("100.00")
    assert variant.get_effective_price().amount == Decimal("75.00")

    cart = CartFactory()
    item = CartItem(cart=cart, product=product, variant=variant, quantity=1)
    item.save()  # no unit_price set -> exercises the save-fallback branch

    assert item.unit_price.amount == Decimal("75.00")
