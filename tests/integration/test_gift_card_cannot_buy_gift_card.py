"""
A gift card can't pay for another gift card, even when the cart changes after the hold.

Reported against 1.9.1: the rule was checked only when a gift card was held against
the checkout. A customer could hold a card against a cart of ordinary goods, swap
the cart for a gift card product, and settle the new card in full with the old one.
Now checkout refuses while a gift card hold is live and the cart holds a gift card.
"""

from decimal import Decimal

import pytest
from django.core.cache import cache
from djmoney.money import Money

from catalog.models import GiftCard
from orders.models import Order
from payment_providers.models import PaymentTransaction
from tests.factories import ProductFactory
from tests.shopper import US_ADDRESS, Shopper

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

GIFT_CARD_FOR_GIFT_CARD = "cannot be used to buy another gift card"


@pytest.fixture(autouse=True)
def request_limits():
    """All test browsers share one address, and with it the per-minute request limits."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def ebook(site_settings, warehouse):
    return ProductFactory(name="Cookbook PDF", product_type="digital", price=Decimal("60.00"))


@pytest.fixture
def gift_card_product(site_settings):
    return ProductFactory(name="Store Gift Card", product_type="gift_card", price=Decimal("50.00"))


@pytest.fixture
def card(gift_card_product):
    """A $100 card the customer already holds."""
    return GiftCard.objects.create(
        product=gift_card_product,
        initial_value=Money(Decimal("100.00"), "USD"),
        current_balance=Money(Decimal("100.00"), "USD"),
        recipient_email="holder@example.com",
        is_active=True,
    )


def _buy_gift_card(shopper, gift_card_product):
    shopper.add(gift_card_product, gift_card_data={"recipient_email": "friend@example.com"})


def _hold_card_against_ordinary_goods(shopper, ebook, card):
    shopper.add(ebook)
    shopper.contact()
    shopper.bill_to(US_ADDRESS)
    shopper.hold_gift_card(card)


def _live_holds(card):
    return PaymentTransaction.objects.filter(
        gift_card=card, transaction_type="authorize", status="authorized"
    )


def test_gift_card_held_before_cart_was_swapped_for_a_gift_card_cannot_pay_for_it(
    ebook, gift_card_product, card
):
    """The report, end to end through the storefront's requests."""
    shopper = Shopper()
    _hold_card_against_ordinary_goods(shopper, ebook, card)
    assert _live_holds(card).count() == 1

    shopper.remove(ebook)
    _buy_gift_card(shopper, gift_card_product)

    is_valid, errors = shopper.validate()
    assert is_valid is False
    assert any(GIFT_CARD_FOR_GIFT_CARD in error for error in errors), errors

    response = shopper.complete(expect=(400,))
    assert GIFT_CARD_FOR_GIFT_CARD in response.json()["message"]
    assert not Order.objects.exists()
    card.refresh_from_db()
    assert card.current_balance == Money(Decimal("100.00"), "USD")
    assert not GiftCard.objects.exclude(pk=card.pk).exists(), "no new card was issued"


def test_gift_card_added_next_to_ordinary_goods_after_hold_stops_checkout(
    ebook, gift_card_product, card
):
    shopper = Shopper()
    _hold_card_against_ordinary_goods(shopper, ebook, card)

    _buy_gift_card(shopper, gift_card_product)

    is_valid, errors = shopper.validate()
    assert is_valid is False
    assert any(GIFT_CARD_FOR_GIFT_CARD in error for error in errors), errors
    shopper.complete(expect=(400,))
    assert not Order.objects.exists()


def test_releasing_the_hold_lifts_the_refusal(ebook, gift_card_product, card):
    """The refusal is about the hold: once it is released, that reason is gone."""
    shopper = Shopper()
    _hold_card_against_ordinary_goods(shopper, ebook, card)
    shopper.remove(ebook)
    _buy_gift_card(shopper, gift_card_product)

    hold = _live_holds(card).get()
    shopper.delete(f"/api/checkout/tenders/{hold.pk}/")

    _is_valid, errors = shopper.validate()
    assert not any(GIFT_CARD_FOR_GIFT_CARD in error for error in errors), errors


def test_gift_card_still_pays_for_ordinary_goods(ebook, card):
    """The control: a held card settles a cart with no gift card in it."""
    shopper = Shopper()
    _hold_card_against_ordinary_goods(shopper, ebook, card)

    assert shopper.validate() == (True, [])
    response = shopper.complete()

    assert response.status_code == 201, response.content
    order = Order.objects.get()
    assert list(order.items.values_list("product_id", flat=True)) == [ebook.id]
