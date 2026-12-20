"""
Checkout reads a country however a customer or a headless client writes it.

The country is stored as an ISO code, and one that can't be read is refused,
so every real country has to be readable: Kosovo's "XK", names in the store's
languages, "The Bahamas", "St Lucia" and common names.
"""

import pytest

from cart.serializers import SetShippingAddressSerializer
from cart.services.checkout_service import CheckoutService
from core.utils.countries import country_code
from tests.factories import CartFactory, ShippingZoneFactory, TaxRateFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]


@pytest.mark.parametrize(
    "written,code",
    [
        ("XK", "XK"),
        ("xk", "XK"),
        ("XKX", "XK"),
        ("Kosovo", "XK"),
        ("Deutschland", "DE"),
        ("Brasil", "BR"),
        ("México", "MX"),
        ("mexico", "MX"),
        ("The Bahamas", "BS"),
        ("The Gambia", "GM"),
        ("St Lucia", "LC"),
        ("St. Lucia", "LC"),
        ("Saint Lucia", "LC"),
        ("Republic of Ireland", "IE"),
        ("United States", "US"),
        ("USA", "US"),
        ("UK", "GB"),
        ("Côte d'Ivoire", "CI"),
    ],
)
def test_real_countries_are_recognised(written, code):
    assert country_code(written) == code


@pytest.mark.parametrize("written", ["Atlantis", "Narnia", "ZZ", "QX"])
def test_anything_else_stays_unrecognised(written):
    assert country_code(written) == ""


def test_a_user_assigned_code_the_store_taxes_is_recognised():
    assert country_code("XA") == ""

    TaxRateFactory(country="XA")

    assert country_code("XA") == "XA"


def test_a_user_assigned_code_the_store_ships_to_is_recognised():
    ShippingZoneFactory(countries=["QZ"])

    assert country_code("qz") == "QZ"


def test_checkout_address_in_the_customers_language_is_accepted():
    serializer = SetShippingAddressSerializer(
        data={
            "name": "Anna Beispiel",
            "address1": "Hauptstraße 1",
            "city": "Berlin",
            "postal_code": "10115",
            "country": "Deutschland",
            "phone": "+49 30 123456",
        }
    )

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["country"] == "DE"


def test_checkout_address_in_kosovo_is_stored_with_its_code(site_settings):
    session = CheckoutService.get_or_create_session(CartFactory())

    ok, message = CheckoutService.set_shipping_address(
        session,
        address_data={
            "name": "Arta Krasniqi",
            "address1": "Rruga Nënë Tereza 1",
            "city": "Prishtina",
            "postal_code": "10000",
            "country": "Kosovo",
            "phone": "+383 44 123456",
        },
    )

    assert ok, message
    session.refresh_from_db()
    assert session.shipping_address_data["country"] == "XK"


def test_checkout_address_in_no_country_is_still_refused(site_settings):
    session = CheckoutService.get_or_create_session(CartFactory())

    ok, message = CheckoutService.set_shipping_address(
        session, address_data={"name": "A", "address1": "1", "country": "Atlantis"}
    )

    assert not ok
    assert "country" in str(message)
