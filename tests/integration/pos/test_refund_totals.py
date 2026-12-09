"""
However an order is refunded, nobody gets back more than was paid, and nothing is forgotten.

Unless a test says otherwise, 3 units were bought for $25 each and paid by card. Money can go back
at the till (in cash or to the card), in the merchant app and in the admin.
"""

import itertools
import threading
from datetime import timedelta
from decimal import Decimal
from functools import partial
from unittest.mock import Mock, patch

import pytest
from django.contrib.messages import get_messages
from django.core.cache import cache
from django.db import OperationalError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from djmoney.money import Money

from affiliate.models import Commission
from attribution.models import AttributionSettings
from catalog.models import GiftCard
from core.context_processors import _compute_badges
from loyalty.models import LoyaltyTransaction
from loyalty.services.ledger_service import ledger_service
from orders.models import Order, Refund
from orders.services.refund_totals import (
    RefundInProgress,
    record_paid_elsewhere,
    refund_totals,
    refunding,
)
from orders.services.tender_refund_allocator import RefundAllocationError, TenderRefundAllocator
from payment_providers.models import PaymentTransaction
from payment_providers.services.refund_service import RefundService
from pos_app.models import POSPayment
from pos_app.terminal_providers.stripe_terminal import StripeTerminalProvider
from tests.factories import PaymentProviderAccountFactory, ProductFactory
from tests.integration.pos.test_pos_refund_stock import till  # noqa: F401
from tests.integration.test_affiliate_referrals import _link
from tests.integration.test_order_stock import Staff, _import_job, _numbers, _order, _stock
from tests.integration.test_payment_retry_races import _at_once
from tests.integration.test_r1_loyalty_refunds import _enrol_member

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.pos]

USD = "USD"


class Provider:
    """Pays back money. A key that it knows is not paid again."""

    def __init__(self):
        self.paid = {}
        self.calls = 0
        self.before = self.after = lambda: None

    @property
    def total(self):
        return sum(self.paid.values())

    def refund(self, transaction_id, amount, reason="", metadata=None):
        assert type(amount) is Decimal
        self.calls += 1
        answer = self.before()
        if answer:
            return answer
        self.paid[metadata["refund_id"]] = amount
        return self.after() or {"success": True, "provider_refund_id": f"re_{self.calls}"}

    def refund_payment(self, payment_intent_id, amount=None, idempotency_key=None):
        """The same at a card terminal."""
        return self.refund(payment_intent_id, amount, metadata={"refund_id": idempotency_key})


@pytest.fixture
def provider():
    provider = Provider()
    AttributionSettings.objects.get_or_create(pk=1)
    with patch(
        "payment_providers.models.PaymentProviderAccount.get_provider_instance",
        return_value=provider,
    ):
        yield provider


@pytest.fixture
def stock(warehouse):
    return _stock(warehouse=warehouse)


def _charge(order, amount="75.00", **fields):
    fields = {
        "transaction_type": "charge",
        "status": "completed",
        "tender_type": "gateway",
    } | fields
    if fields["tender_type"] == "gateway":
        fields["provider_account"] = PaymentProviderAccountFactory()
    return PaymentTransaction.objects.create(
        order=order,
        transaction_id=f"t{order.pk}-{amount}-{fields['tender_type']}",
        provider_transaction_id=f"pi_{order.pk}",
        amount=Money(amount, USD),
        settlement_amount=Money(amount, USD),
        **fields,
    )


def _paid_order(stock, **fields):
    fields = {"total_amount": Decimal("75.00"), "amount_paid": Decimal("75.00")} | fields
    return _order((stock, 3), **fields)


@pytest.fixture
def order(stock, provider):
    order = _paid_order(stock)
    _charge(order)
    return order


class Desk:
    """Everywhere an order can be refunded. Each method returns the answer."""

    def __init__(self, till, user):
        self.till, self.staff, self.user = till, Staff(user), user

    def at_till(self, order, units=None, method="cash", **other):
        data = {"refund_type": "full", "refund_method": method, "reason": "damaged"}
        if units:
            items = [{"order_item_id": order.items.first().pk, "quantity": units}]
            data |= {"refund_type": "partial", "items": items}
        return self.till.post(f"/api/pos/orders/{order.pk}/refund/", data | other, format="json")

    def to_card(self, order, units=None, **data):
        charge = order.payment_transactions.get(transaction_type="charge", tender_type="gateway")
        method = f"provider_{charge.provider_account.component.slug}"
        return self.at_till(order, units, method, **data)

    def in_app(self, order, amount=None):
        data = {"amount": amount} if amount else {}
        url = f"/api/admin/orders/{order.order_number}/refund/"
        return self.staff.app.post(url, data, format="json")


@pytest.fixture
def desk(pos_manager_client, manager_open_shift, admin_user):
    return Desk(pos_manager_client, admin_user)


def _cash(order):
    refunds = order.refunds.filter(status="completed", refund_method="cash")
    return sum(refund.total_amount.amount for refund in refunds)


def _a_minute_passes(order):
    order.refunds.update(processed_at=timezone.now() - timedelta(minutes=1))


def _refunded(order):
    order.refresh_from_db()
    return order.amount_refunded.amount, order.payment_status


# --- Nothing is forgotten ---


def test_refund_in_the_app_remembers_cash_from_the_till(order, desk, provider):
    assert desk.at_till(order, units=2).status_code == 200
    assert desk.in_app(order, "25.00").status_code == 200
    assert _refunded(order) == (75, "refunded")
    assert desk.in_app(order, "50.00").status_code == 400
    assert (provider.total, _cash(order)) == (25, 50)


def test_rest_of_an_order_is_what_the_till_has_left(order, desk, provider):
    desk.at_till(order, units=2)
    assert desk.in_app(order, "25.01").status_code == 400
    assert desk.in_app(order).status_code == 200
    assert (provider.total, _refunded(order)) == (25, (75, "refunded"))


STEPS = {
    "cash": lambda desk, order: desk.at_till(order, units=1),
    "card at the till": lambda desk, order: desk.to_card(order, units=1),
    "app 30": lambda desk, order: desk.in_app(order, "30.00"),
    "app rest": lambda desk, order: desk.in_app(order),
}


@pytest.mark.parametrize("names", list(itertools.permutations(STEPS)), ids=" - ".join)
def test_never_more_than_was_paid(order, desk, provider, names):
    """In any order. Each is tried twice."""
    for name in names * 2:
        assert STEPS[name](desk, order).status_code in (200, 400)
        _a_minute_passes(order)
    out = provider.total + _cash(order)
    assert out == 75
    assert _refunded(order) == (75, "refunded")


def test_gift_card_then_card_then_cash(order, desk, provider):
    """$40 by gift card and $35 by card. Cash has no payment that it goes back to."""
    order.payment_transactions.all().delete()
    card = GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card"),
        initial_value=Money(40, USD),
        recipient_email="a@example.com",
        is_active=True,
    )
    GiftCard.objects.filter(pk=card.pk).update(current_balance=0)
    _charge(order, "40.00", transaction_type="capture", tender_type="gift_card", gift_card=card)
    _charge(order, "35.00")
    assert desk.at_till(order, units=1).status_code == 200
    assert desk.in_app(order).status_code == 200
    card.refresh_from_db()
    assert (_cash(order), card.current_balance.amount, provider.total) == (25, 40, 10)
    assert _refunded(order) == (75, "refunded")
    assert desk.in_app(order, "1.00").status_code == 400


def test_amount_without_any_refund_counts(order, desk, provider):
    """In 1.5.7, the merchant app only wrote the amount on the order."""
    Order.objects.filter(pk=order.pk).update(
        amount_refunded=50, payment_status="partially_refunded"
    )
    assert desk.in_app(order, "30.00").status_code == 400
    assert desk.in_app(order, "20.00").status_code == 200
    assert _refunded(order) == (70, "partially_refunded")


def test_total_that_is_too_low_is_corrected(order, desk):
    """Before 1.9.1, a refund in the app forgot the cash."""
    desk.at_till(order, units=2)
    Order.objects.filter(pk=order.pk).update(amount_refunded=0, payment_status="paid")
    assert desk.in_app(order, "30.00").status_code == 400
    assert desk.in_app(order, "20.00").status_code == 200
    assert _refunded(order) == (70, "partially_refunded")


# --- What was paid ---


@pytest.mark.parametrize("status", ["pending", "cancelled"])
@pytest.mark.parametrize("units", [None, 1], ids=["all", "one unit"])
def test_unpaid_order_is_not_refunded(stock, desk, provider, status, units):
    order = _paid_order(stock, amount_paid=0, payment_status="unpaid", status=status)
    _charge(order, transaction_type="authorize", status="authorized")
    answer = desk.at_till(order, units)
    assert (answer.status_code, answer.json()["error"]["code"]) == (400, "NOT_PAID")
    assert not order.refunds.exists()


@pytest.mark.parametrize("imported", [True, False], ids=["imported", "old"])
def test_paid_order_without_an_amount_was_paid_in_full(stock, desk, admin_user, imported):
    job = _import_job(admin_user) if imported else None
    order = _paid_order(stock, amount_paid=0, status="delivered", migration_job=job)
    assert desk.at_till(order, units=3).status_code == 200
    assert desk.at_till(order).status_code == 400
    assert _refunded(order) == (75, "refunded")


def test_partly_captured_payment(order, desk, provider):
    """Only $50 of an authorized $75 were collected."""
    order.payment_transactions.update(transaction_type="authorize", status="authorized")
    Order.objects.filter(pk=order.pk).update(amount_paid=50)
    _charge(order, "50.00", transaction_type="capture")
    order.refresh_from_db()
    assert refund_totals(order).left == 50
    assert desk.in_app(order).status_code == 200
    assert provider.total == 50


# --- The provider pays, and something goes wrong ---

TOO_LONG = {"refund_method_display": "y" * 101, "reason": "y" * 31, "refund_method": "y" * 51}


@pytest.mark.parametrize("field", [*TOO_LONG, "refund_type", "return_to_stock", "items"])
def test_input_is_checked_before_the_provider_pays(order, desk, provider, field):
    value = TOO_LONG.get(field, "nonsense")
    assert desk.to_card(order, units=1, **{field: value}).status_code == 400
    assert (provider.calls, order.refunds.count()) == (0, 0)


def test_till_repeats_a_refund_that_could_not_be_recorded(order, desk, provider, stock):
    """It sends every request again after an error. The provider has paid by then."""
    desk.till.raise_request_exception = False
    refund = partial(desk.to_card, order, units=1, return_to_stock=True)
    with patch("pos_api.views.orders._finish_refund", side_effect=OSError):
        assert refund().status_code == 500
    assert _refunded(order) == (25, "partially_refunded")
    assert refund().status_code == 200
    assert provider.total == 25
    assert [refund.status for refund in order.refunds.all()] == ["completed"]
    assert _refunded(order) == (25, "partially_refunded")


@pytest.mark.parametrize("method", ["cash", "to the card"])
def test_till_repeats_a_refund_whose_answer_was_lost(order, desk, provider, method):
    refund = partial(desk.at_till if method == "cash" else desk.to_card, order, units=1)
    with patch("pos_api.views.orders._serialize_order", side_effect=OSError):
        assert refund().status_code == 200
    assert refund().status_code == 200
    assert order.refunds.count() == 1
    assert _refunded(order) == (25, "partially_refunded")
    _a_minute_passes(order)
    assert refund().status_code == 200
    assert _refunded(order) == (50, "partially_refunded")


ANSWERS = {
    "timeout": {"success": False, "message": "Read timed out"},
    "unknown text": {"success": False, "message": "Zorp"},
    "server error": {"success": False, "message": "?", "error_code": "SERVER_ERROR"},
}


def _crash():
    raise TimeoutError


@pytest.mark.parametrize("answer", [*ANSWERS, "crash"])
@pytest.mark.parametrize("way", ["in_app", "to_card"])
def test_lost_answer_is_not_paid_twice(order, desk, provider, way, answer):
    """The provider has paid, but nobody knows."""
    refund = partial(desk.in_app, order, "25.00") if way == "in_app" else None
    refund = refund or partial(desk.to_card, order, units=1)
    provider.after = (lambda: ANSWERS[answer]) if answer in ANSWERS else _crash
    assert refund().status_code == 409
    order.refresh_from_db()
    assert (refund_totals(order).waiting, refund_totals(order).left) == (25, 50)
    # Nothing else can be refunded before that is clear
    assert desk.in_app(order, "30.00").status_code == 409
    assert desk.at_till(order, units=2).status_code == 409

    provider.after = lambda: None
    assert refund().status_code == 200
    assert provider.total == 25
    assert _refunded(order) == (25, "partially_refunded")
    assert order.refunds.get().status == "completed"


REFUSALS = [
    {"success": False, "message": "Insufficient funds in your Stripe balance"},
    {"success": False, "message": "Charge ch_1 has already been refunded."},
    {"success": False, "message": "PayPal API request failed: 422 Client Error: x for url: y"},
    {"success": False, "message": "x", "error_code": "CURRENCY_UNKNOWN"},
    {"success": True, "status": "FAILED"},
    {"success": True, "status": "cancelled"},
]

# From its sandbox
PAYPAL_REFUSALS = [
    "The refund amount must be less than or equal to the capture amount that has not yet been "
    "refunded.",
    "You are over the time limit to perform a refund on this capture",
    "Cannot initiate a refund as the capture is pending.",
    "You cannot refund this capture",
    "You have exceeded the maximum number of refund attempts for this capture.",
    "You cannot do a refund less than the original capture amount.",
    "Refund must be in the same currency as the capture",
    "Transaction could not complete because payee account is locked or closed.",
    "Payee account is restricted.",
    "The payer account cannot be used for this transaction.",
    "Partial refunds cannot be offered at this time because there is an open case on this "
    "transaction.",
    "This refund can only be processed by the API caller that had 'captured' the transaction.",
    "You do not have permission to access or perform operations on this resource.",
    "Specified resource ID does not exist.",
]
OTHER_REFUSALS = ["Refund rejected", "Refund status: failed", "Refund status: canceled"]
STRIPE_REFUSALS = [
    "Refund amount ($50.00) is greater than unrefunded amount on charge ($15.00)",
    "Charge ch_1 has already been refunded.",
    "Charge ch_1 has been charged back; cannot issue a refund.",
]
NO_REFUSALS = [
    "An internal server error has occurred.",
    "A previous request on this resource is currently in progress. Please wait for some time and "
    "try again.",
    "There is currently another in-progress request using this Idempotent Key (that probably means "
    "you submitted twice, and the other request is still going through)",
    "HTTPSConnectionPool(host='api-m.paypal.com', port=443): Read timed out. (read timeout=30)",
    "503 Server Error: Service Unavailable for url: x",
    "429 Client Error: Too Many Requests for url: x",
]


def test_what_providers_say():
    for text in PAYPAL_REFUSALS + STRIPE_REFUSALS + NO_REFUSALS:
        for prefix in ("", "Refund failed: PayPal API request failed: ", "Request req_1: "):
            answer = {"success": False, "message": prefix + text}
            assert RefundService.is_refusal(answer) == (text not in NO_REFUSALS), answer
    for text in OTHER_REFUSALS:
        assert RefundService.is_refusal({"success": False, "message": text})
    for text in ("Refund failed: Read timed out", "Refund failed: Zorp", ""):
        assert not RefundService.is_refusal({"success": False, "message": text})


@pytest.mark.parametrize("answer", REFUSALS, ids=str)
def test_refused_refund_can_be_made_in_another_way(order, desk, provider, answer):
    provider.before = lambda: answer
    assert desk.to_card(order, units=1).status_code == 400
    assert desk.in_app(order, "25.00").status_code == 400
    assert desk.at_till(order, units=3).status_code == 200
    assert (provider.total, _refunded(order)) == (0, (75, "refunded"))


@pytest.mark.parametrize("answer", REFUSALS[:4], ids=str)
def test_refusal_after_a_lost_answer_is_not_certain(order, desk, provider, answer):
    """ "Already refunded" can mean our own refund, and a busy provider says nothing about it."""
    provider.after = _crash
    desk.in_app(order)
    provider.before = lambda: answer
    assert desk.in_app(order).status_code == 409
    assert desk.at_till(order).status_code == 409


@pytest.mark.parametrize(
    "answer",
    [
        {"message": "There is currently another in progress request using this Idempotent Key"},
        {"message": "Request is being processed", "error_code": "BAD_REQUEST_ERROR"},
        {"message": "Keys for idempotent requests can only be ...", "outcome_unknown": False},
    ],
    ids=str,
)
@pytest.mark.parametrize("first", ["timeout", "in progress"])
def test_request_that_is_still_in_progress(order, desk, provider, answer, first):
    """The till repeats a request while the provider works on the first one."""
    refund = partial(desk.to_card, order, units=1)
    if first == "timeout":
        provider.after = _crash
        assert refund().status_code == 409
    provider.before = lambda: {"success": False} | answer
    assert refund().status_code == 409
    provider.before = provider.after = lambda: None
    assert refund().status_code == 200
    assert (provider.total, len(provider.paid), order.refunds.count()) == (25, 1, 1)
    assert _refunded(order) == (25, "partially_refunded")


@pytest.mark.parametrize(
    "error, unknown",
    [
        ("APIConnectionError", True),
        ("IdempotencyError", True),
        # The library can have sent the request before, and Stripe can have paid that one
        ("RateLimitError", True),
        ("AuthenticationError", True),
        ("InvalidRequestError", False),
    ],
)
def test_errors_of_a_stripe_terminal(error, unknown):
    stripe = Mock()
    stripe.Refund.create.side_effect = type(error, (Exception,), {})("x")
    terminal = StripeTerminalProvider.__new__(StripeTerminalProvider)
    with patch.object(StripeTerminalProvider, "_get_stripe", return_value=stripe):
        answer = terminal.refund_payment("pi_1", idempotency_key="k")
    assert answer["outcome_unknown"] == unknown
    assert stripe.Refund.create.call_args.kwargs["idempotency_key"] == "k"


@pytest.mark.parametrize("reason", ["too old", "no key"])
def test_unclear_refund_is_not_sent_again_if_it_could_be_paid_twice(order, desk, provider, reason):
    provider.after = _crash
    desk.in_app(order)
    waiting = order.payment_transactions.get(transaction_type="refund")
    if reason == "too old":
        waiting.metadata["sent_at"] = (timezone.now() - timedelta(hours=21)).isoformat()
    else:
        waiting.metadata["repeatable"] = False
    waiting.save()
    provider.after = lambda: None
    answer = desk.in_app(order)
    assert answer.status_code == 409
    assert "dashboard" in answer.json()["error"]["message"]
    assert provider.calls == 1


def test_staff_see_what_the_provider_said(order, desk, provider):
    provider.before = lambda: {"success": False, "message": "Zorp is not possible."}
    message = desk.in_app(order).json()["error"]["message"]
    assert "It said: Zorp is not possible. Refund the same amount again" in message


@pytest.mark.parametrize(
    "amount, right",
    [
        *((amount, True) for amount in (Decimal("25.1"), "25.10", 25.1, "USD 25", None, 0, "", {})),
        *((amount, False) for amount in (Decimal("20.00"), "20.00", 20, 2510)),
    ],
    ids=str,
)
def test_amount_that_the_provider_has_paid(order, desk, provider, amount, right):
    """PayPal answers a key that it knows with the first refund, whatever the amount is."""
    provider.after = lambda: {"success": True, "amount": amount}
    assert desk.in_app(order, "25.10").status_code == (200 if right else 409)


def test_same_request_is_repeated(order, desk, provider):
    """Also if staff type another reason. Some providers refuse a key with other content."""
    reasons = []
    refund = provider.refund
    with patch.object(
        provider,
        "refund",
        lambda transaction_id, amount, reason="", metadata=None: (
            reasons.append(reason) or refund(transaction_id, amount, reason, metadata)
        ),
    ):
        url = f"/api/admin/orders/{order.order_number}/refund/"
        provider.after = _crash
        desk.staff.app.post(url, {"reason": "first"}, format="json")
        provider.after = lambda: None
        assert desk.staff.app.post(url, {"reason": "second"}, format="json").status_code == 200
    assert reasons == ["first", "first"]


@pytest.mark.parametrize("slug, repeated", [("razorpay", False), ("revolut", False), ("x", True)])
def test_providers_that_may_not_look_at_the_key(order, desk, provider, slug, repeated):
    component = order.payment_transactions.get().provider_account.component
    type(component).objects.filter(pk=component.pk).update(slug=slug)
    provider.after = _crash
    desk.in_app(order)
    provider.after = lambda: None
    assert desk.in_app(order).status_code == (200 if repeated else 409)
    assert provider.calls == 1 + repeated


ACCOUNT = "payment_providers.models.PaymentProviderAccount.get_provider_instance"


def _repeat_fails(order, desk, provider):
    """The first attempt was paid, but the answer was lost. Return the second one's status."""
    provider.after = _crash
    assert desk.in_app(order, "25.00").status_code == 409
    provider.after = lambda: None
    with patch(ACCOUNT, side_effect=OSError):
        return desk.in_app(order, "25.00").status_code


def test_unclear_refund_stays_open_if_the_account_cannot_be_loaded(order, desk, provider):
    assert _repeat_fails(order, desk, provider) == 409
    assert order.refunds.get().status == "processing"
    assert desk.in_app(order, "25.00").status_code == 200
    assert (provider.total, order.refunds.count()) == (25, 1)


@pytest.mark.parametrize("answer", ["not a dict", None])
def test_nonsense_from_a_provider(order, desk, provider, answer):
    with patch.object(provider, "refund", lambda transaction_id, amount, reason, metadata: answer):
        assert desk.in_app(order).status_code == 409


@pytest.mark.parametrize("error", [OperationalError, ValueError])
def test_order_is_corrected_if_it_could_not_be_updated(order, desk, provider, error):
    """The provider has paid, and then the database or something else fails."""
    with patch("payment_providers.services.refund_service.record_refunded", side_effect=error):
        assert desk.in_app(order).status_code == 200
    order.refresh_from_db()
    assert (order.status, _refunded(order)) == ("refunded", (75, "refunded"))


def test_refund_that_could_not_be_saved_at_all(order, desk, provider):
    desk.staff.app.raise_request_exception = False
    with patch.object(RefundService, "_save_answer", side_effect=OperationalError):
        assert desk.in_app(order).status_code == 409
    assert desk.in_app(order).status_code == 200
    assert (provider.total, _refunded(order)) == (75, (75, "refunded"))


def test_refund_that_was_paid_but_not_finished(order, desk, provider):
    """The process died. The order is refunded by then, and can still be closed."""
    desk.staff.app.raise_request_exception = False
    with patch("orders.services.refund_totals.finish_full_refund", side_effect=OSError):
        assert desk.in_app(order).status_code == 500
    assert desk.in_app(order).status_code == 200
    order.refresh_from_db()
    assert (order.status, provider.total) == ("refunded", 75)
    assert order.refunds.get().status == "completed"


def test_refund_in_the_app_that_the_till_has_started(order, desk, provider):
    """Finish it, and tap twice."""
    provider.after = _crash
    desk.to_card(order, units=1)
    provider.after = lambda: None
    assert [desk.in_app(order, "25.00").status_code for _tap in range(2)] == [200, 409]
    assert provider.total == 25


def test_refund_goes_back_to_each_payment_once(order, desk, provider):
    """It was interrupted after $5 of $40. Nothing is stuck, and the rest is another refund."""
    order.payment_transactions.all().delete()
    first = _charge(order, "45.00")
    _charge(order, "30.00", tender_type="card", provider_account=PaymentProviderAccountFactory())
    refund = Refund.objects.create(
        order=order, reason="damaged", status="processing", total_amount=Money(40, USD)
    )
    RefundService.create_refund(first, Decimal("5.00"), idempotency_key=refund.pk)
    with pytest.raises(RefundAllocationError, match="5.00 was paid back, but not the rest"):
        refund.execute()
    assert (refund.status, provider.total) == ("failed", 5)
    assert desk.in_app(order).status_code == 200
    assert (provider.total, _refunded(order)) == (75, (75, "refunded"))


@pytest.mark.parametrize("what", ["AuditService.log", "AdminOrderDetailSerializer"])
def test_app_does_not_fail_after_the_money_is_out(order, desk, provider, what):
    with patch(f"admin_api.views.orders.{what}", side_effect=OSError):
        assert desk.in_app(order, "25.00").status_code == 200
    assert desk.in_app(order, "25.00").status_code == 409
    assert provider.total == 25
    order.refunds.update(completed_at=timezone.now() - timedelta(minutes=1))
    assert desk.in_app(order, "25.00").status_code == 200
    assert provider.total == 50


def test_provider_has_paid_after_all(order, desk, provider):
    """Staff said no while the provider was still at work."""
    provider.after = _crash
    desk.in_app(order, "25.00")
    waiting = order.payment_transactions.get(transaction_type="refund")
    RefundService.record_answer(waiting, {"success": False}, by_staff=True)
    late = PaymentTransaction.objects.get(pk=waiting.pk)
    assert late.status == "failed"
    RefundService.record_answer(late, {"success": True})
    assert _refunded(order) == (25, "partially_refunded")
    assert "after all" in order.order_notes.get().note


def test_gift_card_is_checked_before_the_provider_pays(order, desk, provider, gift_card):
    order.payment_transactions.all().delete()
    _charge(
        order, "40.00", transaction_type="capture", tender_type="gift_card", gift_card=gift_card
    )
    _charge(order, "35.00")
    GiftCard.objects.filter(pk=gift_card.pk).update(is_active=False)
    for _attempt in range(2):
        assert desk.in_app(order, "50.00").status_code == 400
    assert (provider.calls, _refunded(order)) == (0, (0, "paid"))


@pytest.fixture
def settle(desk):
    def settle(refund, paid, confirmed=True):
        action = "provider_has_paid" if paid else "provider_has_not_paid"
        data = {"action": action, "_selected_action": [refund.pk]}
        if confirmed:
            data["_confirmed"] = "1"
        return desk.staff.admin.post(reverse("admin:orders_refund_changelist"), data)

    return settle


@pytest.mark.parametrize("way", ["in_app", "to_card"])
@pytest.mark.parametrize("paid", [True, False])
def test_staff_settle_an_unclear_refund(order, desk, provider, settle, way, paid):
    provider.after = _crash
    getattr(desk, way)(order)
    refund = order.refunds.get()
    page = settle(refund, paid, confirmed=False)
    assert b"dashboard" in page.content
    assert _compute_badges()["refunds_waiting"] == 1
    refund.refresh_from_db()
    assert refund.status == "processing"

    assert settle(refund, paid).status_code == 302
    refund.refresh_from_db()
    assert refund.status == ("completed" if paid else "failed")
    assert _refunded(order)[0] == (75 if paid else 0)
    assert order.order_notes.get().author == desk.user
    provider.after = lambda: None
    assert desk.in_app(order).status_code == (400 if paid else 200)
    assert _refunded(order) == (75, "refunded")


def test_settled_refund_of_a_till_is_in_the_shift_and_in_the_stock(
    order, desk, provider, settle, stock, manager_open_shift
):
    desk.staff.set_status("button", "shipped", order)
    assert _numbers(stock) == (7, 2)
    provider.after = _crash
    desk.to_card(order, units=2, return_to_stock=True)
    settle(order.refunds.get(), paid=True)
    manager_open_shift.refresh_from_db()
    assert manager_open_shift.total_refunds == 50
    assert _numbers(stock) == (9, 2)
    assert _refunded(order) == (50, "partially_refunded")
    provider.after = lambda: None
    assert desk.in_app(order).status_code == 200
    assert (provider.total, _refunded(order)) == (75, (75, "refunded"))


def test_till_shows_only_refunds_that_were_paid(order, desk, provider):
    provider.before = lambda: REFUSALS[0]
    desk.to_card(order, units=1)
    assert desk.till.get(f"/api/pos/orders/{order.pk}/").json()["order"]["refunds"] == []


# --- At the same moment ---


@pytest.fixture
def busy(order, provider):
    """The provider takes a while. Returns an event that is set when it is asked."""
    asked = threading.Event()

    def wait():
        asked.set()
        threading.Event().wait(1)

    provider.before = wait
    return asked


def _second(busy, refund):
    busy.wait(10)
    return refund()


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("first, second", [("in_app", "to_card"), ("to_card", "in_app")])
def test_two_refunds_by_card(order, desk, provider, busy, first, second):
    answers = _at_once(
        partial(getattr(desk, first), order),
        partial(_second, busy, partial(getattr(desk, second), order)),
    )
    assert [answer.status_code for answer in answers] == [200, 409]
    assert (provider.total, _refunded(order)) == (75, (75, "refunded"))


@pytest.mark.django_db(transaction=True)
def test_refund_in_the_app_that_came_too_late_leaves_nothing(order, desk, provider, busy):
    """Otherwise it would have to be finished before any other refund, and could still be paid."""
    answers = _at_once(
        partial(desk.to_card, order, units=1),
        partial(_second, busy, partial(desk.in_app, order, "30.00")),
    )
    assert [answer.status_code for answer in answers] == [200, 409]
    assert [refund.status for refund in order.refunds.all()] == ["completed"]
    assert desk.in_app(order, "40.00").status_code == 200


@pytest.mark.django_db(transaction=True)
def test_app_is_tapped_twice(order, desk, provider, busy):
    """The second one must not find the refund of the first, or take it away."""
    tap = partial(desk.in_app, order, "25.00")
    answers = _at_once(tap, tap, partial(_second, busy, tap))
    assert sorted(answer.status_code for answer in answers) == [200, 409, 409]
    assert [refund.status for refund in order.refunds.all()] == ["completed"]
    assert (provider.total, _refunded(order)) == (25, (25, "partially_refunded"))


def test_app_creates_nothing_while_someone_else_refunds(order, desk, provider):
    with refunding(order.pk):
        assert desk.in_app(order).status_code == 409
    assert not order.refunds.exists()


@pytest.fixture
def open_refund(order):
    return Refund.objects.create(
        order=order, reason="damaged", status="processing", total_amount=Money(25, USD)
    )


def test_staff_cannot_record_a_refund_while_it_is_paid(order, desk, open_refund):
    url = reverse("admin:orders_refund_change", args=[open_refund.pk])
    with refunding(order.pk):
        assert desk.staff.admin.post(url, _form(order, "25.00")).status_code == 200
        with pytest.raises(RefundInProgress):
            record_paid_elsewhere(open_refund)
    open_refund.refresh_from_db()
    assert open_refund.status == "processing"


def test_provider_is_not_asked_for_a_refund_that_staff_have_paid(order, provider, open_refund):
    """They recorded it after it was read, and the lock was lost."""
    plan = TenderRefundAllocator.plan

    def meanwhile(*args, **kwargs):
        legs = plan(*args, **kwargs)
        cache.clear()
        record_paid_elsewhere(Refund.objects.get(pk=open_refund.pk))
        return legs

    with patch.object(TenderRefundAllocator, "plan", side_effect=meanwhile):
        with pytest.raises(RefundAllocationError):
            open_refund.execute()
    assert (provider.calls, _refunded(order)) == (0, (25, "partially_refunded"))
    open_refund.refresh_from_db()
    assert open_refund.status == "completed"


def test_staff_close_a_refund_that_was_never_sent(order, desk, provider, settle):
    refund = Refund.objects.create(
        order=order, reason="damaged", status="processing", total_amount=Money(75, USD)
    )
    settle(refund, paid=True)
    refund.refresh_from_db()
    assert refund.status == "processing"
    assert settle(refund, paid=False, confirmed=False).status_code == 200
    settle(refund, paid=False)
    refund.refresh_from_db()
    assert (refund.status, provider.calls) == ("failed", 0)


@pytest.mark.django_db(transaction=True)
def test_cash_while_the_app_refunds(order, desk, provider, busy):
    answers = _at_once(
        partial(desk.in_app, order), partial(_second, busy, partial(desk.at_till, order))
    )
    assert [answer.status_code for answer in answers] == [200, 409]
    assert (provider.total, _cash(order), _refunded(order)) == (75, 0, (75, "refunded"))


@pytest.mark.django_db(transaction=True)
def test_app_while_the_till_hands_out_cash(order, desk, provider, till):  # noqa: F811
    """``till`` makes moving stock slow, with the order locked."""
    till(order.items.get().warehouse)
    started = threading.Event()
    record = Refund.tell_customer

    def tell(*args):
        started.set()
        threading.Event().wait(1)
        return record(*args)

    with patch.object(Refund, "tell_customer", tell):
        answers = _at_once(
            partial(desk.at_till, order), partial(_second, started, partial(desk.in_app, order))
        )
    assert answers[0].status_code == 200
    assert answers[1].status_code in (400, 409)
    assert (provider.total, _cash(order), _refunded(order)) == (0, 75, (75, "refunded"))


@pytest.mark.django_db(transaction=True)
def test_two_people_complete_the_same_refund(order, desk, provider, busy):
    refund = Refund.objects.create(
        order=order, reason="damaged", status="processing", total_amount=Money(75, USD)
    )
    url = reverse("admin:orders_refund_changelist")
    data = {"action": "mark_as_completed", "_selected_action": [refund.pk]}
    complete = partial(desk.staff.admin.post, url, data)
    other = Staff(desk.user)
    _at_once(complete, partial(_second, busy, partial(other.admin.post, url, data)))
    refund.refresh_from_db()
    assert (refund.status, provider.total) == ("completed", 75)
    complete()
    refund.refresh_from_db()
    assert (refund.status, provider.total) == ("completed", 75)


# --- What the till says is what happens ---


@pytest.fixture
def sale(stock, pos_terminal, manager_open_shift, provider):
    """Return a function that sells 3 units at the till."""

    def sale(**payment):
        order = _paid_order(stock, channel="pos", pos_terminal=pos_terminal)
        order.items.update(stock_allocated=False, warehouse=None)
        POSPayment.objects.create(order=order, shift=manager_open_shift, amount=75, **payment)
        type(manager_open_shift).objects.update(total_sales=75, total_transactions=1)
        return order

    return sale


@pytest.fixture
def card_terminal(provider):
    with patch(
        "pos_api.views.terminal_provider._get_provider_instance",
        return_value=(provider, None, None),
    ):
        yield


def test_card_that_was_used_on_a_terminal_gets_the_money(sale, desk, provider, card_terminal):
    order = sale(method="terminal_card", provider_payment_id="pi_1")
    assert desk.at_till(order, 1, "terminal_card").status_code == 200
    _a_minute_passes(order)
    assert desk.at_till(order, 2, "terminal_card").status_code == 200
    assert (provider.total, _refunded(order)) == (75, (75, "refunded"))


@pytest.mark.parametrize("lost", [None, 1, 2])
def test_sale_that_was_paid_with_two_cards(
    sale, desk, provider, card_terminal, manager_open_shift, lost
):
    order = sale(method="terminal_card", provider_payment_id="pi_1")
    order.pos_payments.update(amount=40)
    second = {"method": "terminal_card", "provider_payment_id": "pi_2", "amount": 35}
    POSPayment.objects.create(order=order, shift=manager_open_shift, **second)
    provider.after = lambda: _crash() if provider.calls == lost else None
    if lost:
        assert desk.at_till(order, method="terminal_card").status_code == 409
    assert desk.at_till(order, method="terminal_card").status_code == 200
    assert sorted(provider.paid.values()) == [35, 40]
    assert _refunded(order) == (75, "refunded")


@pytest.fixture
def two_cards(sale, card_terminal, manager_open_shift):
    """A sale that was paid with $40 on one card and $35 on another."""
    order = sale(method="terminal_card", provider_payment_id="pi_1")
    order.pos_payments.update(amount=40)
    second = {"method": "terminal_card", "provider_payment_id": "pi_2", "amount": 35}
    POSPayment.objects.create(order=order, shift=manager_open_shift, **second)
    return order


@pytest.mark.parametrize("call", [1, 2])
def test_staff_settle_one_of_two_cards(two_cards, desk, provider, settle, manager_open_shift, call):
    provider.after = lambda: _crash() if provider.calls == call else None
    assert desk.at_till(two_cards, method="terminal_card").status_code == 409
    settle(two_cards.refunds.get(), paid=True)
    assert sorted(provider.paid.values()) == [35, 40]
    assert two_cards.refunds.get().status == "completed"
    assert _refunded(two_cards) == (75, "refunded")
    manager_open_shift.refresh_from_db()
    assert manager_open_shift.total_refunds == 75


def test_one_of_two_cards_refuses(two_cards, desk, provider, stock, manager_open_shift):
    refund = partial(desk.at_till, two_cards, return_to_stock=True)
    provider.before = lambda: REFUSALS[0] if provider.calls == 2 else None
    answer = refund(method="terminal_card")
    assert answer.status_code == 400
    assert _refunded(two_cards)[1] == "partially_refunded"
    first = provider.total
    assert f"{first:.2f} was paid back, but not the rest" in answer.json()["error"]["message"]
    (shown,) = desk.till.get(f"/api/pos/orders/{two_cards.pk}/").json()["order"]["refunds"]
    assert Decimal(shown["total_amount"]) == first
    assert _numbers(stock) == (10, 5)

    with patch("pos_api.views.orders.time.time", return_value=1000) as clock:
        assert refund().status_code == 400  # the cashier is told how much is left
        clock.return_value = 1004
        assert refund().status_code == 200
    assert (first + _cash(two_cards), _refunded(two_cards)) == (75, (75, "refunded"))
    assert _numbers(stock) == (13, 5)
    manager_open_shift.refresh_from_db()
    assert manager_open_shift.total_refunds == 75


def test_till_does_not_ask_for_a_second_refund_by_hand(sale, desk, provider, card_terminal):
    """The card was refunded, but nobody knows. Then the terminal cannot be reached."""
    order = sale(method="terminal_card", provider_payment_id="pi_1")
    provider.after = _crash
    desk.at_till(order, 1, "terminal_card")
    gone = patch(
        "pos_api.views.terminal_provider._get_provider_instance", return_value=(None, None, None)
    )
    with gone:
        answer = desk.at_till(order, 1, "terminal_card")
    assert answer.status_code == 409
    assert "Card (Manual)" not in answer.json()["error"]["message"]
    assert desk.at_till(order, 1, "card").status_code == 409


def test_old_sale_on_a_terminal_without_an_amount(sale, desk, provider, card_terminal):
    order = sale(method="terminal_card", provider_payment_id="pi_1")
    Order.objects.filter(pk=order.pk).update(amount_paid=0)
    assert desk.at_till(order, 1, "terminal_card").status_code == 200
    assert _refunded(order) == (25, "partially_refunded")
    assert desk.at_till(order, 2, "terminal_card").status_code == 200
    assert (provider.total, _refunded(order)) == (75, (75, "refunded"))


def test_refund_on_a_terminal_with_a_lost_answer(sale, desk, provider, card_terminal):
    order = sale(method="terminal_card", provider_payment_id="pi_1")
    provider.after = _crash
    assert desk.at_till(order, 1, "terminal_card").status_code == 409
    provider.after = lambda: None
    assert desk.at_till(order, 1, "terminal_card").status_code == 200
    assert (provider.total, _refunded(order)) == (25, (25, "partially_refunded"))


@pytest.mark.parametrize("payment", [{"method": "cash"}, {"method": "terminal_card"}], ids=str)
def test_till_does_not_claim_a_refund_to_a_card_it_cannot_reach(sale, desk, provider, payment):
    order = sale(**payment)
    assert desk.at_till(order, method="terminal_card").status_code == 400
    assert _refunded(order) == (0, "paid")
    # The cashier refunds it on the terminal, and records that
    assert desk.at_till(order, method="card").status_code == 200


@pytest.fixture
def gift_card():
    card = GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card"),
        initial_value=Money(100, USD),
        recipient_email="a@example.com",
        is_active=True,
    )
    GiftCard.objects.filter(pk=card.pk).update(current_balance=25)
    return card


def test_gift_card_gets_its_money_back(sale, desk, gift_card):
    order = sale(method="gift_card", gift_card_code=f" {gift_card.code.lower()}")
    assert desk.at_till(order, 1, "gift_card").status_code == 200
    _a_minute_passes(order)
    assert desk.at_till(order, 2, "gift_card").status_code == 200
    gift_card.refresh_from_db()
    assert (gift_card.current_balance.amount, _refunded(order)) == (100, (75, "refunded"))


@pytest.mark.parametrize("case", ["paid in cash", "deactivated"])
def test_till_does_not_claim_a_refund_to_a_gift_card(sale, desk, gift_card, case):
    if case == "deactivated":
        GiftCard.objects.filter(pk=gift_card.pk).update(is_active=False)
        order = sale(method="gift_card", gift_card_code=gift_card.code)
    else:
        order = sale(method="cash")
    assert desk.at_till(order, method="gift_card").status_code == 400
    gift_card.refresh_from_db()
    assert (gift_card.current_balance.amount, _refunded(order)) == (25, (0, "paid"))
    assert not order.refunds.filter(status="completed").exists()


def test_voided_sale_is_not_a_refund_as_well(sale, desk, manager_open_shift):
    order = sale(method="cash")
    assert desk.till.post(f"/api/pos/orders/{order.pk}/void/").status_code == 200
    shift = desk.till.get("/api/pos/shifts/current/").json()["shift"]
    assert [Decimal(shift[name]) for name in ("total_sales", "total_refunds", "net_sales")] == [
        0
    ] * 3
    assert _refunded(order) == (75, "refunded")


@pytest.mark.parametrize("method", ["terminal_card", "gift_card"])
def test_sale_is_not_voided_if_the_money_would_stay_here(sale, desk, method):
    order = sale(method=method)
    assert desk.till.post(f"/api/pos/orders/{order.pk}/void/").status_code == 400


def test_app_says_that_a_cash_sale_is_refunded_at_the_till(sale, desk):
    answer = desk.in_app(sale(method="cash"))
    assert answer.status_code == 400
    assert "at the till" in answer.json()["error"]["message"]


# --- In the admin ---


@pytest.mark.parametrize(
    "status, after, numbers", [("processing", "refunded", (10, 2)), ("shipped", "shipped", (7, 2))]
)
def test_refunded_order_is_closed_unless_it_was_shipped(order, stock, desk, status, after, numbers):
    if status == "shipped":
        desk.staff.set_status("button", "shipped", order)
    assert desk.in_app(order).status_code == 200
    order.refresh_from_db()
    assert (order.status, order.payment_status) == (after, "refunded")
    assert _numbers(stock) == numbers


def test_closing_a_refunded_order_undoes_everything_once(order, desk, gift_card):
    """It was paid by gift card, brought a commission and points, and the customer gets an email."""
    order.payment_transactions.all().delete()
    _charge(order, transaction_type="capture", tender_type="gift_card", gift_card=gift_card)
    link = _link()
    commission = Commission.objects.create(
        affiliate=link.affiliate, program=link.program, order=order, amount=5
    )
    earned = ledger_service.create_transaction(
        member=_enrol_member(order.user),
        transaction_type=LoyaltyTransaction.TYPE_EARN,
        points=75,
        description="Order",
        related_object_type="order",
        related_object_id=str(order.pk),
    )
    with (
        patch("affiliate.signals.send_commission_reversed_email") as told_affiliate,
        patch("email_system.signals.send_refund_email") as told_customer,
        patch("email_system.signals._send_refund_notification") as told_again,
    ):
        with TestCase.captureOnCommitCallbacks(execute=True):
            assert desk.in_app(order).status_code == 200
            order.refresh_from_db()
            assert order.status == "refunded"
            desk.staff.set_status("dropdown", "processing", order)
            desk.staff.set_status("dropdown", "refunded", order)
    gift_card.refresh_from_db()
    commission.refresh_from_db()
    assert gift_card.current_balance.amount == 100
    assert commission.status == "rejected"
    assert LoyaltyTransaction.objects.filter(reversal_of=earned).count() == 1
    calls = [told_affiliate.call_count, told_customer.call_count, told_again.call_count]
    assert calls == [1, 1, 0]


@pytest.mark.parametrize("way", ["in_app", "at_till", "to_card"])
@pytest.mark.parametrize("used", [False, True])
def test_gift_card_that_was_bought_is_not_valid_after_the_refund(order, desk, gift_card, way, used):
    balance = 25 if used else 100
    GiftCard.objects.filter(pk=gift_card.pk).update(
        order_item=order.items.get(), current_balance=balance
    )
    assert getattr(desk, way)(order).status_code == 200
    gift_card.refresh_from_db()
    assert (gift_card.is_active, gift_card.current_balance.amount) == (used, balance * used)


def test_staff_are_told_about_a_gift_card_that_was_used(order, desk, gift_card):
    GiftCard.objects.filter(pk=gift_card.pk).update(order_item=order.items.get())
    assert desk.in_app(order).status_code == 200
    assert gift_card.code in order.order_notes.get().note


def test_gift_card_that_is_held_for_another_order_counts_as_used(order, stock, desk, gift_card):
    GiftCard.objects.filter(pk=gift_card.pk).update(
        order_item=order.items.get(), current_balance=100
    )
    other = _paid_order(stock, amount_paid=0)
    hold = {"transaction_type": "authorize", "status": "authorized"}
    _charge(other, tender_type="gift_card", gift_card=gift_card, **hold)
    assert desk.in_app(order).status_code == 200
    gift_card.refresh_from_db()
    assert gift_card.is_active
    # It says "paid", but nothing was collected yet
    assert desk.at_till(other).json()["error"]["code"] == "NOT_PAID"


def test_gift_card_counts_once_if_an_order_is_marked_as_paid(stock, desk, gift_card):
    """$40 are held on a gift card, and the rest came by bank transfer."""
    order = _paid_order(stock, amount_paid=0, payment_status="unpaid")
    GiftCard.objects.filter(pk=gift_card.pk).update(current_balance=100)
    hold = {"transaction_type": "authorize", "status": "authorized"}
    _charge(order, "40.00", tender_type="gift_card", gift_card=gift_card, **hold)
    with TestCase.captureOnCommitCallbacks(execute=True):
        desk.staff.payment("mark_as_paid", order)
    order.refresh_from_db()
    assert (order.amount_paid.amount, order.payment_status) == (75, "paid")
    assert refund_totals(order).left == 75


def test_paid_amount_that_is_too_high(stock, desk):
    order = _paid_order(stock, amount_paid=115)
    assert desk.at_till(order).status_code == 200
    assert desk.at_till(order, method="card").status_code == 400
    assert _refunded(order) == (75, "refunded")


def test_partly_refunded_order_is_still_to_be_sent(order, stock, desk):
    desk.in_app(order, "25.00")
    order.refresh_from_db()
    assert order.status == "processing"
    assert _numbers(stock) == (10, 5)


@pytest.mark.parametrize("action", ["mark_as_paid", "mark_as_unpaid", "mark_payment_pending"])
@pytest.mark.parametrize("place", ["page", "list"])
def test_payment_buttons_leave_refunds_alone(order, desk, action, place):
    desk.at_till(order, units=1)
    before = Order.objects.values().get(pk=order.pk)
    if place == "page":
        url = reverse("admin:orders_order_change", args=[order.pk])
        answer = desk.staff.admin.post(url, {"action": action})
    else:
        data = {"action": action, "_selected_action": [order.pk], "_confirmed": "1"}
        answer = desk.staff.admin.post(reverse("admin:orders_order_changelist"), data)
    assert any("has refunds" in str(message) for message in get_messages(answer.wsgi_request))
    assert Order.objects.values().get(pk=order.pk) == before


def _form(order, amount, status="completed", currency=USD):
    return {
        "order": order.pk,
        "refund_type": "partial",
        "status": status,
        "reason": "damaged",
        "total_amount_0": amount,
        "total_amount_1": currency,
        "shipping_refund_amount_0": "0",
        "shipping_refund_amount_1": USD,
        "tax_refund_amount_0": "0",
        "tax_refund_amount_1": USD,
        "items_json": "[]",
    }


def test_staff_record_a_refund_that_they_have_paid_themselves(order, desk, provider):
    url = reverse("admin:orders_refund_add")
    assert desk.staff.admin.post(url, _form(order, "50.00")).status_code == 302
    assert _refunded(order) == (50, "partially_refunded")
    answer = desk.staff.admin.post(url, _form(order, "30.00"))
    assert (answer.status_code, order.refunds.count()) == (200, 1)
    assert desk.in_app(order).status_code == 200
    assert (provider.total, _refunded(order)) == (25, (75, "refunded"))


@pytest.mark.parametrize("amount, currency", [("-50.00", USD), ("0", USD), ("50.00", "EUR")])
def test_refund_that_staff_cannot_record(order, desk, amount, currency):
    url = reverse("admin:orders_refund_add")
    desk.staff.admin.post(url, _form(order, amount, currency=currency))
    refund = Refund(order=order, reason="damaged", total_amount=Money(amount, currency))
    with pytest.raises(ValueError):
        record_paid_elsewhere(refund)
    assert (_refunded(order), order.refunds.count()) == ((0, "paid"), 0)


def test_refund_is_recorded_once_if_two_people_complete_it(order):
    refund = Refund.objects.create(order=order, reason="damaged", total_amount=Money(25, USD))
    first, second = Refund.objects.get(pk=refund.pk), Refund.objects.get(pk=refund.pk)
    record_paid_elsewhere(first)
    with pytest.raises(ValueError):
        record_paid_elsewhere(second)
    assert _refunded(order) == (25, "partially_refunded")


@pytest.mark.parametrize("field", ["total_amount_0", "status"])
def test_open_refund_cannot_be_edited(order, desk, provider, field):
    provider.after = _crash
    desk.in_app(order, "25.00")
    refund = order.refunds.get()
    url = reverse("admin:orders_refund_change", args=[refund.pk])
    data = _form(order, "25.00", "processing") | {"refund_type": refund.refund_type}
    data |= {"reason": refund.reason, field: "75.00" if field == "total_amount_0" else "failed"}
    assert desk.staff.admin.post(url, data).status_code == 200
    refund.refresh_from_db()
    assert (refund.status, refund.total_amount.amount) == ("processing", 25)


def test_order_says_who_completed_a_refund(order, desk):
    refund = Refund.objects.create(
        order=order, reason="damaged", status="processing", total_amount=Money(75, USD)
    )
    data = {"action": "mark_as_completed", "_selected_action": [refund.pk]}
    desk.staff.admin.post(reverse("admin:orders_refund_changelist"), data)
    assert order.order_notes.get().author == desk.user
