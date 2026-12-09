"""The warehouse picker and the analytics file export used by the Merchant app."""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from tests.factories import UserFactory, WarehouseFactory

pytestmark = pytest.mark.django_db

JANUARY = {"report_type": "products", "start_date": "2026-01-01", "end_date": "2026-01-31"}


@pytest.fixture
def client():
    api = APIClient()
    api.force_login(
        UserFactory(is_staff=True, is_superuser=True),
        backend="django.contrib.auth.backends.ModelBackend",
    )
    return api


def test_warehouse_list_marks_the_first_in_fulfilment_order_as_default(client):
    WarehouseFactory(code="BACKUP", name="Backup", fulfillment_priority=1)
    WarehouseFactory(code="MAIN", name="Main", fulfillment_priority=10)
    WarehouseFactory(code="CLOSED", name="Closed", fulfillment_priority=99, is_active=False)

    response = client.get(reverse("admin_api:warehouse_list"))

    assert response.status_code == 200
    rows = [(row["code"], row["is_default"]) for row in response.json()["data"]]
    assert rows == [("MAIN", True), ("BACKUP", False)]


@pytest.mark.parametrize(
    "file_format, content_type", [("csv", "text/csv"), ("pdf", "application/pdf")]
)
def test_analytics_export_returns_the_requested_file(client, file_format, content_type):
    response = client.get(reverse("admin_api:analytics_export"), {**JANUARY, "format": file_format})

    assert response.status_code == 200
    assert response["Content-Type"].startswith(content_type)
    assert "attachment" in response["Content-Disposition"]


def test_analytics_export_explains_a_bad_request_as_json(client):
    query = {**JANUARY, "report_type": "nonsense", "format": "csv"}

    response = client.get(reverse("admin_api:analytics_export"), query)

    assert response.status_code == 400
    assert "report_type" in response.json()["error"]["message"]
