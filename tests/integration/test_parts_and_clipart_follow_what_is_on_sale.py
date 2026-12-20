"""
The parts of a bundle or a configured product, and a product's own clipart, follow
what the store has on sale.

- A part need not be on sale on its own: hidden and in-store-only parts still sell
  inside their bundle. But a part switched off, unpublished or deleted after the
  bundle was added stops checkout, naming the bundle and the part, and a bundle can't
  be added with a switched-off variant chosen for a part.
- The design editor lists a product's own clipart only for a product on sale online;
  a product id that is not a number is ignored.
"""

from decimal import Decimal

import pytest
from django.core.cache import cache

from catalog.models import BundleItem, ConfigurationSlot, ConfigurationSlotOption, Product
from orders.models import Order
from tests.factories import (
    MediaAssetFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ProductVariantFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
)
from tests.shopper import US_ADDRESS, Shopper, fake_gateway

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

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
def store(site_settings, warehouse):
    return {
        "method": ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US"])]),
        "stripe": PaymentProviderAccountFactory(display_name="Cards"),
    }


@pytest.fixture
def bundle(site_settings):
    return ProductFactory(name="Tea Set", product_type="bundle", price=Decimal("40.00"))


def _part(name, **fields):
    return ProductFactory(name=name, price=Decimal("10.00"), **fields)


def _to_payment(shopper, store):
    shopper.ship_to(US_ADDRESS, store["method"])
    shopper.bill_same_as_shipping()
    shopper.choose_provider(store["stripe"])


def _assert_refused_naming(shopper, line, part, gateway):
    is_valid, errors = shopper.validate()
    assert is_valid is False
    assert any(line in error and part in error and NO_LONGER_AVAILABLE in error for error in errors)
    response = shopper.pay(expect=(400,))
    assert part in response.json()["message"]
    assert not Order.objects.exists()
    assert gateway.requested == []


# ============================================================
# Bundles
# ============================================================


class TestBundleParts:
    def test_parts_hidden_or_kept_for_the_till_still_sell_inside_the_bundle(
        self, store, gateway, bundle
    ):
        hidden = _part("Strainer", hide_from_storefront=True)
        in_store = _part("Cosy", sales_channel="pos_only")
        for part in (hidden, in_store):
            BundleItem.objects.create(bundle=bundle, component_product=part, quantity=1)
        shopper = Shopper()
        shopper.add(bundle)
        _to_payment(shopper, store)

        assert shopper.validate() == (True, [])
        assert shopper.pay().status_code == 201
        sold = set(Order.objects.get().items.values_list("product_id", flat=True))
        assert {hidden.pk, in_store.pk} <= sold

    @pytest.mark.parametrize(
        "change",
        [
            pytest.param({"status": "draft"}, id="unpublished"),
            pytest.param({"status": "discontinued"}, id="discontinued"),
            pytest.param({"is_deleted": True}, id="deleted"),
        ],
    )
    def test_part_taken_off_sale_after_adding_stops_checkout(self, store, gateway, bundle, change):
        pot = _part("Teapot")
        BundleItem.objects.create(bundle=bundle, component_product=pot, quantity=1)
        BundleItem.objects.create(bundle=bundle, component_product=_part("Cups"), quantity=2)
        shopper = Shopper()
        shopper.add(bundle)
        _to_payment(shopper, store)

        Product.objects.filter(pk=pot.pk).update(**change)

        _assert_refused_naming(shopper, "Tea Set", "Teapot", gateway)

    def test_variant_of_a_part_switched_off_after_adding_stops_checkout(
        self, store, gateway, bundle
    ):
        shirt = _part("Shirt", product_type="variable")
        large = ProductVariantFactory(product=shirt, name="Large")
        choice = BundleItem.objects.create(
            bundle=bundle, component_product=shirt, quantity=1, allow_variant_selection=True
        )
        shopper = Shopper()
        shopper.add(bundle, variant_selections={str(choice.pk): large.pk})
        _to_payment(shopper, store)

        large.is_active = False
        large.save(update_fields=["is_active"])

        _assert_refused_naming(shopper, "Tea Set", "Shirt - Large", gateway)

    def test_bundle_cannot_be_added_with_a_switched_off_variant_chosen(self, store, bundle):
        shirt = _part("Shirt", product_type="variable")
        retired = ProductVariantFactory(product=shirt, name="Retired", is_active=False)
        choice = BundleItem.objects.create(
            bundle=bundle, component_product=shirt, quantity=1, allow_variant_selection=True
        )
        shopper = Shopper()

        shopper.add(bundle, variant_selections={str(choice.pk): retired.pk}, expect=(400,))

        assert shopper.cart()["items"] == []

    def test_bundle_with_an_active_variant_chosen_is_added(self, store, bundle):
        shirt = _part("Shirt", product_type="variable")
        medium = ProductVariantFactory(product=shirt, name="Medium")
        choice = BundleItem.objects.create(
            bundle=bundle, component_product=shirt, quantity=1, allow_variant_selection=True
        )
        shopper = Shopper()

        shopper.add(bundle, variant_selections={str(choice.pk): medium.pk})

        assert len(shopper.cart()["items"]) == 1


# ============================================================
# Configured products
# ============================================================


class TestConfiguredProductParts:
    @pytest.fixture
    def computer(self, site_settings):
        return ProductFactory(name="Desktop", product_type="configurable", price=Decimal("500"))

    def _configure(self, shopper, computer, part):
        slot = ConfigurationSlot.objects.create(product=computer, name="Memory")
        option = ConfigurationSlotOption.objects.create(slot=slot, option_product=part, quantity=1)
        shopper.add(computer, configuration={str(slot.pk): [option.pk]})

    def test_hidden_option_still_sells_as_part_of_the_product(self, store, gateway, computer):
        shopper = Shopper()
        self._configure(shopper, computer, _part("16 GB", hide_from_storefront=True))
        _to_payment(shopper, store)

        assert shopper.validate() == (True, [])
        assert shopper.pay().status_code == 201

    def test_option_unpublished_after_adding_stops_checkout(self, store, gateway, computer):
        memory = _part("32 GB")
        shopper = Shopper()
        self._configure(shopper, computer, memory)
        _to_payment(shopper, store)

        Product.objects.filter(pk=memory.pk).update(status="draft")

        _assert_refused_naming(shopper, "Desktop", "32 GB", gateway)


# ============================================================
# Clipart in the design editor
# ============================================================


class TestClipartFollowsTheProduct:
    URL = "/api/customizable-product/clipart/"

    @pytest.fixture
    def clipart(self, site_settings):
        from customizable_product.models import ClipartAsset, ClipartCategory

        category = ClipartCategory.objects.create(name="Shapes", slug="shapes")

        def make(name, product=None):
            return ClipartAsset.objects.create(
                category=category,
                name=name,
                media_asset=MediaAssetFactory(png=True),
                scope="product" if product else "global",
                product=product,
            )

        return make

    def _names(self, client, product_id):
        response = client.get(self.URL, {"product_id": product_id})
        assert response.status_code == 200, response.status_code
        return {asset["name"] for asset in response.json()["assets"]}

    def test_product_clipart_is_listed_for_a_product_on_sale(self, client, clipart):
        product = ProductFactory(product_type="customizable", allow_customization=True)
        clipart("Star")
        clipart("Our Logo", product=product)

        assert self._names(client, product.pk) == {"Star", "Our Logo"}

    @pytest.mark.parametrize(
        "fields",
        [
            pytest.param({"status": "draft"}, id="draft"),
            pytest.param({"sales_channel": "pos_only"}, id="in-store-only"),
        ],
    )
    def test_product_clipart_stays_private_for_a_product_not_on_sale(self, client, clipart, fields):
        product = ProductFactory(product_type="customizable", allow_customization=True, **fields)
        clipart("Star")
        clipart("Unreleased Logo", product=product)

        assert self._names(client, product.pk) == {"Star"}

    def test_product_id_that_is_not_a_number_is_ignored(self, client, clipart):
        clipart("Star")

        assert self._names(client, "abc") == {"Star"}
