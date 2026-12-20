"""Repricing a cart whose currency is not the one its products are priced in."""

from decimal import Decimal
from unittest.mock import patch

import pytest
from django.core.cache import cache
from djmoney.money import Money

from cart.services.cart_service import CartService
from tests.factories import CartFactory, CartItemFactory, ProductFactory

pytestmark = [pytest.mark.django_db]

FX_CONVERT = "exchange_rates.services.exchange_service.ExchangeRateService.convert"


@pytest.fixture(autouse=True)
def usd_site(db):
    """A site with USD as the default currency and no leftover rate failures."""
    from django.contrib.sites.models import Site

    from core.models import SiteSettings

    Site.objects.get_or_create(pk=1, defaults={"domain": "example.com", "name": "Test"})
    SiteSettings.objects.update_or_create(
        pk=1, defaults={"site_id": 1, "default_currency": "USD", "enable_multi_currency": False}
    )
    cache.clear()


@pytest.fixture
def eur_cart_with_usd_product():
    """A EUR cart holding a USD-priced line left over from when multi-currency was on."""
    product = ProductFactory(price=Decimal("100.00"))
    cart = CartFactory(user=None, session_key="reprice_eur", currency="EUR")
    line = CartItemFactory(
        cart=cart,
        product=product,
        quantity=1,
        unit_price=Decimal("40.00"),
        unit_price_currency="EUR",
    )
    return cart, line


def test_a_line_priced_in_another_currency_is_converted_into_the_carts(
    eur_cart_with_usd_product,
):
    cart, line = eur_cart_with_usd_product

    with patch(FX_CONVERT, side_effect=lambda amount, a, b: Decimal(str(amount)) * Decimal("0.5")):
        changed = CartService.reprice(cart)

    line.refresh_from_db()
    assert changed
    assert line.unit_price == Money(Decimal("50.00"), "EUR")


def test_a_line_with_no_rate_stops_checkout_instead_of_keeping_its_old_price(
    eur_cart_with_usd_product,
):
    cart, line = eur_cart_with_usd_product

    with patch(FX_CONVERT, side_effect=RuntimeError("no rate")):
        changed = CartService.reprice(cart)

    line.refresh_from_db()
    assert changed, "checkout must not accept a price that could not be checked"
    assert line.unit_price == Money(Decimal("40.00"), "EUR")
