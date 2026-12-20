"""
Merchants are warned about payment-method restrictions checkout can't match.

Checkout now checks a voucher's payment-method restriction against the provider
the order is paid with. A value naming a type of payment ("card") is only known
after paying, so it matches no provider: an "only these methods" voucher with it is
refused at every checkout. The voucher list and the voucher's own page warn about
such values, and ``find_unmatchable_voucher_restrictions`` lists them without
changing anything.
"""

from io import StringIO

import pytest
from django.core.cache import cache
from django.core.management import call_command
from django.test import Client

from tests.factories import (
    ComponentRegistryFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    UserFactory,
    VoucherFactory,
)
from tests.shopper import MODEL_BACKEND, US_ADDRESS, Shopper, fake_gateway
from vouchers.models import VoucherCode, VoucherRestriction

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.vouchers]

CHANGELIST = "/en/admin/vouchers/vouchercode/"


@pytest.fixture(autouse=True)
def request_limits():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def stripe(site_settings, warehouse):
    """The store's connected payment provider."""
    return PaymentProviderAccountFactory(connection_status="connected")


def _voucher(code, value, inclusive=True, **fields):
    voucher = VoucherFactory(code=code, currency="USD", **fields)
    VoucherRestriction.objects.create(
        voucher=voucher,
        restriction_type="payment_method",
        restriction_value=value,
        is_inclusive=inclusive,
    )
    return voucher


@pytest.fixture
def merchant():
    client = Client()
    client.force_login(UserFactory(staff=True), backend=MODEL_BACKEND)
    return client


def _warnings(response):
    assert response.status_code == 200, response.status_code
    return [
        str(message) for message in response.context["messages"] if message.level_tag == "warning"
    ]


class TestVoucherListWarns:
    def test_list_warns_about_a_value_no_provider_matches(self, merchant, stripe):
        _voucher("CARDONLY", "card")

        warnings = _warnings(merchant.get(CHANGELIST))

        assert len(warnings) == 1
        assert "CARDONLY" in warnings[0] and '"card"' in warnings[0]

    def test_list_does_not_warn_about_the_connected_providers_name(self, merchant, stripe):
        _voucher("STRIPEONLY", "stripe")
        _voucher("NOTSTRIPE", "Stripe", inclusive=False)

        assert _warnings(merchant.get(CHANGELIST)) == []

    def test_list_names_only_the_voucher_that_needs_changing(self, merchant, stripe):
        _voucher("CARDONLY", "card")
        _voucher("STRIPEONLY", "stripe")

        warnings = _warnings(merchant.get(CHANGELIST))

        assert len(warnings) == 1
        assert "CARDONLY" in warnings[0]
        assert "STRIPEONLY" not in warnings[0]

    def test_list_warns_about_a_provider_the_store_has_switched_off(self, merchant, stripe):
        """
        PayPal was connected once and is switched off now: no checkout can be paid
        with it, so an "only PayPal" voucher is refused at every checkout.
        """
        PaymentProviderAccountFactory(
            component=ComponentRegistryFactory(paypal=True),
            display_name="Old PayPal",
            is_active=False,
            is_default=False,
        )
        _voucher("PAYPALONLY", "paypal")

        warnings = _warnings(merchant.get(CHANGELIST))

        assert len(warnings) == 1 and "PAYPALONLY" in warnings[0]


class TestVoucherPageWarns:
    def test_voucher_page_warns_about_its_own_unmatchable_value(self, merchant, stripe):
        voucher = _voucher("CARDONLY", "card")
        _voucher("APPLEPAY", "apple_pay")

        warnings = _warnings(merchant.get(f"{CHANGELIST}{voucher.pk}/change/"))

        assert len(warnings) == 1
        assert "CARDONLY" in warnings[0] and '"card"' in warnings[0]
        assert "APPLEPAY" not in warnings[0]

    def test_voucher_page_does_not_warn_for_the_connected_provider(self, merchant, stripe):
        voucher = _voucher("STRIPEONLY", "stripe")
        _voucher("CARDONLY", "card")

        warnings = _warnings(merchant.get(f"{CHANGELIST}{voucher.pk}/change/"))

        assert warnings == []


class TestFindUnmatchableCommand:
    def _snapshot(self):
        return (
            list(VoucherCode.objects.order_by("pk").values()),
            list(VoucherRestriction.objects.order_by("pk").values()),
        )

    def test_command_lists_the_affected_voucher_and_changes_nothing(self, stripe):
        _voucher("CARDONLY", "card")
        _voucher("STRIPEONLY", "stripe")
        before = self._snapshot()
        out = StringIO()

        call_command("find_unmatchable_voucher_restrictions", stdout=out)

        output = out.getvalue()
        assert "CARDONLY" in output and '"card"' in output
        assert "STRIPEONLY" not in output
        assert self._snapshot() == before

    def test_command_says_when_nothing_needs_changing(self, stripe):
        _voucher("STRIPEONLY", "stripe")
        out = StringIO()

        call_command("find_unmatchable_voucher_restrictions", stdout=out)

        assert "STRIPEONLY" not in out.getvalue()
        assert "No voucher payment-method restriction needs changing" in out.getvalue()


def test_voucher_the_merchant_is_warned_about_is_the_one_checkout_refuses(merchant, stripe):
    """The warning and checkout agree: "card" is refused, "stripe" is accepted."""
    _voucher("CARDONLY", "card")
    _voucher("STRIPEONLY", "stripe")
    method = ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US"])])
    product = ProductFactory()

    warnings = _warnings(merchant.get(CHANGELIST))
    assert len(warnings) == 1 and "CARDONLY" in warnings[0]

    outcomes = {}
    with fake_gateway():
        for code in ("CARDONLY", "STRIPEONLY"):
            shopper = Shopper(email=f"{code.lower()}@example.com")
            shopper.add(product)
            shopper.apply_voucher(code)
            shopper.ship_to(US_ADDRESS, method)
            shopper.bill_same_as_shipping()
            shopper.choose_provider(stripe)
            outcomes[code] = shopper.pay().status_code

    assert outcomes == {"CARDONLY": 400, "STRIPEONLY": 201}
