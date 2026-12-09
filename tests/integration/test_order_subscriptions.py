"""
A subscription, and a paid membership with it, starts when its order is paid.

Not when the order is placed: anyone can choose a payment method and then not pay. And
whoever records the payment, it starts once.
"""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.utils import timezone

from cart.models import CheckoutSession
from cart.services.cart_service import CartService
from membership.models import Membership, MembershipTier
from orders.models import Order
from orders.services.order_service import OrderService
from payment_providers.models import PaymentIntent
from payment_providers.services.payment_orchestration_service import PaymentOrchestrationService
from subscriptions.models import CustomerSubscription
from subscriptions.order_subscriptions import ORDERED
from tests.factories import (
    OrderFactory,
    PaymentTokenFactory,
    PlanPricingTierFactory,
    ProductFactory,
    ProductVariantFactory,
    SubscriptionPlanFactory,
)
from tests.integration.test_payment_retry import (  # noqa: F401
    FakeProvider,
    Shopper,
    _account_that_cannot_cancel,
    _pay,
    method,
    product,
    providers,
    request_limits,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]


@pytest.fixture
def shopper(customer_user, product, method, django_capture_on_commit_callbacks):  # noqa: F811
    """A signed-in customer. Subscriptions need an account."""
    from tests.integration.test_payment_retry import ADDRESS

    shopper = Shopper(django_capture_on_commit_callbacks, customer_user)
    shopper.add(product)
    shopper.deliver_to(ADDRESS, method)
    return shopper


def _subscribe(user, **options):
    plan = options.pop("plan", None) or SubscriptionPlanFactory()
    product = options.pop("product", None) or ProductFactory(  # noqa: F811
        digital=True, price=Decimal("240.00"), status="published"
    )
    token = PaymentTokenFactory(user=user)
    ok, message, line = CartService.add_item(
        CheckoutSession.objects.get().cart,
        product.pk,
        quantity=1,
        is_subscription=True,
        subscription_plan=plan,
        pricing_tier=PlanPricingTierFactory(plan=plan, annual=True),
        payment_token=token,
        **options,
    )
    assert ok, message
    return line


@pytest.fixture
def membership(shopper, customer_user):
    """A yearly paid membership in the cart."""
    line = _subscribe(customer_user)
    MembershipTier.objects.create(
        name="Gold",
        slug="gold",
        rank=1,
        is_paid=True,
        subscription_plan=line.subscription_plan,
        is_enabled=True,
    )
    return line


def _members():
    active = [m for m in Membership.objects.all() if m.is_active_member]
    assert len(active) == CustomerSubscription.objects.count()
    return len(active)


def _save(order, **changes):
    """What staff do: open the order as it is now, change it and save it."""
    order = Order.objects.get(pk=order.pk)
    for field, value in changes.items():
        setattr(order, field, value)
    order.save()
    return order


def _complete(shopper, account):
    """Choose a provider, and finish the checkout without paying."""
    shopper.post("/api/checkout/payment-method/", {"payment_provider_id": str(account.id)})
    billing = {"same_as_shipping": True, "email": shopper.email}
    shopper.post("/api/checkout/billing-address/", billing)
    shopper.post("/api/checkout/complete/")
    return Order.objects.get()


@pytest.fixture
def bank_transfer(shopper, providers):  # noqa: F811
    class Offline(FakeProvider):
        def create_payment_intent_for_checkout(self, amount, **kwargs):
            return {"success": True, "provider_intent_id": "", "status": "created"}

    accounts, fakes = providers
    fakes[accounts[0].pk] = Offline()
    return lambda: shopper.start_payment(accounts[0]).order


def test_starts_with_the_online_payment(shopper, providers, membership):  # noqa: F811
    intent = shopper.start_payment(providers[0][0])
    assert _members() == 0
    shopper.confirm(intent, "good")
    assert _members() == 1
    _save(intent.order, notes="saved again")
    assert _members() == 1


class TestOrdersPlacedWithoutPaying:
    @pytest.fixture(params=["complete", "bank transfer"])
    def order(self, request, shopper, providers, membership):  # noqa: F811
        if request.param == "complete":
            return _complete(shopper, providers[0][0])
        return request.getfixturevalue("bank_transfer")()

    def test_nothing_starts(self, order):
        assert (order.payment_status, _members()) == ("unpaid", 0)

    def test_starts_when_staff_record_the_payment(self, order):
        _save(order, payment_status="paid")
        assert _members() == 1

    def test_nothing_is_left_after_the_order_was_cancelled(self, order, customer_user):
        assert OrderService.cancel_order(order, customer_user)[0]
        _save(order, notes="saved again")
        assert _members() == 0


def test_starts_with_a_gift_card_that_covers_everything(shopper, membership):
    from tests.integration.test_checkout_session_tenders import _card

    card = _card(ProductFactory(product_type="gift_card", status="published"), "500.00")
    shopper.post("/api/checkout/tenders/gift-card/", {"code": card.code})
    billing = {"same_as_shipping": True, "email": shopper.email}
    shopper.post("/api/checkout/billing-address/", billing)
    shopper.post("/api/checkout/complete/")
    assert (Order.objects.get().payment_status, _members()) == ("paid", 1)


class TestCancelledOrderThatGetsPaid:
    @pytest.fixture
    def order(self, shopper, providers, membership):  # noqa: F811
        accounts, fakes = providers
        _account_that_cannot_cancel(fakes, accounts, "square")
        intent = shopper.start_payment(accounts[0])
        assert OrderService.cancel_by_staff(intent.order)
        fakes[accounts[0].pk].pay_in_browser(intent.provider_intent_id)
        with shopper.run_on_commit(execute=True):
            shopper.client.get(f"/api/payments/intents/{intent.pk}/")
        order = Order.objects.get()
        assert (order.status, order.payment_status) == ("cancelled", "paid")
        return order

    def test_nothing_starts(self, order):
        _save(order, notes="saved again")
        assert _members() == 0

    def test_starts_once_if_staff_reinstate_the_order(self, order):
        _save(order, status="pending")
        _save(order, status="processing")
        assert _members() == 1

    def test_nothing_starts_after_a_refund(self, order):
        _save(order, payment_status="refunded")
        _save(order, status="pending")
        assert _members() == 0


def test_refunded_order_starts_nothing_new(shopper, providers, membership):  # noqa: F811
    order = _pay(shopper, providers[0][0]).order
    CustomerSubscription.objects.all().delete()  # ended, and cleaned up by staff
    for changes in ({"payment_status": "refunded"}, {"payment_status": "paid"}):
        _save(order, **changes)
    assert not CustomerSubscription.objects.exists()


class TestOrdersFromBeforeTheUpdate:
    """They have no note about their subscriptions."""

    def test_paid_order_starts_nothing_when_it_is_saved(self, shopper, providers, membership):  # noqa: F811
        order = _pay(shopper, providers[0][0]).order
        metadata = {k: v for k, v in Order.objects.get().metadata.items() if k != ORDERED}
        for _ in range(2):
            order = _save(order, metadata=metadata)
        assert _members() == 1

    @pytest.mark.parametrize("status", ["delivered", "pending"])
    def test_imported_order(self, status):
        order = OrderFactory(status=status, payment_status="unpaid")
        _save(order, payment_status="paid")
        assert not CustomerSubscription.objects.exists()

    def test_open_payment_still_starts_its_subscription(self, shopper, providers, membership):  # noqa: F811
        """The cart is still there, as it was then."""
        intent = shopper.start_payment(providers[0][0])
        Order.objects.update(metadata={})
        intent.metadata.pop("contents")
        intent.save()
        shopper.confirm(intent, "good")
        assert _members() == 1


class TestSeveralSubscriptions:
    def test_one_that_cannot_start_does_not_stop_the_other(
        self,
        shopper,
        providers,  # noqa: F811
        customer_user,
    ):
        """The customer deletes the saved card before the bank debit arrives."""
        accounts, fakes = providers
        lines = [_subscribe(customer_user) for _ in range(2)]
        intent = shopper.start_payment(accounts[0])
        payment = fakes[accounts[0].pk].payments[intent.provider_intent_id]
        for status in ("processing", "succeeded"):
            payment["status"] = status
            if status == "succeeded":
                lines[0].payment_token.delete()
            with shopper.run_on_commit(execute=True):
                shopper.client.get(f"/api/payments/intents/{intent.pk}/")
        order = Order.objects.get()
        assert order.payment_status == "paid"
        assert [s.product for s in CustomerSubscription.objects.all()] == [lines[1].product]
        note = order.order_notes.get().note
        assert lines[0].product.name in note and "saved payment method is gone" in note
        _save(order, notes="saved again")
        assert order.order_notes.count() == 1

    def test_unexpected_error_is_noted_and_the_order_stays_paid(
        self,
        shopper,
        providers,  # noqa: F811
        membership,
    ):
        with mock.patch(
            "subscriptions.manager.SubscriptionManager.create_subscription",
            side_effect=ValueError("secret detail"),
        ):
            order = _pay(shopper, providers[0][0]).order
        order.refresh_from_db()
        assert order.payment_status == "paid"
        note = order.order_notes.get().note
        assert "could not be started" in note and "secret detail" not in note

    def test_two_sizes_on_the_same_plan(self, shopper, providers, customer_user):  # noqa: F811
        plan = SubscriptionPlanFactory()
        box = ProductFactory(digital=True, price=Decimal("30.00"), status="published")
        sizes = [ProductVariantFactory(product=box, name=name) for name in ("S", "L")]
        for size in sizes:
            _subscribe(customer_user, plan=plan, product=box, variant_id=size.pk)
        _pay(shopper, providers[0][0])
        started = CustomerSubscription.objects.values_list("variant", flat=True)
        assert sorted(started) == sorted(size.pk for size in sizes)


def test_card_chosen_last_is_charged_for_renewals(
    shopper,
    providers,  # noqa: F811
    membership,
    customer_user,
):
    intent = shopper.start_payment(providers[0][0])
    membership.payment_token = PaymentTokenFactory(user=customer_user)
    membership.save(update_fields=["payment_token"])
    assert shopper.start_payment(providers[0][0]) == intent
    shopper.confirm(intent, "good")
    assert CustomerSubscription.objects.get().payment_token == membership.payment_token


def test_starts_although_the_cart_was_emptied_meanwhile(shopper, providers, membership):  # noqa: F811
    accounts, fakes = providers
    intent = shopper.start_payment(accounts[0])
    shopper.empty_cart()
    fakes[accounts[0].pk].pay_in_browser(intent.provider_intent_id)
    with shopper.run_on_commit(execute=True):
        PaymentOrchestrationService.verify_and_sync_payment_status(
            PaymentIntent.objects.get(pk=intent.pk)
        )
    assert _members() == 1
    period = CustomerSubscription.objects.get().current_period_end - timezone.now()
    assert period > timedelta(days=360)
