"""
The signed-in customer's account API, against real data.

These endpoints returned 500 for every customer: money values reached plain
decimal fields, and loyalty progress summed a column that does not exist. The
existing tests replace the service layer with mocks, so they could not see it.
"""

from decimal import Decimal

import pytest

from loyalty.models import LoyaltyMember, LoyaltyTier
from tests.factories import OrderFactory, OrderItemFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def delivered_order(customer_user, simple_product, site_settings):
    order = OrderFactory(
        user=customer_user, status="delivered", total_amount="60.00", discount_amount="5.00"
    )
    OrderItemFactory(order=order, product=simple_product)
    return order


@pytest.mark.parametrize(
    "path",
    [
        "dashboard",
        "stats",
        "insights",
        "lifetime-value",
        "loyalty-status",
        "savings",
        "favorites",
        "recommendations",
    ],
)
@pytest.mark.parametrize("has_order", [False, True])
def test_account_endpoints_work(auth_client, site_settings, request, path, has_order):
    if has_order:
        request.getfixturevalue("delivered_order")
    response = auth_client.get(f"/api/customers/{path}/")
    assert response.status_code == 200, response.content


def test_dashboard_money_is_plain_decimal_strings(auth_client, customer_user, delivered_order):
    from customers.models import CustomerMetrics

    metrics, _ = CustomerMetrics.objects.get_or_create(user=customer_user)
    metrics.total_spent = Decimal("60.00")
    metrics.save()

    data = auth_client.get("/api/customers/dashboard/").json()["data"]
    assert data["total_spent"] == "60.00"
    assert data["total_saved"] == "5.00"


def test_loyalty_progress_counts_the_same_orders_as_tier_upgrades(auth_client, customer_user):
    """Tier upgrades count an order from when it is paid, so progress must too."""
    LoyaltyMember.objects.get_or_create(customer=customer_user, defaults={"is_active": True})
    LoyaltyTier.objects.all().delete()
    LoyaltyTier.objects.create(
        name="Gold", slug="gold", rank=1, min_spend=Decimal("200.00"), is_active=True
    )
    for status, total in (("delivered", "60.00"), ("processing", "40.00"), ("cancelled", "99.00")):
        OrderFactory(user=customer_user, status=status, total_amount=total)

    response = auth_client.get("/api/loyalty/progress/")
    assert response.status_code == 200, response.content
    data = response.json()["data"]
    assert data["current_spend"] == "100.00"
    assert data["current_orders"] == 2
    assert data["spend_progress_percent"] == 50
    assert data["spend_remaining"] == "100.00"
