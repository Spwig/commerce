"""
A voucher check must not tell a shopper anything about other people.

- Before an order is placed, "first orders only" looks at the signed-in account's own
  orders, never at an email typed at checkout: typing someone's address must not tell
  whether that address has paid here. When the order is placed the email is checked,
  and that refusal, like the per-customer limit, gives no reason.
- "Only these email domains" is met by a verified address on a signed-in account,
  not by an address anyone can type; "not these domains" bars any address given.
- The customer voucher check (POST /api/vouchers/vouchers/validate/) says that a voucher has
  restrictions, never their values, except to staff who manage marketing.
"""

from decimal import Decimal

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.core.cache import cache
from rest_framework.test import APIClient

from orders.models import Order
from payment_providers.models import PaymentIntent
from staff_roles.models import StaffRole
from tests.factories import (
    OrderFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    ShippingMethodFactory,
    ShippingZoneFactory,
    UserFactory,
    VoucherFactory,
)
from tests.shopper import US_ADDRESS, Shopper, fake_gateway
from vouchers.models import VoucherRestriction, VoucherUsage

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.checkout,
    pytest.mark.vouchers,
]


@pytest.fixture(autouse=True)
def request_limits():
    """All test browsers share one address, and with it the per-minute request limits."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def store(site_settings, warehouse):
    return {
        "method": ShippingMethodFactory(zones=[ShippingZoneFactory(countries=["US"])]),
        "stripe": PaymentProviderAccountFactory(display_name="Cards"),
    }


@pytest.fixture
def widget(site_settings):
    return ProductFactory(name="Widget", price=Decimal("50.00"))


def _to_payment(shopper, store):
    shopper.ship_to(US_ADDRESS, store["method"])
    shopper.bill_same_as_shipping()
    shopper.choose_provider(store["stripe"])


def _paid_order_with_email(email, user=None):
    """An order someone paid for with ``email``, on an account or as a guest."""
    order = OrderFactory(user=user, email=email)
    Order.objects.filter(pk=order.pk).update(payment_status="paid")
    return order


def _restrict(voucher, kind, value, inclusive=True):
    VoucherRestriction.objects.create(
        voucher=voucher, restriction_type=kind, restriction_value=value, is_inclusive=inclusive
    )
    return voucher


def _verified(user, *emails):
    for email in emails:
        EmailAddress.objects.create(user=user, email=email, verified=True)
    return user


def _refusal_at_placement(shopper, store, code):
    shopper.apply_voucher(code)
    _to_payment(shopper, store)
    return shopper.pay(expect=(400,)).json()["message"]


# ============================================================
# First orders only: no answer to "has this address paid here?"
# ============================================================


class TestFirstOrdersOnlyTellsNothing:
    def test_signed_in_account_is_judged_on_its_own_orders_before_placement(
        self, store, widget, gateway
    ):
        """
        An account whose address once paid as a guest can apply the code: the cart
        looks only at the account's own orders. The order itself is still refused.
        """
        _paid_order_with_email("returning@example.com")  # as a guest, no account
        account = UserFactory(email="returning@example.com")
        voucher = VoucherFactory(code="WELCOME", currency="USD", first_time_customers_only=True)
        shopper = Shopper(user=account)
        shopper.add(widget)

        shopper.apply_voucher("WELCOME")
        _to_payment(shopper, store)
        refused = shopper.pay(expect=(400,))

        assert refused.json()["message"] == "The voucher WELCOME can't be used on this order."
        assert not PaymentIntent.objects.exists()
        assert not VoucherUsage.objects.filter(voucher=voucher).exists()

    def test_refusals_at_placement_do_not_say_whether_an_address_paid_or_used_the_code(
        self, store, widget, gateway
    ):
        """
        A first-orders-only code refused because the address paid before, and a
        once-per-customer code refused because the address used it, read the same.
        """
        VoucherFactory(code="WELCOME", currency="USD", first_time_customers_only=True)
        VoucherFactory(code="ONCE", currency="USD", max_uses_per_customer=1)
        _paid_order_with_email("paid@example.com")
        earlier = Shopper(email="used@example.com")
        earlier.add(widget)
        earlier.apply_voucher("ONCE")
        _to_payment(earlier, store)
        assert earlier.pay().status_code == 201

        paid_before = Shopper(email="paid@example.com")
        paid_before.add(widget)
        used_before = Shopper(email="used@example.com")
        used_before.add(widget)

        assert _refusal_at_placement(paid_before, store, "WELCOME") == (
            "The voucher WELCOME can't be used on this order."
        )
        assert _refusal_at_placement(used_before, store, "ONCE") == (
            "The voucher ONCE can't be used on this order."
        )

    def test_address_that_never_paid_here_is_placed(self, store, widget, gateway):
        VoucherFactory(code="WELCOME", currency="USD", first_time_customers_only=True)
        _paid_order_with_email("paid@example.com")
        shopper = Shopper(email="new@example.com")
        shopper.add(widget)
        shopper.apply_voucher("WELCOME")
        _to_payment(shopper, store)

        assert shopper.pay().status_code == 201


# ============================================================
# Email domains: proved by a verified address
# ============================================================


class TestOnlyTheseDomains:
    def test_verified_second_address_at_the_domain_meets_it(self, store, widget, gateway):
        voucher = _restrict(
            VoucherFactory(code="PARTNER", currency="USD"), "user_email_domain", "partner.test"
        )
        member = _verified(UserFactory(email="me@home.test"), "me@partner.test")
        shopper = Shopper(user=member)
        shopper.add(widget)
        shopper.apply_voucher("PARTNER")
        _to_payment(shopper, store)

        response = shopper.pay()

        assert response.status_code == 201, response.content
        assert VoucherUsage.objects.filter(voucher=voucher).count() == 1

    def test_account_email_at_the_domain_that_is_not_verified_does_not(self, store, widget):
        _restrict(
            VoucherFactory(code="PARTNER", currency="USD"), "user_email_domain", "partner.test"
        )
        claimed = _verified(UserFactory(email="me@partner.test"), "me@home.test")
        shopper = Shopper(user=claimed)
        shopper.add(widget)

        response = shopper.apply_voucher("PARTNER", expect=(400,))

        assert "who can use it" in response.json()["message"]


class TestNotTheseDomains:
    @pytest.fixture
    def voucher(self):
        return _restrict(
            VoucherFactory(code="NOTRIVAL", currency="USD"),
            "user_email_domain",
            "rival.test",
            inclusive=False,
        )

    def test_guest_typing_a_barred_address_is_refused_when_ordering(
        self, store, widget, gateway, voucher
    ):
        shopper = Shopper(email="buyer@rival.test")
        shopper.add(widget)

        message = _refusal_at_placement(shopper, store, "NOTRIVAL")

        assert "NOTRIVAL" in message
        assert not VoucherUsage.objects.filter(voucher=voucher).exists()
        assert gateway.requested == []

    def test_guest_with_another_address_is_placed(self, store, widget, gateway, voucher):
        shopper = Shopper(email="buyer@friendly.test")
        shopper.add(widget)
        shopper.apply_voucher("NOTRIVAL")
        _to_payment(shopper, store)

        assert shopper.pay().status_code == 201

    def test_unverified_account_address_at_the_barred_domain_is_refused(
        self, store, widget, voucher
    ):
        shopper = Shopper(user=UserFactory(email="me@rival.test"))
        shopper.add(widget)

        shopper.apply_voucher("NOTRIVAL", expect=(400,))

    def test_verified_second_address_at_the_barred_domain_is_refused(self, store, widget, voucher):
        account = _verified(UserFactory(email="me@home.test"), "me@rival.test")
        shopper = Shopper(user=account)
        shopper.add(widget)

        shopper.apply_voucher("NOTRIVAL", expect=(400,))


# ============================================================
# The voucher check API keeps restriction values for staff
# ============================================================


class TestVoucherCheckApi:
    URL = "/api/vouchers/vouchers/validate/"

    @pytest.fixture
    def voucher(self, site_settings):
        voucher = VoucherFactory(code="SECRETRULES", currency="USD")
        _restrict(voucher, "shipping_country", "US, CA")
        _restrict(voucher, "user_email_domain", "rival.test", inclusive=False)
        return voucher

    def _check(self, user, code="SECRETRULES"):
        client = APIClient()
        client.force_authenticate(user=user)
        response = client.post(self.URL, {"code": code, "cart_total": "50.00"}, format="json")
        assert response.status_code == 200, response.content
        assert response.json()["valid"] is True
        return response

    def _staff(self, categories):
        group = Group.objects.create(name=f"Role {len(categories)}{sorted(categories)}")
        StaffRole.objects.create(
            group=group,
            display_name="Role",
            can_access_admin=True,
            permission_categories=categories,
        )
        user = UserFactory(is_staff=True)
        user.groups.add(group)
        return user

    @pytest.mark.parametrize("who", ["customer", "staff without marketing"])
    def test_customer_is_told_there_are_restrictions_but_not_their_values(self, voucher, who):
        user = UserFactory() if who == "customer" else self._staff({"orders": "full"})

        response = self._check(user)

        data = response.json()["voucher"]
        assert "restrictions" not in data
        assert data["has_restrictions"] is True
        assert "rival.test" not in response.content.decode()
        assert '"CA"' not in response.content.decode() and "US, CA" not in (
            response.content.decode()
        )

    def test_staff_who_manage_marketing_see_the_values(self, voucher):
        response = self._check(self._staff({"marketing": "view"}))

        values = {r["restriction_value"] for r in response.json()["voucher"]["restrictions"]}
        assert values == {"US, CA", "rival.test"}

    def test_voucher_without_restrictions_says_so(self, site_settings):
        VoucherFactory(code="PLAIN", currency="USD")

        data = self._check(UserFactory(), code="PLAIN").json()["voucher"]

        assert data["has_restrictions"] is False
