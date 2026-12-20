"""
Bulk licence key generation answers without exception text.

The staff endpoint put the exception's text in its 500 and in its per-key
errors list. The template's own rules (key too short or too long) are still
shown, since they tell the merchant what to fix.
"""

from unittest.mock import patch

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework.test import APIClient

from catalog.models import LicenseKey, LicensePool
from tests.factories import ProductFactory, UserFactory

pytestmark = [pytest.mark.django_db]

SECRET = 'relation "catalog_secret_table": password=hunter2'


@pytest.fixture
def staff():
    client = APIClient()
    client.force_authenticate(user=UserFactory(staff=True))
    return client


@pytest.fixture
def pool():
    return LicensePool.objects.create(name="Launch keys", product=ProductFactory(), total_keys=3)


def _generate(client, pool):
    return client.post(
        reverse("catalog_api:license-bulk-generate"), {"pool_id": pool.pk}, format="json"
    )


def _assert_no_exception_text(response):
    text = response.content.decode()
    assert "hunter2" not in text
    assert "catalog_secret_table" not in text
    assert "RuntimeError" not in text


def test_bulk_generation_works(staff, pool):
    response = _generate(staff, pool)

    assert response.status_code == 200, response.content
    assert response.json()["keys_generated"] == 3
    assert LicenseKey.objects.filter(license_pool=pool).count() == 3


def test_a_key_that_fails_to_generate_is_reported_without_the_exception_text(staff, pool):
    with patch(
        "catalog.services.license_generator.LicenseKeyGenerator.generate",
        side_effect=RuntimeError(SECRET),
    ):
        response = _generate(staff, pool)

    _assert_no_exception_text(response)
    body = response.json()
    assert body["keys_generated"] == 0
    assert body["errors"]  # the failure is still reported
    assert not LicenseKey.objects.filter(license_pool=pool).exists()


def test_a_failure_of_the_whole_run_is_answered_without_the_exception_text(staff, pool):
    with patch("catalog.license_api_views.LicensePoolSerializer", side_effect=RuntimeError(SECRET)):
        response = _generate(staff, pool)

    assert response.status_code == 500
    _assert_no_exception_text(response)
    assert response.json()["success"] is False
    assert response.json()["message"]


def test_the_templates_own_rule_is_still_shown(staff, pool):
    rule = "Generated key is too short: 4 < 20"
    with patch(
        "catalog.services.license_generator.LicenseKeyGenerator.generate",
        side_effect=ValidationError(rule),
    ):
        response = _generate(staff, pool)

    assert response.json()["errors"] == [rule]


def test_customers_cannot_generate_keys(pool):
    client = APIClient()
    client.force_authenticate(user=UserFactory())

    response = _generate(client, pool)

    assert response.status_code in (401, 403)
    assert not LicenseKey.objects.filter(license_pool=pool).exists()
