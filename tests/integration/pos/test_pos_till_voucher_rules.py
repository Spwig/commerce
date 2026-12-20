"""
The till holds vouchers to their rules and use limits.

Till checkout made the order without checking the cart's vouchers again or recording
their use, so the till ignored use limits and rules. The till applies a voucher
without knowing the customer, so group and email rules were never checked at all.

Every till checkout now runs record_till_voucher_use when it makes the order: the
total use cap, the per-customer count for a customer attached to the sale, whether
the voucher is still valid, and every rule, with nothing skipped (a group or
email-domain rule fails for a walk-in). The use is recorded, a walk-in's with
session_key "pos:<order number>". A failure refuses the sale with VOUCHER_INVALID.
The card reader endpoints refuse a voucher that can't be used on a card before the
reader is asked for money; once a reader has the money, the use is recorded and staff
are told.
"""

import threading
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.contrib.auth.models import Group
from django.db import connection, transaction
from django.utils import timezone
from djmoney.money import Money

from catalog.models import GiftCard, StockItem
from orders.models import Order
from tests.factories import ProductFactory, UserFactory, VoucherFactory
from tests.helpers import assert_pos_error, assert_pos_success
from tests.integration.pos.test_pos_checkout import (
    CARD_URL,
    CASH_URL,
    GIFT_CARD_URL,
    SPLIT_URL,
    _add_item_to_cart,
)
from vouchers.models import VoucherCode, VoucherRestriction, VoucherUsage

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.pos]

VOUCHER_URL = "/api/pos/cart/voucher/"
TERMINAL_CARD_URL = "/api/pos/checkout/terminal-card/"
CREATE_INTENT_URL = "/api/pos/terminal-provider/create-payment-intent/"
CLOUD_PAYMENT_URL = "/api/pos/terminal-provider/initiate-cloud-payment/"
PROVIDER_LOOKUP = "pos_api.views.terminal_provider._get_provider_instance"


def _confirmed_customer(**fields):
    """A customer whose email is confirmed: a till sale goes to this account itself, not to
    the store's record for that address."""
    from allauth.account.models import EmailAddress

    user = UserFactory(**fields)
    EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
    return user


def _confirming_reader():
    """A reader provider that confirms the payment went through."""
    reader = mock.MagicMock()
    reader.capture_payment_intent.return_value = {"success": True, "status": "succeeded"}
    return (reader, mock.MagicMock(provider_key="stripe_terminal"), None)


def _voucher_on_sale(pos_client, product, **voucher_fields):
    """A 10% voucher applied to a till cart holding one ``product`` (25.00)."""
    voucher = VoucherFactory(
        discount_type="percentage", discount_value=Decimal("10.00"), **voucher_fields
    )
    assert _add_item_to_cart(pos_client, product).status_code == 200
    response = pos_client.post(VOUCHER_URL, {"code": voucher.code})
    assert response.status_code == 200, response.content
    return voucher


def _cash(pos_client, customer=None):
    body = {"amount_tendered": "50.00"}
    if customer is not None:
        body["customer_id"] = customer.pk
    return pos_client.post(CASH_URL, body)


def _restrict(voucher, restriction_type, value):
    return VoucherRestriction.objects.create(
        voucher=voucher, restriction_type=restriction_type, restriction_value=value
    )


def _uses(voucher):
    voucher.refresh_from_db()
    return voucher.current_uses


def _reader():
    reader = mock.MagicMock()
    reader.integration_mode = "cloud"
    reader.create_payment_intent.return_value = {
        "success": True,
        "payment_intent_id": "pi_reader_1",
        "client_secret": "secret",
    }
    reader.initiate_cloud_payment.return_value = {"success": True, "transaction_id": "t_1"}
    return reader, mock.MagicMock(provider_key="test_reader")


class TestTillRecordsVoucherUse:
    def test_walk_in_use_is_recorded_under_the_order_number(
        self, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock, max_uses_total=5)

        data = assert_pos_success(_cash(pos_client))

        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert _uses(voucher) == 1
        use = VoucherUsage.objects.get(voucher=voucher)
        assert use.user is None
        assert use.order == order
        assert use.session_key == f"pos:{order.order_number}"
        assert use.discount_amount == Money(Decimal("2.50"), "USD")

    def test_customer_use_is_recorded_against_the_customer(
        self, pos_client, open_shift, product_with_stock
    ):
        customer = _confirmed_customer(email="regular@example.test")
        voucher = _voucher_on_sale(pos_client, product_with_stock)

        assert_pos_success(_cash(pos_client, customer))

        use = VoucherUsage.objects.get(voucher=voucher)
        assert (use.user, use.session_key) == (customer, None)
        assert voucher.count_uses_by(customer) == 1

    def test_sale_without_a_voucher_records_nothing(
        self, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)

        assert_pos_success(_cash(pos_client))

        assert not VoucherUsage.objects.exists()


class TestTillRefusesVouchersThatCannotBeUsed:
    @pytest.mark.parametrize("tender", ["cash", "card", "gift_card", "split"])
    def test_fully_used_voucher_refuses_the_sale(
        self, tender, pos_client, open_shift, product_with_stock
    ):
        card = GiftCard.objects.create(
            product=ProductFactory(product_type="gift_card"),
            initial_value=Money(Decimal("100.00"), "USD"),
            recipient_email="recipient@example.test",
            is_active=True,
        )
        voucher = _voucher_on_sale(pos_client, product_with_stock, max_uses_total=1)
        VoucherCode.objects.filter(pk=voucher.pk).update(current_uses=1)
        bodies = {
            "cash": (CASH_URL, {"amount_tendered": "50.00"}),
            "card": (CARD_URL, {"card_last_four": "4242"}),
            "gift_card": (GIFT_CARD_URL, {"gift_card_code": card.code}),
            "split": (
                SPLIT_URL,
                {
                    "payments": [
                        {"method": "gift_card", "amount": "10.00", "gift_card_code": card.code},
                        {"method": "cash", "amount": "12.50"},
                    ]
                },
            ),
        }
        url, body = bodies[tender]

        response = pos_client.post(url, body, format="json")

        data = assert_pos_error(response, "VOUCHER_INVALID", http_status=400)
        assert voucher.code in data["error"]["message"]
        # Rolled back: no order, no stock taken, no use, nothing off the gift card
        assert not Order.objects.exists()
        assert StockItem.objects.get(product=product_with_stock).on_hand == 50
        assert _uses(voucher) == 1
        assert not VoucherUsage.objects.exists()
        card.refresh_from_db()
        assert card.current_balance.amount == Decimal("100.00")

    def test_customer_who_used_up_their_uses_is_refused(
        self, pos_client, open_shift, product_with_stock
    ):
        buyer = _confirmed_customer(email="buyer@example.test")
        voucher = _voucher_on_sale(pos_client, product_with_stock, max_uses_per_customer=1)
        VoucherUsage.objects.create(
            voucher=voucher,
            user=buyer,
            discount_amount=Money("1.00", "USD"),
            cart_total=Money("10.00", "USD"),
        )

        data = assert_pos_error(_cash(pos_client, buyer), "VOUCHER_INVALID", http_status=400)

        assert "usage limit" in data["error"]["message"]
        assert not Order.objects.exists()

    def test_customer_with_uses_left_may_use_it(self, pos_client, open_shift, product_with_stock):
        buyer = _confirmed_customer(email="buyer@example.test")
        voucher = _voucher_on_sale(pos_client, product_with_stock, max_uses_per_customer=2)
        VoucherUsage.objects.create(
            voucher=voucher,
            user=buyer,
            discount_amount=Money("1.00", "USD"),
            cart_total=Money("10.00", "USD"),
        )

        assert_pos_success(_cash(pos_client, buyer))

        assert voucher.count_uses_by(buyer) == 2

    def test_walk_in_is_not_counted_against_another_customers_uses(
        self, pos_client, open_shift, product_with_stock
    ):
        """A walk-in has no identity to count, so the per-customer limit can't refuse them."""
        buyer = _confirmed_customer(email="buyer@example.test")
        voucher = _voucher_on_sale(pos_client, product_with_stock, max_uses_per_customer=1)
        VoucherUsage.objects.create(
            voucher=voucher,
            user=buyer,
            discount_amount=Money("1.00", "USD"),
            cart_total=Money("10.00", "USD"),
        )

        assert_pos_success(_cash(pos_client))

    @pytest.mark.parametrize("window", ["ended", "not_started"])
    def test_voucher_outside_its_validity_window_is_refused(
        self, window, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock)
        now = timezone.now()
        if window == "ended":
            VoucherCode.objects.filter(pk=voucher.pk).update(end_date=now - timedelta(minutes=1))
        else:
            VoucherCode.objects.filter(pk=voucher.pk).update(start_date=now + timedelta(days=1))

        data = assert_pos_error(_cash(pos_client), "VOUCHER_INVALID", http_status=400)

        assert "no longer valid" in data["error"]["message"]
        assert not Order.objects.exists()

    def test_switched_off_voucher_is_refused(self, pos_client, open_shift, product_with_stock):
        voucher = _voucher_on_sale(pos_client, product_with_stock)
        VoucherCode.objects.filter(pk=voucher.pk).update(is_active=False)

        assert_pos_error(_cash(pos_client), "VOUCHER_INVALID", http_status=400)
        assert not Order.objects.exists()


class TestTillChecksWhoTheVoucherIsFor:
    def test_group_voucher_is_refused_for_a_walk_in(
        self, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock)
        _restrict(voucher, "user_group", "VIP")

        data = assert_pos_error(_cash(pos_client), "VOUCHER_INVALID", http_status=400)

        assert "who can use it" in data["error"]["message"]
        assert not Order.objects.exists()

    def test_group_voucher_is_refused_for_a_customer_outside_the_group(
        self, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock)
        _restrict(voucher, "user_group", "VIP")
        Group.objects.create(name="VIP")

        assert_pos_error(
            _cash(pos_client, _confirmed_customer(email="plain@example.test")),
            "VOUCHER_INVALID",
            http_status=400,
        )

    def test_group_voucher_is_accepted_for_a_member_of_the_group(
        self, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock)
        _restrict(voucher, "user_group", "VIP")
        member = _confirmed_customer(email="vip@example.test")
        member.groups.add(Group.objects.create(name="VIP"))

        assert_pos_success(_cash(pos_client, member))

        assert VoucherUsage.objects.get(voucher=voucher).user == member

    def test_email_domain_voucher_is_refused_for_a_walk_in(
        self, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock)
        _restrict(voucher, "user_email_domain", "staff.example.test")

        assert_pos_error(_cash(pos_client), "VOUCHER_INVALID", http_status=400)
        assert not VoucherUsage.objects.exists()

    def test_email_domain_voucher_follows_the_customers_address(
        self, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock)
        _restrict(voucher, "user_email_domain", "staff.example.test")

        assert_pos_error(
            _cash(pos_client, _confirmed_customer(email="someone@elsewhere.example.test")),
            "VOUCHER_INVALID",
            http_status=400,
        )
        assert_pos_success(_cash(pos_client, _confirmed_customer(email="ana@staff.example.test")))


class TestTillChecksHowTheSaleIsPaid:
    def test_cash_only_voucher_is_refused_on_a_card_sale(
        self, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock)
        _restrict(voucher, "payment_method", "cash")

        data = assert_pos_error(
            pos_client.post(CARD_URL, {"card_last_four": "4242"}),
            "VOUCHER_INVALID",
            http_status=400,
        )

        assert "payment method" in data["error"]["message"]
        assert_pos_success(_cash(pos_client))

    @pytest.mark.parametrize("url", [CREATE_INTENT_URL, CLOUD_PAYMENT_URL])
    def test_reader_is_not_asked_for_money_for_a_voucher_it_cannot_pay_for(
        self, url, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock)
        _restrict(voucher, "payment_method", "cash")
        reader, account = _reader()
        body = {"amount": "22.50", "reader_id": "reader-1"}

        with mock.patch(PROVIDER_LOOKUP, return_value=(reader, account, None)):
            response = pos_client.post(url, body, format="json")

        data = assert_pos_error(response, "VOUCHER_INVALID", http_status=400)
        assert voucher.code in data["error"]["message"]
        reader.create_payment_intent.assert_not_called()
        reader.initiate_cloud_payment.assert_not_called()

    @pytest.mark.parametrize("url", [CREATE_INTENT_URL, CLOUD_PAYMENT_URL])
    def test_reader_is_not_asked_for_money_for_a_fully_used_voucher(
        self, url, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock, max_uses_total=1)
        VoucherCode.objects.filter(pk=voucher.pk).update(current_uses=1)
        reader, account = _reader()

        with mock.patch(PROVIDER_LOOKUP, return_value=(reader, account, None)):
            response = pos_client.post(
                url, {"amount": "22.50", "reader_id": "reader-1"}, format="json"
            )

        assert_pos_error(response, "VOUCHER_INVALID", http_status=400)
        reader.create_payment_intent.assert_not_called()
        reader.initiate_cloud_payment.assert_not_called()

    def test_card_reader_counts_as_a_card(self, pos_client, open_shift, product_with_stock):
        voucher = _voucher_on_sale(pos_client, product_with_stock)
        _restrict(voucher, "payment_method", "card")
        reader, account = _reader()

        with mock.patch(PROVIDER_LOOKUP, return_value=(reader, account, None)):
            response = pos_client.post(CREATE_INTENT_URL, {"amount": "22.50"}, format="json")

        assert response.status_code == 200, response.content
        reader.create_payment_intent.assert_called_once()

    def test_sale_the_reader_has_taken_records_the_use_and_tells_staff(
        self, pos_client, open_shift, product_with_stock
    ):
        voucher = _voucher_on_sale(pos_client, product_with_stock, max_uses_total=1)
        VoucherCode.objects.filter(pk=voucher.pk).update(current_uses=1)

        with mock.patch(PROVIDER_LOOKUP, return_value=_confirming_reader()):
            response = pos_client.post(
                TERMINAL_CARD_URL, {"provider_payment_id": "pi_taken"}, format="json"
            )

        data = assert_pos_success(response)
        (warning,) = data["warnings"]
        assert warning["code"] == "VOUCHER_INVALID"
        assert voucher.code in warning["message"]
        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert _uses(voucher) == 2
        assert VoucherUsage.objects.get(voucher=voucher).order == order
        note = order.order_notes.get()
        assert note.is_customer_note is False
        assert "card reader" in note.note and voucher.code in note.note


# ============================================================
# Two tills, one last use
# ============================================================


def _wait_until_a_session_waits_for_a_lock(timeout=20.0):
    """Block until another connection to this database is waiting on a lock."""
    import time

    deadline = time.monotonic() + timeout
    with connection.cursor() as cursor:
        while time.monotonic() < deadline:
            # Read inside a transaction, the activity view is a snapshot unless cleared
            cursor.execute("SELECT pg_stat_clear_snapshot()")
            cursor.execute(
                "SELECT count(*) FROM pg_stat_activity "
                "WHERE datname = current_database() AND wait_event_type = 'Lock' "
                "AND pid <> pg_backend_pid()"
            )
            if cursor.fetchone()[0]:
                return True
            time.sleep(0.02)
    return False


@pytest.mark.django_db(transaction=True)
def test_two_tills_cannot_both_take_a_vouchers_last_use(site_settings):
    """The second till waits for the first, then finds the voucher used up."""
    from cart.services.checkout_service import VoucherNoLongerValid
    from pos_app.services.voucher_usage import record_till_voucher_use
    from tests.factories import CartFactory, CartItemFactory, OrderFactory

    voucher = VoucherFactory(discount_type="percentage", max_uses_total=1)
    sales = []
    for _ in range(2):
        cart = CartFactory(user=UserFactory())
        CartItemFactory(cart=cart, product=ProductFactory(price=Decimal("25.00")))
        applied, message, _discount = cart.apply_voucher(voucher.code, None)
        assert applied, message
        sales.append((cart, OrderFactory()))

    first_has_it = threading.Event()
    outcome = {}
    errors = []

    def till(name, cart, order, first):
        try:
            if not first:
                assert first_has_it.wait(timeout=20)
            with transaction.atomic():
                record_till_voucher_use(cart, order, None, ["cash"])
                if first:
                    first_has_it.set()
                    # Keep the sale open until the other till is waiting on it
                    assert _wait_until_a_session_waits_for_a_lock()
            outcome[name] = "sold"
        except VoucherNoLongerValid:
            outcome[name] = "refused"
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    threads = [
        threading.Thread(target=till, args=("one", *sales[0], True)),
        threading.Thread(target=till, args=("two", *sales[1], False)),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)

    assert not any(thread.is_alive() for thread in threads)
    assert errors == []
    assert outcome == {"one": "sold", "two": "refused"}
    voucher.refresh_from_db()
    assert voucher.current_uses == 1
    assert VoucherUsage.objects.filter(voucher=voucher).count() == 1
