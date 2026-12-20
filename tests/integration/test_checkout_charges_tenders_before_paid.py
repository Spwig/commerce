"""
A web order is paid only once its gift cards and store credit are charged.

An order the gift cards covered in full used to be marked paid on the strength of
its holds, and the cards were charged after the transaction committed. When that
failed, the order stayed paid with a note: gift cards it sold were issued, and
licences and subscriptions started, with nothing taken from the customer's card.
A split order (gift card plus online payment) did the same.

Now:

- Gift cards cover the whole order: they are charged in the transaction that places
  it. A card that refuses refuses the order (no order, stock or voucher use), its
  holds are released and the customer is told why. A database error is raised, not
  taken for a refusal.
- Gift card plus online payment: the provider's status decides the payment. A card
  that refuses leaves the order partly paid with amount_paid the online payment,
  flagged for staff, and its holds released. Paid only when the payment and the
  cards make up the total. A database error rolls the confirmation back.
- Staff mark an order paid: the cards are charged after commit; a refusal leaves
  the order partly paid, a database error keeps the holds for another try.
"""

import uuid
from decimal import Decimal
from unittest import mock

import pytest
from django.db import OperationalError
from djmoney.money import Money

from cart.models import CheckoutSession
from cart.services.checkout_service import CheckoutService
from catalog.models import GiftCard, GiftCardTransaction
from catalog.services.gift_card_tender_service import GiftCardTenderService
from orders.models import Order
from payment_providers.models import PaymentIntent, PaymentTransaction
from payment_providers.services.payment_orchestration_service import (
    PaymentOrchestrationService,
)
from tests.factories import (
    CartFactory,
    CartItemFactory,
    OrderFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    StockItemFactory,
    UserFactory,
    VoucherFactory,
)
from vouchers.models import VoucherUsage

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

GET_PROVIDER = "payment_providers.models.PaymentProviderAccount.get_provider_instance"
REGISTRY = "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider"
# Where each path looks collect_tenders up
ORCHESTRATION_COLLECT = "payment_providers.services.payment_orchestration_service.collect_tenders"
TENDER_HOLDS_COLLECT = "payment_providers.services.tender_holds.collect_tenders"

PAID = {
    "success": True,
    "status": "succeeded",
    "provider_status": "succeeded",
    "requires_action": False,
    "payment_method_type": "card",
    "payment_method_last4": "4242",
    "error": None,
}

BILLING_ADDRESS = {
    "address_type": "billing",
    "name": "Tess Tender",
    "address1": "1 Ledger Way",
    "city": "Beverly Hills",
    "state": "CA",
    "country": "US",
    "postal_code": "90210",
}


# ============================================================
# Helpers
# ============================================================


def _card(value, **fields):
    return GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card", status="published"),
        initial_value=Money(Decimal(value), "USD"),
        recipient_email="recipient@example.test",
        is_active=True,
        **fields,
    )


def _hold(session, value, card_value=None):
    """A gift card holding ``card_value``, with ``value`` of it held for ``session``."""
    card = _card(card_value or value)
    GiftCardTenderService.authorize_for_session(
        session, card.code, amount=Money(Decimal(value), "USD")
    )
    return card


def _balance(card):
    card.refresh_from_db()
    return card.current_balance.amount


def _store_credit_held(session, value):
    """Store credit of ``value`` in the customer's wallet, all of it held for ``session``."""
    from wallet.services import WalletService
    from wallet.tender_service import WalletTenderService

    customer = session.cart.user
    WalletService.credit(customer, Decimal(value), "USD", "manual", "Goodwill credit")
    WalletTenderService.authorize_for_session(
        session, customer, amount=Money(Decimal(value), "USD")
    )


def _freeze_wallet(session):
    from wallet.models import CustomerWallet

    CustomerWallet.objects.filter(customer=session.cart.user).update(is_active=False)


def _live_holds():
    return PaymentTransaction.objects.filter(transaction_type="authorize", status="authorized")


def _captures():
    return PaymentTransaction.objects.filter(transaction_type="capture")


@pytest.fixture
def provider():
    """A payment provider that takes every payment it is asked for."""
    stub = mock.MagicMock()
    stub.capabilities = {"reliable_payment_status": True}
    stub.retrieve_payment_intent.return_value = PAID
    stub.create_payment_intent_for_checkout.side_effect = lambda **kwargs: {
        "success": True,
        "provider_intent_id": f"pi_{uuid.uuid4().hex[:12]}",
        "status": "created",
    }
    with mock.patch(GET_PROVIDER, return_value=stub), mock.patch(REGISTRY):
        yield stub


@pytest.fixture
def store(site_settings, django_site, warehouse, category):
    """A 100.00 product the store tracks stock of, and ships nothing."""
    product = ProductFactory(
        category=category,
        price=Decimal("100.00"),
        requires_shipping=False,
        track_inventory=True,
    )
    stock = StockItemFactory(product=product, warehouse=warehouse, on_hand=10, allocated=0)
    return product, stock


@pytest.fixture
def checkout(store, provider):
    """A checkout for the 100.00 product, and a function that starts its online payment."""
    product, _stock = store
    account = PaymentProviderAccountFactory()
    customer = UserFactory(email=f"buyer-{uuid.uuid4().hex[:6]}@example.test")
    cart = CartFactory(user=customer)
    CartItemFactory(cart=cart, product=product, quantity=1)
    session = CheckoutService.get_or_create_session(cart)
    CheckoutService.set_billing_address(
        session, same_as_shipping=False, address_data=dict(BILLING_ADDRESS)
    )
    session.payment_provider = account
    session.save(update_fields=["payment_provider"])
    session.recalculate_totals()

    def start_payment():
        ok, intent, message = PaymentOrchestrationService.create_payment_intent(
            session, account, "https://shop.example.test/r", "https://shop.example.test/c"
        )
        assert ok, message
        return intent

    return session, start_payment


def _with_voucher(session, amount="10.00"):
    """Put a fixed-amount voucher on the checkout's cart, as the storefront does."""
    voucher = VoucherFactory(fixed=True, discount_value=Decimal(amount))
    applied, message, _discount = session.cart.apply_voucher(voucher.code, session.cart.user)
    assert applied, message
    session.recalculate_totals()
    return voucher


# ============================================================
# Gift cards cover the whole order
# ============================================================


class TestGiftCardsCoverTheWholeOrder:
    def test_cards_are_charged_before_the_transaction_commits(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, _ = checkout
        card = _hold(session, "100.00")

        # The after-commit callbacks are NOT run: the charge has to be in the order's
        # own transaction, not left for afterwards.
        with django_capture_on_commit_callbacks(execute=False):
            ok, message, order = CheckoutService.create_order(session)

        assert ok, message
        assert _balance(card) == Decimal("0.00")
        order.refresh_from_db()
        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("100.00"))
        assert order.amount_paid_base == Decimal("100.00")
        assert _captures().filter(order=order, gift_card=card).count() == 1
        assert not _live_holds().exists()

    def test_after_commit_settlement_finds_nothing_left_to_charge(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, _ = checkout
        card = _hold(session, "100.00")

        with django_capture_on_commit_callbacks(execute=True):
            ok, message, order = CheckoutService.create_order(session)

        assert ok, message
        order.refresh_from_db()
        # Charged once, credited once
        assert order.amount_paid.amount == Decimal("100.00")
        assert _balance(card) == Decimal("0.00")
        assert (
            GiftCardTransaction.objects.filter(
                gift_card=card, transaction_type="redemption"
            ).count()
            == 1
        )

    @pytest.mark.parametrize("problem", ["expired", "deactivated"])
    def test_card_that_cannot_be_charged_refuses_the_order(
        self, problem, checkout, store, django_capture_on_commit_callbacks
    ):
        from datetime import timedelta

        from django.utils import timezone

        session, _ = checkout
        _product, stock = store
        voucher = _with_voucher(session, "10.00")
        card = _hold(session, "90.00")
        if problem == "expired":
            GiftCard.objects.filter(pk=card.pk).update(
                expires_at=timezone.now() - timedelta(minutes=1)
            )
        else:
            GiftCard.objects.filter(pk=card.pk).update(is_active=False)
        orders_before = Order.objects.count()

        with django_capture_on_commit_callbacks(execute=True):
            ok, message, order = CheckoutService.create_order(session)

        assert ok is False
        assert order is None
        # The customer is told why, and that nothing was taken
        assert "could not be charged" in str(message), message
        assert "not placed" in str(message), message
        assert "removed from your checkout" in str(message), message
        if problem == "expired":
            assert "expired" in str(message), message
        # No order, stock or voucher use
        assert Order.objects.count() == orders_before
        stock.refresh_from_db()
        assert (stock.on_hand, stock.allocated) == (10, 0)
        voucher.refresh_from_db()
        assert voucher.current_uses == 0
        assert not VoucherUsage.objects.filter(voucher=voucher).exists()
        # Nothing taken from the card, and its hold released
        assert _balance(card) == Decimal("90.00")
        assert not _captures().exists()
        assert not _live_holds().exists()
        # The checkout is still there, with its cart, for another way to pay
        assert session.pk is not None
        assert CheckoutSession.objects.filter(pk=session.pk).exists()
        assert session.cart.items.count() == 1

    def test_one_card_refusing_takes_nothing_from_the_other(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, _ = checkout
        good = _hold(session, "50.00")
        bad = _hold(session, "50.00")
        GiftCard.objects.filter(pk=bad.pk).update(is_active=False)

        with django_capture_on_commit_callbacks(execute=True):
            ok, _message, order = CheckoutService.create_order(session)

        assert (ok, order) == (False, None)
        assert _balance(good) == Decimal("50.00")
        assert not GiftCardTransaction.objects.filter(transaction_type="redemption").exists()

    def test_the_other_card_is_not_charged_when_it_comes_first(
        self, checkout, django_capture_on_commit_callbacks
    ):
        """Same as above with the cards the other way round: the first is charged, then undone."""
        session, _ = checkout
        bad = _hold(session, "50.00")
        good = _hold(session, "50.00")
        GiftCard.objects.filter(pk=bad.pk).update(is_active=False)

        with django_capture_on_commit_callbacks(execute=True):
            ok, _message, order = CheckoutService.create_order(session)

        assert (ok, order) == (False, None)
        assert _balance(good) == Decimal("50.00")
        assert not GiftCardTransaction.objects.filter(transaction_type="redemption").exists()

    def test_store_credit_that_cannot_be_charged_takes_nothing_from_the_gift_card(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, _ = checkout
        card = _hold(session, "70.00")
        _store_credit_held(session, "30.00")
        _freeze_wallet(session)

        with django_capture_on_commit_callbacks(execute=True):
            ok, message, order = CheckoutService.create_order(session)

        assert (ok, order) == (False, None)
        assert "store credit" in str(message)
        assert _balance(card) == Decimal("70.00")
        assert not _captures().exists()
        assert not _live_holds().exists()

    def test_customer_can_pay_with_another_card_after_a_refusal(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, _ = checkout
        bad = _hold(session, "100.00")
        GiftCard.objects.filter(pk=bad.pk).update(is_active=False)
        with django_capture_on_commit_callbacks(execute=True):
            assert CheckoutService.create_order(session)[0] is False

        good = _hold(session, "100.00")
        with django_capture_on_commit_callbacks(execute=True):
            ok, message, order = CheckoutService.create_order(session)

        assert ok, message
        order.refresh_from_db()
        assert order.payment_status == "paid"
        assert _balance(good) == Decimal("0.00")
        assert _balance(bad) == Decimal("100.00")

    def test_refusal_while_starting_an_online_payment_leaves_the_card_on_the_checkout(
        self, checkout
    ):
        """That caller rolls its own work back on a refusal, so it can't say the card was removed."""
        session, _ = checkout
        card = _hold(session, "100.00")
        GiftCard.objects.filter(pk=card.pk).update(is_active=False)
        orders_before = Order.objects.count()

        ok, intent, message = PaymentOrchestrationService.create_payment_intent(
            session,
            session.payment_provider,
            "https://shop.example.test/r",
            "https://shop.example.test/c",
        )

        assert (ok, intent) == (False, None)
        assert "could not be charged" in str(message), message
        assert "Take it off your checkout" in str(message), message
        assert "removed from your checkout" not in str(message), message
        assert Order.objects.count() == orders_before
        hold = _live_holds().get()
        assert (hold.gift_card_id, hold.checkout_session_id) == (card.pk, session.pk)
        assert _balance(card) == Decimal("100.00")

    def test_database_error_is_raised_not_taken_for_a_refusal(self, checkout):
        session, _ = checkout
        card = _hold(session, "100.00")
        session_id = session.pk
        orders_before = Order.objects.count()

        with mock.patch(
            TENDER_HOLDS_COLLECT, side_effect=OperationalError("deadlock detected"), create=True
        ):
            with pytest.raises(OperationalError):
                CheckoutService.create_order(session)

        assert Order.objects.count() == orders_before
        # The card did not refuse: its hold stays on the checkout
        hold = _live_holds().get()
        assert (hold.gift_card_id, hold.checkout_session_id) == (card.pk, session_id)
        assert _balance(card) == Decimal("100.00")

        # And placing the order again works
        ok, message, order = CheckoutService.create_order(
            CheckoutSession.objects.get(pk=session_id)
        )
        assert ok, message
        order.refresh_from_db()
        assert order.payment_status == "paid"
        assert _balance(card) == Decimal("0.00")


# ============================================================
# Gift card plus an online payment
# ============================================================


def _settle(intent, capture_on_commit, provider_data=PAID):
    with capture_on_commit(execute=True):
        ok, message = PaymentOrchestrationService.handle_payment_success(intent, provider_data)
    assert ok, message
    return Order.objects.get(pk=intent.order_id)


class TestGiftCardWithOnlinePayment:
    def test_card_is_charged_before_the_order_counts_as_paid(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        card = _hold(session, "40.00")
        intent = start_payment()
        assert intent.amount.amount == Decimal("60.00")

        with django_capture_on_commit_callbacks(execute=False):
            ok, message = PaymentOrchestrationService.handle_payment_success(intent, PAID)

        assert ok, message
        order = Order.objects.get(pk=intent.order_id)
        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("100.00"))
        assert order.amount_paid_base == Decimal("100.00")
        assert _balance(card) == Decimal("0.00")
        assert _captures().filter(order=order).count() == 1

    def test_card_that_cannot_be_charged_leaves_the_order_partly_paid(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        card = _hold(session, "40.00")
        intent = start_payment()
        GiftCard.objects.filter(pk=card.pk).update(is_active=False)

        order = _settle(intent, django_capture_on_commit_callbacks)

        assert order.payment_status == "partially_paid"
        assert order.amount_paid.amount == Decimal("60.00")
        assert order.paid_at is None
        assert order.metadata.get("tender_capture_failed") is True
        assert order.metadata.get("tender_capture_error")
        note = order.order_notes.get()
        assert note.is_customer_note is False
        assert "could not be charged" in note.note and "40.00 is still owed" in note.note
        # The online payment is recorded; nothing was taken from the card
        assert (
            PaymentTransaction.objects.filter(order=order, transaction_type="charge").count() == 1
        )
        assert not _captures().exists()
        assert _balance(card) == Decimal("40.00")
        # And its hold is released
        assert not _live_holds().exists()
        intent.refresh_from_db()
        assert intent.status == "succeeded"

    def test_store_credit_that_cannot_be_charged_takes_nothing_from_the_gift_card(
        self, checkout, django_capture_on_commit_callbacks
    ):
        """The gift card is charged first; the refusal after it takes that back too."""
        from wallet.models import CustomerWallet

        session, start_payment = checkout
        card = _hold(session, "30.00")
        _store_credit_held(session, "10.00")
        intent = start_payment()
        assert intent.amount.amount == Decimal("60.00")
        _freeze_wallet(session)

        order = _settle(intent, django_capture_on_commit_callbacks)

        assert (order.payment_status, order.amount_paid.amount) == (
            "partially_paid",
            Decimal("60.00"),
        )
        assert _balance(card) == Decimal("30.00")
        assert not GiftCardTransaction.objects.exists()
        assert not _captures().exists()
        wallet = CustomerWallet.objects.get(customer=session.cart.user)
        assert wallet.available_balance.amount == Decimal("10.00")
        assert not _live_holds().exists()
        assert order.metadata.get("tender_capture_failed") is True

    def test_order_is_not_paid_when_the_cards_take_less_than_the_rest(
        self, checkout, django_capture_on_commit_callbacks
    ):
        """Counted on the holds, the payment covers the order; only what was taken counts."""
        session, start_payment = checkout
        _hold(session, "40.00")
        intent = start_payment()

        with mock.patch(ORCHESTRATION_COLLECT, return_value=[], create=True):
            order = _settle(intent, django_capture_on_commit_callbacks)

        assert order.payment_status == "partially_paid"
        assert order.amount_paid.amount == Decimal("60.00")
        assert order.paid_at is None

    def test_database_error_rolls_the_confirmation_back_so_it_can_be_retried(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        card = _hold(session, "40.00")
        intent = start_payment()

        with mock.patch(
            ORCHESTRATION_COLLECT, side_effect=OperationalError("deadlock detected"), create=True
        ):
            with pytest.raises(OperationalError):
                PaymentOrchestrationService.handle_payment_success(intent, PAID)

        order = Order.objects.get(pk=intent.order_id)
        assert order.payment_status == "unpaid"
        assert PaymentIntent.objects.get(pk=intent.pk).status != "succeeded"
        assert not PaymentTransaction.objects.filter(transaction_type="charge").exists()
        assert _live_holds().count() == 1
        assert _balance(card) == Decimal("40.00")

        # The next check of the payment settles it
        order = _settle(intent, django_capture_on_commit_callbacks)
        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("100.00"))
        assert _balance(card) == Decimal("0.00")

    def test_repeated_webhook_does_not_charge_the_card_twice(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        card = _hold(session, "30.00")
        other = _hold(session, "10.00")
        intent = start_payment()

        first = _settle(intent, django_capture_on_commit_callbacks)
        again = _settle(PaymentIntent.objects.get(pk=intent.pk), django_capture_on_commit_callbacks)

        assert (first.payment_status, again.payment_status) == ("paid", "paid")
        assert again.amount_paid.amount == Decimal("100.00")
        assert (_balance(card), _balance(other)) == (Decimal("0.00"), Decimal("0.00"))
        assert GiftCardTransaction.objects.filter(transaction_type="redemption").count() == 2
        assert _captures().count() == 2
        assert PaymentTransaction.objects.filter(transaction_type="charge").count() == 1

    def test_repeated_webhook_after_a_refusal_changes_nothing(
        self, checkout, django_capture_on_commit_callbacks
    ):
        session, start_payment = checkout
        card = _hold(session, "40.00")
        intent = start_payment()
        GiftCard.objects.filter(pk=card.pk).update(is_active=False)
        _settle(intent, django_capture_on_commit_callbacks)
        GiftCard.objects.filter(pk=card.pk).update(is_active=True)

        order = _settle(PaymentIntent.objects.get(pk=intent.pk), django_capture_on_commit_callbacks)

        assert (order.payment_status, order.amount_paid.amount) == (
            "partially_paid",
            Decimal("60.00"),
        )
        assert _balance(card) == Decimal("40.00")
        assert PaymentTransaction.objects.filter(transaction_type="charge").count() == 1


# ============================================================
# Staff mark an order paid
# ============================================================


def _order_with_hold(card, held="40.00", total="100.00"):
    order = OrderFactory(
        total_amount=Decimal(total), payment_status="unpaid", amount_paid=Decimal("0")
    )
    PaymentTransaction.objects.create(
        transaction_id=f"gc-auth:{uuid.uuid4().hex[:16]}",
        order=order,
        tender_type=PaymentTransaction.TENDER_GIFT_CARD,
        gift_card=card,
        transaction_type="authorize",
        status="authorized",
        amount=Money(held, "USD"),
        settlement_amount=Money(held, "USD"),
        provider_account=None,
    )
    return order


class TestStaffMarkOrderPaid:
    def test_marking_paid_charges_the_held_card(self, django_capture_on_commit_callbacks):
        from orders.services.refund_totals import set_payment_status

        card = _card("40.00")
        order = _order_with_hold(card)

        with django_capture_on_commit_callbacks(execute=True):
            assert set_payment_status(order, "paid")

        order.refresh_from_db()
        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("100.00"))
        assert _balance(card) == Decimal("0.00")

    def test_card_that_cannot_be_charged_leaves_the_order_partly_paid(
        self, django_capture_on_commit_callbacks
    ):
        from orders.services.refund_totals import set_payment_status

        card = _card("40.00")
        order = _order_with_hold(card)
        GiftCard.objects.filter(pk=card.pk).update(is_active=False)

        with django_capture_on_commit_callbacks(execute=True):
            assert set_payment_status(order, "paid")

        order.refresh_from_db()
        assert (order.payment_status, order.amount_paid.amount) == (
            "partially_paid",
            Decimal("60.00"),
        )
        assert order.paid_at is None
        assert order.metadata.get("tender_capture_failed") is True
        note = order.order_notes.get()
        assert note.is_customer_note is False
        assert "could not be charged" in note.note
        assert not _live_holds().exists()
        assert _balance(card) == Decimal("40.00")

    def test_refusal_releases_the_hold_when_the_order_was_paid_in_full_anyway(
        self, django_capture_on_commit_callbacks
    ):
        card = _card("40.00")
        order = _order_with_hold(card)
        GiftCard.objects.filter(pk=card.pk).update(is_active=False)

        # Saved as paid in full by hand: nothing to downgrade, but the hold must go
        order.payment_status = "paid"
        order.amount_paid = Money(Decimal("100.00"), "USD")
        with django_capture_on_commit_callbacks(execute=True):
            order.save()

        assert not _live_holds().exists()
        order.refresh_from_db()
        assert order.payment_status == "paid"
        assert "could not be charged" in order.order_notes.get().note

    def test_database_error_keeps_the_hold_so_marking_paid_again_retries(
        self, django_capture_on_commit_callbacks
    ):
        from orders.services.refund_totals import set_payment_status

        card = _card("40.00")
        order = _order_with_hold(card)

        with mock.patch(
            TENDER_HOLDS_COLLECT, side_effect=OperationalError("deadlock detected"), create=True
        ):
            with django_capture_on_commit_callbacks(execute=True):
                assert set_payment_status(order, "paid")

        order.refresh_from_db()
        assert (order.payment_status, order.amount_paid.amount) == (
            "partially_paid",
            Decimal("60.00"),
        )
        assert _live_holds().count() == 1
        assert "try once more" in order.order_notes.get().note
        assert _balance(card) == Decimal("40.00")

        with django_capture_on_commit_callbacks(execute=True):
            assert set_payment_status(order, "paid")

        order.refresh_from_db()
        assert (order.payment_status, order.amount_paid.amount) == ("paid", Decimal("100.00"))
        assert _balance(card) == Decimal("0.00")
