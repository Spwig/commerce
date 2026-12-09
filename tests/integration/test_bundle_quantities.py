"""
A customer who pays for three sets gets the parts of three sets.

Changing the quantity of a bundle in the cart looked the parts up by a wrong field name,
ignored the error and counted one of each.
"""

from decimal import Decimal

import pytest

from cart.services.cart_service import CartService
from catalog.models import BundleItem, ConfigurationSlot, ConfigurationSlotOption
from tests.factories import (
    CartFactory,
    ProductFactory,
    ProductVariantFactory,
    StockItemFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]


def _part(warehouse, on_hand=50):
    part = ProductFactory(track_inventory=True, allow_backorders=False, price=Decimal("5.00"))
    StockItemFactory(product=part, warehouse=warehouse, on_hand=on_hand)
    return part


@pytest.fixture
def cart(site_settings, warehouse):
    return CartFactory(user=UserFactory())


@pytest.fixture
def bundle():
    return ProductFactory(product_type="bundle", price=Decimal("30.00"), track_inventory=False)


def _contents(cart):
    """Each set in the cart: its quantity, and the quantity of each part."""
    return [
        (
            item.quantity,
            {
                (part.product_id, part.variant_id): part.quantity
                for part in item.component_items.all()
            },
        )
        for item in cart.items.filter(parent_bundle=None).order_by("pk")
    ]


def _add(cart, product, quantity=1, **choices):
    added, message, item = CartService.add_item(cart, product.pk, quantity=quantity, **choices)
    assert added, message
    return item


def test_parts_of_a_bundle_follow_its_quantity(cart, bundle, warehouse):
    two, one = _part(warehouse), _part(warehouse)
    BundleItem.objects.create(bundle=bundle, component_product=two, quantity=2)
    BundleItem.objects.create(bundle=bundle, component_product=one, quantity=1)
    item = _add(cart, bundle, 2)
    assert _contents(cart) == [(2, {(two.pk, None): 4, (one.pk, None): 2})]

    for sets in (3, 1):
        assert CartService.update_item(item, quantity=sets)[0]
        assert _contents(cart) == [(sets, {(two.pk, None): 2 * sets, (one.pk, None): sets})]

    _add(cart, bundle, 4)
    assert _contents(cart) == [(5, {(two.pk, None): 10, (one.pk, None): 5})]


def test_refused_quantity_changes_nothing(cart, bundle, warehouse):
    plenty, short = _part(warehouse), _part(warehouse, on_hand=4)
    BundleItem.objects.create(bundle=bundle, component_product=plenty, quantity=1, sort_order=1)
    BundleItem.objects.create(bundle=bundle, component_product=short, quantity=2, sort_order=2)
    item = _add(cart, bundle, 2)
    before = _contents(cart)

    assert CartService.update_item(item, quantity=3)[0] is False
    assert _contents(cart) == before
    assert CartService.add_item(cart, bundle.pk, quantity=1)[0] is False
    assert _contents(cart) == before


def test_bundle_with_a_chosen_variant(cart, bundle, warehouse):
    """The same bundle in another size was added as one more in the first size."""
    shirt = ProductFactory(product_type="variable", track_inventory=False, price=Decimal("9.00"))
    medium, large = (ProductVariantFactory(product=shirt) for _ in range(2))
    choice = BundleItem.objects.create(
        bundle=bundle, component_product=shirt, quantity=2, allow_variant_selection=True
    )

    _add(cart, bundle, 1, variant_selections={str(choice.pk): medium.pk})
    _add(cart, bundle, 1, variant_selections={str(choice.pk): large.pk})
    _add(cart, bundle, 1, variant_selections={str(choice.pk): medium.pk})

    assert _contents(cart) == [(2, {(shirt.pk, medium.pk): 4}), (1, {(shirt.pk, large.pk): 2})]


def test_bundle_without_an_optional_part_is_another_line(cart, bundle, warehouse):
    main, extra = _part(warehouse), _part(warehouse)
    BundleItem.objects.create(bundle=bundle, component_product=main, quantity=1)
    optional = BundleItem.objects.create(
        bundle=bundle, component_product=extra, quantity=1, is_optional=True
    )

    _add(cart, bundle, 1, excluded_optional_items=[optional.pk])
    _add(cart, bundle, 1)

    assert _contents(cart) == [
        (1, {(main.pk, None): 1}),
        (1, {(main.pk, None): 1, (extra.pk, None): 1}),
    ]


def test_parts_of_a_configured_product_follow_its_quantity(cart, warehouse):
    computer = ProductFactory(
        product_type="configurable", price=Decimal("500.00"), track_inventory=False
    )
    slot = ConfigurationSlot.objects.create(product=computer, name="Memory")
    memory = _part(warehouse)
    option = ConfigurationSlotOption.objects.create(slot=slot, option_product=memory, quantity=2)
    item = _add(cart, computer, 1, configuration={str(slot.pk): [option.pk]})

    assert CartService.update_item(item, quantity=3)[0]
    assert _contents(cart) == [(3, {(memory.pk, None): 6})]
