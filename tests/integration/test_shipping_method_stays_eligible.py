"""
A shipping method must still fit the order when it is placed, not only when chosen.

Reported against 1.9.1: eligibility was checked once, when the customer picked a
method. After that the cart and the address could change and the method stayed:

- a free method offered only over a cart total stayed after the cart fell below it;
- a method limited to some countries stayed after the saved address it was chosen
  for (same address id) was edited to another country;
- a method the merchant switched off stayed selected.

Now checkout refuses each of these with "no longer available", on the web checkout
and the agentic checkout, and a method that does fit is still accepted.
"""

from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from djmoney.money import Money

from cart.models import ShippingMethod
from orders.models import Order
from payment_providers.models import PaymentIntent
from shipping.models import ShippingPromotion
from tests.factories import (
    AddressFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
)
from tests.shopper import GB_ADDRESS, US_ADDRESS, Shopper, fake_gateway

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.checkout,
    pytest.mark.shipping,
]

NO_LONGER_AVAILABLE = "no longer available"


@pytest.fixture(autouse=True)
def request_limits():
    """All test browsers share one address, and with it the per-minute request limits."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def account(site_settings, warehouse):
    return PaymentProviderAccountFactory()


@pytest.fixture
def us_zone(db):
    return ShippingZoneFactory(name="United States", countries=["US"])


@pytest.fixture
def standard(us_zone):
    return ShippingMethodFactory(name="Standard", zones=[us_zone])


@pytest.fixture
def free_over_100(us_zone):
    """Free shipping, shown only when the cart comes to $100 or more."""
    method = ShippingMethodFactory(
        name="Free over $100", zones=[us_zone], flat_rate_cost=Decimal("0.00")
    )
    promotion = ShippingPromotion.objects.create(
        name="Free shipping over $100",
        promotion_type="free_shipping",
        min_cart_value=Money(Decimal("100.00"), "USD"),
        controls_visibility=True,
        is_active=True,
    )
    promotion.shipping_methods.add(method)
    return method


@pytest.fixture
def lamp(site_settings):
    return ProductFactory(name="Desk Lamp", price=Decimal("60.00"))


def _ready_to_pay(shopper, account):
    shopper.bill_same_as_shipping()
    shopper.choose_provider(account)


def _assert_refused_for(shopper, method, gateway):
    """Checkout says the method is no longer available, and no order or payment is made."""
    is_valid, errors = shopper.validate()
    assert is_valid is False
    assert any(method.name in error and NO_LONGER_AVAILABLE in error for error in errors), errors

    response = shopper.pay(expect=(400,))
    assert NO_LONGER_AVAILABLE in response.json()["message"]
    assert not Order.objects.exists()
    assert not PaymentIntent.objects.exists()
    assert gateway.requested == []


# ============================================================
# Free shipping over a cart total
# ============================================================


class TestFreeShippingOverACartTotal:
    def test_free_method_cannot_be_chosen_below_the_threshold(self, lamp, free_over_100):
        """The rule the rest of this class relies on: it is offered over $100 only."""
        shopper = Shopper()
        shopper.add(lamp)  # $60
        shopper.ship_to(US_ADDRESS)

        shopper.choose_shipping(free_over_100, expect=(400,))

    def test_free_method_kept_after_cart_falls_below_threshold_stops_checkout(
        self, lamp, free_over_100, standard, account, gateway
    ):
        shopper = Shopper()
        shopper.add(lamp, quantity=2)  # $120
        shopper.ship_to(US_ADDRESS, free_over_100)
        _ready_to_pay(shopper, account)

        shopper.set_quantity(lamp, 1)  # $60

        _assert_refused_for(shopper, free_over_100, gateway)

    def test_free_method_still_fits_while_cart_stays_over_threshold(
        self, lamp, free_over_100, account, gateway
    ):
        shopper = Shopper()
        shopper.add(lamp, quantity=3)  # $180
        shopper.ship_to(US_ADDRESS, free_over_100)
        _ready_to_pay(shopper, account)

        shopper.set_quantity(lamp, 2)  # $120, still over

        assert shopper.validate() == (True, [])
        assert shopper.pay().status_code == 201
        assert Order.objects.get().shipping_cost.amount == Decimal("0.00")


def test_customer_who_lost_free_shipping_can_choose_another_method_and_pay(
    lamp, free_over_100, standard, account, gateway
):
    """
    The report end to end, through the storefront's requests: free shipping is chosen
    on a $120 cart, the cart drops to $60, and the order is refused until the customer
    picks a method that fits. Then it goes through with that method's cost.
    """
    shopper = Shopper()
    shopper.add(lamp, quantity=2)
    shopper.ship_to(US_ADDRESS, free_over_100)
    _ready_to_pay(shopper, account)
    shopper.set_quantity(lamp, 1)

    refused = shopper.pay(expect=(400,))
    assert NO_LONGER_AVAILABLE in refused.json()["message"]
    assert gateway.requested == []

    shopper.choose_shipping(standard)
    paid = shopper.pay()

    assert paid.status_code == 201, paid.content
    order = Order.objects.get()
    assert order.shipping_cost.amount == standard.flat_rate_cost.amount
    assert gateway.requested == [order.total_amount.amount]


# ============================================================
# A country-limited method and an edited saved address
# ============================================================


class TestSavedAddressEditedToAnotherCountry:
    @pytest.fixture
    def customer(self, customer_user):
        return customer_user

    @pytest.fixture
    def saved_address(self, customer):
        return AddressFactory(user=customer, address_type="shipping", **US_ADDRESS)

    def _choose_for_saved_address(self, shopper, address, method):
        shopper.post("/api/checkout/shipping-address/", {"address_id": address.id})
        shopper.choose_shipping(method)

    def _edit_to_gb(self, shopper, address):
        edited = shopper.patch(
            f"/api/accounts/addresses/{address.id}/",
            {key: value for key, value in GB_ADDRESS.items() if key != "name"},
        )
        assert edited.json()["data"]["id"] == address.id  # edited in place, same id
        address.refresh_from_db()
        assert address.country == "GB"

    def test_us_only_method_kept_for_address_edited_to_gb_stops_checkout(
        self, customer, saved_address, lamp, standard, account, gateway
    ):
        shopper = Shopper(user=customer)
        shopper.add(lamp)
        self._choose_for_saved_address(shopper, saved_address, standard)
        _ready_to_pay(shopper, account)

        self._edit_to_gb(shopper, saved_address)
        # The checkout page submits the same saved address again
        shopper.post("/api/checkout/shipping-address/", {"address_id": saved_address.id})
        session = shopper.client.get("/api/checkout/").json()["session"]
        assert session["selected_shipping_method"] is not None, "the method stays selected"

        _assert_refused_for(shopper, standard, gateway)

    def test_us_only_method_for_unchanged_saved_address_is_accepted(
        self, customer, saved_address, lamp, standard, account, gateway
    ):
        shopper = Shopper(user=customer)
        shopper.add(lamp)
        self._choose_for_saved_address(shopper, saved_address, standard)
        _ready_to_pay(shopper, account)
        shopper.post("/api/checkout/shipping-address/", {"address_id": saved_address.id})

        assert shopper.validate() == (True, [])
        assert shopper.pay().status_code == 201


# ============================================================
# A method switched off after it was chosen
# ============================================================


def test_method_switched_off_after_it_was_chosen_stops_checkout(lamp, standard, account, gateway):
    shopper = Shopper()
    shopper.add(lamp)
    shopper.ship_to(US_ADDRESS, standard)
    _ready_to_pay(shopper, account)

    ShippingMethod.objects.filter(pk=standard.pk).update(is_active=False)

    _assert_refused_for(shopper, standard, gateway)


def test_method_that_fits_is_accepted_and_charged(lamp, standard, account, gateway):
    shopper = Shopper()
    shopper.add(lamp)
    shopper.ship_to(US_ADDRESS, standard)
    _ready_to_pay(shopper, account)

    assert shopper.validate() == (True, [])
    response = shopper.pay()

    assert response.status_code == 201, response.content
    order = Order.objects.get()
    assert order.shipping_method_name == "Standard"
    assert order.shipping_cost.amount == standard.flat_rate_cost.amount
    assert gateway.requested == [order.total_amount.amount]


# ============================================================
# The agentic checkout
# ============================================================


class TestAgentCheckout:
    BUYER = {
        "email": "agent-buyer@example.com",
        "name": "Sam Shopper",
        "shipping_address": {**US_ADDRESS, "address_type": "shipping"},
    }

    @pytest.fixture
    def provider(self):
        provider = mock.MagicMock()
        provider.get_supported_currencies.return_value = ["USD"]
        provider.create_payment_intent_for_checkout.return_value = {
            "success": True,
            "provider_intent_id": "pi_agent_shipping",
            "status": "requires_payment_method",
        }
        provider.confirm_payment_intent.return_value = {"success": True, "status": "succeeded"}
        with (
            mock.patch(
                "payment_providers.models.PaymentProviderAccount.get_provider_instance",
                return_value=provider,
            ),
            mock.patch(
                "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider"
            ),
        ):
            yield provider

    @pytest.fixture
    def agent(self, db):
        from agentic.models import AgentIdentity

        return AgentIdentity.objects.create(
            directory="agent.example.com",
            key_thumbprint="kid-shipping",
            algorithm="ed25519",
            public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
        )

    def _checkout_with(self, agent, product, method):
        from agentic.services import checkout_service as acs

        checkout_id = acs.create_checkout_session(
            agent=agent, line_items=[{"product_id": product.id}], buyer=self.BUYER
        )
        acs.update_checkout_session(checkout_id, agent, fulfillment_option_id=method.id)
        return checkout_id

    def test_agent_checkout_with_method_switched_off_after_choosing_is_refused(
        self, agent, lamp, standard, account, provider
    ):
        from agentic.services import checkout_service as acs

        checkout_id = self._checkout_with(agent, lamp, standard)
        ShippingMethod.objects.filter(pk=standard.pk).update(is_active=False)

        with pytest.raises(acs.CheckoutError) as refused:
            acs.complete_checkout_session(checkout_id, agent, payment={"card": {"number": "4242"}})

        assert refused.value.code == "not_ready"
        assert any(NO_LONGER_AVAILABLE in str(message) for message in refused.value.messages)
        assert not Order.objects.exists()
        provider.create_payment_intent_for_checkout.assert_not_called()

    def test_agent_checkout_with_method_that_fits_is_paid(
        self, agent, lamp, standard, account, provider
    ):
        from agentic.services import checkout_service as acs

        checkout_id = self._checkout_with(agent, lamp, standard)

        result = acs.complete_checkout_session(
            checkout_id, agent, payment={"card": {"number": "4242"}}
        )

        assert result["status"] == acs.STATUS_COMPLETED
        order = Order.objects.get()
        assert order.channel == "agent"
        assert order.payment_status == "paid"
