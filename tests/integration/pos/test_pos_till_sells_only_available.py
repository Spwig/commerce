"""
The till sells only what is still sold in store, and spends only unheld gift card value.

A product unpublished, deleted or made online-only after it went into the till's
cart, or a variant switched off, used to be sold anyway: till checkout does not run
the web checkout's checks. Every tender now refuses such a cart with
PRODUCT_UNAVAILABLE, and the card reader endpoints refuse it before the reader is
asked for money. Once a reader has taken the money, the sale goes through and staff
are told.

The till also used to show and take a gift card's whole balance, value a web
checkout was holding included.
"""

from decimal import Decimal
from unittest import mock

import pytest
from djmoney.money import Money

from catalog.models import GiftCard, Product, StockItem
from orders.models import Order
from tests.factories import CheckoutSessionFactory, ProductFactory
from tests.helpers import assert_pos_error, assert_pos_success
from tests.integration.pos.test_pos_checkout import (
    CARD_URL,
    CASH_URL,
    GIFT_CARD_BALANCE_URL,
    GIFT_CARD_URL,
    SPLIT_URL,
    _add_item_to_cart,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.pos]

TERMINAL_CARD_URL = "/api/pos/checkout/terminal-card/"
CREATE_INTENT_URL = "/api/pos/terminal-provider/create-payment-intent/"
CLOUD_PAYMENT_URL = "/api/pos/terminal-provider/initiate-cloud-payment/"
PROVIDER_LOOKUP = "pos_api.views.terminal_provider._get_provider_instance"


def _confirming_reader():
    """A reader provider that confirms the payment went through."""
    reader = mock.MagicMock()
    reader.capture_payment_intent.return_value = {"success": True, "status": "succeeded"}
    return (reader, mock.MagicMock(provider_key="stripe_terminal"), None)


NO_LONGER_SOLD = {
    "unpublished": {"status": "draft"},
    "online_only": {"sales_channel": "online_only"},
    "deleted": {"is_deleted": True},
}


def _card(value, currency="USD"):
    return GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card", status="published"),
        initial_value=Money(Decimal(value), currency),
        recipient_email="recipient@example.test",
        is_active=True,
    )


def _pay(pos_client, tender, card=None):
    """Check the cart out with ``tender``, as the till does."""
    if tender == "cash":
        return pos_client.post(CASH_URL, {"amount_tendered": "50.00"})
    if tender == "card":
        return pos_client.post(CARD_URL, {"card_last_four": "4242"})
    if tender == "gift_card":
        return pos_client.post(GIFT_CARD_URL, {"gift_card_code": card.code})
    return pos_client.post(
        SPLIT_URL,
        {
            "payments": [
                {"method": "gift_card", "amount": "10.00", "gift_card_code": card.code},
                {"method": "cash", "amount": "15.00"},
            ]
        },
        format="json",
    )


def _reader():
    """A card reader provider that would take any payment it is asked for."""
    reader = mock.MagicMock()
    reader.integration_mode = "cloud"
    reader.create_payment_intent.return_value = {
        "success": True,
        "payment_intent_id": "pi_reader_1",
        "client_secret": "secret",
    }
    reader.initiate_cloud_payment.return_value = {"success": True, "transaction_id": "t_1"}
    account = mock.MagicMock(provider_key="test_reader")
    return reader, account


def _ask_reader(pos_client, url):
    body = {"amount": "25.00"}
    if url == CLOUD_PAYMENT_URL:
        body["reader_id"] = "reader-1"
    return pos_client.post(url, body, format="json")


class TestTillRefusesProductsNoLongerSold:
    @pytest.mark.parametrize("tender", ["cash", "card", "gift_card", "split"])
    @pytest.mark.parametrize("change", list(NO_LONGER_SOLD))
    def test_sale_is_refused_and_nothing_is_taken(
        self, change, tender, pos_client, open_shift, product_with_stock
    ):
        card = _card("100.00")
        assert _add_item_to_cart(pos_client, product_with_stock).status_code == 200
        Product.all_objects.filter(pk=product_with_stock.pk).update(**NO_LONGER_SOLD[change])
        orders_before = Order.objects.count()

        response = _pay(pos_client, tender, card)

        data = assert_pos_error(response, "PRODUCT_UNAVAILABLE", http_status=400)
        assert str(product_with_stock.name) in data["error"]["message"]
        from cart.models import CartItem

        (line,) = CartItem.objects.filter(product=product_with_stock)
        assert data["error"]["cart_item_ids"] == [line.pk]
        assert Order.objects.count() == orders_before
        assert StockItem.objects.get(product=product_with_stock).on_hand == 50
        card.refresh_from_db()
        assert card.current_balance.amount == Decimal("100.00")

    def test_switched_off_variant_is_refused(self, pos_client, open_shift, warehouse):
        from tests.factories import ProductVariantFactory, StockItemFactory

        product = ProductFactory(name="Tee", product_type="variable", price=Decimal("25.00"))
        variant = ProductVariantFactory(product=product, name="Large")
        StockItemFactory(product=product, variant=variant, warehouse=warehouse, on_hand=5)
        response = pos_client.post(
            "/api/pos/cart/items/", {"product_id": product.pk, "variant_id": variant.pk}
        )
        assert response.status_code == 200, response.content
        type(variant).objects.filter(pk=variant.pk).update(is_active=False)

        data = assert_pos_error(_pay(pos_client, "cash"), "PRODUCT_UNAVAILABLE", http_status=400)

        assert "Tee - Large" in data["error"]["message"]
        assert not Order.objects.exists()

    @pytest.mark.parametrize("channel", ["all", "pos_only"])
    def test_product_sold_in_store_still_sells(
        self, channel, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)
        Product.all_objects.filter(pk=product_with_stock.pk).update(sales_channel=channel)

        data = assert_pos_success(_pay(pos_client, "cash"))

        assert data["order"]["payment_status"] == "paid"
        assert "warnings" not in data


class TestCardReader:
    @pytest.mark.parametrize("url", [CREATE_INTENT_URL, CLOUD_PAYMENT_URL])
    def test_reader_is_not_asked_for_money_for_a_product_no_longer_sold(
        self, url, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)
        Product.all_objects.filter(pk=product_with_stock.pk).update(status="draft")
        reader, account = _reader()

        with mock.patch(PROVIDER_LOOKUP, return_value=(reader, account, None)):
            response = _ask_reader(pos_client, url)

        data = assert_pos_error(response, "PRODUCT_UNAVAILABLE", http_status=400)
        assert str(product_with_stock.name) in data["error"]["message"]
        reader.create_payment_intent.assert_not_called()
        reader.initiate_cloud_payment.assert_not_called()

    @pytest.mark.parametrize("url", [CREATE_INTENT_URL, CLOUD_PAYMENT_URL])
    def test_reader_is_asked_for_money_for_a_cart_it_may_sell(
        self, url, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)
        reader, account = _reader()

        with mock.patch(PROVIDER_LOOKUP, return_value=(reader, account, None)):
            response = _ask_reader(pos_client, url)

        assert response.status_code == 200, response.content
        asked = (
            reader.create_payment_intent
            if url == CREATE_INTENT_URL
            else reader.initiate_cloud_payment
        )
        asked.assert_called_once()

    def test_sale_the_reader_has_taken_goes_through_and_staff_are_told(
        self, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)
        Product.all_objects.filter(pk=product_with_stock.pk).update(status="draft")

        # A reader provider confirms the payment: it is taken, so the sale goes through
        with mock.patch(PROVIDER_LOOKUP, return_value=_confirming_reader()):
            response = pos_client.post(
                TERMINAL_CARD_URL, {"provider_payment_id": "pi_taken"}, format="json"
            )

        data = assert_pos_success(response)
        (warning,) = data["warnings"]
        assert warning["code"] == "PRODUCT_UNAVAILABLE"
        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert order.payment_status == "paid"
        note = order.order_notes.get()
        assert note.is_customer_note is False
        assert "card reader" in note.note and str(product_with_stock.name) in note.note

    def test_split_with_a_reader_leg_goes_through_and_staff_are_told(
        self, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)
        Product.all_objects.filter(pk=product_with_stock.pk).update(sales_channel="online_only")

        with mock.patch(PROVIDER_LOOKUP, return_value=_confirming_reader()):
            response = pos_client.post(
                SPLIT_URL,
                {
                    "payments": [
                        {
                            "method": "terminal_card",
                            "amount": "20.00",
                            "provider_payment_id": "pi_y",
                        },
                        {"method": "cash", "amount": "5.00"},
                    ]
                },
                format="json",
            )

        data = assert_pos_success(response)
        assert data["warnings"][0]["code"] == "PRODUCT_UNAVAILABLE"
        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert "card reader" in order.order_notes.get().note

    def test_split_without_a_reader_leg_is_refused(
        self, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)
        Product.all_objects.filter(pk=product_with_stock.pk).update(sales_channel="online_only")

        response = pos_client.post(
            SPLIT_URL,
            {
                "payments": [
                    {"method": "card", "amount": "20.00"},
                    {"method": "cash", "amount": "5.00"},
                ]
            },
            format="json",
        )

        assert_pos_error(response, "PRODUCT_UNAVAILABLE", http_status=400)
        assert not Order.objects.exists()


class TestTillLeavesGiftCardValueHeldOnline:
    def _held(self, value="100.00", held="90.00"):
        from catalog.services.gift_card_tender_service import GiftCardTenderService

        card = _card(value)
        GiftCardTenderService.authorize_for_session(
            CheckoutSessionFactory(), card.code, amount=Money(Decimal(held), "USD")
        )
        return card

    def test_balance_check_shows_what_the_till_may_take(self, pos_client):
        card = self._held()

        data = assert_pos_success(pos_client.post(GIFT_CARD_BALANCE_URL, {"code": card.code}))

        assert Decimal(data["balance"]) == Decimal("10.00")

    def test_gift_card_sale_is_refused_when_the_rest_is_held(
        self, pos_client, open_shift, product_with_stock
    ):
        card = self._held()
        _add_item_to_cart(pos_client, product_with_stock)

        assert_pos_error(
            pos_client.post(GIFT_CARD_URL, {"gift_card_code": card.code}),
            "INSUFFICIENT_BALANCE",
            http_status=400,
        )

        card.refresh_from_db()
        assert card.current_balance.amount == Decimal("100.00")
        assert not Order.objects.exists()

    def test_split_takes_only_what_is_not_held(self, pos_client, open_shift, product_with_stock):
        card = self._held()
        _add_item_to_cart(pos_client, product_with_stock)

        refused = pos_client.post(
            SPLIT_URL,
            {
                "payments": [
                    {"method": "gift_card", "amount": "15.00", "gift_card_code": card.code},
                    {"method": "cash", "amount": "10.00"},
                ]
            },
            format="json",
        )
        assert_pos_error(refused, "INSUFFICIENT_BALANCE", http_status=400)

        taken = pos_client.post(
            SPLIT_URL,
            {
                "payments": [
                    {"method": "gift_card", "amount": "10.00", "gift_card_code": card.code},
                    {"method": "cash", "amount": "15.00"},
                ]
            },
            format="json",
        )
        assert_pos_success(taken)
        card.refresh_from_db()
        assert card.current_balance.amount == Decimal("90.00")


class TestTillRefusesGiftCardsInAnotherCurrency:
    """A gift card pays only in the currency it was issued in, never at face value."""

    def test_balance_check_refuses_a_card_in_another_currency(self, pos_client):
        eur = _card("100.00", currency="EUR")

        response = pos_client.post(GIFT_CARD_BALANCE_URL, {"code": eur.code})

        assert response.status_code == 400
        assert "EUR" in response.json()["error"]

    def test_gift_card_sale_with_a_card_in_another_currency_is_refused(
        self, pos_client, open_shift, product_with_stock
    ):
        eur = _card("100.00", currency="EUR")
        _add_item_to_cart(pos_client, product_with_stock)

        data = assert_pos_error(
            pos_client.post(GIFT_CARD_URL, {"gift_card_code": eur.code}),
            "GIFT_CARD_INVALID",
            http_status=400,
        )

        assert "EUR" in data["error"]["message"]
        eur.refresh_from_db()
        assert eur.current_balance.amount == Decimal("100.00")
        assert not Order.objects.exists()

    def test_split_with_a_card_in_another_currency_is_refused(
        self, pos_client, open_shift, product_with_stock
    ):
        eur = _card("100.00", currency="EUR")
        _add_item_to_cart(pos_client, product_with_stock)

        response = pos_client.post(
            SPLIT_URL,
            {
                "payments": [
                    {"method": "gift_card", "amount": "20.00", "gift_card_code": eur.code},
                    {"method": "cash", "amount": "5.00"},
                ]
            },
            format="json",
        )

        assert_pos_error(response, "GIFT_CARD_INVALID", http_status=400)
        eur.refresh_from_db()
        assert eur.current_balance.amount == Decimal("100.00")


class TestReaderMustTakeTheTotal:
    """A terminal card sale is paid only when the reader took its total."""

    def _checkout_after_reader_took(self, pos_client, amount):
        reader = mock.MagicMock()
        reader.capture_payment_intent.return_value = {
            "success": True,
            "status": "succeeded",
            "amount": amount,
            "last4": "4242",
        }
        account = mock.MagicMock(provider_key="test_reader")
        with mock.patch(PROVIDER_LOOKUP, return_value=(reader, account, None)):
            response = pos_client.post(
                TERMINAL_CARD_URL, {"provider_payment_id": "pi_taken"}, format="json"
            )
        data = assert_pos_success(response)
        return data, Order.objects.get(order_number=data["order"]["order_number"])

    def test_reader_that_took_less_leaves_the_sale_partly_paid(
        self, pos_client, open_shift, product_with_stock
    ):
        from pos_app.models import POSPayment

        _add_item_to_cart(pos_client, product_with_stock)

        data, order = self._checkout_after_reader_took(pos_client, "20.00")

        assert order.payment_status == "partially_paid"
        assert order.amount_paid.amount == Decimal("20.00")
        assert order.paid_at is None
        assert POSPayment.objects.get(order=order).amount == Decimal("20.00")
        (warning,) = data["warnings"]
        assert warning["code"] == "READER_AMOUNT_MISMATCH"
        assert "5.00" in order.order_notes.get().note

    def test_reader_that_took_more_pays_the_sale_and_staff_are_told(
        self, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)

        data, order = self._checkout_after_reader_took(pos_client, "30.00")

        assert order.payment_status == "paid"
        assert data["warnings"][0]["code"] == "READER_AMOUNT_MISMATCH"
        assert "Refund" in order.order_notes.get().note

    def test_reader_that_took_the_total_pays_the_sale(
        self, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)

        data, order = self._checkout_after_reader_took(pos_client, "25.00")

        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("25.00"))
        assert "warnings" not in data
        assert not order.order_notes.exists()


class TestSplitReaderLegIsConfirmed:
    """A split payment's card reader leg is confirmed with the provider before the sale."""

    def _reader(self, **answer):
        reader = mock.MagicMock()
        if "raises" in answer:
            reader.capture_payment_intent.side_effect = answer["raises"]
        else:
            reader.capture_payment_intent.return_value = {
                "success": True,
                "status": "succeeded",
                **answer,
            }
        return reader, mock.MagicMock(provider_key="test_reader")

    def _split(self, pos_client, reader, account, card=None):
        payments = [
            {"method": "terminal_card", "amount": "15.00", "provider_payment_id": "pi_leg"},
            {"method": "cash", "amount": "10.00"},
        ]
        if card is not None:
            payments[1] = {"method": "gift_card", "amount": "10.00", "gift_card_code": card.code}
        with mock.patch(PROVIDER_LOOKUP, return_value=(reader, account, None)):
            return pos_client.post(SPLIT_URL, {"payments": payments}, format="json")

    def test_leg_the_reader_took_in_full_pays_the_sale(
        self, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)
        reader, account = self._reader(amount="15.00")

        data = assert_pos_success(self._split(pos_client, reader, account))

        reader.capture_payment_intent.assert_called_once_with("pi_leg")
        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("25.00"))
        assert "warnings" not in data

    def test_leg_the_provider_does_not_confirm_refuses_the_sale(
        self, pos_client, open_shift, product_with_stock
    ):
        card = _card("100.00")
        _add_item_to_cart(pos_client, product_with_stock)
        reader = mock.MagicMock()
        reader.capture_payment_intent.return_value = {"success": False, "status": "canceled"}

        response = self._split(pos_client, reader, mock.MagicMock(provider_key="r"), card=card)

        assert_pos_error(response, "PAYMENT_NOT_CONFIRMED", http_status=400)
        assert not Order.objects.exists()
        card.refresh_from_db()
        assert card.current_balance.amount == Decimal("100.00")
        assert StockItem.objects.get(product=product_with_stock).on_hand == 50

    def test_leg_the_provider_cannot_be_asked_about_refuses_the_sale(
        self, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)
        reader, account = self._reader(raises=ConnectionError("provider unreachable"))

        response = self._split(pos_client, reader, account)

        assert_pos_error(response, "VERIFICATION_ERROR", http_status=500)
        assert not Order.objects.exists()

    def test_leg_that_took_less_leaves_the_sale_partly_paid(
        self, pos_client, open_shift, product_with_stock
    ):
        from pos_app.models import POSPayment

        _add_item_to_cart(pos_client, product_with_stock)
        reader, account = self._reader(amount="12.00")

        data = assert_pos_success(self._split(pos_client, reader, account))

        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert order.payment_status == "partially_paid"
        assert order.amount_paid.amount == Decimal("22.00")
        assert order.paid_at is None
        leg = POSPayment.objects.get(order=order, method="terminal_card")
        assert leg.amount == Decimal("12.00")
        (warning,) = data["warnings"]
        assert warning["code"] == "READER_AMOUNT_MISMATCH"
        note = order.order_notes.get().note
        assert "split payment" in note and "3.00" in note

    def test_leg_that_took_more_pays_the_sale_and_staff_are_told(
        self, pos_client, open_shift, product_with_stock
    ):
        _add_item_to_cart(pos_client, product_with_stock)
        reader, account = self._reader(amount="18.00")

        data = assert_pos_success(self._split(pos_client, reader, account))

        order = Order.objects.get(order_number=data["order"]["order_number"])
        assert order.payment_status == "paid"
        assert data["warnings"][0]["code"] == "READER_AMOUNT_MISMATCH"
        assert "Refund" in order.order_notes.get().note

    def test_manual_reader_is_not_asked(self, pos_client, open_shift, product_with_stock):
        _add_item_to_cart(pos_client, product_with_stock)
        reader = mock.MagicMock()

        with mock.patch(
            PROVIDER_LOOKUP, return_value=(reader, mock.MagicMock(provider_key="manual"), None)
        ):
            response = pos_client.post(
                SPLIT_URL,
                {
                    "payments": [
                        {"method": "terminal_card", "amount": "15.00", "provider_payment_id": "p"},
                        {"method": "cash", "amount": "10.00"},
                    ]
                },
                format="json",
            )

        assert_pos_success(response)
        reader.capture_payment_intent.assert_not_called()
