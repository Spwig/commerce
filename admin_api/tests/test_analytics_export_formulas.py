"""Customer details never run as formulas in the Merchant app's analytics CSV."""

import csv
import io

import pytest
from django.utils import timezone

from admin_api.services.analytics_export_service import AnalyticsExportService
from tests.factories import OrderFactory, UserFactory

pytestmark = pytest.mark.django_db

# "=" and "+" are allowed at the start of an email address.
FORMULA_EMAIL = "=1+1+cmd@example.com"
FORMULA_NAME = '=HYPERLINK("http://attacker.invalid","Open")'


def test_customer_report_neutralises_customer_name_and_email():
    customer = UserFactory(first_name=FORMULA_NAME, last_name="", email=FORMULA_EMAIL)
    OrderFactory(user=customer, email=FORMULA_EMAIL, payment_status="paid")
    today = timezone.localdate()

    content = AnalyticsExportService.export_csv("customers", today, today)

    cells = {cell for row in csv.reader(io.StringIO(content)) for cell in row}
    assert {"'" + FORMULA_NAME, "'" + FORMULA_EMAIL} <= cells
    assert FORMULA_EMAIL not in cells
