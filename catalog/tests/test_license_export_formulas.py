"""Customer and product text never runs as a formula in the licence exports."""

import csv
import io

import pytest
from django.test import Client
from django.urls import reverse

from catalog.models import DigitalAsset, LicenseKey, LicensePool
from tests.factories import ProductFactory, UserFactory

pytestmark = pytest.mark.django_db

# "=" and "+" are allowed at the start of an email address.
FORMULA_EMAIL = "=1+1+cmd@example.com"
FORMULA_NAME = '=HYPERLINK("http://attacker.invalid","Open")'


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _cells(response):
    rows = csv.reader(io.StringIO(response.content.decode("utf-8")))
    return {cell for row in rows for cell in row}


def test_license_key_export_neutralises_the_customer_email(staff_client):
    key = LicenseKey.objects.create(max_activations=1, user=UserFactory(email=FORMULA_EMAIL))

    response = staff_client.post(
        reverse("admin:catalog_licensekey_changelist"),
        {"action": "export_license_keys", "_selected_action": [key.pk]},
    )

    cells = _cells(response)
    assert "'" + FORMULA_EMAIL in cells
    assert FORMULA_EMAIL not in cells


def test_license_pool_export_neutralises_the_pool_name(staff_client):
    pool = LicensePool.objects.create(name=FORMULA_NAME, product=ProductFactory(), total_keys=1)
    LicenseKey.objects.create(license_pool=pool)

    response = staff_client.post(
        reverse("admin:catalog_licensepool_changelist"),
        {"action": "export_pool_keys", "_selected_action": [pool.pk]},
    )

    assert "'" + FORMULA_NAME in _cells(response)


def test_asset_report_neutralises_the_product_name(staff_client):
    product = ProductFactory(name=FORMULA_NAME, digital=True)
    asset = DigitalAsset.objects.create(product=product, filename="-cmd.zip", file_size=1024)

    response = staff_client.post(
        reverse("admin:catalog_digitalasset_changelist"),
        {"action": "export_asset_report", "_selected_action": [asset.pk]},
    )

    cells = _cells(response)
    assert {"'-cmd.zip", "'" + FORMULA_NAME} <= cells
