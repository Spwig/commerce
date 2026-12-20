"""The Merchant app's orders and summary reports download as CSV and PDF."""

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from tests.factories import OrderFactory, UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    api = APIClient()
    api.force_login(
        UserFactory(is_staff=True, is_superuser=True),
        backend="django.contrib.auth.backends.ModelBackend",
    )
    return api


@pytest.mark.parametrize("report_type", ["orders", "summary"])
@pytest.mark.parametrize(
    "file_format, content_type", [("csv", "text/csv"), ("pdf", "application/pdf")]
)
def test_orders_and_summary_reports_download(client, report_type, file_format, content_type):
    order = OrderFactory(payment_status="paid")
    today = timezone.localdate().isoformat()

    response = client.get(
        reverse("admin_api:analytics_export"),
        {
            "report_type": report_type,
            "start_date": today,
            "end_date": today,
            "format": file_format,
        },
    )

    assert response.status_code == 200, response.content[:500]
    assert response["Content-Type"].startswith(content_type)
    body = b"".join(response.streaming_content) if response.streaming else response.content
    if file_format == "pdf":
        assert body.startswith(b"%PDF")
    else:
        text = body.decode("utf-8")
        assert "USD" in text  # the store currency heads the report
        if report_type == "orders":
            assert order.order_number in text
