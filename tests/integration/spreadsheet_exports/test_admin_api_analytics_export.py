"""The Merchant app's analytics CSV writes customer, order and catalogue text as text.

Each report is fetched through the admin API's export endpoint, as the app does.
"""

from decimal import Decimal
from unittest.mock import patch

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from admin_api.services.analytics_export_service import AnalyticsService
from catalog.models import Brand
from tests.factories import (
    CategoryFactory,
    OrderFactory,
    OrderItemFactory,
    ProductFactory,
    UserFactory,
)

from .sheet_checks import (
    PLAIN_NUMBER,
    SEMICOLON_VALUE,
    TRIGGER_PREFIXES,
    assert_neutralised,
    assert_no_live_formula,
    assert_semicolon_locale_safe,
    csv_rows,
    hostile,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    api = APIClient()
    api.force_login(
        UserFactory(is_staff=True, is_superuser=True),
        backend="django.contrib.auth.backends.ModelBackend",
    )
    return api


def _sale(i, prefix):
    product = ProductFactory(
        name=hostile(f"product{i}", prefix),
        sku=f"{prefix}SKU-{i}",
        category=CategoryFactory(name=hostile(f"category{i}", prefix)),
        brand=Brand.objects.create(name=hostile(f"brand{i}", prefix), slug=f"brand-{i}"),
    )
    customer = UserFactory(
        first_name=hostile(f"first{i}", prefix),
        last_name=hostile(f"last{i}", prefix),
        email=f"{prefix}cmd{i}@example.com",
    )
    order = OrderFactory(
        user=customer,
        email=f"{prefix}order{i}@example.com",
        payment_status="paid",
        shipping_country=f"{prefix}C{i}",
    )
    OrderItemFactory(order=order, product=product)
    return order


@pytest.fixture
def sales():
    """Per trigger: a paid order whose customer, address and products all carry it."""
    return [_sale(i, prefix) for i, prefix in enumerate(TRIGGER_PREFIXES)]


def _report(client, report_type):
    today = timezone.localdate().isoformat()
    response = client.get(
        reverse("admin_api:analytics_export"),
        {"report_type": report_type, "start_date": today, "end_date": today, "format": "csv"},
    )
    assert response.status_code == 200, response.content[:500]
    assert response["Content-Type"].startswith("text/csv")
    return response


def _customer_name(order):
    return f"{order.user.first_name} {order.user.last_name}".strip()


def test_customers_report_writes_names_emails_and_countries_as_text(client, sales):
    response = _report(client, "customers")

    assert_no_live_formula(response)
    for order in sales:
        assert_neutralised(response, _customer_name(order), order.user.email)
        assert_neutralised(response, order.shipping_country)


def test_orders_report_writes_customers_emails_and_countries_as_text(client, sales):
    response = _report(client, "orders")

    assert_no_live_formula(response)
    for order in sales:
        assert_neutralised(response, _customer_name(order), order.email, order.shipping_country)


def test_summary_report_writes_category_and_brand_names_as_text(client, sales):
    response = _report(client, "summary")

    assert_no_live_formula(response)
    for order in sales:
        product = order.items.get().product
        assert_neutralised(response, product.category.name, product.brand.name)


def test_products_report_writes_product_category_and_brand_names_as_text(client, sales):
    response = _report(client, "products")

    assert_no_live_formula(response)
    for order in sales:
        item = order.items.get()
        assert_neutralised(
            response,
            item.product_name,
            item.sku,
            item.product.category.name,
            item.product.brand.name,
        )


def test_orders_report_keeps_a_semicolon_email_in_one_cell_and_counts_numeric(client):
    customer = UserFactory(first_name=SEMICOLON_VALUE, last_name="")
    order = OrderFactory(user=customer, payment_status="paid")
    OrderItemFactory(order=order)
    OrderItemFactory(order=order)

    response = _report(client, "orders")

    assert_semicolon_locale_safe(response)
    columns = dict(zip(*csv_rows(response)[3:5], strict=True))
    assert columns["Items"] == "2"
    # The total is a formatted amount; it is written without an apostrophe, so it sums.
    (total,) = [value for name, value in columns.items() if name.startswith("Total (")]
    assert PLAIN_NUMBER.match(total), total
    assert f'"{SEMICOLON_VALUE}",' in response.content.decode("utf-8")
    assert response.content.decode("utf-8").splitlines()[4].endswith(',2,"US"')


def test_a_negative_formatted_amount_stays_a_number(client):
    # A category whose refunds outweigh its sales in the period.
    categories = {
        "categories": [
            {"category_name": "Returns", "revenue": Decimal("-1234.50"), "units_sold": -3}
        ]
    }
    with patch.object(AnalyticsService, "get_category_analytics", return_value=categories):
        response = _report(client, "summary")

    assert_no_live_formula(response)
    assert ["Returns", "-1,234.50", "-3"] in csv_rows(response)
