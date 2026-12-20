"""
Only what a store has on sale through a channel can be bought through it.

Reported against 1.9.1: an anonymous visitor could add draft, discontinued and
in-store-only products to the web cart by id and buy them, and the design editor
answered (config, templates, price, prepare-for-cart, save) for draft products.

What must hold now:

- the web cart refuses draft, discontinued and in-store-only products, and
  switched-off variants;
- checkout refuses a product unpublished after it was added, and names it;
- the till still sells in-store-only products, but not drafts, by id included;
- "hidden from the storefront" means unlisted, not unsold: it can still be bought;
- the design editor gives 404 for a product that is not on sale online.
"""

import json
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache

from catalog.models import Product
from orders.models import Order
from payment_providers.models import PaymentIntent
from tests.factories import (
    PaymentProviderAccountFactory,
    ProductFactory,
    ProductVariantFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
)
from tests.helpers import assert_pos_success
from tests.shopper import US_ADDRESS, Shopper, fake_gateway

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

NOT_ON_SALE_ONLINE = [
    pytest.param({"status": "draft"}, id="draft"),
    pytest.param({"status": "discontinued"}, id="discontinued"),
    pytest.param({"sales_channel": "pos_only"}, id="in-store-only"),
    pytest.param({"is_deleted": True}, id="deleted"),
]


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
def store(site_settings, warehouse):
    """A store that ships to the US and takes payments."""
    return {
        "method": ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US"])]),
        "account": PaymentProviderAccountFactory(),
    }


def _product(**fields):
    return ProductFactory(price=Decimal("30.00"), **fields)


# ============================================================
# The web cart
# ============================================================


class TestWebCartSellsOnlyWhatIsOnSale:
    @pytest.mark.parametrize("fields", NOT_ON_SALE_ONLINE)
    def test_product_not_on_sale_online_cannot_be_added_by_id(self, site_settings, fields):
        product = _product(**fields)
        shopper = Shopper()

        response = shopper.add(product, expect=(400,))

        assert response.json()["success"] is False
        assert shopper.cart()["items"] == []

    def test_published_product_for_all_channels_can_be_added(self, site_settings):
        product = _product()
        shopper = Shopper()

        shopper.add(product)

        assert [item["product"]["id"] for item in shopper.cart()["items"]] == [product.id]

    def test_online_only_product_can_be_added_on_the_web(self, site_settings):
        product = _product(sales_channel="online_only")
        shopper = Shopper()

        shopper.add(product)

        assert len(shopper.cart()["items"]) == 1

    def test_switched_off_variant_cannot_be_added(self, site_settings):
        product = _product(product_type="variable")
        variant = ProductVariantFactory(product=product, is_active=False)
        shopper = Shopper()

        shopper.add(product, variant_id=variant.id, expect=(400,))

        assert shopper.cart()["items"] == []

    def test_active_variant_of_the_same_product_can_be_added(self, site_settings):
        product = _product(product_type="variable")
        ProductVariantFactory(product=product, is_active=False)
        active = ProductVariantFactory(product=product, is_active=True)
        shopper = Shopper()

        shopper.add(product, variant_id=active.id)

        assert len(shopper.cart()["items"]) == 1

    def test_product_hidden_from_storefront_can_still_be_bought(self, store, gateway):
        """Hidden means unlisted: someone with the link still buys it."""
        product = _product(hide_from_storefront=True)
        shopper = Shopper()

        shopper.add(product)
        shopper.ship_to(US_ADDRESS, store["method"])
        shopper.bill_same_as_shipping()
        shopper.choose_provider(store["account"])
        response = shopper.pay()

        assert response.status_code == 201, response.content
        order = Order.objects.get()
        assert list(order.items.values_list("product_id", flat=True)) == [product.id]
        assert gateway.requested == [order.total_amount.amount]


# ============================================================
# Checkout looks again
# ============================================================


class TestCheckoutRefusesWhatWentOffSale:
    @pytest.mark.parametrize(
        "change",
        [
            pytest.param({"status": "draft"}, id="back-to-draft"),
            pytest.param({"status": "discontinued"}, id="discontinued"),
            pytest.param({"sales_channel": "pos_only"}, id="made-in-store-only"),
            pytest.param({"is_deleted": True}, id="deleted"),
        ],
    )
    def test_product_taken_off_sale_after_adding_stops_checkout_by_name(
        self, store, gateway, change
    ):
        product = _product(name="Limited Lamp")
        shopper = Shopper()
        shopper.add(product)
        shopper.ship_to(US_ADDRESS, store["method"])
        shopper.bill_same_as_shipping()
        shopper.choose_provider(store["account"])

        Product.objects.filter(pk=product.pk).update(**change)

        is_valid, errors = shopper.validate()
        assert is_valid is False
        assert any("Limited Lamp" in error and "no longer available" in error for error in errors)

        response = shopper.pay(expect=(400,))
        assert "Limited Lamp" in response.json()["message"]
        assert not Order.objects.exists()
        assert not PaymentIntent.objects.exists()
        assert gateway.requested == []

    def test_variant_switched_off_after_adding_stops_checkout_by_name(self, store, gateway):
        product = _product(name="Sweater", product_type="variable")
        variant = ProductVariantFactory(product=product, name="Large")
        shopper = Shopper()
        shopper.add(product, variant_id=variant.id)
        shopper.ship_to(US_ADDRESS, store["method"])
        shopper.bill_same_as_shipping()
        shopper.choose_provider(store["account"])

        variant.is_active = False
        variant.save(update_fields=["is_active"])

        is_valid, errors = shopper.validate()
        assert is_valid is False
        assert any("Sweater" in error and "Large" in error for error in errors)
        shopper.pay(expect=(400,))
        assert not Order.objects.exists()
        assert gateway.requested == []

    def test_checkout_of_products_still_on_sale_is_valid(self, store, gateway):
        """The control for the two above: nothing changed, nothing refused."""
        product = _product(name="Limited Lamp")
        shopper = Shopper()
        shopper.add(product)
        shopper.ship_to(US_ADDRESS, store["method"])
        shopper.bill_same_as_shipping()
        shopper.choose_provider(store["account"])

        assert shopper.validate() == (True, [])


def test_anonymous_visitor_cannot_buy_unpublished_products_through_the_api(store, gateway):
    """
    The report, end to end. A visitor tries a draft by id, then buys a product that
    the merchant unpublishes while it sits in the cart: neither is sold.
    """
    draft = _product(name="Unreleased Kettle", status="draft")
    on_sale = _product(name="Teapot")
    shopper = Shopper()

    shopper.add(draft, expect=(400,))
    shopper.add(on_sale)
    shopper.ship_to(US_ADDRESS, store["method"])
    shopper.bill_same_as_shipping()
    shopper.choose_provider(store["account"])
    Product.objects.filter(pk=on_sale.pk).update(status="draft")

    response = shopper.pay(expect=(400,))

    assert "Teapot" in response.json()["message"]
    assert not Order.objects.exists()
    assert not PaymentIntent.objects.exists()
    assert gateway.requested == []


# ============================================================
# The agentic checkout
# ============================================================


def test_agent_checkout_refuses_product_unpublished_after_session_was_created(
    site_settings, warehouse, digital_product
):
    from agentic.models import AgentIdentity, AgentPolicy
    from agentic.services import checkout_service as acs

    provider = mock.MagicMock()
    provider.get_supported_currencies.return_value = ["USD"]
    provider.create_payment_intent_for_checkout.return_value = {
        "success": True,
        "provider_intent_id": "pi_agent",
        "status": "requires_payment_method",
    }
    agent = AgentIdentity.objects.create(
        directory="agent.example.com",
        key_thumbprint="kid-unpublished",
        algorithm="ed25519",
        public_jwk={"kty": "OKP", "crv": "Ed25519", "x": "x"},
    )
    # An assistant may not buy digital products unless the store allows it.
    AgentPolicy.objects.create(agent=agent, allow_digital_goods=True)
    PaymentProviderAccountFactory()
    buyer = {
        "email": "agent-buyer@example.com",
        "name": "Dana Digital",
        "billing_address": {**US_ADDRESS, "address_type": "billing"},
    }

    with (
        mock.patch(
            "payment_providers.models.PaymentProviderAccount.get_provider_instance",
            return_value=provider,
        ),
        mock.patch(
            "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider"
        ),
    ):
        checkout_id = acs.create_checkout_session(
            agent=agent, line_items=[{"product_id": digital_product.id}], buyer=buyer
        )
        Product.objects.filter(pk=digital_product.pk).update(status="draft")

        with pytest.raises(acs.CheckoutError) as refused:
            acs.complete_checkout_session(checkout_id, agent, payment={"card": {"number": "4242"}})

    assert refused.value.code == "not_ready"
    assert any(digital_product.name in str(message) for message in refused.value.messages)
    assert not Order.objects.exists()
    provider.create_payment_intent_for_checkout.assert_not_called()


# ============================================================
# The till
# ============================================================


@pytest.mark.pos
class TestTillSellsInStoreProducts:
    """The till, through the POS API a terminal uses."""

    @pytest.fixture(autouse=True)
    def _pos_license(self, monkeypatch):
        monkeypatch.setattr("pos_app.license.pos_license_is_valid", lambda: True)

    @pytest.fixture
    def till(self, site_settings, warehouse):
        """A cashier signed in to a terminal with an open shift. Returns the API client."""
        from django.contrib.auth.models import Group
        from rest_framework.test import APIClient

        from staff_roles.models import StaffRole
        from tests.factories import (
            MobileAuthTokenFactory,
            POSShiftFactory,
            POSTerminalFactory,
            UserFactory,
        )

        group, _ = Group.objects.get_or_create(name="Till cashiers")
        StaffRole.objects.update_or_create(
            group=group,
            defaults={
                "display_name": "Till cashier",
                "can_access_pos": True,
                "pos_permissions": {"pos_access": True},
            },
        )
        cashier = UserFactory(is_staff=True)
        cashier.groups.add(group)
        warehouse.is_retail_location = True
        warehouse.save(update_fields=["is_retail_location"])
        terminal = POSTerminalFactory(warehouse=warehouse)
        token = MobileAuthTokenFactory(
            user=cashier, token_type="access", device_id=f"terminal-{terminal.uuid}"
        )
        POSShiftFactory(terminal=terminal, cashier=cashier, opening_cash=Decimal("100.00"))
        client = APIClient()
        client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token.token}", HTTP_X_TERMINAL_UUID=str(terminal.uuid)
        )
        return client

    def test_in_store_only_product_is_sold_at_the_till_by_id(self, till):
        product = _product(name="Counter Candy", sales_channel="pos_only")

        added = till.post("/api/pos/cart/items/", {"product_id": product.id})
        assert_pos_success(added)
        sold = till.post("/api/pos/checkout/cash/", {"amount_tendered": "50.00"})

        data = assert_pos_success(sold)
        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert order.channel == "pos"
        assert list(order.items.values_list("product_id", flat=True)) == [product.id]

    @pytest.mark.parametrize(
        "fields",
        [
            pytest.param({"status": "draft"}, id="draft"),
            pytest.param({"status": "draft", "sales_channel": "pos_only"}, id="in-store-draft"),
            pytest.param({"sales_channel": "online_only"}, id="online-only"),
        ],
    )
    def test_product_not_on_sale_in_store_is_refused_at_the_till_by_id(self, till, fields):
        product = _product(**fields)

        response = till.post("/api/pos/cart/items/", {"product_id": product.id})

        assert response.status_code == 400, response.content
        assert response.json()["success"] is False
        cart = till.get("/api/pos/cart/").json()
        assert not any(item["product_id"] == product.id for item in cart["cart"]["items"])


# ============================================================
# The design editor
# ============================================================


@pytest.fixture
def customizable(site_settings):
    """A customizable product with a design editor and one surface."""
    from customizable_product.models import ProductDesignConfig, ProductSurface

    def make(**fields):
        product = ProductFactory(
            product_type="customizable", allow_customization=True, price=Decimal("20.00"), **fields
        )
        config = ProductDesignConfig.objects.create(product=product, is_enabled=True)
        ProductSurface.objects.create(
            design_config=config, name="Front", slug="front", dimension_unit="in", width=1, height=1
        )
        return product

    return make


DESIGN = {
    "surfaces": {
        "front": {"canvas_json": {"objects": [{"type": "textbox", "text": "Hi", "left": 1}]}}
    }
}


def _editor_requests(client, product):
    """Every design editor request about ``product``, with its response status."""
    base = "/api/customizable-product"
    post = {"content_type": "application/json"}
    return {
        "config": client.get(f"{base}/{product.id}/config/").status_code,
        "templates": client.get(f"{base}/templates/{product.id}/").status_code,
        "price": client.post(
            f"{base}/calculate-price/",
            json.dumps({"product_id": product.id, "design_data": DESIGN}),
            **post,
        ).status_code,
        "prepare_for_cart": client.post(
            f"{base}/prepare-for-cart/",
            json.dumps({"product_id": product.id, "design_data": DESIGN}),
            **post,
        ).status_code,
        "save_design": client.post(
            f"{base}/designs/save/",
            json.dumps({"product_id": product.id, "name": "Mine", "design_data": DESIGN}),
            **post,
        ).status_code,
    }


class TestDesignEditorServesOnlyProductsOnSale:
    @pytest.fixture
    def browser(self, customer_user):
        from django.test import Client

        from tests.shopper import MODEL_BACKEND

        client = Client()
        client.force_login(customer_user, backend=MODEL_BACKEND)
        return client

    def test_editor_answers_for_a_product_on_sale(self, browser, customizable):
        product = customizable()

        assert _editor_requests(browser, product) == {
            "config": 200,
            "templates": 200,
            "price": 200,
            "prepare_for_cart": 200,
            "save_design": 200,
        }

    @pytest.mark.parametrize(
        "fields",
        [
            pytest.param({"status": "draft"}, id="draft"),
            pytest.param({"status": "discontinued"}, id="discontinued"),
            pytest.param({"sales_channel": "pos_only"}, id="in-store-only"),
        ],
    )
    def test_editor_gives_404_for_a_product_not_on_sale_online(self, browser, customizable, fields):
        from customizable_product.models import DesignDraft, SavedDesign

        product = customizable(**fields)

        assert _editor_requests(browser, product) == {
            "config": 404,
            "templates": 404,
            "price": 404,
            "prepare_for_cart": 404,
            "save_design": 404,
        }
        assert not DesignDraft.objects.filter(product=product).exists()
        assert not SavedDesign.objects.filter(product=product).exists()
