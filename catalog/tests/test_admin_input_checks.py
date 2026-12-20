"""Booking and swatch inputs that admin screens post as JSON are checked.

The booking and swatch screens post JSON that was stored as it came: reminder
hours, availability dates and weekdays of any type, and a colour that only had
to start with "#" and be 7 characters long (it goes into style attributes).
"""

import json
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import Client
from django.urls import reverse

from catalog.input_validation import (
    is_valid_color_hex,
    parse_days_of_week,
    parse_reminder_hours,
    parse_specific_dates,
)
from catalog.models import (
    AttributeValue,
    BookingAvailabilityRule,
    BookingConfig,
    Category,
    Product,
    ProductAttribute,
)

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


def _product(**fields):
    category, _ = Category.objects.get_or_create(slug="safety", defaults={"name": "Safety"})
    defaults = {"name": "Shirt", "sku": "SAFE-1", "price": Decimal("10.00"), "category": category}
    return Product.objects.create(**{**defaults, **fields})


@pytest.mark.parametrize("value", ["#fff", "#FFFFFF", "#a1B2c3"])
def test_swatch_colours_in_short_or_long_hex_form_are_accepted(value):
    assert is_valid_color_hex(value)


@pytest.mark.parametrize("value", ["#ff;x:1", "#12345", "red", "#ggg", "#fff;", " #fff", None, 7])
def test_swatch_colours_that_are_not_hex_are_refused(value):
    assert not is_valid_color_hex(value)


@pytest.fixture
def owner_client(db):
    user = get_user_model().objects.create_superuser("cat-owner", "cat-owner@test.invalid", "x")
    client = Client()
    client.force_login(user, backend=MODEL_BACKEND)
    return client


def _post(client, url, data):
    return client.post(
        url,
        json.dumps(data),
        content_type="application/json",
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )


@pytest.mark.django_db
@pytest.mark.parametrize("colour,status", [("#0f0", 200), ("#00ff00", 200), ('#0"><x', 400)])
def test_the_swatch_colour_endpoint_accepts_only_hex_colours(owner_client, colour, status):
    attribute = ProductAttribute.objects.create(name="Colour", slug="colour-safety", type="color")
    value = AttributeValue.objects.create(attribute=attribute, value="Green", slug="green")

    response = _post(
        owner_client,
        reverse("catalog_admin:update_attribute_color", args=[value.pk]),
        {"color_hex": colour},
    )

    value.refresh_from_db()
    assert response.status_code == status
    assert value.color_hex == (colour if status == 200 else "")


@pytest.mark.django_db
def test_an_attribute_value_with_a_bad_colour_does_not_validate():
    attribute = ProductAttribute.objects.create(name="Colour", slug="colour-model", type="color")
    value = AttributeValue(attribute=attribute, value="Red", slug="red", color_hex="red;x")

    with pytest.raises(ValidationError):
        value.full_clean()


def test_reminder_hours_are_whole_hours_within_a_year():
    assert parse_reminder_hours([24, 1, 24]) == [1, 24]
    assert parse_reminder_hours("[168]") == [168]
    assert parse_reminder_hours("") == []
    for bad in (["1"], [0], [1.5], [True], [10_000], "not json", {"a": 1}, list(range(1, 12))):
        with pytest.raises(ValueError):
            parse_reminder_hours(bad)


def test_specific_dates_and_weekdays_are_checked():
    assert parse_specific_dates(["2026-12-25", "2026-12-24", "2026-12-25"]) == [
        "2026-12-24",
        "2026-12-25",
    ]
    assert parse_days_of_week([6, 0]) == [0, 6]
    for bad in (["2026-13-01"], ["<img src=x>"], [20261225], "2026-12-25"):
        with pytest.raises(ValueError):
            parse_specific_dates(bad)
    for bad in ([7], [-1], ["1"], [True], 3):
        with pytest.raises(ValueError):
            parse_days_of_week(bad)


@pytest.mark.django_db
def test_booking_reminder_hours_that_are_not_numbers_are_refused(owner_client):
    product = _product(product_type="booking", sku="BOOK-1")
    url = reverse("catalog_admin:booking_config_save", args=[product.pk])

    bad = _post(owner_client, url, {"reminder_hours_before": ["<script>", {"x": 1}]})
    good = _post(owner_client, url, {"reminder_hours_before": "[24, 1]"})

    assert bad.status_code == 400
    assert good.status_code == 200
    assert BookingConfig.objects.get(product=product).reminder_hours_before == [1, 24]


@pytest.mark.django_db
def test_availability_rules_refuse_bad_dates_weekdays_and_choices(owner_client):
    product = _product(product_type="booking", sku="BOOK-2")
    create_url = reverse("catalog_admin:create_booking_availability_rule", args=[product.pk])

    for bad in (
        {"scope": "specific_dates", "specific_dates": ["2026-02-30"]},
        {"scope": "specific_dates", "specific_dates": [{"x": "<img>"}]},
        {"scope": "days_of_week", "days_of_week": [9]},
        {"rule_type": "<b>x</b>"},
        {"scope": "everything"},
    ):
        assert _post(owner_client, create_url, bad).status_code == 400, bad
    assert not BookingAvailabilityRule.objects.filter(product=product).exists()

    response = _post(
        owner_client,
        create_url,
        {"scope": "specific_dates", "specific_dates": ["2026-12-25"], "days_of_week": [0, 6]},
    )
    assert response.status_code == 200
    rule = BookingAvailabilityRule.objects.get(product=product)
    assert rule.specific_dates == ["2026-12-25"] and rule.days_of_week == [0, 6]

    update_url = reverse("catalog_admin:update_booking_availability_rule", args=[rule.pk])
    assert _post(owner_client, update_url, {"specific_dates": ["soon"]}).status_code == 400
    assert _post(owner_client, update_url, {"priority": 5}).status_code == 200
    rule.refresh_from_db()
    assert rule.specific_dates == ["2026-12-25"] and rule.priority == 5
