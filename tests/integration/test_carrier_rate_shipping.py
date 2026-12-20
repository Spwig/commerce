"""
A real-time carrier shipping method costs its carrier's rate, and is never free.

Up to 1.9.1 a method of the "real-time carrier rates" type was priced with a placeholder
of 0: a customer who chose it shipped for free. It is priced now from the store's shipping
provider account for its carrier. Without a rate (no account, a lookup that fails, no rate
for its service, a rate of 0) it is not offered, can't be chosen, and an order isn't placed
with it.
"""

from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache

from cart.models import CheckoutSession
from cart.services.checkout_service import CheckoutService
from component_updates.models import ComponentRegistry
from orders.models import Order
from shipping.models import ProviderAccount
from shipping.services.carrier_rates import CarrierRateUnavailable
from tests.factories import (
    CartFactory,
    CartItemFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    StockItemFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

GET_RATES = "shipping.services.rate_service.RateService.get_rates"

ADDRESS = {
    "name": "Casey Carrier",
    "address1": "1 Depot Road",
    "city": "Portland",
    "state": "OR",
    "postal_code": "97201",
    "country": "US",
    "phone": "+1 503 555 0100",
    "email": "casey@example.com",
}


def _rate(code, amount, currency="USD"):
    return {
        "service_code": code,
        "service_name": code.title(),
        "carrier": "Test Carrier",
        "rate": amount,
        "currency": currency,
        "delivery_days": 3,
    }


@pytest.fixture(autouse=True)
def _fresh_quotes():
    """Quotes are kept in the cache: each test asks the carrier itself."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def carrier(db):
    """The store's account with a shipping provider that quotes rates."""
    component = ComponentRegistry.objects.create(
        slug="test_carrier",
        component_type="shipping_provider",
        name="Test Carrier",
        current_version="1.0.0",
        author="Spwig",
        description="Test carrier",
    )
    return ProviderAccount.objects.create(
        component=component,
        user=UserFactory(is_staff=True),
        display_name="Carrier account",
        is_active=True,
    )


@pytest.fixture
def method(db):
    """A real-time carrier method for the carrier's ground service."""
    return ShippingMethodFactory(
        name="Carrier Ground",
        method_type="real_time",
        flat_rate_cost=None,
        carrier="test_carrier",
        carrier_service_code="GROUND",
        zones=[ShippingZoneFactory(countries=["US"])],
    )


@pytest.fixture
def session(site_settings, customer_user, warehouse):
    """A checkout for a parcel with a weight and size, to a US address."""
    product = ProductFactory(
        price=Decimal("40.00"),
        weight=Decimal("1.0"),
        length=Decimal("20"),
        width=Decimal("15"),
        height=Decimal("10"),
        status="published",
        track_inventory=True,
        allow_backorders=False,
    )
    StockItemFactory(product=product, warehouse=warehouse, on_hand=5)
    cart = CartFactory(user=customer_user)
    CartItemFactory(cart=cart, product=product, unit_price=Decimal("40.00"))
    session = CheckoutService.get_or_create_session(cart)
    session.shipping_address_data = ADDRESS
    session.billing_same_as_shipping = True
    session.payment_provider = PaymentProviderAccountFactory()
    session.save()
    return session


def _offered(session):
    return {
        m["id"]: Decimal(str(m["final_cost"]))
        for m in CheckoutService.get_available_shipping_methods(session, refresh=True)
    }


def test_carrier_method_is_priced_at_the_carriers_rate(session, carrier, method):
    rates = [_rate("EXPRESS", Decimal("30.00")), _rate("GROUND", Decimal("12.50"))]
    with mock.patch(GET_RATES, return_value=rates) as asked:
        assert _offered(session)[method.pk] == Decimal("12.50")

        ok, message = CheckoutService.set_shipping_method(session, method.pk)
        assert ok, message
        session.refresh_from_db()
        assert session.shipping_cost.amount == Decimal("12.50")
        assert session.total_amount.amount == Decimal("52.50")

    # The carrier was asked once: the price shown is the price charged
    assert asked.call_count == 1
    assert asked.call_args.kwargs["provider_account"] == carrier
    assert asked.call_args.kwargs["destination"]["postal_code"] == "97201"
    assert asked.call_args.kwargs["parcels"]


def test_carrier_method_order_is_placed_with_the_carriers_rate(session, carrier, method):
    with mock.patch(GET_RATES, return_value=[_rate("GROUND", Decimal("12.50"))]):
        assert CheckoutService.set_shipping_method(session, method.pk)[0]
        ok, message, order = CheckoutService.create_order(
            CheckoutSession.objects.get(pk=session.pk)
        )
    assert ok, message
    assert order.shipping_cost.amount == Decimal("12.50")
    assert order.total_amount.amount == Decimal("52.50")


def test_carrier_method_without_a_service_takes_the_cheapest_rate(session, carrier, method):
    method.carrier_service_code = ""
    method.save()
    rates = [_rate("EXPRESS", Decimal("30.00")), _rate("ECONOMY", Decimal("8.75"))]
    with mock.patch(GET_RATES, return_value=rates):
        assert _offered(session)[method.pk] == Decimal("8.75")


@pytest.mark.parametrize(
    "rates",
    [
        [_rate("GROUND", Decimal("0.00"))],
        [_rate("GROUND", None)],
        [_rate("GROUND", Decimal("12.50"), currency="")],
        [_rate("EXPRESS", Decimal("30.00"))],
        [],
    ],
    ids=["zero", "no price", "no currency", "not its service", "no rates"],
)
def test_carrier_method_is_never_priced_at_zero(session, carrier, method, rates):
    with mock.patch(GET_RATES, return_value=rates):
        assert method.pk not in _offered(session)
        with pytest.raises(CarrierRateUnavailable):
            method.calculate_cost(session.cart, ADDRESS)
        ok, message = CheckoutService.set_shipping_method(session, method.pk)
    assert not ok
    assert "Carrier Ground" in message
    session.refresh_from_db()
    assert session.selected_shipping_method is None


def test_carrier_method_is_not_offered_without_a_provider_account(session, method):
    with mock.patch(GET_RATES) as asked:
        assert method.pk not in _offered(session)
        assert not CheckoutService.set_shipping_method(session, method.pk)[0]
    asked.assert_not_called()


def test_carrier_method_is_not_offered_when_the_rate_lookup_fails(session, carrier, method):
    with mock.patch(GET_RATES, side_effect=ConnectionError("carrier down")):
        assert method.pk not in _offered(session)
        assert not CheckoutService.set_shipping_method(session, method.pk)[0]


def test_carrier_method_is_not_offered_for_items_without_weight_and_size(
    site_settings, customer_user, carrier, method
):
    cart = CartFactory(user=customer_user)
    CartItemFactory(cart=cart, product=ProductFactory(weight=None, status="published"))
    session = CheckoutService.get_or_create_session(cart)
    session.shipping_address_data = ADDRESS
    session.save()
    with mock.patch(GET_RATES) as asked:
        assert method.pk not in _offered(session)
    asked.assert_not_called()


def test_other_methods_are_still_offered_when_the_carrier_has_no_rate(session, carrier, method):
    flat = ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US"])])
    with mock.patch(GET_RATES, side_effect=ConnectionError("carrier down")):
        offered = _offered(session)
    assert method.pk not in offered
    assert offered[flat.pk] == Decimal("5.99")


class TestChosenCarrierMethodWhoseRateIsGone:
    """Chosen while the carrier quoted it, then the carrier has no rate any more."""

    @pytest.fixture
    def chosen(self, session, carrier, method):
        with mock.patch(GET_RATES, return_value=[_rate("GROUND", Decimal("12.50"))]):
            assert CheckoutService.set_shipping_method(session, method.pk)[0]
        cache.clear()  # the quote is no longer kept
        with mock.patch(GET_RATES, side_effect=ConnectionError("carrier down")):
            yield CheckoutSession.objects.get(pk=session.pk)

    def test_checkout_recheck_refuses_it(self, chosen):
        is_valid, errors = CheckoutService.validate_checkout(chosen)
        assert not is_valid
        assert any("Carrier Ground" in str(error) for error in errors)

    def test_no_order_is_placed_with_it(self, chosen):
        ok, message, order = CheckoutService.create_order(chosen)
        assert (ok, order) == (False, None)
        assert not Order.objects.exists()

    def test_recalculating_drops_it_instead_of_charging_nothing(self, chosen):
        chosen.recalculate_totals()
        chosen.refresh_from_db()
        assert chosen.selected_shipping_method is None
        assert chosen.total_amount.amount == Decimal("40.00")
        is_valid, errors = CheckoutService.validate_checkout(chosen)
        assert not is_valid
        assert any("Shipping method is required" in str(error) for error in errors)
