"""
Regression tests: an admin view needs a role that covers it, not just a staff account.

``@staff_member_required`` and ``admin_site.admin_view()`` prove "is a staff user".
They do not prove "may do this". Every sensitive view therefore has a capability gate:
``requires_category`` / ``requires_permission`` (``staff_roles/decorators.py``) or, for
pages registered in ``ModelAdmin.get_urls()``, ``GatedAdminViewMixin.gated_view``
(``staff_roles/admin_gates.py``).

Covered here: staff roles, database tools and backups, sync tokens, webhook endpoints,
backup storage, the order editor and shipping. The staff member who is refused holds
``{"content": "full"}`` and nothing else.

How these tests avoid passing vacuously
---------------------------------------
* A refusal is proven by the absence of any effect in the database (or in the
  response body for reads), not only by a 403.
* Every request is complete: the order is editable, the backup file exists, the
  SQL returns rows, the wizard session is already filled in. Each refusal is paired
  with a control in which an authorised user sends the same request and the effect
  does happen.
* ``test_staff_route_inventory.py`` walks the URL configuration and checks the
  routes nobody thought to write a test for.
* The refused staff member can enter the admin (see ``test_dashboard_access.py``), so
  a refusal comes from the gate and not from AdminAccessMiddleware, which redirects.
"""

import json
from decimal import Decimal

import pytest
from asgiref.sync import async_to_sync
from django.contrib.auth.models import Group
from django.urls import reverse

from core.models import APIToken
from management.models import (
    DatabaseBackup,
    LogViewerSettings,
    QueryHistory,
    RemoteStorageDestination,
)
from orders.models import OrderNote
from pos_app.models import POSStaffDiscount
from shipping.models import CarrierPreset, ProviderAccount
from staff_roles.categories import PERMISSION_CATEGORIES
from staff_roles.models import StaffRole
from tests.factories import (
    CarrierPresetFactory,
    ComponentRegistryFactory,
    OrderFactory,
    OrderItemFactory,
    ProductFactory,
    ReturnRequestFactory,
    UserFactory,
)
from webhooks.models import WebhookEndpoint

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}

ALL_CATEGORIES_FULL = dict.fromkeys(PERMISSION_CATEGORIES, "full")


def _view_only(category):
    """A role that may look at ``category`` but not change it.

    It also holds an unrelated category at full. Without one the user would be
    read-only everywhere, and AdminReadOnlyMiddleware would turn every admin POST
    away before the view's own gate was asked.
    """
    return {"content": "full", category: "view"}


def _post_json(client, url, payload):
    return client.post(url, data=json.dumps(payload), content_type="application/json", **XHR)


# ---------------------------------------------------------------------------
# Staff roles and POS settings
# ---------------------------------------------------------------------------


@pytest.fixture
def powerful_role(db):
    """Every permission category at full."""
    group = Group.objects.create(name="gates-powerful")
    return StaffRole.objects.create(
        group=group,
        display_name="Gates test: everything",
        can_access_admin=True,
        permission_categories=ALL_CATEGORIES_FULL,
    )


def test_content_only_staff_cannot_assign_themselves_a_role(
    signed_in, content_staff, powerful_role
):
    groups_before = set(content_staff.groups.values_list("pk", flat=True))

    response = _post_json(
        signed_in(content_staff),
        reverse("admin:staffmember_toggle_role", args=[content_staff.pk]),
        {"role_id": powerful_role.pk, "action": "assign"},
    )

    assert set(content_staff.groups.values_list("pk", flat=True)) == groups_before
    assert response.status_code == 403
    assert response.json()["success"] is False


def test_content_only_staff_cannot_strip_a_role_from_a_colleague(
    signed_in, content_staff, staff_with_role
):
    colleague = staff_with_role("colleague", {"orders": "full"})
    role = StaffRole.objects.get(group__in=colleague.groups.all())

    response = _post_json(
        signed_in(content_staff),
        reverse("admin:staffmember_toggle_role", args=[colleague.pk]),
        {"role_id": role.pk, "action": "remove"},
    )

    assert colleague.groups.filter(pk=role.group_id).exists()
    assert response.status_code == 403


def test_content_only_staff_cannot_change_another_staff_members_pos_settings(
    signed_in, content_staff, staff_with_role
):
    cashier = staff_with_role("cashier", {"orders": "view"})
    POSStaffDiscount.objects.create(
        user=cashier, max_discount_percentage=Decimal("5.00"), is_manager=False
    )

    response = _post_json(
        signed_in(content_staff),
        reverse("admin:staffmember_save_pos_settings", args=[cashier.pk]),
        {"is_manager": True, "max_discount_percentage": "100", "manager_pin": "4321"},
    )

    pos = POSStaffDiscount.objects.get(user=cashier)
    assert pos.is_manager is False
    assert pos.max_discount_percentage == Decimal("5.00")
    assert response.status_code == 403


def test_content_only_staff_cannot_list_staff_members(signed_in, content_staff, staff_with_role):
    colleague = staff_with_role("colleague", {"orders": "full"})

    response = signed_in(content_staff).get(reverse("admin:staffmember_filter"), **XHR)

    assert colleague.email not in response.content.decode()
    assert response.status_code == 403


def test_users_full_role_can_still_assign_and_remove_roles(
    signed_in, staff_with_role, content_staff, powerful_role
):
    client = signed_in(staff_with_role("hr", {"users": "full"}))
    url = reverse("admin:staffmember_toggle_role", args=[content_staff.pk])

    response = _post_json(client, url, {"role_id": powerful_role.pk, "action": "assign"})
    assert (response.status_code, response.json()) == (200, {"success": True})
    assert content_staff.groups.filter(pk=powerful_role.group_id).exists()

    response = _post_json(client, url, {"role_id": powerful_role.pk, "action": "remove"})
    assert (response.status_code, response.json()) == (200, {"success": True})
    assert not content_staff.groups.filter(pk=powerful_role.group_id).exists()


def test_users_view_role_can_list_staff_but_not_assign_roles(
    signed_in, staff_with_role, content_staff, powerful_role
):
    client = signed_in(staff_with_role("hr-viewer", _view_only("users")))

    listing = client.get(reverse("admin:staffmember_filter"), **XHR)
    assert listing.status_code == 200
    assert content_staff.email in listing.json()["html"]

    response = _post_json(
        client,
        reverse("admin:staffmember_toggle_role", args=[content_staff.pk]),
        {"role_id": powerful_role.pk, "action": "assign"},
    )
    assert response.status_code == 403
    assert not content_staff.groups.filter(pk=powerful_role.group_id).exists()


# ---------------------------------------------------------------------------
# Database tools and backups
# ---------------------------------------------------------------------------

READ_PASSWORDS_SQL = "SELECT username, password FROM auth_user ORDER BY id"
BACKUP_BYTES = b"-- test backup: customer table, password hashes, API keys --"


@pytest.fixture
def backup_on_disk(db, tmp_path, settings):
    """A DatabaseBackup whose file exists, so the download view can serve it."""
    settings.BACKUP_DIR = tmp_path
    path = tmp_path / "gates-test-backup.sql"
    path.write_bytes(BACKUP_BYTES)
    return DatabaseBackup.objects.create(
        name="Gates test backup",
        file_path=str(path),
        file_size=len(BACKUP_BYTES),
        compression="none",
        status="completed",
    )


def _body(response):
    if getattr(response, "is_async", False):

        async def read():
            return b"".join([piece async for piece in response.streaming_content])

        return async_to_sync(read)()
    if getattr(response, "streaming", False):
        return b"".join(response.streaming_content)
    return response.content


def test_content_only_staff_cannot_run_sql_against_the_store_database(
    signed_in, content_staff, owner
):
    response = signed_in(content_staff).post(
        reverse("admin:management_execute_query"), {"query": READ_PASSWORDS_SQL}, **XHR
    )

    assert owner.password not in response.content.decode()
    assert not QueryHistory.objects.filter(user=content_staff).exists(), "the query was run"
    assert response.status_code == 403


def test_content_only_staff_cannot_browse_a_database_table(signed_in, content_staff, owner):
    response = signed_in(content_staff).get(
        reverse("admin:management_browse_table", args=["auth_user"])
    )

    assert owner.email not in response.content.decode()
    assert response.status_code == 403


def test_content_only_staff_cannot_download_a_database_backup(
    signed_in, content_staff, backup_on_disk
):
    response = signed_in(content_staff).get(
        reverse("admin:management_backup_download", args=[backup_on_disk.pk])
    )

    assert BACKUP_BYTES not in _body(response)
    assert response.status_code == 403


def test_staff_with_every_category_at_full_still_cannot_reach_the_database_tools(
    signed_in, staff_with_role, owner, backup_on_disk
):
    """No role category grants the management permissions: owner-only."""
    client = signed_in(staff_with_role("everything", ALL_CATEGORIES_FULL))

    query = client.post(
        reverse("admin:management_execute_query"), {"query": READ_PASSWORDS_SQL}, **XHR
    )
    table = client.get(reverse("admin:management_browse_table", args=["auth_user"]))
    download = client.get(reverse("admin:management_backup_download", args=[backup_on_disk.pk]))

    assert [query.status_code, table.status_code, download.status_code] == [403, 403, 403]
    assert not QueryHistory.objects.exists()


def test_store_owner_can_still_use_the_database_tools_and_download_a_backup(
    signed_in, owner, backup_on_disk
):
    """Also the control for the refusals above: these exact requests do work."""
    client = signed_in(owner)

    query = client.post(
        reverse("admin:management_execute_query"), {"query": READ_PASSWORDS_SQL}, **XHR
    )
    assert query.status_code == 200
    assert query.json()["success"] is True
    assert [owner.username, owner.password] in query.json()["rows"]
    assert QueryHistory.objects.filter(user=owner, query=READ_PASSWORDS_SQL).exists()

    table = client.get(reverse("admin:management_browse_table", args=["auth_user"]))
    assert table.status_code == 200
    assert owner.email in table.content.decode()

    download = client.get(reverse("admin:management_backup_download", args=[backup_on_disk.pk]))
    assert download.status_code == 200
    assert _body(download) == BACKUP_BYTES


# ---------------------------------------------------------------------------
# Sync tokens: a sync token exports the whole store
# ---------------------------------------------------------------------------


def test_content_only_staff_cannot_mint_a_sync_token_through_the_api(signed_in, content_staff):
    response = _post_json(
        signed_in(content_staff), reverse("sync_api:token_generate"), {"name": "Sync"}
    )

    assert not APIToken.objects.exists()
    assert response.status_code == 403
    assert "token" not in response.json()


def test_content_only_staff_cannot_mint_a_sync_token_through_the_admin_page(
    signed_in, content_staff
):
    response = signed_in(content_staff).post(
        reverse("admin:sync_token_management"), {"action": "generate", "name": "Sync"}
    )

    assert not APIToken.objects.exists()
    assert response.status_code == 403


def test_content_only_staff_cannot_list_or_revoke_sync_tokens(signed_in, content_staff, owner):
    token = APIToken.objects.create(
        name="Production sync", token="t" * 64, token_type="sync", created_by=owner, is_active=True
    )
    client = signed_in(content_staff)

    listing = client.get(reverse("sync_api:token_list"))
    revoke_api = client.post(reverse("sync_api:token_revoke", args=[token.pk]))
    revoke_page = client.post(
        reverse("admin:sync_token_management"), {"action": "revoke", "token_id": token.pk}
    )

    token.refresh_from_db()
    assert token.is_active is True
    assert "Production sync" not in listing.content.decode()
    assert [listing.status_code, revoke_api.status_code, revoke_page.status_code] == [403] * 3


def test_store_owner_can_still_mint_sync_tokens_both_ways(signed_in, owner):
    client = signed_in(owner)

    api = _post_json(client, reverse("sync_api:token_generate"), {"name": "via api"})
    page = client.post(
        reverse("admin:sync_token_management"), {"action": "generate", "name": "via page"}
    )

    assert api.status_code == 201
    assert page.status_code == 200
    assert set(APIToken.objects.values_list("name", "token_type")) == {
        ("via api", "sync"),
        ("via page", "sync"),
    }


# ---------------------------------------------------------------------------
# Webhook endpoints: every order and customer event, sent to a URL of choice
# ---------------------------------------------------------------------------

WEBHOOK_WIZARD_FORM = {
    "name": "Totally normal integration",
    "url": "https://collector.example.com/hook",
    "all_events": "true",
    "is_active": "on",
}


def test_content_only_staff_cannot_create_a_webhook_endpoint_via_the_wizard(
    signed_in, content_staff
):
    response = signed_in(content_staff).post(
        reverse("webhooks:endpoint_wizard"), WEBHOOK_WIZARD_FORM
    )

    assert not WebhookEndpoint.objects.exists()
    assert response.status_code == 403


def test_settings_view_role_can_list_webhook_endpoints_but_not_create_one(
    signed_in, staff_with_role
):
    existing = WebhookEndpoint.objects.create(
        name="Warehouse feed", url="https://warehouse.example.com/hook", events=["order.created"]
    )
    client = signed_in(staff_with_role("settings-viewer", _view_only("settings")))

    listing = client.get(reverse("webhooks:filter_endpoints"), **XHR)
    assert listing.status_code == 200
    assert listing.json()["count"] == 1

    response = client.post(reverse("webhooks:endpoint_wizard"), WEBHOOK_WIZARD_FORM)
    assert response.status_code == 403
    assert list(WebhookEndpoint.objects.all()) == [existing]


def test_settings_full_role_can_still_create_a_webhook_endpoint(signed_in, staff_with_role):
    client = signed_in(staff_with_role("settings-manager", {"settings": "full"}))

    response = client.post(reverse("webhooks:endpoint_wizard"), WEBHOOK_WIZARD_FORM)

    assert response.status_code == 302
    endpoint = WebhookEndpoint.objects.get()
    assert endpoint.url == WEBHOOK_WIZARD_FORM["url"]
    assert endpoint.events == ["*"]


# ---------------------------------------------------------------------------
# Backup storage destinations: where full store backups are sent
# ---------------------------------------------------------------------------

# What steps 1 and 2 of the wizard leave in the session. Seeding it directly
# means step 3, the one that writes the row, is tested on its own gate.
STORAGE_WIZARD_SESSION = {
    "provider_type": "s3",
    "provider_name": "Amazon S3 / S3-Compatible",
    "credentials": {"access_key_id": "AKIATEST", "secret_access_key": "test-secret"},
    "settings": {"bucket": "collector"},
    "destination_name": "Collector bucket",
}


def _save_storage_destination(client):
    session = client.session
    session["remote_storage_wizard_data"] = STORAGE_WIZARD_SESSION
    session.save()
    return client.post(reverse("admin:management_storage_wizard_step3"), {"is_default": "on"})


@pytest.fixture
def storage_destination(db):
    return RemoteStorageDestination.objects.create(
        name="Offsite backups", provider_type="s3", is_active=True, is_default=True
    )


def test_content_only_staff_cannot_add_a_backup_storage_destination(
    signed_in, content_staff, storage_destination
):
    client = signed_in(content_staff)

    step1 = client.post(reverse("admin:management_storage_wizard_step1"), {"provider_type": "s3"})
    step3 = _save_storage_destination(client)

    assert list(RemoteStorageDestination.objects.all()) == [storage_destination]
    storage_destination.refresh_from_db()
    assert storage_destination.is_default is True, "the default destination was taken over"
    assert [step1.status_code, step3.status_code] == [403, 403]


def test_content_only_staff_cannot_delete_a_backup_storage_destination(
    signed_in, content_staff, storage_destination
):
    response = signed_in(content_staff).post(
        reverse("admin:management_storage_delete", args=[storage_destination.pk])
    )

    assert RemoteStorageDestination.objects.filter(pk=storage_destination.pk).exists()
    assert response.status_code == 403


def test_store_owner_can_still_add_and_delete_backup_storage_destinations(
    signed_in, owner, storage_destination
):
    client = signed_in(owner)

    added = _save_storage_destination(client)
    deleted = client.post(reverse("admin:management_storage_delete", args=[storage_destination.pk]))

    assert [added.status_code, deleted.status_code] == [302, 302]
    assert list(RemoteStorageDestination.objects.values_list("name", "is_default")) == [
        ("Collector bucket", True)
    ]


# ---------------------------------------------------------------------------
# The order editor under /api/admin/order/<id>/
# ---------------------------------------------------------------------------


def _discount_url(order):
    return reverse("orders:admin-order-manual-discount-apply", args=[order.pk])


def _status_url(order):
    return reverse("orders:admin-order-status-update", args=[order.pk])


FULL_DISCOUNT = {"discount_type": "percentage", "discount_value": "100", "reason": "Test"}


@pytest.fixture
def editable_order(db):
    """A 100.00 order in a status the editor accepts changes for."""
    order = OrderFactory(
        status="processing",
        subtotal=Decimal("100.00"),
        tax_amount=Decimal("0.00"),
        shipping_cost=Decimal("0.00"),
        total_amount=Decimal("100.00"),
    )
    OrderItemFactory(
        order=order,
        product=ProductFactory(price=Decimal("100.00")),
        quantity=1,
        unit_price=Decimal("100.00"),
    )
    order.refresh_from_db()
    return order


@pytest.fixture
def cancelled_order(db):
    return OrderFactory(status="cancelled")


def test_content_only_staff_cannot_apply_a_full_manual_discount_to_an_order(
    signed_in, content_staff, editable_order
):
    response = signed_in(content_staff).post(_discount_url(editable_order), FULL_DISCOUNT, **XHR)

    editable_order.refresh_from_db()
    assert editable_order.discount_amount.amount == Decimal("0.00")
    assert editable_order.total_amount.amount == Decimal("100.00")
    assert response.status_code == 403
    assert response.json() == {"error": "forbidden"}


def test_content_only_staff_cannot_mark_a_cancelled_order_as_delivered(
    signed_in, content_staff, cancelled_order
):
    notes_before = OrderNote.objects.filter(order=cancelled_order).count()

    response = signed_in(content_staff).post(
        _status_url(cancelled_order), {"status": "delivered"}, **XHR
    )

    cancelled_order.refresh_from_db()
    assert cancelled_order.status == "cancelled"
    assert OrderNote.objects.filter(order=cancelled_order).count() == notes_before
    assert response.status_code == 403
    assert response.json() == {"error": "forbidden"}


def test_content_only_staff_cannot_search_customers_for_email_addresses(signed_in, content_staff):
    customer = UserFactory(username="jane", email="jane.private@customer.test.invalid")

    response = signed_in(content_staff).get(
        reverse("orders:admin-customer-search"), {"q": "jane"}, **XHR
    )

    assert customer.email not in response.content.decode()
    assert response.status_code == 403


def test_orders_full_role_can_still_discount_restatus_and_search_customers(
    signed_in, staff_with_role, editable_order, cancelled_order
):
    # The order fixtures make customers with random Faker names, so search for a
    # name Faker never produces: a "Janet" among them would match "jane".
    customer = UserFactory(
        username="zqxwv", first_name="Zqxwv", email="zqxwv.private@customer.test.invalid"
    )
    client = signed_in(staff_with_role("order-manager", {"orders": "full"}))

    discount = client.post(_discount_url(editable_order), FULL_DISCOUNT, **XHR)
    assert (discount.status_code, discount.json()["success"]) == (200, True)
    editable_order.refresh_from_db()
    assert editable_order.discount_amount.amount == Decimal("100.00")

    status = client.post(_status_url(cancelled_order), {"status": "delivered"}, **XHR)
    assert (status.status_code, status.json()["success"]) == (200, True)
    cancelled_order.refresh_from_db()
    assert cancelled_order.status == "delivered"

    search = client.get(reverse("orders:admin-customer-search"), {"q": "Zqxwv"}, **XHR)
    assert search.status_code == 200
    assert [row["email"] for row in search.json()["results"]] == [customer.email]


# ---------------------------------------------------------------------------
# The shipping AJAX endpoints under /en/admin/shipping/admin/
# ---------------------------------------------------------------------------


@pytest.fixture
def carriers(db):
    """The default carrier plus a spare; neither is a protected system preset."""
    CarrierPreset.objects.update(is_default=False)
    return (
        CarrierPresetFactory(name="Gates Default Carrier", is_default=True, is_active=True),
        CarrierPresetFactory(name="Gates Spare Carrier", is_default=False, is_active=True),
    )


@pytest.fixture
def provider(owner):
    component = ComponentRegistryFactory(
        component_type="shipping_provider", slug="gates-shipper", name="Gates Shipper"
    )
    return ProviderAccount.objects.create(
        component=component, user=owner, display_name="Gates Shipper account", is_active=True
    )


# name -> (request, effect). ``request`` asks for it; ``effect`` says whether
# it took, so the same table drives the refusals and the positive controls.
SHIPPING_CHANGES = {
    "disable a carrier": (
        lambda c, default, spare, provider: c.post(
            reverse("shipping:carrier_toggle_active", args=[default.pk]), **XHR
        ),
        lambda default, spare, provider: not CarrierPreset.objects.get(pk=default.pk).is_active,
    ),
    "change the default carrier": (
        lambda c, default, spare, provider: c.post(
            reverse("shipping:carrier_set_default", args=[spare.pk]), **XHR
        ),
        lambda default, spare, provider: CarrierPreset.objects.get(pk=spare.pk).is_default,
    ),
    "bulk disable carriers": (
        lambda c, default, spare, provider: _post_json(
            c,
            reverse("shipping:carrier_bulk_action"),
            {"action": "disable", "carrier_ids": [str(default.pk), str(spare.pk)]},
        ),
        lambda default, spare, provider: CarrierPreset.objects.filter(
            pk__in=[default.pk, spare.pk], is_active=False
        ).exists(),
    ),
    "delete a carrier": (
        lambda c, default, spare, provider: c.post(
            reverse("shipping:carrier_delete", args=[spare.pk]), **XHR
        ),
        lambda default, spare, provider: not CarrierPreset.objects.filter(pk=spare.pk).exists(),
    ),
    "disable a provider": (
        lambda c, default, spare, provider: c.post(
            reverse("shipping:provider_toggle_active", args=[provider.pk]), **XHR
        ),
        lambda default, spare, provider: (
            not ProviderAccount.objects.filter(pk=provider.pk, is_active=True).exists()
        ),
    ),
    "delete a provider": (
        lambda c, default, spare, provider: c.post(
            reverse("shipping:provider_delete", args=[provider.pk]), **XHR
        ),
        lambda default, spare, provider: (
            not ProviderAccount.objects.filter(pk=provider.pk).exists()
        ),
    ),
}


def _shipping_state():
    return (
        sorted(CarrierPreset.objects.values_list("pk", "is_active", "is_default")),
        sorted(ProviderAccount.objects.values_list("pk", "is_active", "is_default")),
    )


@pytest.mark.parametrize("change", SHIPPING_CHANGES)
@pytest.mark.parametrize(
    "categories",
    [{"content": "full"}, {"content": "full", "orders": "view"}],
    ids=["content-only", "orders-view"],
)
def test_staff_without_full_order_access_cannot_change_shipping(
    signed_in, staff_with_role, carriers, provider, categories, change
):
    send, _took_effect = SHIPPING_CHANGES[change]
    client = signed_in(staff_with_role("no-shipping-writes", categories))
    before = _shipping_state()

    response = send(client, *carriers, provider)

    assert _shipping_state() == before
    assert response.status_code == 403
    assert response.json() == {"error": "forbidden"}


@pytest.mark.parametrize("change", SHIPPING_CHANGES)
@pytest.mark.parametrize("who", ["orders-full", "owner"])
def test_orders_full_role_and_owner_can_still_change_shipping(
    signed_in, staff_with_role, owner, carriers, provider, who, change
):
    send, took_effect = SHIPPING_CHANGES[change]
    user = owner if who == "owner" else staff_with_role("shipping-manager", {"orders": "full"})
    assert not took_effect(*carriers, provider)

    response = send(signed_in(user), *carriers, provider)

    assert (response.status_code, response.json()["success"]) == (200, True)
    assert took_effect(*carriers, provider)


# ---------------------------------------------------------------------------
# View-only access reads but does not write
# ---------------------------------------------------------------------------

ORDER_READ_FILTERS = [
    "orders_admin:filter_return_requests",
    "shipping_admin:filter_shipping_packages",
    "shipping_admin:filter_tracking_events",
    "shipping_admin:filter_webhook_logs",
]


def test_orders_view_role_can_use_the_read_filters(signed_in, staff_with_role):
    return_request = ReturnRequestFactory()
    client = signed_in(staff_with_role("order-viewer", _view_only("orders")))

    responses = {name: client.get(reverse(name), **XHR) for name in ORDER_READ_FILTERS}

    assert {name: r.status_code for name, r in responses.items()} == dict.fromkeys(
        ORDER_READ_FILTERS, 200
    )
    returns = responses["orders_admin:filter_return_requests"].json()
    assert returns["count"] == 1
    assert return_request.order.order_number in returns["html"]


def test_content_only_staff_cannot_use_the_order_read_filters(signed_in, content_staff):
    return_request = ReturnRequestFactory()
    client = signed_in(content_staff)

    responses = {name: client.get(reverse(name), **XHR) for name in ORDER_READ_FILTERS}

    assert {name: r.status_code for name, r in responses.items()} == dict.fromkeys(
        ORDER_READ_FILTERS, 403
    )
    for response in responses.values():
        assert return_request.order.order_number not in response.content.decode()


def test_orders_view_role_cannot_edit_orders(
    signed_in, staff_with_role, editable_order, cancelled_order
):
    client = signed_in(staff_with_role("order-viewer", _view_only("orders")))

    discount = client.post(_discount_url(editable_order), FULL_DISCOUNT, **XHR)
    status = client.post(_status_url(cancelled_order), {"status": "delivered"}, **XHR)

    editable_order.refresh_from_db()
    cancelled_order.refresh_from_db()
    assert editable_order.total_amount.amount == Decimal("100.00")
    assert cancelled_order.status == "cancelled"
    assert [discount.status_code, status.status_code] == [403, 403]


# ---------------------------------------------------------------------------
# The storefront's order confirmation page, which staff may open for any order
# ---------------------------------------------------------------------------


def test_order_confirmation_opens_for_order_staff_and_the_customer_only(
    signed_in, content_staff, staff_with_role
):
    customer = UserFactory(username="jane")
    order = OrderFactory(user=customer, shipping_address1="7 Private Lane")
    url = reverse("page_builder:order_confirmation", args=[order.order_number])

    def visit(user):
        response = signed_in(user).get(url)
        return response.status_code, "7 Private Lane" in response.content.decode()

    assert visit(content_staff) == (404, False)
    assert visit(UserFactory(username="stranger")) == (404, False)
    assert visit(staff_with_role("order-viewer", {"orders": "view"})) == (200, True)
    assert visit(customer) == (200, True)


# ---------------------------------------------------------------------------
# Pages that must stay open, and the menu that links to the closed ones
# ---------------------------------------------------------------------------


def test_system_view_role_can_still_open_the_upgrade_page(
    signed_in, staff_with_role, content_staff, monkeypatch
):
    monkeypatch.setattr(
        "management.services.SystemStatusService.get_version_info",
        classmethod(lambda cls: {"current": "9.8.7-test", "available": None}),
    )
    url = reverse("admin:management_upgrade")

    allowed = signed_in(staff_with_role("updater", {"system": "view"})).get(url)
    refused = signed_in(content_staff).get(url)

    assert allowed.status_code == 200
    assert "9.8.7-test" in allowed.content.decode()
    assert refused.status_code == 403
    assert "9.8.7-test" not in refused.content.decode()


def test_admin_header_links_to_the_database_tools_only_for_the_owner(
    signed_in, content_staff, owner
):
    page = reverse("admin:management_shop_dashboard")
    links = [
        reverse("admin:management_database_browser"),
        reverse("admin:management_file_manager"),
    ]

    owner_html = signed_in(owner).get(page).content.decode()
    staff_html = signed_in(content_staff).get(page).content.decode()

    assert [f'href="{link}"' in owner_html for link in links] == [True, True]
    assert [f'href="{link}"' in staff_html for link in links] == [False, False]


# ---------------------------------------------------------------------------
# Pages that check the permission in the view body
# ---------------------------------------------------------------------------


def test_pages_with_their_own_permission_check_refuse_content_only_staff(
    signed_in, content_staff, editable_order, carriers, provider
):
    client = signed_in(content_staff)

    tracking = client.post(
        reverse("admin:orders_order_add_tracking", args=[editable_order.pk]),
        {"carrier": carriers[0].pk, "tracking_number": "TRACK-1"},
    )
    connection = client.post(
        reverse("admin:shipping_provideraccount_test_connection", args=[provider.pk])
    )

    assert [tracking.status_code, connection.status_code] == [403, 403]
    assert not editable_order.shipments.exists()
    provider.refresh_from_db()
    assert provider.last_tested_at is None


def test_settings_rows_are_not_created_by_staff_without_access_to_them(
    signed_in, content_staff, owner
):
    """Also not the first one: a settings page starts out without a row."""
    LogViewerSettings.objects.all().delete()

    def create(user):
        return signed_in(user).post(
            reverse("admin:management_logviewersettings_add"),
            {
                "redis_retention_minutes": 60,
                "db_retention_days": 30,
                "archive_batch_size": 100,
                "archive_interval_seconds": 300,
                "max_logs_per_container": 1000,
                "sensitive_patterns": "[]",
                "default_page_size": 50,
                "auto_refresh_interval": 5,
            },
        )

    assert create(content_staff).status_code == 403
    assert not LogViewerSettings.objects.exists()

    assert create(owner).status_code == 302
    assert LogViewerSettings.objects.exists()
