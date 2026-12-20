"""
Voucher usage statistics (GET /api/vouchers/vouchers/<id>/usage-stats/).

Amounts come back as decimal strings with two places, in the voucher's
currency (given as ``currency``). A voucher nobody has used yet gives "0.00",
where it used to fail with a server error.
"""

from decimal import Decimal

import pytest
from djmoney.money import Money
from rest_framework.test import APIClient

from tests.factories import UserFactory, VoucherFactory
from vouchers.models import VoucherUsage

pytestmark = [pytest.mark.django_db]

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


@pytest.fixture
def staff_api(admin_user):
    client = APIClient()
    client.force_login(admin_user, backend=MODEL_BACKEND)
    return client


@pytest.fixture
def voucher(db):
    voucher = VoucherFactory(code="STATS10")
    voucher.refresh_from_db()
    assert voucher.currency  # issued in the store's currency
    return voucher


def _stats(client, voucher):
    resp = client.get(f"/api/vouchers/vouchers/{voucher.pk}/usage-stats/")
    assert resp.status_code == 200, resp.content
    return resp.json()


def _use(voucher, amount):
    VoucherUsage.objects.create(
        voucher=voucher,
        user=UserFactory(),
        discount_amount=Money(Decimal(amount), voucher.currency),
        cart_total=Money(Decimal("100.00"), voucher.currency),
    )


def test_usage_stats_for_an_unused_voucher_are_zero(staff_api, voucher):
    stats = _stats(staff_api, voucher)

    assert stats["total_uses"] == 0
    assert stats["total_discount_given"] == "0.00"
    assert stats["average_discount"] == "0.00"
    assert stats["currency"] == voucher.currency


def test_usage_stats_give_two_decimal_amounts_and_the_currency(staff_api, voucher):
    _use(voucher, "5.00")
    _use(voucher, "2.25")

    stats = _stats(staff_api, voucher)

    assert stats["total_uses"] == 2
    assert stats["unique_customers"] == 2
    assert stats["total_discount_given"] == "7.25"
    assert stats["average_discount"] == "3.63"  # 3.625, rounded half up
    assert stats["currency"] == voucher.currency
    assert len(stats["recent_uses"]) == 2
