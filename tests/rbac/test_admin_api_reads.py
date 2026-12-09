"""
Reading through the mobile Admin API follows the same role categories as the admin.

Every endpoint below asks for "view" access to one of the categories listed next to
it. Some lists are needed in more than one area: somebody who handles orders also
looks products up and sees the sales figures on the app's home screen.

The refusal is tried with the strongest role that should still be refused, namely
every other category at full, and the permission with the weakest one that should do.
"""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from admin_api.scope_map import SCOPE_MAP, required_access
from core.api_scopes import get_available_scopes
from core.models import APIToken
from staff_roles.categories import PERMISSION_CATEGORIES
from staff_roles.permissions import staff_has_category
from tests.factories import (
    CategoryFactory,
    CustomerMessageFactory,
    OrderFactory,
    ProductFactory,
    ProductVariantFactory,
    UserFactory,
)
from tests.rbac.conftest import MODEL_BACKEND

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

CUSTOMER_EMAIL = "jane.private@customer.test.invalid"

READS = {
    "order_list": {"orders"},
    "order_counts": {"orders"},
    "order_detail": {"orders"},
    "order_notes": {"orders"},
    "message_list": {"customers"},
    "message_counts": {"customers"},
    "unread_count": {"customers"},
    "message_detail": {"customers"},
    "product_list": {"catalog", "orders"},
    "product_counts": {"catalog", "orders"},
    "product_by_sku": {"catalog", "orders"},
    "low_stock_products": {"catalog", "orders"},
    "warehouse_list": {"catalog", "orders"},
    "product_detail": {"catalog", "orders"},
    "variant_list": {"catalog", "orders"},
    "category_list": {"catalog"},
    "category_detail": {"catalog"},
    "attribute_list": {"catalog"},
    "dashboard_analytics": {"analytics", "orders"},
    "quick_stats": {"analytics", "orders"},
    "sales_kpi": {"analytics"},
    "top_products": {"analytics"},
    "sales_comparison": {"analytics"},
    "daily_stats": {"analytics"},
    "sales_hourly": {"analytics"},
    "product_analytics": {"analytics"},
    "customer_analytics": {"analytics"},
    "category_analytics": {"analytics"},
    "brand_analytics": {"analytics"},
    "analytics_comparison": {"analytics"},
    "analytics_export": {"analytics"},
    "traffic_analytics": {"analytics"},
}

DATE_RANGE = {"start_date": "2026-01-01", "end_date": "2026-01-31"}


@pytest.fixture
def requests_by_name(db):
    """url name -> (url, query), pointing at records that exist."""
    customer = UserFactory(username="jane", email=CUSTOMER_EMAIL)
    order = OrderFactory(user=customer, email=CUSTOMER_EMAIL)
    message = CustomerMessageFactory(user=customer)
    product = ProductFactory(sku="GATES-SKU")
    variant = ProductVariantFactory()
    args = {
        "order_detail": [order.order_number],
        "order_notes": [order.order_number],
        "message_detail": ["contact_form", message.pk],
        "product_detail": [product.pk],
        "variant_list": [variant.product_id],
        "category_detail": [CategoryFactory().pk],
    }
    query = {
        "product_by_sku": {"sku": product.sku},
        "traffic_analytics": {"period": "7_days"},
        "product_analytics": DATE_RANGE,
        "customer_analytics": DATE_RANGE,
        "category_analytics": DATE_RANGE,
        "brand_analytics": DATE_RANGE,
        "sales_hourly": DATE_RANGE,
        "analytics_comparison": DATE_RANGE,
        "analytics_export": {**DATE_RANGE, "report_type": "products", "format": "csv"},
    }
    return {
        name: (reverse(f"admin_api:{name}", args=args.get(name, [])), query.get(name, {}))
        for name in READS
    }


def _client(user=None):
    client = APIClient(raise_request_exception=False)
    if user is not None:
        client.force_login(user, backend=MODEL_BACKEND)
    return client


def _statuses(client, requests_by_name, names=READS):
    return {name: client.get(*requests_by_name[name]).status_code for name in names}


def _assert_only_these_answer(statuses, expected):
    """``expected`` are the endpoints the caller may read; the rest must answer 403."""
    refused = {name for name, status in statuses.items() if status == 403}
    assert refused == set(statuses) - set(expected)
    unanswered = {n: s for n, s in statuses.items() if n in expected and s != 200}
    assert unanswered == {}


def test_staff_holding_every_other_category_are_refused(staff_with_role, requests_by_name):
    for categories in {frozenset(accepted) for accepted in READS.values()}:
        names = [name for name, accepted in READS.items() if accepted == categories]
        others = dict.fromkeys(set(PERMISSION_CATEGORIES) - categories, "full")
        outsider = staff_with_role("no-" + "-".join(sorted(categories)), others)

        statuses = _statuses(_client(outsider), requests_by_name, names)

        assert statuses == dict.fromkeys(names, 403)


@pytest.mark.parametrize("category", ["orders", "customers", "catalog", "analytics"])
def test_view_access_to_one_matching_category_is_enough(
    staff_with_role, requests_by_name, category
):
    reader = staff_with_role(f"{category}-viewer", {category: "view"})

    statuses = _statuses(_client(reader), requests_by_name)

    _assert_only_these_answer(
        statuses, {name for name, accepted in READS.items() if category in accepted}
    )


def test_the_owner_needs_no_role(owner, requests_by_name):
    _assert_only_these_answer(_statuses(_client(owner), requests_by_name), set(READS))


def test_customers_and_anonymous_visitors_are_refused(requests_by_name):
    customer = _statuses(_client(UserFactory(username="shopper")), requests_by_name)
    anonymous = _statuses(_client(), requests_by_name)

    assert customer == dict.fromkeys(READS, 403)
    assert set(anonymous.values()) <= {401, 403}


def test_customer_details_reach_order_staff_only(content_staff, staff_with_role, requests_by_name):
    """The same rule, seen from the data instead of the status code."""
    order_viewer = staff_with_role("order-viewer", {"orders": "view"})

    def sees_the_email(user, name):
        return CUSTOMER_EMAIL in _client(user).get(*requests_by_name[name]).content.decode()

    for name in ("order_list", "order_detail"):
        assert sees_the_email(order_viewer, name)
        assert not sees_the_email(content_staff, name)


# ---------------------------------------------------------------------------
# API tokens
# ---------------------------------------------------------------------------

# A token has a scope and acts as the person who created it. Superuser rights are taken
# away from it, and an owner normally has no role either, so for the owner's tokens the
# scope alone decides about reading.

# The scopes that cover READS, as strong as they come.
READ_SCOPES = {
    key: "write" if scope["supports_write"] else "read"
    for key, scope in get_available_scopes().items()
    if key in {SCOPE_MAP[name] for name in READS}
}


def _bearer_of_a_new_token(creator, scopes):
    token = APIToken.objects.create(
        name="Integration",
        token=APIToken.objects.count() * "x" + "t" * 40,
        token_type="custom",
        created_by=creator,
        scopes=scopes,
    )
    client = _client()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.token}")
    return client


@pytest.mark.parametrize("scope", READ_SCOPES)
def test_the_owners_token_reads_what_its_scope_covers_and_nothing_else(
    owner, requests_by_name, scope
):
    covered = {name for name in READS if SCOPE_MAP[name] == scope}
    client = _bearer_of_a_new_token(owner, {scope: READ_SCOPES[scope]})

    _assert_only_these_answer(_statuses(client, requests_by_name), covered)


def test_the_owners_token_with_read_scopes_reads_everything_that_only_reads(
    owner, requests_by_name
):
    """Opening a message also marks it as read, so that needs "write"."""
    client = _bearer_of_a_new_token(owner, dict.fromkeys(READ_SCOPES, "read"))

    _assert_only_these_answer(
        _statuses(client, requests_by_name),
        {name for name in READS if required_access(name, "GET") == "read"},
    )


def test_the_owners_token_does_not_reach_staff_accounts(owner, requests_by_name):
    client = _bearer_of_a_new_token(owner, {"staff": "write"})

    statuses = {
        name: client.get(reverse(f"admin_api:{name}")).status_code
        for name in ("staff_list", "role_list", "permissions_list")
    }

    assert statuses == dict.fromkeys(statuses, 403)


def test_the_owners_token_counts_for_reading_store_data_only(owner):
    """The rule itself, for the categories no endpoint above belongs to."""
    owner.is_superuser = False  # as APITokenAuthentication does, in memory only
    assert not any(staff_has_category(owner, category) for category in PERMISSION_CATEGORIES)

    owner._is_scoped_token_of_superuser = True

    readable = {
        category for category in PERMISSION_CATEGORIES if staff_has_category(owner, category)
    }
    assert readable == set(PERMISSION_CATEGORIES) - {"users", "system"}
    assert not any(
        staff_has_category(owner, category, level="full") for category in PERMISSION_CATEGORIES
    )


def test_a_staff_members_token_stays_within_their_role(staff_with_role, requests_by_name):
    roleless = UserFactory(username="roleless", is_staff=True)
    clerk = staff_with_role("clerk", {"orders": "view"})

    refused = _statuses(_bearer_of_a_new_token(roleless, READ_SCOPES), requests_by_name)
    assert refused == dict.fromkeys(READS, 403)

    _assert_only_these_answer(
        _statuses(_bearer_of_a_new_token(clerk, READ_SCOPES), requests_by_name),
        {name for name, accepted in READS.items() if "orders" in accepted},
    )
