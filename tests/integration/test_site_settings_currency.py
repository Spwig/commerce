"""Saving Site Settings in a store that has only one currency."""

import pytest
from django.core.exceptions import ValidationError

from core.models import SiteSettings
from orders.models import Order
from tests.factories import OrderFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def save_settings(site_settings):
    def save():
        settings = SiteSettings.get_settings()
        settings.enable_multi_currency, settings.enable_multi_warehouse = False, True
        settings.site_name = "New name"
        settings.save()
        return SiteSettings.get_settings().site_name

    return save


@pytest.mark.parametrize("currency", [None, "", "USD"])
def test_settings_can_be_saved_with_orders_in_the_stores_own_currency(save_settings, currency):
    """Sales at the till and imported orders have no currency recorded."""
    Order.objects.filter(pk=OrderFactory().pk).update(customer_currency=currency)
    assert save_settings() == "New name"


def test_multi_currency_stays_on_after_an_order_in_another_currency(save_settings):
    for currency in (None, "EUR"):
        Order.objects.filter(pk=OrderFactory().pk).update(customer_currency=currency)
    with pytest.raises(ValidationError, match=r"1 order\(s\).*\(EUR\)"):
        save_settings()
