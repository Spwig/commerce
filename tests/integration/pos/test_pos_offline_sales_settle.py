"""
Sales the till made offline are settled when they are uploaded.

The upload used to write an order paid in full and a gift card payment with the
card's code, and never charged the card. Now each gift card payment is charged
inside the sale's transaction and its lock on local_id, with what the card still has
available. The sale is never refused for it (the goods are gone, and a refused upload
is sent again and again): what a card falls short by is left owing, and staff are
told.

The till may also have sold, offline, a product that is no longer sold in store. The
sale is accepted with a warning for the same reason.
"""

import uuid
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.utils import timezone
from djmoney.money import Money

from catalog.models import GiftCard, GiftCardTransaction
from orders.models import Order
from payment_providers.models import PaymentTransaction
from pos_app.models import POSPayment
from tests.factories import CheckoutSessionFactory, ProductFactory
from tests.helpers import assert_pos_success

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.pos]

URL = "/api/pos/sync/offline-transactions/"
MASK = "••••"


def _card(value, currency="USD", **fields):
    return GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card", status="published"),
        initial_value=Money(Decimal(value), currency),
        recipient_email="recipient@example.test",
        is_active=True,
        **fields,
    )


def _balance(card):
    card.refresh_from_db()
    return card.current_balance.amount


def _sale(product, terminal, cashier, payments, local_id=None, quantity=2, **item):
    """An offline sale of ``quantity`` of ``product``, as the till uploads it."""
    return {
        "local_id": local_id or f"off-{uuid.uuid4().hex[:10]}",
        "terminal_uuid": str(terminal.uuid),
        "cashier_id": cashier.id,
        "items": [
            {
                "product_id": product.id,
                "quantity": quantity,
                "unit_price": str(product.price.amount),
                **item,
            }
        ],
        "payments": payments,
        "created_at": timezone.now().isoformat(),
    }


def _paid_with_card(code, amount, cash=None):
    payments = [{"method": "gift_card", "amount": str(amount), "gift_card_code": code}]
    if cash:
        payments.append({"method": "cash", "amount": str(cash)})
    return payments


@pytest.fixture
def upload(pos_client):
    def _upload(*sales):
        return assert_pos_success(
            pos_client.post(URL, {"transactions": list(sales)}, format="json")
        )

    return _upload


@pytest.fixture
def till(pos_terminal, pos_staff_user, product_with_stock, open_shift):
    """The product (25.00) and a sale-builder for this till and cashier."""

    def sale(payments, **kwargs):
        return _sale(product_with_stock, pos_terminal, pos_staff_user, payments, **kwargs)

    return product_with_stock, sale


class TestOfflineGiftCardIsCharged:
    def test_card_that_covers_the_sale_is_charged(self, till, upload):
        _product, sale = till
        card = _card("60.00")
        txn = sale(_paid_with_card(card.code, "50.00"), local_id="gc-ok-1")

        data = upload(txn)

        assert _balance(card) == Decimal("10.00")
        assert (data["processed"], data["failed"], data["warnings"]) == (1, 0, [])
        order = Order.objects.get(external_id="gc-ok-1", channel="pos")
        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("50.00"))
        assert order.paid_at is not None
        assert "offline_gift_card_owed" not in (order.metadata or {})
        ledger = GiftCardTransaction.objects.get(gift_card=card, transaction_type="redemption")
        assert ledger.order == order
        assert ledger.amount == Money(Decimal("-50.00"), "USD")
        payment = POSPayment.objects.get(order=order)
        assert (payment.amount, payment.gift_card_code) == (Decimal("50.00"), card.code)

    def test_card_typed_in_lower_case_is_found(self, till, upload):
        _product, sale = till
        card = _card("60.00")

        upload(sale(_paid_with_card(card.code.lower(), "50.00"), local_id="gc-lower-1"))

        assert _balance(card) == Decimal("10.00")
        order = Order.objects.get(external_id="gc-lower-1")
        assert order.payment_status == "paid"

    def test_upload_sent_again_does_not_charge_twice(self, till, upload):
        _product, sale = till
        card = _card("120.00")
        txn = sale(_paid_with_card(card.code, "50.00"), local_id="gc-twice-1")

        upload(txn)
        data = upload(txn)

        assert data["processed"] == 1
        assert _balance(card) == Decimal("70.00")
        assert Order.objects.filter(external_id="gc-twice-1").count() == 1
        assert GiftCardTransaction.objects.filter(gift_card=card).count() == 1

    def test_charge_is_undone_when_the_rest_of_the_sale_fails(self, till, upload):
        """Charged inside the sale's own transaction: a sale that fails takes nothing."""
        _product, sale = till
        card = _card("60.00")
        txn = sale(_paid_with_card(card.code, "50.00"), local_id="gc-fail-1")

        with mock.patch.object(POSPayment.objects, "create", side_effect=RuntimeError("disk full")):
            data = upload(txn)

        assert (data["processed"], data["failed"]) == (0, 1)
        assert not Order.objects.filter(external_id="gc-fail-1").exists()
        assert _balance(card) == Decimal("60.00")
        assert not GiftCardTransaction.objects.filter(gift_card=card).exists()


class TestOfflineGiftCardShortfall:
    def test_card_that_falls_short_leaves_the_sale_partly_paid(self, till, upload):
        _product, sale = till
        card = _card("5.00")
        txn = sale(_paid_with_card(card.code, "50.00"), local_id="gc-short-1")

        data = upload(txn)

        assert (data["processed"], data["failed"]) == (1, 0)
        order = Order.objects.get(external_id="gc-short-1")
        assert order.payment_status == "partially_paid"
        assert order.amount_paid.amount == Decimal("5.00")  # total less what is owed
        assert order.paid_at is None
        assert order.metadata["offline_gift_card_owed"] == "45.00"
        assert _balance(card) == Decimal("0.00")
        # The payment records what the card paid, so a refund can't give back more
        assert POSPayment.objects.get(order=order).amount == Decimal("5.00")

        (warning,) = data["warnings"]
        assert warning["local_id"] == "gc-short-1"
        assert warning["order_number"] == order.order_number
        assert warning["code"] == "GIFT_CARD_SHORTFALL"
        assert Decimal(warning["amount_owed"]) == Decimal("45.00")

        note = order.order_notes.get()
        assert note.is_customer_note is False
        assert "45.00" in note.note and "still owed" in note.note
        assert warning["message"] == note.note

    def test_note_and_warning_show_only_the_cards_last_four(self, till, upload):
        _product, sale = till
        card = _card("5.00")

        data = upload(sale(_paid_with_card(card.code, "50.00"), local_id="gc-mask-1"))

        note = Order.objects.get(external_id="gc-mask-1").order_notes.get().note
        (warning,) = data["warnings"]
        for text in (note, warning["message"]):
            assert card.code not in text
            assert MASK + card.code[-4:] in text
        # The payment keeps the code: a refund to the card needs it
        assert POSPayment.objects.get(order__external_id="gc-mask-1").gift_card_code == card.code

    def test_cash_part_of_a_short_sale_still_counts(self, till, upload):
        _product, sale = till
        card = _card("15.00")

        upload(sale(_paid_with_card(card.code, "30.00", cash="20.00"), local_id="gc-cash-1"))

        order = Order.objects.get(external_id="gc-cash-1")
        assert order.payment_status == "partially_paid"
        assert order.amount_paid.amount == Decimal("35.00")  # 20 cash + 15 card
        assert order.metadata["offline_gift_card_owed"] == "15.00"

    def test_value_held_by_a_web_checkout_is_left_on_the_card(self, till, upload):
        from catalog.services.gift_card_tender_service import GiftCardTenderService

        _product, sale = till
        card = _card("100.00")
        hold = GiftCardTenderService.authorize_for_session(
            CheckoutSessionFactory(), card.code, amount=Money(Decimal("90.00"), "USD")
        )

        data = upload(sale(_paid_with_card(card.code, "50.00"), local_id="gc-held-1"))

        assert _balance(card) == Decimal("90.00")
        hold.refresh_from_db()
        assert hold.status == "authorized"
        order = Order.objects.get(external_id="gc-held-1")
        assert (order.payment_status, order.amount_paid.amount) == (
            "partially_paid",
            Decimal("10.00"),
        )
        assert Decimal(data["warnings"][0]["amount_owed"]) == Decimal("40.00")

    @pytest.mark.parametrize("unusable", ["missing", "deactivated", "expired", "other_currency"])
    def test_unusable_card_pays_nothing(self, unusable, till, upload):
        _product, sale = till
        card = _card("500.00", currency="EUR" if unusable == "other_currency" else "USD")
        code = card.code
        if unusable == "missing":
            code = "GC-GONE-GONE-GONE"
        elif unusable == "deactivated":
            GiftCard.objects.filter(pk=card.pk).update(is_active=False)
        elif unusable == "expired":
            # Valid when the sale was made, expired by the time it reached the shop
            GiftCard.objects.filter(pk=card.pk).update(
                expires_at=timezone.now() - timedelta(minutes=1)
            )
        local_id = f"gc-{unusable}-1"

        data = upload(sale(_paid_with_card(code, "49.00", cash="1.00"), local_id=local_id))

        assert data["processed"] == 1
        order = Order.objects.get(external_id=local_id)
        assert (order.payment_status, order.amount_paid.amount) == (
            "partially_paid",
            Decimal("1.00"),
        )
        assert _balance(card) == Decimal("500.00")
        assert not GiftCardTransaction.objects.filter(gift_card=card).exists()
        assert data["warnings"][0]["code"] == "GIFT_CARD_SHORTFALL"
        assert Decimal(data["warnings"][0]["amount_owed"]) == Decimal("49.00")

    def test_sales_without_gift_cards_have_no_warnings(self, till, upload):
        _product, sale = till

        data = upload(sale([{"method": "cash", "amount": "50.00"}], local_id="cash-1"))

        assert data["warnings"] == []
        assert Order.objects.get(external_id="cash-1").payment_status == "paid"
        assert not PaymentTransaction.objects.exists()


class TestOfflineGiftCardCannotBuyAGiftCard:
    def test_gift_card_pays_only_for_the_lines_that_are_not_gift_cards(
        self, pos_terminal, pos_staff_user, product_with_stock, open_shift, upload
    ):
        card = _card("100.00")
        voucher_product = ProductFactory(product_type="gift_card", price=Decimal("20.00"))
        txn = {
            "local_id": "gc-for-gc-1",
            "terminal_uuid": str(pos_terminal.uuid),
            "cashier_id": pos_staff_user.id,
            "items": [
                {"product_id": product_with_stock.id, "quantity": 1, "unit_price": "25.00"},
                {"product_id": voucher_product.id, "quantity": 1, "unit_price": "20.00"},
            ],
            "payments": [{"method": "gift_card", "amount": "45.00", "gift_card_code": card.code}],
            "created_at": timezone.now().isoformat(),
        }

        data = upload(txn)

        assert data["processed"] == 1
        assert _balance(card) == Decimal("75.00")
        order = Order.objects.get(external_id="gc-for-gc-1")
        assert (order.payment_status, order.amount_paid.amount) == (
            "partially_paid",
            Decimal("25.00"),
        )
        # The gift card line itself is also flagged: an offline sale can't issue it
        by_code = {warning["code"]: warning for warning in data["warnings"]}
        assert set(by_code) == {"GIFT_CARD_SHORTFALL", "GIFT_CARD_NOT_ISSUED"}
        warning = by_code["GIFT_CARD_SHORTFALL"]
        assert Decimal(warning["amount_owed"]) == Decimal("20.00")
        assert "can't pay for" in warning["message"]
        assert order.order_notes.filter(note__contains="can't pay for").exists()
        # The card paid only for the other line
        payment = POSPayment.objects.get(order=order)
        assert payment.amount == Decimal("25.00")
        # Partly paid: the gift card it sold is not issued
        assert not GiftCard.objects.filter(order_item__order=order).exists()


class TestOfflineSaleOfProductNoLongerSold:
    @pytest.mark.parametrize(
        "change",
        [{"status": "draft"}, {"sales_channel": "online_only"}, {"is_deleted": True}],
        ids=["unpublished", "online_only", "deleted"],
    )
    def test_sale_is_kept_and_staff_are_told(self, change, till, upload):
        from catalog.models import Product

        product, sale = till
        Product.all_objects.filter(pk=product.pk).update(**change)

        data = upload(sale([{"method": "cash", "amount": "50.00"}], local_id="gone-1"))

        assert (data["processed"], data["failed"]) == (1, 0)
        order = Order.objects.get(external_id="gone-1")
        assert order.payment_status == "paid"
        assert order.items.get().product_id == product.pk
        (warning,) = data["warnings"]
        assert warning["code"] == "PRODUCT_UNAVAILABLE"
        assert warning["local_id"] == "gone-1"
        assert warning["order_number"] == order.order_number
        note = order.order_notes.get()
        assert note.is_customer_note is False
        assert str(product.name) in note.note

    def test_sale_of_a_switched_off_variant_is_kept_and_staff_are_told(
        self, pos_terminal, pos_staff_user, open_shift, upload, warehouse
    ):
        from tests.factories import ProductVariantFactory, StockItemFactory

        product = ProductFactory(product_type="variable", price=Decimal("25.00"))
        variant = ProductVariantFactory(product=product, name="Large", is_active=False)
        StockItemFactory(product=product, variant=variant, warehouse=warehouse, on_hand=5)
        txn = _sale(
            product,
            pos_terminal,
            pos_staff_user,
            [{"method": "cash", "amount": "25.00"}],
            local_id="var-off-1",
            quantity=1,
            variant_id=variant.pk,
        )

        data = upload(txn)

        assert data["processed"] == 1
        (warning,) = data["warnings"]
        assert warning["code"] == "PRODUCT_UNAVAILABLE"
        assert "Large" in warning["message"]

    def test_product_still_sold_in_store_gets_no_warning(self, till, upload):
        from catalog.models import Product

        product, sale = till
        Product.all_objects.filter(pk=product.pk).update(sales_channel="pos_only")

        data = upload(sale([{"method": "cash", "amount": "50.00"}], local_id="pos-only-1"))

        assert data["warnings"] == []
        assert not Order.objects.get(external_id="pos-only-1").order_notes.exists()


# ============================================================
# The same sale uploaded twice at once
# ============================================================


def _wait_until_a_session_waits_for_a_lock(timeout=20.0):
    """Block until another connection to this database is waiting on a lock."""
    import time

    from django.db import connection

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
def test_sale_uploaded_twice_at_once_charges_the_card_once(
    pos_access_token, pos_terminal, pos_staff_user, product_with_stock, open_shift
):
    """The second upload waits for the first, then finds the sale already there."""
    import threading

    from django.db import connection
    from rest_framework.test import APIClient

    from pos_api.views import sync

    card = _card("120.00")
    txn = _sale(
        product_with_stock,
        pos_terminal,
        pos_staff_user,
        _paid_with_card(card.code, "50.00"),
        local_id="gc-race-1",
    )
    real = getattr(sync, "_take_gift_card_payments", None)
    first_charged = threading.Event()
    responses, errors = [], []

    def charge_then_hold_the_sale_open(*args, **kwargs):
        taken = real(*args, **kwargs)
        if not first_charged.is_set():
            first_charged.set()
            assert _wait_until_a_session_waits_for_a_lock()
        return taken

    def upload():
        client = APIClient()
        client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {pos_access_token.token}",
            HTTP_X_TERMINAL_UUID=str(pos_terminal.uuid),
        )
        try:
            responses.append(client.post(URL, {"transactions": [txn]}, format="json").json())
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    with mock.patch.object(
        sync, "_take_gift_card_payments", charge_then_hold_the_sale_open, create=True
    ):
        one = threading.Thread(target=upload)
        one.start()
        first_charged.wait(timeout=20)
        two = threading.Thread(target=upload)
        two.start()
        for thread in (one, two):
            thread.join(timeout=60)

    assert not one.is_alive() and not two.is_alive()
    assert errors == []
    assert [(r["processed"], r["failed"]) for r in responses] == [(1, 0), (1, 0)]
    assert Order.objects.filter(external_id="gc-race-1").count() == 1
    assert _balance(card) == Decimal("70.00")
    assert GiftCardTransaction.objects.filter(gift_card=card).count() == 1
