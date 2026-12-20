"""A customer's spend and lifetime value read the stored amounts, wherever they are shown."""

from decimal import Decimal

import pytest
from django.contrib.admin.sites import AdminSite
from djmoney.money import Money

from accounts.models import CustomerProfile
from accounts.serializers import CustomerProfileSerializer
from customers.admin import EnhancedCustomerProfileAdmin
from customers.models import CustomerMetrics
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def profile():
    user = UserFactory()
    profile, _ = CustomerProfile.objects.get_or_create(user=user)
    CustomerMetrics.objects.update_or_create(
        user=user,
        defaults={
            "total_spent": Money("1250.00", "USD"),
            "lifetime_value": Money("1800.50", "USD"),
        },
    )
    return CustomerProfile.objects.get(pk=profile.pk)


def test_total_spent_and_lifetime_value_are_the_stored_amounts(profile):
    assert profile.total_spent == Decimal("1250.00")
    assert profile.lifetime_value == Decimal("1800.50")


def test_a_customer_without_metrics_has_spent_nothing():
    profile, _ = CustomerProfile.objects.get_or_create(user=UserFactory())
    CustomerMetrics.objects.filter(user=profile.user).delete()
    profile = CustomerProfile.objects.get(pk=profile.pk)

    assert (profile.total_spent, profile.lifetime_value) == (Decimal("0"), Decimal("0"))


def test_customer_api_shows_the_stored_amounts(profile):
    data = CustomerProfileSerializer(profile).data

    assert (data["total_spent"], data["lifetime_value"]) == ("1250.00", "1800.50")


def test_admin_customer_value_column_shows_the_amount_and_its_band(profile):
    column = EnhancedCustomerProfileAdmin(CustomerProfile, AdminSite()).customer_value(profile)

    assert column == '<span class="customer-value-high">1250.00</span>'
