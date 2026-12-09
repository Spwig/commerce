"""
The admin's landing page is open to every staff member, the figures on it are not.

Sales figures are for roles with access to analytics, orders or settings (the setup
guide opens on this page), customer messages for roles with access to customers.
"""

from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from staff_roles.categories import PERMISSION_CATEGORIES
from tests.factories import OrderFactory, OrderNoteFactory

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "store"),
]

XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
FIGURES = ("analytics", "orders", "settings")


@pytest.fixture
def store(db):
    """One paid order from today, with a message from the customer."""
    order = OrderFactory(
        status="processing",
        payment_status="paid",
        subtotal=Decimal("7431.00"),
        total_amount=Decimal("7431.00"),
        created_at=timezone.now(),
    )
    OrderNoteFactory(order=order, customer_note=True, note="A message from a customer")


def _page(client):
    response = client.get(reverse("admin:management_shop_dashboard"))
    assert response.status_code == 200
    return response


def _api(client, name="management_shop_dashboard_api", *args):
    return client.get(reverse(f"admin:{name}", args=args), **XHR)


def _shows_figures(response):
    return "7,431" in response.content.decode() or "7431" in response.content.decode()


def _shows_messages(response):
    return "A message from a customer" in response.content.decode()


@pytest.mark.parametrize(
    "categories",
    [{}, dict.fromkeys(set(PERMISSION_CATEGORIES) - set(FIGURES), "full")],
    ids=["no-categories", "everything-else"],
)
def test_other_roles_get_a_landing_page_without_figures(signed_in, staff_with_role, categories):
    client = signed_in(staff_with_role("staff", categories))

    page = _page(client)

    assert "admin/management/shop_dashboard_limited.html" in [t.name for t in page.templates]
    assert not _shows_figures(page)
    assert not _shows_messages(page)
    for response in (_api(client), _api(client, "management_geography_cities", "SG")):
        assert (response.status_code, response.json()) == (403, {"error": "forbidden"})


@pytest.mark.parametrize("category", FIGURES)
def test_roles_that_work_with_figures_see_them(signed_in, staff_with_role, category):
    client = signed_in(staff_with_role("staff", {category: "view"}))

    assert _shows_figures(_page(client))
    assert _api(client).status_code == 200
    assert _shows_figures(_api(client))
    assert _api(client, "management_geography_cities", "SG").status_code == 200


def test_customer_messages_need_access_to_customers(signed_in, staff_with_role, owner):
    without = signed_in(staff_with_role("analyst", {"analytics": "full"}))
    assert not _shows_messages(_page(without))
    assert not _shows_messages(_api(without))

    for user in (staff_with_role("support", {"analytics": "view", "customers": "view"}), owner):
        client = signed_in(user)
        assert _shows_messages(_page(client))
        assert _shows_messages(_api(client))


@pytest.mark.parametrize(
    "categories, status",
    [({"analytics": "view"}, 200), ({"settings": "view"}, 200), ({"content": "full"}, 403)],
)
def test_visitor_analytics_opens_for_the_roles_the_dashboard_links_it_to(
    signed_in, staff_with_role, categories, status
):
    client = signed_in(staff_with_role("analyst", categories))

    assert client.get(reverse("geoip_admin:visitor_analytics")).status_code == status
