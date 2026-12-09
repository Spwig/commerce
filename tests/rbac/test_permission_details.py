"""Smaller permission rules: what each role may read, change and be told about."""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from admin_api.models import DeviceRegistration
from core.models import APIToken
from orders.models import OrderNote, ReturnRequest
from tests.factories import (
    OrderFactory,
    OrderItemFactory,
    POSStaffDiscountFactory,
    UserFactory,
    VoucherFactory,
)
from tests.rbac.conftest import MODEL_BACKEND
from tests.rbac.test_users_role_limits import _create_token

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


def _session_client(user):
    client = APIClient()
    client.force_login(user, backend=MODEL_BACKEND)
    return client


def test_checking_eligibility_does_not_reveal_a_voucher_code():
    voucher = VoucherFactory(code="GATES-VIP")
    url = reverse("vouchers_api:voucher-check-eligibility", args=[voucher.pk])

    response = _session_client(UserFactory(username="shopper")).post(url)

    assert voucher.code not in response.content.decode()


@pytest.mark.parametrize("field", ["manager_pin_hash", "cashier_pin_hash"])
def test_pos_limits_cannot_be_filtered_by_the_hash_of_a_pin(
    signed_in, staff_with_role, owner, field
):
    row = POSStaffDiscountFactory(user=owner, manager=True)
    client = signed_in(staff_with_role("pos-viewer", {"pos_admin": "view"}))
    url = reverse("admin:pos_app_posstaffdiscount_changelist")

    response = client.get(url, {f"{field}__startswith": getattr(row, field)[:30]})

    assert response.status_code != 200


def test_view_access_to_orders_does_not_write_to_a_customers_order(staff_with_role):
    order = OrderFactory(user=UserFactory(username="jane"), status="delivered")
    item = OrderItemFactory(order=order)
    client = _session_client(staff_with_role("viewer", {"orders": "view"}))

    client.post(
        reverse("orders:order-add-note", args=[order.order_number]), {"note": "Hi"}, format="json"
    )
    client.post(
        reverse("orders:return-request-create-for-order", args=[order.order_number]),
        {
            "reason": "defective",
            "items": [{"order_item_id": item.pk, "quantity": 1, "reason": "defective"}],
        },
        format="json",
    )

    assert not OrderNote.objects.filter(order=order, is_customer_note=True).exists()
    assert not ReturnRequest.objects.filter(order=order).exists()


def test_view_access_to_orders_reads_the_tracking_of_an_order(staff_with_role):
    order = OrderFactory(user=UserFactory(username="jane"), status="shipped")
    client = _session_client(staff_with_role("viewer", {"orders": "view"}))

    response = client.get(reverse("orders:order-get-tracking", args=[order.order_number]))

    assert response.status_code == 200


def test_every_token_created_in_the_admin_has_a_value_of_its_own(signed_in, owner):
    client = signed_in(owner)

    assert [_create_token(client, "custom").status_code for _ in range(2)] == [302, 302]

    values = set(APIToken.objects.values_list("token", flat=True))
    assert len(values) == 2
    assert all(len(value) >= 32 for value in values)


def test_push_notifications_go_to_staff_whose_role_covers_them(content_staff, staff_with_role):
    support = staff_with_role("support", {"customers": "view"})
    for user in (content_staff, support):
        DeviceRegistration.objects.create(
            user=user, device_id=f"device-{user.pk}", push_token=f"push-{user.pk}", platform="ios"
        )

    devices = DeviceRegistration.get_devices_for_notification("customer_message")

    assert [device.user for device in devices] == [support]


@pytest.mark.parametrize(
    "scope, name",
    [
        ("brands", "brand_list"),
        ("inventory", "inventory_dashboard"),
        ("analytics.attribution", "attribution_analytics"),
    ],
)
def test_the_owners_token_reads_the_remaining_scopes_too(owner, scope, name):
    token = APIToken.objects.create(
        name="x", token="t" * 64, token_type="custom", created_by=owner, scopes={scope: "read"}
    )
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.token}")

    assert client.get(reverse(f"admin_api:{name}")).status_code == 200
