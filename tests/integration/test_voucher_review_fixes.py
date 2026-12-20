"""
Voucher rules from the final WP7 review: copies keep their restrictions, and
the rules count what the customer actually buys.
"""

from decimal import Decimal

import pytest
from django.urls import reverse

from tests.factories import VoucherFactory
from vouchers.models import VoucherCode, VoucherRestriction

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.vouchers]


@pytest.fixture
def staff(client, admin_user, site_settings):
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def _restrict(voucher, kind, value, inclusive=True):
    return VoucherRestriction.objects.create(
        voucher=voucher, restriction_type=kind, restriction_value=value, is_inclusive=inclusive
    )


class TestCloneKeepsRestrictions:
    def test_a_cloned_voucher_keeps_its_restrictions(self, staff):
        voucher = VoucherFactory(code="UKWEEKDAY", discount_value=Decimal("10.00"))
        _restrict(voucher, "shipping_country", "GB")
        _restrict(voucher, "day_of_week", "Saturday,Sunday", inclusive=False)
        before = set(VoucherCode.objects.values_list("pk", flat=True))

        response = staff.post(
            reverse("admin:vouchers_vouchercode_changelist"),
            {"action": "clone_vouchers", "_selected_action": [voucher.pk]},
        )

        assert response.status_code == 302
        clone = VoucherCode.objects.exclude(pk__in=before).get()
        assert sorted(
            clone.restrictions.values_list("restriction_type", "restriction_value", "is_inclusive")
        ) == [("day_of_week", "Saturday,Sunday", False), ("shipping_country", "GB", True)]
        assert voucher.restrictions.count() == 2


class TestGroupsBelongToAccounts:
    def test_a_guest_record_in_a_group_does_not_meet_a_group_rule(self, site_settings):
        from django.contrib.auth.models import Group

        from accounts.services.account_creation_service import AccountCreationService

        guest = AccountCreationService.create_guest_user("vip@example.com")
        guest.groups.add(Group.objects.create(name="VIP"))
        rule = _restrict(VoucherFactory(code="VIPONLY"), "user_group", "VIP")

        assert rule.evaluate({"user": guest}) is False

    def test_a_signed_in_member_meets_it(self, site_settings):
        from django.contrib.auth.models import Group

        from tests.factories import UserFactory

        member = UserFactory()
        member.groups.add(Group.objects.create(name="VIP"))
        rule = _restrict(VoucherFactory(code="VIPONLY"), "user_group", "VIP")

        assert rule.evaluate({"user": member}) is True


class TestUsesAreMatchedByAnEmailOnlyWhenItIsTheirs:
    @pytest.fixture
    def used_by_victim(self, site_settings):
        from accounts.services.account_creation_service import AccountCreationService
        from tests.factories import OrderFactory
        from vouchers.models import VoucherUsage

        voucher = VoucherFactory(code="ONCE", max_uses_per_customer=1)
        guest = AccountCreationService.create_guest_user("victim@example.com")
        VoucherUsage.objects.create(
            voucher=voucher,
            user=guest,
            order=OrderFactory(user=guest),
            discount_amount=1,
            cart_total=10,
        )
        return voucher

    def test_an_account_with_someone_elses_unconfirmed_address_learns_nothing(self, used_by_victim):
        from tests.factories import UserFactory

        impostor = UserFactory(email="VICTIM@example.com")

        assert used_by_victim.count_uses_by(impostor) == 0
        assert used_by_victim.can_be_used_by_customer(impostor)[0] is True

    def test_the_owner_who_confirmed_the_address_has_used_it(self, used_by_victim):
        from accounts.services.email_ownership import confirm_email
        from tests.factories import UserFactory

        owner = UserFactory(email="victim@example.com")
        confirm_email(owner)

        assert used_by_victim.count_uses_by(owner) == 1
        assert used_by_victim.can_be_used_by_customer(owner)[0] is False


class TestMinimumOrderCountsGoodsOnly:
    @pytest.fixture
    def voucher(self, site_settings):
        from djmoney.money import Money

        return VoucherFactory(
            code="MIN20",
            currency="USD",
            discount_type="fixed",
            discount_value=Decimal("1.00"),
            min_order_value=Money(Decimal("20.00"), "USD"),
        )

    def test_a_gift_card_in_the_cart_does_not_count_towards_the_minimum(self, voucher):
        from tests.factories import CartFactory, CartItemFactory, ProductFactory, UserFactory

        user = UserFactory()
        cart = CartFactory(user=user, currency="USD")
        card = ProductFactory(product_type="gift_card", price=Decimal("50.00"))
        CartItemFactory(cart=cart, product=card, unit_price=Decimal("50.00"))
        sticker = ProductFactory(price=Decimal("1.00"))
        CartItemFactory(cart=cart, product=sticker, unit_price=Decimal("1.00"))

        ok, message, _discount = cart.apply_voucher("MIN20", user)

        assert not ok
        assert "minimum" in str(message)

    def test_staff_minimum_counts_the_orders_goods_only(self, voucher):
        from django.core.exceptions import ValidationError

        from orders.utils import apply_voucher_to_order
        from tests.factories import OrderFactory, OrderItemFactory, ProductFactory, UserFactory

        order = OrderFactory(user=UserFactory(), subtotal=Decimal("51.00"))
        OrderItemFactory(
            order=order, product=ProductFactory(product_type="gift_card", price=Decimal("50.00"))
        )
        OrderItemFactory(order=order, product=ProductFactory(price=Decimal("1.00")))

        with pytest.raises(ValidationError) as refused:
            apply_voucher_to_order(order, "MIN20")

        assert "Minimum" in str(refused.value)


class TestStaffVoucherKeepsCurrencyAndCombining:
    @pytest.fixture
    def order(self, site_settings):
        from tests.factories import OrderFactory, OrderItemFactory, ProductFactory, UserFactory

        order = OrderFactory(user=UserFactory(), subtotal=Decimal("40.00"))
        OrderItemFactory(order=order, product=ProductFactory(price=Decimal("40.00")))
        return order

    def test_a_voucher_issued_in_another_currency_is_refused(self, order):
        from django.core.exceptions import ValidationError

        from orders.utils import apply_voucher_to_order

        VoucherFactory(code="EUROS", currency="EUR")

        with pytest.raises(ValidationError) as refused:
            apply_voucher_to_order(order, "EUROS")

        assert "EUR" in str(refused.value)

    def test_a_voucher_that_cannot_be_combined_is_refused_next_to_another(self, order):
        from django.core.exceptions import ValidationError

        from orders.utils import apply_voucher_to_order

        VoucherFactory(code="FIRST", currency="USD", cannot_combine_with_other_vouchers=True)
        VoucherFactory(code="SECOND", currency="USD")
        apply_voucher_to_order(order, "FIRST")

        with pytest.raises(ValidationError) as refused:
            apply_voucher_to_order(order, "SECOND")

        assert "combined" in str(refused.value)


class TestGiftCardValueVouchersAreRefused:
    @pytest.fixture
    def legacy(self, site_settings):
        from djmoney.money import Money

        voucher = VoucherFactory(
            code="GIFTVAL", currency="USD", discount_type="gift_card", discount_value=50
        )
        voucher.original_gift_card_value = Money(Decimal("50.00"), "USD")
        voucher.save()
        return voucher

    @pytest.fixture
    def cart(self, site_settings):
        from tests.factories import CartFactory, CartItemFactory, ProductFactory, UserFactory

        cart = CartFactory(user=UserFactory(), currency="USD")
        card = ProductFactory(product_type="gift_card", price=Decimal("50.00"))
        CartItemFactory(cart=cart, product=card, unit_price=Decimal("50.00"))
        sticker = ProductFactory(price=Decimal("1.00"))
        CartItemFactory(cart=cart, product=sticker, unit_price=Decimal("1.00"))
        return cart

    def test_it_cannot_be_applied(self, legacy, cart):
        ok, message, _discount = cart.apply_voucher("GIFTVAL", cart.user)

        assert not ok
        assert "gift card code" in str(message)

    def test_one_already_on_a_cart_is_taken_off_when_it_changes(self, legacy, cart):
        from djmoney.money import Money

        from vouchers.models import AppliedVoucher

        AppliedVoucher.objects.create(
            cart=cart, voucher=legacy, discount_amount=Money(Decimal("50.00"), "USD")
        )

        notices = cart.recalculate_voucher_discounts()

        assert not cart.applied_vouchers.exists()
        assert notices and "GIFTVAL" in notices[0]

    def test_its_discount_never_comes_off_gift_cards(self, legacy):
        from djmoney.money import Money

        discount = legacy.calculate_discount(
            Money(Decimal("51.00"), "USD"), Money(Decimal("1.00"), "USD")
        )

        assert discount == Money(Decimal("1.00"), "USD")

    def test_the_upgrade_listing_names_it(self, legacy):
        from io import StringIO

        from django.core.management import call_command

        out = StringIO()
        call_command("find_gift_card_value_vouchers", stdout=out)

        assert "GIFTVAL: active, balance" in out.getvalue()


class TestPlacementPricesTheCartAgain:
    @pytest.fixture
    def gateway(self):
        from tests.shopper import fake_gateway

        with fake_gateway() as gateway:
            yield gateway

    @pytest.fixture
    def provider(self, site_settings, warehouse):
        from django.core.cache import cache

        from tests.factories import PaymentProviderAccountFactory

        cache.clear()
        return PaymentProviderAccountFactory(display_name="Cards")

    def test_a_price_raised_after_adding_is_not_charged_stale(self, provider, gateway):
        from djmoney.money import Money

        from orders.models import Order
        from tests.factories import ProductFactory
        from tests.shopper import US_ADDRESS, Shopper

        lamp = ProductFactory(name="Lamp", product_type="digital", price=Decimal("100.00"))
        shopper = Shopper()
        shopper.add(lamp)
        lamp.price = Money(Decimal("300.00"), "USD")
        lamp.save()
        shopper.contact()
        shopper.bill_to(US_ADDRESS)
        shopper.choose_provider(provider)

        refused = shopper.pay(expect=(400,))

        assert "Prices in your cart changed" in refused.json()["message"]
        assert not Order.objects.exists() and gateway.requested == []
        cart = shopper.cart()
        assert cart["items"][0]["unit_price"] in ("300.00", 300.0, "300")
        assert any("Prices in your cart changed" in notice for notice in cart["voucher_notices"])

        placed = shopper.pay(expect=(201,))

        assert placed.status_code == 201
        assert gateway.requested == [Decimal("300.00")]

    def test_create_order_prices_the_cart_again_too(self, site_settings, warehouse):
        from djmoney.money import Money

        from cart.services.cart_service import PRICES_CHANGED
        from cart.services.checkout_service import CheckoutService
        from tests.factories import CartFactory, CartItemFactory, ProductFactory, UserFactory

        lamp = ProductFactory(price=Decimal("100.00"))
        cart = CartFactory(user=UserFactory(), currency="USD")
        line = CartItemFactory(cart=cart, product=lamp, unit_price=Decimal("100.00"))
        session = CheckoutService.get_or_create_session(cart)
        lamp.price = Money(Decimal("120.00"), "USD")
        lamp.save()

        ok, message, order = CheckoutService.create_order(session)

        assert not ok and order is None
        assert str(message) == str(PRICES_CHANGED)
        line.refresh_from_db()
        assert line.unit_price == Money(Decimal("120.00"), "USD")


@pytest.mark.django_db(transaction=True)
def test_a_voucher_held_by_another_checkout_refuses_after_a_bounded_wait():
    """
    Another checkout holds the voucher while it asks its payment provider. This
    one waits only so long, then refuses with a message to try again, and its
    own transaction is still usable.
    """
    import threading
    from unittest import mock

    from django.db import connection, transaction

    from cart.services.checkout_service import CheckoutService, VoucherNoLongerValid

    voucher = VoucherFactory(code="BUSY")
    holding, release = threading.Event(), threading.Event()

    def other_checkout():
        try:
            with transaction.atomic():
                list(VoucherCode.objects.select_for_update().filter(pk=voucher.pk))
                holding.set()
                release.wait(10)
        finally:
            connection.close()

    thread = threading.Thread(target=other_checkout)
    thread.start()
    try:
        assert holding.wait(10)
        with mock.patch.object(CheckoutService, "VOUCHER_LOCK_TIMEOUT", "200ms"):
            with transaction.atomic():
                with pytest.raises(VoucherNoLongerValid, match="try again"):
                    CheckoutService._lock_vouchers(VoucherCode, [voucher.pk])
                assert VoucherCode.objects.filter(pk=voucher.pk).exists()
    finally:
        release.set()
        thread.join(10)

    with transaction.atomic():
        locked = CheckoutService._lock_vouchers(VoucherCode, [voucher.pk])
    assert list(locked) == [voucher.pk]


def test_a_customised_line_priced_again_keeps_its_customisations_in_step(
    site_settings, django_site
):
    """
    A customised line, its price later raised, priced again in another currency
    and switched back: the customisation comes back at its own price, not at its
    amount read in the other currency.
    """
    from unittest import mock

    from djmoney.money import Money

    from cart.services.cart_service import CartService
    from core.models import SiteSettings
    from tests.factories import CartFactory, CartItemFactory, ProductFactory

    SiteSettings.objects.filter(pk=site_settings.pk).update(enable_multi_currency=True)
    rates = {("USD", "EUR"): Decimal("0.5"), ("EUR", "USD"): Decimal("2")}

    def convert(amount, from_currency, to_currency):
        return (Decimal(str(amount)) * rates[(from_currency, to_currency)]).quantize(
            Decimal("0.01")
        )

    lamp = ProductFactory(price=Decimal("100.00"))
    cart = CartFactory(currency="USD")
    line = CartItemFactory(
        cart=cart,
        product=lamp,
        unit_price=Decimal("100.00"),
        customizations={"5": {"value": "engrave", "calculated_price": "10.00"}},
    )
    with mock.patch(
        "exchange_rates.services.exchange_service.ExchangeRateService.convert",
        side_effect=convert,
    ):
        cart.currency = "EUR"
        cart.save(update_fields=["currency"])
        CartService.sync_cart_currency(cart)
        lamp.price = Money(Decimal("120.00"), "USD")
        lamp.save()

        assert CartService.reprice(cart)
        line.refresh_from_db()
        assert line.unit_price == Money(Decimal("60.00"), "EUR")
        assert line.base_unit_price == Money(Decimal("120.00"), "USD")

        cart.currency = "USD"
        cart.save(update_fields=["currency"])
        CartService.sync_cart_currency(cart)

    line.refresh_from_db()
    assert line.unit_price == Money(Decimal("120.00"), "USD")
    assert line.customizations["5"]["calculated_price"] == "10.00"


class TestAGuestsUseCountsForTheirNewAccountAtPlacement:
    def test_registering_with_the_guests_email_does_not_redeem_it_again(self, site_settings):
        from accounts.services.account_creation_service import AccountCreationService
        from cart.services.checkout_service import CheckoutService, VoucherNoLongerValid
        from tests.factories import (
            CartFactory,
            CartItemFactory,
            OrderFactory,
            ProductFactory,
            UserFactory,
        )
        from vouchers.models import VoucherUsage

        voucher = VoucherFactory(code="ONCE", currency="USD", max_uses_per_customer=1)
        guest = AccountCreationService.create_guest_user("gwen@example.com")
        VoucherUsage.objects.create(
            voucher=voucher,
            user=guest,
            order=OrderFactory(user=guest, email="gwen@example.com"),
            discount_amount=1,
            cart_total=10,
        )
        account = UserFactory(email="gwen@example.com")  # not confirmed
        cart = CartFactory(user=account, currency="USD")
        CartItemFactory(cart=cart, product=ProductFactory(price=Decimal("20.00")))

        # Applying tells nothing about the guest's use
        ok, message, _discount = cart.apply_voucher("ONCE", account)
        assert ok, message

        # Placing the order counts it, and says only that the code can't be used
        order = OrderFactory(user=account, email="gwen@example.com")
        with pytest.raises(VoucherNoLongerValid) as refused:
            CheckoutService._process_voucher_usage(cart, order)

        assert str(refused.value) == "The voucher ONCE can't be used on this order."
        assert voucher.uses.count() == 1


class TestADigitalOrderIsCheckedAgainstItsBillingCountry:
    @pytest.fixture
    def digital_session(self, site_settings):
        from cart.services.checkout_service import CheckoutService
        from tests.factories import CartFactory, CartItemFactory, ProductFactory, UserFactory

        cart = CartFactory(user=UserFactory(), currency="USD")
        CartItemFactory(
            cart=cart,
            product=ProductFactory(
                product_type="digital", requires_shipping=False, price=Decimal("20.00")
            ),
        )
        session = CheckoutService.get_or_create_session(cart)
        # A shipping address left from when the cart had something to ship
        session.shipping_address_data = {"country": "GB", "name": "Old"}
        session.billing_address_data = {"country": "US", "name": "Now"}
        session.save()
        return session

    def test_the_cart_context_uses_the_billing_country(self, digital_session):
        assert digital_session.cart.voucher_context()["shipping_country"] == "US"

    def test_the_placement_context_uses_the_billing_country(self, digital_session):
        from cart.services.checkout_service import CheckoutService
        from tests.factories import OrderFactory

        context = CheckoutService.voucher_context(
            digital_session, OrderFactory(user=digital_session.cart.user)
        )

        assert context["shipping_country"] == "US"

    def test_a_us_only_voucher_applies_to_it(self, digital_session):
        voucher = VoucherFactory(code="USONLY", currency="USD")
        _restrict(voucher, "shipping_country", "US")
        cart = digital_session.cart

        ok, message, _discount = cart.apply_voucher("USONLY", cart.user)

        assert ok, message
