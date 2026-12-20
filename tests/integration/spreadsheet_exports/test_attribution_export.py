"""The revenue attribution export keeps amounts numeric and writes channel names as text."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from attribution.models import TouchPoint
from attribution.services.resolution import resolve_order
from tests.factories import OrderFactory, UserFactory

from .sheet_checks import assert_no_live_formula, csv_rows

pytestmark = pytest.mark.django_db


def _attributed_order(channel, username):
    buyer = get_user_model().objects.create_user(username=username, password="x")
    order = OrderFactory(user=buyer, status="processing", total_amount=Decimal("100.00"))
    touchpoint = TouchPoint.objects.create(
        visitor_key=f"vk-{username}", customer=buyer, channel=channel, medium="email"
    )
    TouchPoint.objects.filter(pk=touchpoint.pk).update(
        occurred_at=timezone.now() - timedelta(minutes=30)
    )
    resolve_order(order)


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _export(client):
    return client.get(reverse("attribution:dashboard_export"), {"period": "last_30_days"})


def test_attribution_export_keeps_revenue_orders_and_share_numeric(staff_client):
    _attributed_order("email", "buyer")

    response = _export(staff_client)

    assert response.status_code == 200
    rows = csv_rows(response)
    assert rows[0] == ["Channel", "Revenue", "Orders", "Share %"]
    assert ["Email", "100.00", "1", "100.0"] in rows
    assert '"Email",100.00,1,100.0' in response.content.decode("utf-8")


def test_a_channel_without_a_label_is_written_as_text(staff_client):
    # A channel name that is not one of the known labels is written as stored.
    _attributed_order("=cmd|' /C calc'!A0", "buyer2")

    response = _export(staff_client)

    assert response.status_code == 200
    assert_no_live_formula(response)
    assert "'=cmd|' /C calc'!A0" in [row[0] for row in csv_rows(response)[1:]]
