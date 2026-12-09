"""A cloned voucher keeps its limits and starts its own validity period."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from tests.factories import CategoryFactory, ProductFactory, VoucherFactory
from vouchers.models import VoucherCode

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def staff(client, admin_user, site_settings):
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def _clone(client, voucher):
    before = set(VoucherCode.objects.values_list("pk", flat=True))
    response = client.post(
        reverse("admin:vouchers_vouchercode_changelist"),
        {"action": "clone_vouchers", "_selected_action": [voucher.pk]},
    )
    assert response.status_code == 302
    return VoucherCode.objects.exclude(pk__in=before).get()


def test_cloned_voucher_keeps_its_product_and_category_limits(staff):
    voucher = VoucherFactory()
    product, category = ProductFactory(), CategoryFactory()
    voucher.eligible_products.set([product])
    voucher.eligible_categories.set([category])

    clone = _clone(staff, voucher)

    assert list(clone.eligible_products.all()) == [product]
    assert list(clone.eligible_categories.all()) == [category]
    assert list(voucher.eligible_products.all()) == [product]
    assert list(voucher.eligible_categories.all()) == [category]


def test_cloned_voucher_is_valid_from_the_day_it_was_cloned(staff):
    voucher = VoucherFactory(days_valid=7, created_at=timezone.now() - timedelta(days=30))
    assert not voucher.is_valid

    clone = _clone(staff, voucher)

    assert clone.is_valid
