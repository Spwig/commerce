"""
Checkout-time enforcement of ``VoucherCode.max_uses_per_customer``.

Regression suite for an externally reported bypass. The per-customer limit was
checked only when a code was applied to a cart (``can_be_used_by_customer``),
and that check counts ``VoucherUsage`` rows, which do not exist until an order
is placed. A customer legitimately holds several carts (the regular cart plus
isolated checkout carts, see ``CartService.get_or_create_cart``), so a
once-per-customer code could be applied to two carts and checked out from both.
The commit point (``CheckoutService._process_voucher_usage``, under the voucher
row lock taken inside ``create_order``) re-checked only ``max_uses_total`` and
``is_valid``.

The fix re-counts the customer's usage rows under the same lock, strictly:
every ``VoucherUsage`` row for the voucher and user counts, including usage
left by an earlier, never-paid attempt whose payment intent was canceled. A
locally "canceled" intent is not proof the provider cannot still take the
payment — the cart-change path in payment orchestration never cancels at the
provider, and ``handle_payment_success`` does not refuse a canceled intent — so
excluding those rows let a customer complete the old attempt after checking out
a new one. Releasing an abandoned attempt's usage is planned, not built (see
the skipped test below).

Guests are counted too: ``create_order`` attaches a guest user, matched by
email, to an anonymous cart before the check runs.

``create_order`` does not propagate ``VoucherNoLongerValid``: it rolls its
transaction back and returns ``(False, message, None)``. Only the tests that
call ``_process_voucher_usage`` directly expect the exception.
"""

import threading
import uuid
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.db import connection
from django.utils import timezone
from djmoney.money import Money

from cart.models import CheckoutSession
from cart.services.checkout_service import CheckoutService, VoucherNoLongerValid
from orders.models import Order
from payment_providers.models import PaymentIntent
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
    VoucherFactory,
)
from vouchers.models import VoucherUsage

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.checkout,
    pytest.mark.vouchers,
]

# Placing the order refuses without naming the limit: the reason would tell
# whoever types an email at checkout whether that address used the code
USAGE_LIMIT_TEXT = "can't be used on this order"

# Intent statuses under which the earlier attempt's order can still be paid,
# derived from the model so a status added to PaymentIntent later is covered.
TERMINAL_UNPAID_INTENT_STATUSES = ("canceled", "failed")
LIVE_INTENT_STATUSES = [
    status
    for status, _label in PaymentIntent.STATUS_CHOICES
    if status not in TERMINAL_UNPAID_INTENT_STATUSES
]

BILLING_ADDRESS = {
    "address_type": "billing",
    "name": "Dana Digital",
    "address1": "500 Market St",
    "city": "Beverly Hills",
    "state": "CA",
    "country": "US",
    "postal_code": "90210",
}

# Provider stubs, same seams as tests/integration/test_payment_intent_idempotency.py
REGISTRY = "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider"
GET_PROVIDER = "payment_providers.models.PaymentProviderAccount.get_provider_instance"


# ============================================================
# Fixtures and helpers
# ============================================================


@pytest.fixture
def provider_account(db):
    return PaymentProviderAccountFactory()


@pytest.fixture
def checkout_ready(site_settings, django_site, warehouse, provider_account, digital_product):
    """Store prerequisites for create_order on a digital (no-shipping) cart.

    ``warehouse`` is required even for digital goods: warehouse selection
    raises when no warehouse exists at all.
    """
    return provider_account, digital_product


@pytest.fixture
def tracked_checkout(checkout_ready, category, warehouse):
    """A stock-tracked product that ships nothing, so order placement really
    allocates stock without needing shipping setup. (A ``digital`` product is
    force-untracked and would never allocate.) Returns
    ``(provider_account, product, stock_item)``.
    """
    provider_account, _digital = checkout_ready
    product = ProductFactory(
        name="Tracked No-Ship Item",
        slug="tracked-no-ship-item",
        category=category,
        price=Decimal("20.00"),
        requires_shipping=False,
        track_inventory=True,
    )
    stock = StockItemFactory(product=product, warehouse=warehouse, on_hand=10, allocated=0)
    return provider_account, product, stock


def _cart_with_code(user, product, provider_account, code):
    """A one-item cart for ``user`` with ``code`` applied through
    ``Cart.apply_voucher`` and a checkout session complete enough for
    ``create_order``. Returns ``(cart, session)``.
    """
    cart = CartFactory(user=user)
    CartItemFactory(cart=cart, product=product)

    applied, message, discount = cart.apply_voucher(code, user)
    assert applied, f"apply_voucher refused {code}: {message}"
    assert discount.amount > 0

    session = CheckoutService.get_or_create_session(cart)
    CheckoutService.set_billing_address(
        session, same_as_shipping=False, address_data=dict(BILLING_ADDRESS)
    )
    session.payment_provider = provider_account
    session.save(update_fields=["payment_provider"])
    session.recalculate_totals()
    return cart, session


def _guest_cart_with_code(product, provider_account, code, email):
    """An anonymous cart with ``code`` applied (apply-time has no identity to
    count against, so it passes) and a session carrying the guest's email,
    which create_order uses to attach a guest user. Returns ``(cart, session)``.
    """
    cart = CartFactory(user=None, session_key=f"guest-{uuid.uuid4().hex}")
    CartItemFactory(cart=cart, product=product)

    applied, message, _discount = cart.apply_voucher(code, None)
    assert applied, f"apply_voucher refused {code} for a guest: {message}"

    session = CheckoutService.get_or_create_session(cart)
    CheckoutService.set_billing_address(
        session, same_as_shipping=False, address_data=dict(BILLING_ADDRESS), email=email
    )
    session.payment_provider = provider_account
    session.save(update_fields=["payment_provider"])
    session.recalculate_totals()
    return cart, session


def _usages(voucher, user):
    return VoucherUsage.objects.filter(voucher=voucher, user=user)


def _raise_intent(order, session, provider_account, status):
    """Record a PaymentIntent for ``order`` on ``session`` without a provider."""
    return PaymentIntent.objects.create(
        order=order,
        checkout_session=session,
        provider_account=provider_account,
        provider_intent_id=f"pi_test_{uuid.uuid4().hex[:12]}",
        amount=order.total_amount,
        status=status,
        expires_at=timezone.now() + timedelta(hours=1),
    )


def _set_payment_status(order, payment_status):
    """Set payment_status without firing the Order post_save receivers
    (settlement, gift-card issuance, emails) that a paid transition triggers."""
    Order.objects.filter(pk=order.pk).update(payment_status=payment_status)


def _stub_provider():
    """
    Provider double for create_payment_intent; a distinct id per call.

    It cannot cancel payments. They stay payable until the customer pays.
    """
    provider = mock.MagicMock()
    provider.capabilities = {}
    provider.cancel_payment_intent.return_value = {"success": False, "status": "unsupported"}
    provider.retrieve_payment_intent.return_value = {
        "success": True,
        "status": "requires_payment_method",
    }
    provider.create_payment_intent_for_checkout.side_effect = lambda **kwargs: {
        "success": True,
        "provider_intent_id": f"pi_stub_{uuid.uuid4().hex[:12]}",
        "status": "requires_payment_method",
    }
    return provider


# Ways create_payment_intent can fail AFTER place_order has raised the order.
PROVIDER_FAILURES = [
    "provider_not_registered",
    "provider_init_raises",
    "intent_call_raises",
    "provider_declines",
]


def _provider_patches(failure=None):
    """Patches for one create_payment_intent call: a working stub provider
    when ``failure`` is None, otherwise one that fails in that way."""
    provider = _stub_provider()
    if failure == "intent_call_raises":
        provider.create_payment_intent_for_checkout.side_effect = ConnectionError("PSP timeout")
    elif failure == "provider_declines":
        provider.create_payment_intent_for_checkout.side_effect = None
        provider.create_payment_intent_for_checkout.return_value = {
            "success": False,
            "message": "Gateway unavailable",
        }

    registry = mock.patch(
        REGISTRY, return_value=None if failure == "provider_not_registered" else mock.MagicMock()
    )
    if failure == "provider_init_raises":
        instance = mock.patch(GET_PROVIDER, side_effect=RuntimeError("bad credentials"))
    else:
        instance = mock.patch(GET_PROVIDER, return_value=provider)
    return registry, instance


def _create_intent(session, provider_account, failure=None):
    registry, instance = _provider_patches(failure)
    with registry, instance:
        return PaymentOrchestrationService.create_payment_intent(
            session, provider_account, "http://return", "http://cancel"
        )


def _assert_refused_for_usage_limit(result, voucher):
    ok, message, order = result
    assert ok is False, "a checkout over the per-customer limit was accepted"
    assert order is None
    assert USAGE_LIMIT_TEXT in str(message).lower(), message
    assert voucher.code in str(message)


# ============================================================
# Per-customer limit at the commit point
# ============================================================


class TestPerCustomerLimitAtCheckout:
    def test_second_cart_checkout_of_once_per_customer_code_is_refused(
        self, checkout_ready, customer_user
    ):
        """The reported bypass: apply a once-per-customer code to two carts
        first, then check out both. The second checkout must be refused and
        leave no trace."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(
            code="ONCE-PER-CUSTOMER", max_uses_per_customer=1, max_uses_total=None
        )

        # Both applications pass: no usage has been recorded yet.
        _cart_a, session_a = _cart_with_code(customer_user, product, provider_account, voucher.code)
        cart_b, session_b = _cart_with_code(customer_user, product, provider_account, voucher.code)

        ok_a, message_a, order_a = CheckoutService.create_order(session_a)
        assert ok_a, message_a
        assert order_a.discount_amount.amount > 0, "first order did not carry the voucher"

        result_b = CheckoutService.create_order(session_b)

        _assert_refused_for_usage_limit(result_b, voucher)
        # create_order rolled back: no second order, no second usage row.
        assert Order.objects.filter(user=customer_user).count() == 1
        usages = list(_usages(voucher, customer_user))
        assert len(usages) == 1
        assert usages[0].order_id == order_a.pk
        voucher.refresh_from_db()
        assert voucher.current_uses == 1
        # Nothing on the refused cart was cleared: the customer returns to it.
        assert cart_b.applied_vouchers.filter(voucher=voucher).exists()
        assert cart_b.items.count() == 1
        assert CheckoutSession.objects.filter(pk=session_b.pk).exists()

    def test_refused_cart_checks_out_at_full_price_once_code_is_removed(
        self, checkout_ready, customer_user
    ):
        """A refusal is recoverable: dropping the code lets the same cart and
        session complete, without a discount and without another usage row."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="ONCE-THEN-FULL", max_uses_per_customer=1)
        _cart_a, session_a = _cart_with_code(customer_user, product, provider_account, voucher.code)
        cart_b, session_b = _cart_with_code(customer_user, product, provider_account, voucher.code)

        ok_a, message_a, _order_a = CheckoutService.create_order(session_a)
        assert ok_a, message_a
        _assert_refused_for_usage_limit(CheckoutService.create_order(session_b), voucher)

        assert cart_b.remove_voucher(voucher.code)
        session_b.recalculate_totals()
        ok_b, message_b, order_b = CheckoutService.create_order(session_b)

        assert ok_b, message_b
        assert order_b.discount_amount.amount == Decimal("0")
        assert _usages(voucher, customer_user).count() == 1

    def test_code_allowing_two_uses_per_customer_is_refused_on_third_cart(
        self, checkout_ready, customer_user
    ):
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="TWICE-PER-CUSTOMER", max_uses_per_customer=2)
        sessions = [
            _cart_with_code(customer_user, product, provider_account, voucher.code)[1]
            for _ in range(3)
        ]

        first = CheckoutService.create_order(sessions[0])
        second = CheckoutService.create_order(sessions[1])
        assert first[0], first[1]
        assert second[0], second[1]

        _assert_refused_for_usage_limit(CheckoutService.create_order(sessions[2]), voucher)
        assert Order.objects.filter(user=customer_user).count() == 2
        assert _usages(voucher, customer_user).count() == 2
        voucher.refresh_from_db()
        assert voucher.current_uses == 2

    def test_per_customer_limit_is_counted_separately_for_each_customer(
        self, checkout_ready, customer_user, customer_user_uk
    ):
        """Customer A reaching the limit does not block customer B, and B's
        usage does not stop A's second cart being refused."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="ONCE-EACH", max_uses_per_customer=1)
        _a1, session_a1 = _cart_with_code(customer_user, product, provider_account, voucher.code)
        _a2, session_a2 = _cart_with_code(customer_user, product, provider_account, voucher.code)
        _b1, session_b1 = _cart_with_code(customer_user_uk, product, provider_account, voucher.code)

        ok_a1, message_a1, _order_a1 = CheckoutService.create_order(session_a1)
        assert ok_a1, message_a1

        ok_b1, message_b1, order_b1 = CheckoutService.create_order(session_b1)
        assert ok_b1, message_b1
        assert order_b1.discount_amount.amount > 0

        _assert_refused_for_usage_limit(CheckoutService.create_order(session_a2), voucher)

        assert _usages(voucher, customer_user).count() == 1
        assert _usages(voucher, customer_user_uk).count() == 1
        voucher.refresh_from_db()
        assert voucher.current_uses == 2

    def test_total_use_cap_still_refuses_second_checkout(
        self, checkout_ready, customer_user, customer_user_uk
    ):
        """Control for the pre-existing max_uses_total re-check. Two different
        customers and no per-customer limit, so only the total cap applies."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(
            code="SINGLE-USE-TOTAL", max_uses_total=1, max_uses_per_customer=None
        )
        _a, session_a = _cart_with_code(customer_user, product, provider_account, voucher.code)
        _b, session_b = _cart_with_code(customer_user_uk, product, provider_account, voucher.code)

        ok_a, message_a, _order_a = CheckoutService.create_order(session_a)
        assert ok_a, message_a

        ok_b, message_b, order_b = CheckoutService.create_order(session_b)
        assert ok_b is False
        assert order_b is None
        assert "fully used" in str(message_b).lower(), message_b
        assert Order.objects.filter(user=customer_user_uk).count() == 0
        assert VoucherUsage.objects.filter(voucher=voucher).count() == 1
        voucher.refresh_from_db()
        assert voucher.current_uses == 1

    @pytest.mark.parametrize("unset_limit", [None, 0], ids=["none", "zero"])
    def test_code_without_per_customer_limit_allows_repeat_checkouts(
        self, checkout_ready, customer_user, unset_limit
    ):
        """None and 0 both mean unlimited (the field's help text says
        "0 = unlimited")."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code=f"UNLIMITED-{unset_limit}", max_uses_per_customer=unset_limit)
        sessions = [
            _cart_with_code(customer_user, product, provider_account, voucher.code)[1]
            for _ in range(3)
        ]

        for session in sessions:
            ok, message, order = CheckoutService.create_order(session)
            assert ok, message
            assert order.discount_amount.amount > 0

        assert _usages(voucher, customer_user).count() == 3
        voucher.refresh_from_db()
        assert voucher.current_uses == 3

    def test_usage_row_without_an_order_still_counts(self, checkout_ready, customer_user):
        """Usage rows with no order (imported/migrated history) count toward
        the limit, as they do at apply time. Guards any future filtering on the
        nullable order FK: a NOT IN over a NULL column would silently drop
        these rows."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="IMPORTED-HISTORY", max_uses_per_customer=1)
        _cart, session = _cart_with_code(customer_user, product, provider_account, voucher.code)
        # Recorded after apply, so the apply-time check cannot be what refuses.
        VoucherUsage.objects.create(
            voucher=voucher,
            user=customer_user,
            order=None,
            discount_amount=Money(Decimal("1.00"), "USD"),
            cart_total=Money(Decimal("9.99"), "USD"),
        )

        _assert_refused_for_usage_limit(CheckoutService.create_order(session), voucher)
        assert Order.objects.filter(user=customer_user).count() == 0
        assert _usages(voucher, customer_user).count() == 1

    def test_process_voucher_usage_raises_when_customer_has_reached_limit(
        self, checkout_ready, customer_user
    ):
        """The service seam itself raises; create_order is what converts the
        raise into a refused (False, message, None) result."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="SEAM-ONCE", max_uses_per_customer=1)
        _cart_a, session_a = _cart_with_code(customer_user, product, provider_account, voucher.code)
        cart_b, _session_b = _cart_with_code(customer_user, product, provider_account, voucher.code)
        ok_a, message_a, _order_a = CheckoutService.create_order(session_a)
        assert ok_a, message_a

        pending_order = OrderFactory(user=customer_user)
        with pytest.raises(VoucherNoLongerValid, match=USAGE_LIMIT_TEXT):
            CheckoutService._process_voucher_usage(cart_b, pending_order)

        assert _usages(voucher, customer_user).count() == 1
        assert not VoucherUsage.objects.filter(order=pending_order).exists()
        voucher.refresh_from_db()
        assert voucher.current_uses == 1


# ============================================================
# Guest checkouts
# ============================================================


class TestGuestCheckoutsCountedPerEmail:
    """Apply-time cannot count an anonymous cart, but create_order attaches a
    guest user matched by (case-insensitive) email before the check runs, so
    at checkout a guest is counted per email."""

    @pytest.mark.parametrize(
        "second_email", ["guest@example.com", "Guest@Example.COM"], ids=["same", "case-variant"]
    )
    def test_second_guest_checkout_with_same_email_is_refused(self, checkout_ready, second_email):
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="GUEST-ONCE", max_uses_per_customer=1)
        _cart_a, session_a = _guest_cart_with_code(
            product, provider_account, voucher.code, "guest@example.com"
        )
        cart_b, session_b = _guest_cart_with_code(
            product, provider_account, voucher.code, second_email
        )

        ok_a, message_a, order_a = CheckoutService.create_order(session_a)
        assert ok_a, message_a
        guest = order_a.user
        assert guest.username.startswith("guest_")

        result_b = CheckoutService.create_order(session_b)

        _assert_refused_for_usage_limit(result_b, voucher)
        assert list(Order.objects.filter(user=guest)) == [order_a]
        assert VoucherUsage.objects.filter(voucher=voucher).count() == 1
        assert _usages(voucher, guest).count() == 1
        assert cart_b.applied_vouchers.filter(voucher=voucher).exists()

    def test_guest_checkout_with_different_email_is_counted_separately(self, checkout_ready):
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="GUEST-EACH", max_uses_per_customer=1)
        _cart_a, session_a = _guest_cart_with_code(
            product, provider_account, voucher.code, "first.guest@example.com"
        )
        _cart_b, session_b = _guest_cart_with_code(
            product, provider_account, voucher.code, "second.guest@example.com"
        )

        ok_a, message_a, order_a = CheckoutService.create_order(session_a)
        ok_b, message_b, order_b = CheckoutService.create_order(session_b)

        assert ok_a, message_a
        assert ok_b, message_b
        assert order_a.user_id != order_b.user_id
        assert order_b.discount_amount.amount > 0
        assert _usages(voucher, order_a.user).count() == 1
        assert _usages(voucher, order_b.user).count() == 1


# ============================================================
# Earlier attempts count, whatever became of them
# ============================================================


class TestEarlierAttemptsCountTowardLimit:
    """Payment orchestration records usage when it raises the unpaid order,
    before the customer pays. That usage counts from then on, whether the
    attempt is still payable, abandoned, paid, or from another cart, unless the
    provider confirms that it can no longer be paid. Fail closed: a locally
    canceled intent may still be payable at the provider, and this provider
    cannot close it."""

    @pytest.fixture(autouse=True)
    def provider_that_cannot_cancel(self):
        with mock.patch(GET_PROVIDER, return_value=_stub_provider()):
            yield

    @pytest.mark.parametrize(
        "intent_status,payment_status",
        [
            ("canceled", "unpaid"),
            ("failed", "unpaid"),
            ("failed", "failed"),
            # What cancel_payment_intent / the payment_intent.canceled webhook leave.
            ("canceled", "cancelled"),
        ],
    )
    def test_same_cart_retry_after_abandoned_attempt_is_refused(
        self, checkout_ready, customer_user, intent_status, payment_status
    ):
        provider_account, product = checkout_ready
        voucher = VoucherFactory(
            code=f"RETRY-{intent_status}-{payment_status}", max_uses_per_customer=1
        )
        _cart, session = _cart_with_code(customer_user, product, provider_account, voucher.code)

        ok_a, message_a, order_a = CheckoutService.create_order(session, clear_session=False)
        assert ok_a, message_a
        _raise_intent(order_a, session, provider_account, intent_status)
        _set_payment_status(order_a, payment_status)

        result_b = CheckoutService.create_order(session, clear_session=False)

        _assert_refused_for_usage_limit(result_b, voucher)
        assert list(Order.objects.filter(user=customer_user)) == [order_a]
        assert _usages(voucher, customer_user).count() == 1

    @pytest.mark.parametrize(
        "live_status", [status for status in LIVE_INTENT_STATUSES if status != "succeeded"]
    )
    def test_same_cart_retry_refused_while_earlier_attempt_can_still_be_paid(
        self, checkout_ready, customer_user, live_status
    ):
        """Leaving a card payment open, placing a second order from the same
        cart, then completing the first: the open attempt must still count."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code=f"OPEN-{live_status}", max_uses_per_customer=1)
        _cart, session = _cart_with_code(customer_user, product, provider_account, voucher.code)

        ok_a, message_a, order_a = CheckoutService.create_order(session, clear_session=False)
        assert ok_a, message_a
        _raise_intent(order_a, session, provider_account, live_status)

        result_b = CheckoutService.create_order(session, clear_session=False)

        _assert_refused_for_usage_limit(result_b, voucher)
        assert list(Order.objects.filter(user=customer_user)) == [order_a]
        assert _usages(voucher, customer_user).count() == 1

    def test_attempt_with_one_live_intent_among_canceled_ones_still_counts(
        self, checkout_ready, customer_user
    ):
        """One live intent keeps the attempt payable at the provider."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="MIXED-INTENTS", max_uses_per_customer=1)
        _cart, session = _cart_with_code(customer_user, product, provider_account, voucher.code)

        ok_a, message_a, order_a = CheckoutService.create_order(session, clear_session=False)
        assert ok_a, message_a
        _raise_intent(order_a, session, provider_account, "canceled")
        _raise_intent(order_a, session, provider_account, "requires_action")

        result_b = CheckoutService.create_order(session, clear_session=False)

        _assert_refused_for_usage_limit(result_b, voucher)
        assert _usages(voucher, customer_user).count() == 1

    def test_abandoned_attempt_from_another_cart_still_counts(self, checkout_ready, customer_user):
        """A canceled attempt on the customer's other cart is a use of the
        code here too."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="OTHER-CART-ATTEMPT", max_uses_per_customer=1)
        _cart_x, session_x = _cart_with_code(customer_user, product, provider_account, voucher.code)
        _cart_y, session_y = _cart_with_code(customer_user, product, provider_account, voucher.code)

        ok_y, message_y, order_y = CheckoutService.create_order(session_y, clear_session=False)
        assert ok_y, message_y
        _raise_intent(order_y, session_y, provider_account, "canceled")

        result_x = CheckoutService.create_order(session_x, clear_session=False)

        _assert_refused_for_usage_limit(result_x, voucher)
        assert list(Order.objects.filter(user=customer_user)) == [order_y]
        assert _usages(voucher, customer_user).count() == 1

    @pytest.mark.parametrize(
        "intent_status,payment_status",
        [("succeeded", "paid"), ("canceled", "paid"), ("canceled", "partially_paid")],
        ids=["succeeded-paid", "canceled-intent-paid", "canceled-intent-partially-paid"],
    )
    def test_paid_attempt_from_same_cart_still_counts(
        self, checkout_ready, customer_user, intent_status, payment_status
    ):
        """A paid order always counts, including one settled on an intent
        that had been canceled locally."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(
            code=f"PAID-{intent_status}-{payment_status}", max_uses_per_customer=1
        )
        _cart, session = _cart_with_code(customer_user, product, provider_account, voucher.code)

        ok_a, message_a, order_a = CheckoutService.create_order(session, clear_session=False)
        assert ok_a, message_a
        _raise_intent(order_a, session, provider_account, intent_status)
        _set_payment_status(order_a, payment_status)

        result_b = CheckoutService.create_order(session, clear_session=False)

        _assert_refused_for_usage_limit(result_b, voucher)
        assert _usages(voucher, customer_user).count() == 1


# ============================================================
# Through the real card-payment path (provider stubbed)
# ============================================================


class TestPerCustomerLimitThroughPaymentOrchestration:
    """``create_payment_intent`` raises the unpaid order (via place_order ->
    create_order) before the customer pays: this is where usage is recorded
    on the card path."""

    def test_payment_for_second_cart_is_refused_before_an_intent_is_raised(
        self, checkout_ready, customer_user
    ):
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="CARD-ONCE", max_uses_per_customer=1)
        _cart_a, session_a = _cart_with_code(customer_user, product, provider_account, voucher.code)
        _cart_b, session_b = _cart_with_code(customer_user, product, provider_account, voucher.code)

        with (
            mock.patch(REGISTRY, return_value=mock.MagicMock()),
            mock.patch(GET_PROVIDER, return_value=_stub_provider()),
        ):
            ok_a, intent_a, message_a = PaymentOrchestrationService.create_payment_intent(
                session_a, provider_account, "http://return", "http://cancel"
            )
            ok_b, intent_b, message_b = PaymentOrchestrationService.create_payment_intent(
                session_b, provider_account, "http://return", "http://cancel"
            )

        assert ok_a, message_a
        assert ok_b is False, "second cart got a payment intent for an exhausted code"
        assert intent_b is None
        assert USAGE_LIMIT_TEXT in str(message_b).lower(), message_b
        assert list(Order.objects.filter(user=customer_user)) == [intent_a.order]
        assert not PaymentIntent.objects.filter(checkout_session=session_b).exists()
        assert _usages(voucher, customer_user).count() == 1

    @staticmethod
    def _open_payment_then_edit_cart(customer, product, provider_account, category, code):
        """Open the payment page (order A + usage recorded), go back and add an
        item, then pay again: the cart changed, so orchestration gives up order A
        and tries to raise a fresh one. Returns
        ``(intent_a, (ok_b, intent_b, message_b))``.
        """
        cart, session = _cart_with_code(customer, product, provider_account, code)
        extra = ProductFactory(
            name="Digital Extra",
            slug="digital-extra",
            category=category,
            price=Decimal("4.00"),
            digital=True,
        )
        ok_a, intent_a, message_a = PaymentOrchestrationService.create_payment_intent(
            session, provider_account, "http://return", "http://cancel"
        )
        assert ok_a, message_a

        CartItemFactory(cart=cart, product=extra)
        cart.recalculate_voucher_discounts()

        result_b = PaymentOrchestrationService.create_payment_intent(
            session, provider_account, "http://return", "http://cancel"
        )
        return intent_a, result_b

    def test_edited_cart_payment_is_refused_while_earlier_attempt_holds_the_code(
        self, checkout_ready, customer_user, category
    ):
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="EDIT-AND-RETRY", max_uses_per_customer=1)

        with (
            mock.patch(REGISTRY, return_value=mock.MagicMock()),
            mock.patch(GET_PROVIDER, return_value=_stub_provider()),
        ):
            intent_a, (ok_b, intent_b, message_b) = self._open_payment_then_edit_cart(
                customer_user, product, provider_account, category, voucher.code
            )

        assert ok_b is False, "a second order took a once-per-customer code"
        assert intent_b is None
        assert USAGE_LIMIT_TEXT in str(message_b).lower(), message_b
        assert list(Order.objects.filter(user=customer_user)) == [intent_a.order]
        assert list(PaymentIntent.objects.filter(order__user=customer_user)) == [intent_a]
        assert _usages(voucher, customer_user).count() == 1

    def test_stale_payment_tab_cannot_redeem_the_code_a_second_time(
        self, checkout_ready, customer_user, category
    ):
        """The bypass that ruled out excluding abandoned attempts. This provider
        cannot close the old payment, and handle_payment_success settles even a
        canceled intent, so the old payment tab stays payable. With order B refused
        at checkout, settling the old intent leaves exactly one discounted paid
        order, not two."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="STALE-TAB", max_uses_per_customer=1)
        provider = _stub_provider()

        with (
            mock.patch(REGISTRY, return_value=mock.MagicMock()),
            mock.patch(GET_PROVIDER, return_value=provider),
        ):
            intent_a, (ok_b, _intent_b, message_b) = self._open_payment_then_edit_cart(
                customer_user, product, provider_account, category, voucher.code
            )
            # The customer completes the payment still open in the old tab;
            # the provider's webhook settles it.
            settled, settle_message = PaymentOrchestrationService.handle_payment_success(
                intent_a, {}
            )

        assert ok_b is False, message_b
        assert settled, settle_message
        paid = list(Order.objects.filter(user=customer_user, payment_status="paid"))
        assert paid == [intent_a.order]
        assert paid[0].discount_amount.amount > 0
        assert list(_usages(voucher, customer_user).values_list("order_id", flat=True)) == [
            intent_a.order_id
        ]

    def test_refused_cart_edit_leaves_earlier_payment_attempt_live(
        self, checkout_ready, customer_user, category
    ):
        """The earlier order is given up before placement. When placement is
        then refused, that must be rolled back with it, leaving the earlier
        attempt payable, as it is at the provider."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="EDIT-KEEPS-LIVE", max_uses_per_customer=1)

        with (
            mock.patch(REGISTRY, return_value=mock.MagicMock()),
            mock.patch(GET_PROVIDER, return_value=_stub_provider()),
        ):
            intent_a, (ok_b, _intent_b, message_b) = self._open_payment_then_edit_cart(
                customer_user, product, provider_account, category, voucher.code
            )

        assert ok_b is False, message_b
        intent_a.refresh_from_db()
        assert intent_a.status == "requires_payment_method"
        assert Order.objects.get(pk=intent_a.order_id).payment_status == "unpaid"

    def test_reverting_cart_after_refused_edit_resumes_the_earlier_order(
        self, checkout_ready, customer_user, category
    ):
        """After the refused edit, undoing it brings the totals back in line,
        so payment resumes on order A, which already holds the code's one use."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="EDIT-THEN-REVERT", max_uses_per_customer=1)

        with (
            mock.patch(REGISTRY, return_value=mock.MagicMock()),
            mock.patch(GET_PROVIDER, return_value=_stub_provider()),
        ):
            intent_a, (ok_b, _intent_b, message_b) = self._open_payment_then_edit_cart(
                customer_user, product, provider_account, category, voucher.code
            )
            assert ok_b is False, message_b

            session = intent_a.checkout_session
            session.cart.items.filter(product__slug="digital-extra").delete()
            session.cart.recalculate_voucher_discounts()

            ok_c, intent_c, message_c = PaymentOrchestrationService.create_payment_intent(
                session, provider_account, "http://return", "http://cancel"
            )

        assert ok_c, message_c
        assert intent_c.order_id == intent_a.order_id, "a fresh order was raised"
        assert list(Order.objects.filter(user=customer_user)) == [intent_a.order]
        assert list(_usages(voucher, customer_user).values_list("order_id", flat=True)) == [
            intent_a.order_id
        ]
        voucher.refresh_from_db()
        assert voucher.current_uses == 1

    @pytest.mark.parametrize("failure", PROVIDER_FAILURES)
    def test_provider_failure_after_placement_leaves_no_order_or_voucher_use(
        self, tracked_checkout, customer_user, failure
    ):
        """place_order has already raised the unpaid order, recorded the usage,
        bumped current_uses and allocated stock when the provider step fails.
        All of it must roll back: the customer never got a client secret, and
        an orphaned usage row would refuse every retry for the usage limit."""
        provider_account, product, stock = tracked_checkout
        voucher = VoucherFactory(code=f"PSP-{failure}", max_uses_per_customer=1)
        _cart, session = _cart_with_code(customer_user, product, provider_account, voucher.code)

        ok, intent, message = _create_intent(session, provider_account, failure)

        assert ok is False
        assert intent is None
        assert message
        assert not Order.objects.filter(user=customer_user).exists()
        assert not VoucherUsage.objects.filter(voucher=voucher).exists()
        assert not PaymentIntent.objects.filter(checkout_session=session).exists()
        voucher.refresh_from_db()
        assert voucher.current_uses == 0
        stock.refresh_from_db()
        assert stock.allocated == 0

    @pytest.mark.parametrize("failure", PROVIDER_FAILURES)
    def test_retry_after_provider_failure_redeems_code_exactly_once(
        self, tracked_checkout, customer_user, failure
    ):
        provider_account, product, stock = tracked_checkout
        voucher = VoucherFactory(code=f"PSP-RETRY-{failure}", max_uses_per_customer=1)
        _cart, session = _cart_with_code(customer_user, product, provider_account, voucher.code)

        failed, _intent, failure_message = _create_intent(session, provider_account, failure)
        assert failed is False, failure_message

        ok, intent, message = _create_intent(session, provider_account)

        assert ok, message
        assert list(Order.objects.filter(user=customer_user)) == [intent.order]
        assert intent.order.discount_amount.amount > 0
        assert list(_usages(voucher, customer_user).values_list("order_id", flat=True)) == [
            intent.order_id
        ]
        voucher.refresh_from_db()
        assert voucher.current_uses == 1
        stock.refresh_from_db()
        assert stock.allocated == 1

    def test_abandoned_attempt_releases_its_voucher_usage(
        self, checkout_ready, customer_user, category
    ):
        """Once the attempt is cancelled at the provider, its usage is released
        and the customer can redeem the code on a new order. Paying for the old
        one is refused."""
        provider_account, product = checkout_ready
        voucher = VoucherFactory(code="CLOSED-ATTEMPT", max_uses_per_customer=1, max_uses_total=1)
        provider = _stub_provider()
        provider.cancel_payment_intent.return_value = {"success": True, "status": "canceled"}

        with (
            mock.patch(REGISTRY, return_value=mock.MagicMock()),
            mock.patch(GET_PROVIDER, return_value=provider),
        ):
            intent_a, (ok_b, intent_b, message_b) = self._open_payment_then_edit_cart(
                customer_user, product, provider_account, category, voucher.code
            )
            intent_a.refresh_from_db()
            confirmed, _message = PaymentOrchestrationService.confirm_payment_intent(intent_a)

        assert ok_b, message_b
        assert not confirmed
        provider.confirm_payment_intent.assert_not_called()
        assert Order.objects.get(pk=intent_a.order_id).status == "cancelled"
        assert list(_usages(voucher, customer_user).values_list("order_id", flat=True)) == [
            intent_b.order_id
        ]
        voucher.refresh_from_db()
        assert voucher.current_uses == 1


# ============================================================
# Concurrency
# ============================================================


@pytest.mark.django_db(transaction=True)
def test_concurrent_checkouts_of_two_carts_redeem_once_per_customer_code_once(
    checkout_ready, customer_user
):
    """Two carts of one customer checked out at the same moment: the voucher
    row lock queues the second, which must then see the first's usage row.

    Real commits are needed for the threads to see each other, hence
    ``transaction=True``. A barrier releases both threads together; without it
    the first thread routinely finishes before the second starts.
    """
    provider_account, product = checkout_ready
    voucher = VoucherFactory(code="RACE-ONCE", max_uses_per_customer=1)
    _cart_1, session_1 = _cart_with_code(customer_user, product, provider_account, voucher.code)
    _cart_2, session_2 = _cart_with_code(customer_user, product, provider_account, voucher.code)

    barrier = threading.Barrier(2)
    results = []
    errors = []

    def checkout(session_pk):
        try:
            session = CheckoutSession.objects.select_related("cart__user").get(pk=session_pk)
            barrier.wait(timeout=30)
            ok, message, order = CheckoutService.create_order(session)
            results.append((ok, str(message), order.pk if order else None))
        except Exception as exc:  # noqa: BLE001 — surfaced by the assertion below
            errors.append(exc)
        finally:
            connection.close()

    threads = [
        threading.Thread(target=checkout, args=(session.pk,)) for session in (session_1, session_2)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=120)

    assert not any(thread.is_alive() for thread in threads), "checkout thread hung"
    assert errors == [], errors
    accepted = [result for result in results if result[0]]
    refused = [result for result in results if not result[0]]
    assert len(accepted) == 1, results
    assert len(refused) == 1, results
    assert USAGE_LIMIT_TEXT in refused[0][1].lower(), refused[0][1]
    assert refused[0][2] is None
    assert list(Order.objects.filter(user=customer_user).values_list("pk", flat=True)) == [
        accepted[0][2]
    ]
    assert _usages(voucher, customer_user).count() == 1
    voucher.refresh_from_db()
    assert voucher.current_uses == 1
