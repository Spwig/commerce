"""The country staff-edited orders are checked against for voucher rules."""

import pytest

from orders.utils import voucher_context_for_order
from tests.factories import OrderFactory, OrderItemFactory, ProductFactory

pytestmark = [pytest.mark.django_db]


def _digital_order(**fields):
    order = OrderFactory(**fields)
    OrderItemFactory(order=order, product=ProductFactory(requires_shipping=False))
    return order


def test_a_digital_order_billed_to_its_shipping_address_takes_that_country():
    order = _digital_order(
        billing_same_as_shipping=True,
        shipping_country="DE",
        billing_country="",
        billing_address1="",
    )

    assert voucher_context_for_order(order)["shipping_country"] == "DE"


def test_a_digital_order_with_its_own_billing_address_uses_the_billing_country():
    order = _digital_order(
        billing_same_as_shipping=False, shipping_country="DE", billing_country="FR"
    )

    assert voucher_context_for_order(order)["shipping_country"] == "FR"
