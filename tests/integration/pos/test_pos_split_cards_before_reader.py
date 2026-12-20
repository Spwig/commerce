"""
A split charges its gift cards before its card reader, and never strands the reader's money.

The gift cards are charged first, then the reader is confirmed. A reader payment that did not
go through gives the gift card money back; a gift card that fails once the reader holds the
money (a web checkout's hold landing after the till's check) leaves the sale part paid.
"""

from decimal import Decimal
from unittest import mock

import pytest
from djmoney.money import Money

from catalog.models import GiftCard
from catalog.services.gift_card_service import GiftCardService
from payment_providers.models import PaymentTransaction
from tests.integration.pos.test_pos_checkout import SPLIT_URL, _add_item_to_cart

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

LOOKUP = "pos_api.views.terminal_provider._get_provider_instance"


def _card(value):
    from tests.factories import ProductFactory

    return GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card", status="published"),
        initial_value=Money(Decimal(value), "USD"),
        is_active=True,
    )


def _web_hold(card, amount):
    PaymentTransaction.objects.create(
        transaction_id=f"gc-auth:web:{card.pk}",
        tender_type=PaymentTransaction.TENDER_GIFT_CARD,
        gift_card=card,
        transaction_type="authorize",
        status="authorized",
        amount=Money(amount, "USD"),
        settlement_amount=Money(amount, "USD"),
        provider_account=None,
    )


def _split(pos_client, card, reader_result):
    reader = mock.MagicMock()
    reader.capture_payment_intent.return_value = reader_result
    account = mock.MagicMock(provider_key="stripe_terminal")
    with mock.patch(LOOKUP, return_value=(reader, account, None)):
        return pos_client.post(
            SPLIT_URL,
            {
                "payments": [
                    {"method": "terminal_card", "amount": "20.00", "provider_payment_id": "pi_x"},
                    {"method": "gift_card", "amount": "5.00", "gift_card_code": card.code},
                ]
            },
            format="json",
        )


def test_reader_not_confirmed_gives_the_gift_card_back(
    pos_client, open_shift, product_with_stock, site_settings
):
    from orders.models import Order

    card = _card("50.00")
    _add_item_to_cart(pos_client, product_with_stock, quantity=1)
    before = Order.objects.count()
    r = _split(pos_client, card, {"success": False, "status": "requires_payment_method"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "PAYMENT_NOT_CONFIRMED", r.content
    assert Order.objects.count() == before
    card.refresh_from_db()
    assert card.current_balance.amount == Decimal("50.00")


def test_without_a_reader_a_card_that_fails_refuses_the_sale(
    pos_client, open_shift, product_with_stock, site_settings
):
    card = _card("5.00")
    _add_item_to_cart(pos_client, product_with_stock, quantity=1)
    real_validate = GiftCardService.validate_card

    def validate_then_hold(code, currency=None):
        result = real_validate(code, currency)
        _web_hold(card, "5.00")
        return result

    with mock.patch.object(GiftCardService, "validate_card", side_effect=validate_then_hold):
        r = pos_client.post(
            SPLIT_URL,
            {
                "payments": [
                    {"method": "cash", "amount": "20.00"},
                    {"method": "gift_card", "amount": "5.00", "gift_card_code": card.code},
                ]
            },
            format="json",
        )
    assert r.status_code == 400 and r.json()["error"]["code"] == "GIFT_CARD_DEDUCT_FAILED", (
        r.content
    )


def test_deduct_balance_lets_a_database_error_through(db):
    from django.db import OperationalError

    card = _card("50.00")
    with mock.patch.object(GiftCard, "redeem", side_effect=OperationalError("lock timeout")):
        with pytest.raises(OperationalError):
            GiftCardService.deduct_balance(card.code, Decimal("5.00"))


class _CloudReader:
    """A cloud reader: it answers check_payment_status, and has no capture_payment_intent."""

    integration_mode = "cloud"

    def __init__(self, answer):
        self.answer = answer

    def check_payment_status(self, transaction_id):
        return self.answer

    def capture_payment_intent(self, payment_intent_id):
        raise NotImplementedError("SDK only")


def _with_cloud_reader(answer):
    account = mock.MagicMock(provider_key="square_terminal")
    return mock.patch(LOOKUP, return_value=(_CloudReader(answer), account, None))


def test_cloud_reader_payment_pays_a_split(
    pos_client, open_shift, product_with_stock, site_settings
):
    from orders.models import Order

    _add_item_to_cart(pos_client, product_with_stock, quantity=1)
    answer = {"success": True, "status": "succeeded", "amount": Decimal("20.00")}
    with _with_cloud_reader(answer):
        response = pos_client.post(
            SPLIT_URL,
            {
                "payments": [
                    {"method": "terminal_card", "amount": "20.00", "provider_payment_id": "txn_1"},
                    {"method": "cash", "amount": "5.00"},
                ]
            },
            format="json",
        )
    assert response.status_code == 200, response.content
    assert Order.objects.latest("created_at").payment_status == "paid"


def test_cloud_reader_payment_pays_a_terminal_card_sale(
    pos_client, open_shift, product_with_stock, site_settings
):
    from orders.models import Order

    _add_item_to_cart(pos_client, product_with_stock, quantity=1)
    answer = {"success": True, "status": "succeeded", "amount": Decimal("25.00")}
    with _with_cloud_reader(answer):
        response = pos_client.post(
            "/api/pos/checkout/terminal-card/", {"provider_payment_id": "txn_2"}, format="json"
        )
    assert response.status_code == 200, response.content
    assert Order.objects.latest("created_at").payment_status == "paid"


def test_cloud_reader_payment_still_pending_is_not_paid(
    pos_client, open_shift, product_with_stock, site_settings
):
    from orders.models import Order

    card = _card("50.00")
    _add_item_to_cart(pos_client, product_with_stock, quantity=1)
    before = Order.objects.count()
    with _with_cloud_reader({"success": True, "status": "pending"}):
        response = pos_client.post(
            SPLIT_URL,
            {
                "payments": [
                    {"method": "terminal_card", "amount": "20.00", "provider_payment_id": "txn_3"},
                    {"method": "gift_card", "amount": "5.00", "gift_card_code": card.code},
                ]
            },
            format="json",
        )
    assert response.json()["error"]["code"] == "PAYMENT_NOT_CONFIRMED", response.content
    assert Order.objects.count() == before
    card.refresh_from_db()
    assert card.current_balance.amount == Decimal("50.00")


def test_web_hold_landing_while_the_reader_collects_leaves_the_sale_part_paid(
    pos_client, open_shift, product_with_stock, site_settings
):
    """The reader may have the money already, so a card that can't pay never refuses the sale."""
    from orders.models import Order
    from pos_app.models import POSPayment

    card = _card("5.00")
    _web_hold(card, "5.00")
    _add_item_to_cart(pos_client, product_with_stock, quantity=1)

    response = _split(
        pos_client, card, {"success": True, "status": "succeeded", "amount": Decimal("20.00")}
    )

    assert response.status_code == 200, response.content
    assert response.json()["warnings"][0]["code"] == "GIFT_CARD_SHORTFALL"
    order = Order.objects.latest("created_at")
    assert (order.payment_status, order.amount_paid.amount) == ("partially_paid", Decimal("20.00"))
    assert POSPayment.objects.get(order=order, method="gift_card").amount == 0
    card.refresh_from_db()
    assert card.current_balance.amount == Decimal("5.00")


def test_gift_card_sale_links_the_charge_and_gives_it_back_when_refused(
    pos_client, open_shift, product_with_stock, site_settings
):
    from catalog.models import GiftCardTransaction
    from orders.models import Order
    from tests.factories import VoucherFactory
    from vouchers.models import VoucherCode

    card = _card("100.00")
    _add_item_to_cart(pos_client, product_with_stock, quantity=1)
    response = pos_client.post(
        "/api/pos/checkout/gift-card/", {"gift_card_code": card.code}, format="json"
    )
    assert response.status_code == 200, response.content
    order = Order.objects.latest("created_at")
    assert (
        GiftCardTransaction.objects.get(gift_card=card, transaction_type="redemption").order
        == order
    )

    # A voucher that turns out used up refuses the next sale after the card was charged
    voucher = VoucherFactory(
        discount_type="percentage", discount_value=Decimal("10.00"), max_uses_total=1
    )
    _add_item_to_cart(pos_client, product_with_stock, quantity=1)
    assert pos_client.post("/api/pos/cart/voucher/", {"code": voucher.code}).status_code == 200
    VoucherCode.objects.filter(pk=voucher.pk).update(current_uses=1)
    card.refresh_from_db()
    balance = card.current_balance.amount
    response = pos_client.post(
        "/api/pos/checkout/gift-card/", {"gift_card_code": card.code}, format="json"
    )
    assert response.json()["error"]["code"] == "VOUCHER_INVALID", response.content
    card.refresh_from_db()
    assert card.current_balance.amount == balance


class TestOnlyAConfirmedReaderExempts:
    """A sale with a reader leg goes through despite its problems only when a reader
    provider confirms the payment. With none, or the manual one, it is checked like a
    manual card sale."""

    def test_unavailable_product_refuses_a_terminal_sale_without_a_reader(
        self, pos_client, open_shift, product_with_stock, site_settings
    ):
        from catalog.models import Product

        _add_item_to_cart(pos_client, product_with_stock, quantity=1)
        Product.all_objects.filter(pk=product_with_stock.pk).update(status="draft")
        with mock.patch(LOOKUP, return_value=(None, None, None)):
            response = pos_client.post(
                "/api/pos/checkout/terminal-card/",
                {"provider_payment_id": "pi_none"},
                format="json",
            )
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "PRODUCT_UNAVAILABLE"

    def test_failing_voucher_refuses_a_split_with_a_manual_reader(
        self, pos_client, open_shift, product_with_stock, site_settings
    ):
        from tests.factories import VoucherFactory
        from vouchers.models import VoucherCode

        voucher = VoucherFactory(
            discount_type="percentage", discount_value=Decimal("10.00"), max_uses_total=1
        )
        _add_item_to_cart(pos_client, product_with_stock, quantity=1)
        assert pos_client.post("/api/pos/cart/voucher/", {"code": voucher.code}).status_code == 200
        VoucherCode.objects.filter(pk=voucher.pk).update(current_uses=1)
        manual = mock.MagicMock(provider_key="manual")
        with mock.patch(LOOKUP, return_value=(mock.MagicMock(), manual, None)):
            response = pos_client.post(
                SPLIT_URL,
                {
                    "payments": [
                        {
                            "method": "terminal_card",
                            "amount": "22.50",
                            "provider_payment_id": "pi_manual",
                        }
                    ]
                },
                format="json",
            )
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "VOUCHER_INVALID"
