"""
Customer and admin endpoints in the customers app never answer with an exception's text.

Their 500s used to carry ``str(e)``, which can hold table names, file paths and
values from the database. Now the exception is logged and the caller gets a
generic message in the same place.
"""

from unittest.mock import patch

import pytest
from django.test import Client
from django.urls import reverse

from orders.models import Address
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.customers]

SECRET = 'relation "customer_secret_table": password=hunter2'


def _assert_no_exception_text(response):
    text = response.content.decode()
    assert "hunter2" not in text
    assert "customer_secret_table" not in text
    assert "RuntimeError" not in text


@pytest.mark.parametrize(
    ("path", "service"),
    [
        ("dashboard", "customers.views.CustomerService.get_dashboard_summary"),
        ("stats", "customers.views.CustomerService.get_order_statistics"),
    ],
)
def test_account_endpoint_error_returns_a_generic_message(
    auth_client, site_settings, path, service
):
    with patch(service, side_effect=RuntimeError(SECRET)):
        response = auth_client.get(f"/api/customers/{path}/")

    assert response.status_code == 500
    _assert_no_exception_text(response)
    body = response.json()
    assert body["success"] is False
    assert body["message"]
    assert body["error"]  # still there for clients that read it, now generic


def test_admin_endpoint_error_returns_a_generic_message(admin_user, site_settings):
    address = Address.objects.create(
        user=UserFactory(),
        name="Test",
        address1="123 Test St",
        city="NYC",
        state="NY",
        postal_code="10001",
        country="US",
    )
    staff = Client()
    staff.force_login(admin_user)

    with patch(
        "orders.services.address_service.AddressService.set_default_address",
        side_effect=RuntimeError(SECRET),
    ):
        response = staff.post(reverse("admin-set-address-default", args=[address.pk]))

    assert response.status_code == 500
    _assert_no_exception_text(response)
    assert response.json()["success"] is False
    assert response.json()["message"]
