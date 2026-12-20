"""
Where one role category ends and the next begins.

A staff account with a role for one area of the store, and that role only, gets
nothing from the other areas, whichever door it uses: the POS API, the customer-facing
order and voucher APIs, the builders' APIs, or the lists that admin pages load in the
background.

Larger areas have a module of their own: ``test_admin_api_reads.py``,
``test_admin_bulk_actions.py``, ``test_affiliate_api_access.py``,
``test_dashboard_access.py``, ``test_newsletter_access.py``,
``test_platform_update_access.py`` and ``test_secret_values.py``.
"""

from decimal import Decimal

import pytest
from asgiref.sync import async_to_sync
from django.test import Client
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.services.email_ownership import confirm_email
from design.models import DesignToken, Menu
from loyalty.models import (
    LoyaltyBadge,
    LoyaltyMember,
    LoyaltyRedemption,
    LoyaltyReward,
    LoyaltyTier,
)
from pos_app.consumers import DisplayConsumer
from pos_app.models import POSStaffDiscount
from staff_roles.categories import PERMISSION_CATEGORIES
from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache
from tests.factories import (
    MobileAuthTokenFactory,
    OrderFactory,
    PageFactory,
    POSStaffDiscountFactory,
    POSTerminalFactory,
    ProductFactory,
    UserFactory,
    VoucherFactory,
)
from tests.rbac.conftest import MODEL_BACKEND
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

CUSTOMER_EMAIL = "jane.private@customer.test.invalid"
XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


# ---------------------------------------------------------------------------
# Point of sale
# ---------------------------------------------------------------------------


def _set_pos_access(user, allowed):
    StaffRole.objects.filter(group__in=user.groups.all()).update(can_access_pos=allowed)
    invalidate_user_cache(user)


def _token_client(user):
    """The POS API takes the same mobile tokens as the Merchant app."""
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {MobileAuthTokenFactory(user=user).token}")
    return client


def _customer_sync(client):
    response = client.get(reverse("pos_api:sync_customers"))
    return response.status_code, CUSTOMER_EMAIL in response.content.decode()


def _till_customer():
    """A customer the till lists: the till shows only customers who confirmed their email."""
    customer = UserFactory(username="jane", email=CUSTOMER_EMAIL)
    confirm_email(customer)
    return customer


def test_the_pos_api_needs_a_role_with_pos_access(content_staff, staff_with_role, owner):
    _till_customer()
    everything_but_pos = staff_with_role("manager", dict.fromkeys(PERMISSION_CATEGORIES, "full"))
    cashier = staff_with_role("cashier", {})
    _set_pos_access(cashier, True)

    assert _customer_sync(_token_client(content_staff)) == (403, False)
    assert _customer_sync(_token_client(everything_but_pos)) == (403, False)
    assert _customer_sync(_token_client(cashier)) == (200, True)
    assert _customer_sync(_token_client(owner)) == (200, True)


def test_losing_pos_access_takes_effect_without_signing_out(staff_with_role):
    _till_customer()
    cashier = staff_with_role("cashier", {})
    _set_pos_access(cashier, True)
    client = _token_client(cashier)
    assert _customer_sync(client) == (200, True)

    _set_pos_access(cashier, False)

    assert _customer_sync(client) == (403, False)


def _save_pos_settings(client, user):
    return client.post(
        reverse("admin:staffmember_save_pos_settings", args=[user.pk]),
        data='{"is_manager": true, "manager_pin": "4321"}',
        content_type="application/json",
        **XHR,
    )


def test_pos_settings_of_the_owner_are_not_managed_by_staff(signed_in, staff_with_role, owner):
    client = signed_in(staff_with_role("hr-manager", {"users": "full"}))
    colleague = staff_with_role("colleague", {})

    refused = _save_pos_settings(client, owner)
    assert not POSStaffDiscount.objects.filter(user=owner).exists()
    assert refused.status_code == 403

    assert _save_pos_settings(client, colleague).status_code == 200
    assert POSStaffDiscount.objects.get(user=colleague).is_manager


def test_the_owners_pos_limits_are_not_edited_by_pos_managers(signed_in, staff_with_role, owner):
    """They include the PINs that approve refunds and unlock a terminal."""
    manager = staff_with_role("pos-manager", {"pos_admin": "full"})
    client = signed_in(manager)
    owners = POSStaffDiscountFactory(user=owner)
    colleagues = POSStaffDiscountFactory(user=staff_with_role("colleague", {}))

    def url(row):
        return reverse("admin:pos_app_posstaffdiscount_change", args=[row.pk])

    data = _filled_in(client.get(url(colleagues)), max_discount_percentage="99.00")
    data.pop("cashier_pin", None)

    assert client.post(url(owners), {**data, "user": owner.pk}).status_code == 403
    # Nor can another row be handed to the owner.
    POSStaffDiscount.objects.filter(pk=owners.pk).delete()
    assert client.post(url(colleagues), {**data, "user": owner.pk}).status_code == 403
    colleagues.refresh_from_db()
    assert colleagues.user != owner
    assert colleagues.max_discount_percentage != Decimal("99.00")

    assert client.post(url(colleagues), data).status_code == 302
    colleagues.refresh_from_db()
    assert colleagues.max_discount_percentage == Decimal("99.00")


def test_pos_managers_create_limits_for_staff_but_not_for_the_owner(
    signed_in, staff_with_role, owner
):
    client = signed_in(staff_with_role("pos-manager", {"pos_admin": "full"}))
    colleague = staff_with_role("colleague", {})
    url = reverse("admin:pos_app_posstaffdiscount_add")
    form = client.get(url)

    assert client.post(url, _filled_in(form, user=owner.pk)).status_code == 403
    assert not POSStaffDiscount.objects.exists()

    assert client.post(url, _filled_in(form, user=colleague.pk)).status_code == 302
    assert POSStaffDiscount.objects.get().user == colleague


def _authenticate_terminal(user):
    """What a customer display's WebSocket answers to a till signed in as ``user`` on it."""
    answers = []

    async def send_json(message):
        answers.append(message["type"])

    terminal = POSTerminalFactory()
    consumer = DisplayConsumer()
    consumer.terminal_uuid = str(terminal.uuid)
    consumer.is_terminal = False
    consumer.send_json = send_json
    MobileAuthTokenFactory(user=user, device_id=f"pos-{terminal.uuid}", refresh=True)
    token = MobileAuthTokenFactory(user=user, device_id=f"pos-{terminal.uuid}").token
    async_to_sync(consumer.receive_json)({"type": "AUTHENTICATE_TERMINAL", "token": token})
    return answers, consumer.is_terminal


def test_a_terminal_connects_to_a_display_only_with_pos_access(
    monkeypatch, content_staff, staff_with_role, owner
):
    # Channels drops the database connection after every query of a consumer, and with
    # it the transaction this test runs in.
    monkeypatch.setattr("channels.db.close_old_connections", lambda: None)
    cashier = staff_with_role("cashier", {})
    _set_pos_access(cashier, True)

    assert _authenticate_terminal(content_staff) == (["AUTH_FAILED"], False)
    assert _authenticate_terminal(cashier) == (["TERMINAL_AUTHENTICATED"], True)
    assert _authenticate_terminal(owner) == (["TERMINAL_AUTHENTICATED"], True)


# ---------------------------------------------------------------------------
# /api/orders/ and /api/vouchers/, which customers use as well
# ---------------------------------------------------------------------------


def _session_client(user):
    client = APIClient()
    client.force_login(user, backend=MODEL_BACKEND)
    return client


@pytest.fixture
def order(db):
    return OrderFactory(
        user=UserFactory(username="jane", email=CUSTOMER_EMAIL),
        email=CUSTOMER_EMAIL,
        status="pending",
    )


def _read_and_cancel(user, order):
    """Whether ``user`` can read the order, and whether they can cancel it."""
    client = _session_client(user)
    detail = client.get(reverse("orders:order-detail", args=[order.order_number]))
    client.post(
        reverse("orders:order-cancel", args=[order.order_number]),
        {"reason": "Changed my mind"},
        format="json",
    )
    order.refresh_from_db()
    return CUSTOMER_EMAIL in detail.content.decode(), order.status == "cancelled"


@pytest.mark.parametrize(
    "categories, can",
    [
        (None, (False, False)),
        ({"content": "full"}, (False, False)),
        ({"customers": "full"}, (False, False)),
        ({"orders": "view"}, (True, False)),
        ({"orders": "full"}, (True, True)),
    ],
    ids=["no-role", "content-full", "customers-full", "orders-view", "orders-full"],
)
def test_a_customers_order_is_open_to_order_staff(staff_with_role, order, categories, can):
    if categories is None:
        user = UserFactory(username="roleless", is_staff=True)
    else:
        user = staff_with_role("clerk", categories)

    assert _read_and_cancel(user, order) == can


def test_customers_read_and_cancel_their_own_order_and_no_other(order, owner, content_staff):
    assert _read_and_cancel(UserFactory(username="stranger"), order) == (False, False)
    assert _read_and_cancel(order.user, order) == (True, True)

    # Staff shop too, and the role does not take that away.
    own_order = OrderFactory(user=content_staff, email=CUSTOMER_EMAIL, status="pending")
    assert _read_and_cancel(content_staff, own_order) == (True, True)


def test_customers_check_a_voucher_code_they_have_but_cannot_look_codes_up(
    content_staff, staff_with_role
):
    voucher = VoucherFactory(code="GATES-VIP")
    listing = reverse("vouchers_api:voucher-list")
    detail = reverse("vouchers_api:voucher-detail", args=[voucher.pk])

    for user in (UserFactory(username="shopper"), content_staff):
        client = _session_client(user)
        assert voucher.code not in client.get(listing).content.decode()
        assert client.get(listing, {"search": "GATES"}).json()["results"] == []
        assert client.get(detail).status_code == 404
        checked = client.post(
            reverse("vouchers_api:voucher-validate-code"), {"code": voucher.code}, format="json"
        )
        assert (checked.status_code, checked.json()["valid"]) == (200, True)

    marketer = _session_client(staff_with_role("marketer", {"marketing": "view"}))
    for url in (listing, detail):
        assert voucher.code in marketer.get(url).content.decode()


def test_customers_see_the_vouchers_issued_to_them_and_no_one_elses():
    jane, bob = UserFactory(username="jane"), UserFactory(username="bob")
    reward = VoucherFactory(code="JANE-REWARD", issued_to=jane)
    VoucherFactory(code="BOB-REWARD", issued_to=bob)
    detail = reverse("vouchers_api:voucher-detail", args=[reward.pk])

    listing = _session_client(jane).get(reverse("vouchers_api:voucher-list")).json()["results"]

    assert [row["code"] for row in listing] == ["JANE-REWARD"]
    assert _session_client(jane).get(detail).status_code == 200
    assert _session_client(bob).get(detail).status_code == 404


# ---------------------------------------------------------------------------
# The page builder's pickers, which other builders use as well
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("category", ["marketing", "email"])
def test_marketing_and_email_builders_use_the_pickers_but_not_the_page_builder(
    staff_with_role, category
):
    product = ProductFactory(name="Gates product", status="published")
    page = PageFactory(title="Gates page")
    reader = _session_client(staff_with_role("reader", {category: "view"}))
    writer = _session_client(staff_with_role("writer", {category: "full"}))

    def status(client, name, *args, method="get", **query):
        return getattr(client, method)(reverse(f"page_builder_api:{name}", args=args), query)

    found = status(reader, "product_search", q=product.name)
    assert found.status_code == 200
    assert product.name in found.content.decode()
    assert status(reader, "link_sources").status_code == 200

    for client in (reader, writer):
        assert status(client, "page_data", page.pk).status_code == 403
        assert status(client, "versions", page.pk).status_code == 403
        assert status(client, "publish", page.pk, method="post").status_code == 403
        assert status(client, "rule_groups").status_code == 403


def test_the_pickers_are_closed_to_roles_without_a_builder(staff_with_role):
    product = ProductFactory(name="Gates product", status="published")
    client = _session_client(staff_with_role("clerk", {"orders": "full", "settings": "full"}))

    for name in ("product_search", "link_sources"):
        response = client.get(reverse(f"page_builder_api:{name}"), {"q": product.name})
        assert response.status_code == 403
        assert product.name not in response.content.decode()


# ---------------------------------------------------------------------------
# Storefront menus
# ---------------------------------------------------------------------------


def test_storefront_menus_belong_to_the_design_category(staff_with_role):
    menu = Menu.objects.create(name="Main menu", slug="gates-main-menu")
    url = reverse("menu_api:menu_detail", args=[menu.pk])

    def delete_as(username, categories):
        return _session_client(staff_with_role(username, categories)).delete(url).status_code

    assert delete_as("order-desk", {"orders": "full"}) == 403
    assert delete_as("design-viewer", {"design": "view"}) == 403
    assert Menu.objects.filter(pk=menu.pk).exists()

    assert delete_as("designer", {"design": "full"}) == 204
    assert not Menu.objects.filter(pk=menu.pk).exists()


# ---------------------------------------------------------------------------
# Lists that admin pages load in the background
# ---------------------------------------------------------------------------

# url name -> (category, what the list shows)
BACKGROUND_LISTS = {
    "loyalty:filter_redemptions": ("marketing", "LOYALTY-GATES-00001"),
    "loyalty:filter_tiers": ("marketing", "Gates tier"),
    "loyalty:filter_badges": ("marketing", "Gates badge"),
    "design_admin:filter_design_tokens": ("design", "gates-token"),
}


@pytest.fixture
def listed_rows(db):
    """One row for each of the lists."""
    member, _created = LoyaltyMember.objects.get_or_create(customer=UserFactory(username="jane"))
    reward = LoyaltyReward.objects.create(
        name="Ten off", slug="gates-ten-off", description="Ten off", points_cost=100
    )
    LoyaltyRedemption.objects.create(
        member=member, reward=reward, redemption_code="LOYALTY-GATES-00001", points_spent=100
    )
    LoyaltyTier.objects.create(name="Gates tier", slug="gates-tier", rank=901)
    LoyaltyBadge.objects.create(
        name="Gates badge",
        slug="gates-badge",
        description="For tests",
        criteria_type=LoyaltyBadge.CRITERIA_FIRST_PURCHASE,
    )
    DesignToken.objects.create(name="gates-token", token_type="color", value="#123456")


@pytest.mark.usefixtures("listed_rows")
@pytest.mark.parametrize("url_name", BACKGROUND_LISTS)
def test_background_lists_need_view_access_to_their_category(signed_in, staff_with_role, url_name):
    category, content = BACKGROUND_LISTS[url_name]
    others = dict.fromkeys(set(PERMISSION_CATEGORIES) - {category}, "full")

    def load(client):
        response = client.get(reverse(url_name), **XHR)
        return response.status_code, content in response.content.decode()

    # Visitors and customers are sent to the staff sign-in page.
    assert load(Client()) == (302, False)
    assert load(signed_in(UserFactory(username="shopper"))) == (302, False)
    assert load(signed_in(staff_with_role("outsider", others))) == (403, False)
    assert load(signed_in(staff_with_role("viewer", {category: "view"}))) == (200, True)
