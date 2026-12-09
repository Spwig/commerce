"""Nothing private about products and customers comes back from an API that needs no sign-in.

The test fills private fields with values that can't appear by chance, calls every API route without
signing in, and looks for those values. New routes are covered without changing it.

Stock numbers, the low stock threshold, sales and view counts, and the names and codes of warehouses
are in the API on purpose, so they aren't checked.
"""

import re
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.urls import URLPattern, URLResolver, get_resolver
from djmoney.money import Money

from catalog.models import ProductReview, StockItem
from tests.factories import (
    OrderFactory,
    OrderItemFactory,
    ProductVariantFactory,
    UserFactory,
    WarehouseFactory,
)

pytestmark = pytest.mark.django_db

PRIVATE = {
    "cost of the product": "1313.37",
    "import data of the product": "zq-product-import",
    "import ID of the product": "zq-product-external",
    "customs value of the product": "1414.47",
    "export licence of the product": "zq-export-licence",
    "import data of the variant": "zq-variant-import",
    "import ID of the variant": "zq-variant-external",
    "address of a warehouse": "zq-warehouse-street",
    "contact of a warehouse": "zq-warehouse-contact",
    "email address of a customer": "zq-customer",
    "address of a customer": "zq-home-street",
}


@pytest.fixture
def product(simple_product):
    """A product, its warehouse and a customer whose private fields hold recognisable values."""
    simple_product.cost = Money(Decimal(PRIVATE["cost of the product"]), "USD")
    simple_product.imported_meta = {"note": PRIVATE["import data of the product"]}
    simple_product.external_id = PRIVATE["import ID of the product"]
    simple_product.unit_price_for_customs = Decimal(PRIVATE["customs value of the product"])
    simple_product.export_license_number = PRIVATE["export licence of the product"]
    simple_product.track_inventory = True
    simple_product.save()
    variant = ProductVariantFactory(
        product=simple_product,
        external_id=PRIVATE["import ID of the variant"],
        imported_meta={"note": PRIVATE["import data of the variant"]},
    )
    warehouse = WarehouseFactory(
        code="PRIVATE-WH",
        address_line1=PRIVATE["address of a warehouse"],
        contact_name=PRIVATE["contact of a warehouse"],
        contact_email=f"{PRIVATE['contact of a warehouse']}@example.com",
        contact_phone=PRIVATE["contact of a warehouse"],
        show_on_frontend=False,
    )
    for item in (None, variant):
        StockItem.objects.create(
            product=simple_product, variant=item, warehouse=warehouse, on_hand=40, allocated=0
        )
    email = f"{PRIVATE['email address of a customer']}@example.com"
    customer = UserFactory(username=email, email=email)  # as for a guest who made an account later
    order = OrderFactory(
        user=customer, email=email, shipping_address1=PRIVATE["address of a customer"]
    )
    OrderItemFactory(order=order, product=simple_product)
    ProductReview.objects.create(
        product=simple_product,
        user=customer,
        rating=5,
        title="Good",
        comment="Very good",
        is_approved=True,
    )
    return simple_product


def found_in(response):
    """Names of the private values in a response."""
    body = b"".join(response.streaming_content) if response.streaming else response.content
    text = body.decode("utf-8", "replace")
    return [name for name, value in PRIVATE.items() if value in text]


def api_routes(patterns=None, prefix=""):
    """Every URL route under /api/, as Django writes it."""
    for entry in get_resolver().url_patterns if patterns is None else patterns:
        route = prefix + str(entry.pattern).lstrip("^")
        if isinstance(entry, URLResolver):
            if route.startswith("api") or "api/".startswith(route):
                yield from api_routes(entry.url_patterns, route)
        elif isinstance(entry, URLPattern) and route.startswith("api/"):
            yield route


def paths_for(route, product):
    """The addresses to try for a route: every variable part by slug, ID and order number."""
    plain = re.sub(r"\\\.\(\?P<format>.*|\\Z|\$$", "", route)
    variable = r"<[^<>]+>|\(\?P<\w+>(?:[^()]|\([^()]*\))*\)"
    if not re.search(variable, plain):
        return [plain]
    item = product.orderitem_set.select_related("order").get()
    values = (
        product.slug,
        product.pk,
        product.variants.get().pk,
        item.order.order_number,
        item.order.pk,
        item.order.user.pk,
        item.order.user.email,
        product.reviews.get().pk,
    )
    return list(dict.fromkeys(re.sub(variable, str(value), plain) for value in values))


def test_no_public_api_route_returns_private_data(client, product):
    client.raise_request_exception = False
    answered, leaks = set(), {}
    for route in set(api_routes()):
        for path in paths_for(route, product):
            cache.clear()  # rate limits
            response = client.get(f"/{path}")
            if response.status_code in (401, 403):
                break  # needs a sign-in, whatever is asked for
            if response.status_code == 200:
                answered.add(path)
                if found := found_in(response):
                    leaks[path] = found
    assert f"api/catalog/products/{product.slug}/" in answered
    assert "api/catalog/products/" in answered
    assert not leaks


def test_cart_never_returns_private_data(client, product):
    added = client.post(
        "/api/cart/add/",
        {"product_id": product.pk, "quantity": 1},
        content_type="application/json",
    )
    assert added.status_code in (200, 201), added.content
    for response in (added, client.get("/api/cart/"), client.get("/api/checkout/")):
        assert response.status_code in (200, 201), response.content
        assert not found_in(response)
