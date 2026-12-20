"""Everything a customer typed into their account exports as text in all three customer exports."""

import pytest
from django.test import Client
from django.urls import reverse
from djmoney.money import Money

from accounts.models import CustomerProfile
from customers.models import CustomerMetrics
from tests.factories import OrderFactory, UserFactory

from .sheet_checks import (
    SEMICOLON_VALUE,
    TRIGGER_PREFIXES,
    assert_neutralised,
    assert_no_live_formula,
    assert_semicolon_locale_safe,
    csv_rows,
    hostile,
)

pytestmark = pytest.mark.django_db


def _customer(i, prefix):
    user = UserFactory(
        # A username never holds whitespace (and the single export names its file after it).
        username=f"{prefix.strip()}user{i}",
        email=f"{prefix}cmd{i}@example.com",
        first_name=hostile(f"first{i}", prefix),
        last_name=hostile(f"last{i}", prefix),
    )
    profile, _ = CustomerProfile.objects.get_or_create(user=user)
    profile.phone = f"{prefix}1+{i}"
    profile.save(update_fields=["phone"])
    return profile


def _typed_values(profile):
    """The columns a customer controls, as the export writes them."""
    user = profile.user
    return [user.username, user.email, user.get_full_name(), profile.phone]


@pytest.fixture
def customers():
    """One customer per formula trigger, with it in every column they can type into."""
    return [_customer(i, prefix) for i, prefix in enumerate(TRIGGER_PREFIXES)]


@pytest.fixture
def semicolon_customer():
    user = UserFactory(first_name=SEMICOLON_VALUE, last_name="")
    profile, _ = CustomerProfile.objects.get_or_create(user=user)
    return profile


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def test_bulk_customer_export_writes_every_customer_typed_column_as_text(
    staff_client, customers, semicolon_customer
):
    response = staff_client.get(reverse("customers:export"))

    assert response.status_code == 200
    assert_no_live_formula(response)
    for profile in customers:
        assert_neutralised(response, *_typed_values(profile))
    assert_semicolon_locale_safe(response)


def test_customer_export_admin_action_writes_every_customer_typed_column_as_text(
    staff_client, customers, semicolon_customer
):
    response = staff_client.post(
        reverse("admin:accounts_customerprofile_changelist"),
        {
            "action": "export_customer_data",
            "_selected_action": [p.pk for p in [*customers, semicolon_customer]],
        },
    )

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    assert_no_live_formula(response)
    for profile in customers:
        assert_neutralised(response, *_typed_values(profile))
    assert_semicolon_locale_safe(response)


@pytest.mark.parametrize("index", range(len(TRIGGER_PREFIXES)))
def test_single_customer_export_writes_every_customer_typed_field_as_text(
    staff_client, customers, index
):
    profile = customers[index]
    url = reverse("customers:customer_profile_actions", args=[profile.pk])

    response = staff_client.get(url, {"action": "export"})

    assert response.status_code == 200
    assert_no_live_formula(response)
    assert_neutralised(response, *_typed_values(profile))


def test_single_customer_export_keeps_a_semicolon_name_in_one_cell(
    staff_client, semicolon_customer
):
    url = reverse("customers:customer_profile_actions", args=[semicolon_customer.pk])

    response = staff_client.get(url, {"action": "export"})

    assert_semicolon_locale_safe(response)


def test_customer_export_counts_and_amounts_stay_numbers(staff_client, customers):
    profile = customers[0]
    OrderFactory(user=profile.user, status="delivered", payment_status="paid")
    OrderFactory(user=profile.user, status="processing", payment_status="paid")

    response = staff_client.post(
        reverse("admin:accounts_customerprofile_changelist"),
        {"action": "export_customer_data", "_selected_action": [profile.pk]},
    )

    header, row = csv_rows(response)
    columns = dict(zip(header, row, strict=True))
    assert (columns["Total Orders"], columns["Completed Orders"]) == ("2", "1")
    assert columns["Total Spent"] == "114.87"  # the delivered order
    # Spent, lifetime value, orders, completed orders and days since the last order
    # are bare numbers, so the merchant can sort and sum them.
    numbers = f",{columns['Total Spent']},{columns['Lifetime Value']},2,1,0,"
    assert numbers in response.content.decode("utf-8")


def test_customer_export_shows_what_the_customer_has_spent(staff_client):
    user = UserFactory()
    profile, _ = CustomerProfile.objects.get_or_create(user=user)
    CustomerMetrics.objects.update_or_create(
        user=user,
        defaults={
            "total_spent": Money("50.00", "USD"),
            "lifetime_value": Money("80.00", "USD"),
        },
    )

    response = staff_client.post(
        reverse("admin:accounts_customerprofile_changelist"),
        {"action": "export_customer_data", "_selected_action": [profile.pk]},
    )

    header, row = csv_rows(response)
    columns = dict(zip(header, row, strict=True))
    assert (columns["Total Spent"], columns["Lifetime Value"]) == ("50.00", "80.00")
