"""
A trial bought through checkout costs nothing at checkout, and is charged once: when it ends.

Up to 1.9.1 checkout charged the first cycle of a plan with a trial, ignoring the trial,
and billing charged the first cycle again when the trial ended. Now the subscription line
costs the trial price (nothing, unless the plan sets a reduced one), the card is saved for
the charges to come, and the first full cycle is charged when the trial ends. An order that
charged a full cycle for the line (a cart priced before the update) starts its subscription
without a trial, so nothing is charged twice either way.
"""

import csv
from datetime import timedelta
from decimal import Decimal
from io import StringIO

import pytest
from django.core.management import call_command
from django.db.models import F
from django.utils import timezone
from djmoney.money import Money

from cart.models import CartItem, TaxRate
from cart.services.cart_service import CartService
from orders.models import Order
from payment_providers.models import PaymentIntent
from subscriptions.models import BillingCycleLog, CustomerSubscription
from subscriptions.order_subscriptions import ORDERED, TRIAL_DAYS
from subscriptions.tasks import (
    confirm_unsettled_charge,
    process_due_subscriptions,
    process_trial_expirations,
    retry_billing_cycle,
)
from subscriptions.tests.billing_steps import no_worker
from subscriptions.tests.fake_gateway import fake_gateway
from subscriptions.trials import CHARGED_TWICE, TRIAL_RUNNING, list_trials_charged_at_checkout
from tests.factories import (
    BillingCycleLogFactory,
    CartFactory,
    CartItemFactory,
    CustomerSubscriptionFactory,
    OrderFactory,
    OrderItemFactory,
    PaymentTokenFactory,
    PlanPricingTierFactory,
    ProductFactory,
    SubscriptionPlanFactory,
)
from tests.integration.test_payment_retry import (  # noqa: F401
    ADDRESS,
    FakeProvider,
    Shopper,
    method,
    product,
    providers,
    request_limits,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

TRIAL = 14
CYCLE = Decimal("240.00")
BILLING = {
    "same_as_shipping": False,
    "name": "Tess Trial",
    "address1": "1 Free Street",
    "city": "Portland",
    "state": "OR",
    "postal_code": "97201",
    "country": "US",
    "phone": "+1 503 555 0100",
    "email": Shopper.email,
}


@pytest.fixture
def gateway():
    """The saved card's provider: keeps what billing charges it."""
    with fake_gateway() as gateway:
        yield gateway


@pytest.fixture
def plan():
    """A yearly plan with a two-week trial."""
    plan = SubscriptionPlanFactory(name="Yearly with trial", trial_period_days=TRIAL)
    PlanPricingTierFactory(plan=plan, annual=True)
    return plan


@pytest.fixture
def shopper(site_settings, warehouse, customer_user, django_capture_on_commit_callbacks):
    return Shopper(django_capture_on_commit_callbacks, customer_user)


@pytest.fixture
def token(customer_user):
    return PaymentTokenFactory(user=customer_user)


def _trial_product(plan, **options):
    options.setdefault("digital", True)
    return ProductFactory(
        price=CYCLE,
        status="published",
        is_subscription_enabled=True,
        subscription_plans=[plan],
        **options,
    )


def _subscribe(shopper, plan, token, product=None):
    """Add the plan's product to the cart as a subscription, paid with the saved card."""
    product = product or _trial_product(plan)  # noqa: F811
    shopper.add(
        product,
        is_subscription=True,
        subscription_plan_id=str(plan.plan_id),
        pricing_tier_id=str(plan.get_default_tier().tier_id),
        payment_token_id=str(token.token_id),
    )
    return CartItem.objects.get(is_subscription=True, product=product)


def _sweeps():
    """Every billing sweep, a few times over (no worker runs what they schedule)."""
    with no_worker(confirm_unsettled_charge, retry_billing_cycle):
        for _ in range(3):
            process_trial_expirations()
            process_due_subscriptions()


def _trial_ends(subscription):
    """Move the subscription's dates back, as if its trial had run its course."""
    subscription.refresh_from_db()
    shift = subscription.trial_end_date - timezone.now() + timedelta(minutes=1)
    CustomerSubscription.objects.filter(pk=subscription.pk).update(
        current_period_start=F("current_period_start") - shift,
        current_period_end=F("current_period_end") - shift,
        next_billing_date=F("next_billing_date") - shift,
        trial_end_date=F("trial_end_date") - shift,
    )
    subscription.refresh_from_db()
    return subscription.trial_end_date


def _pay_without_shipping(shopper, account):
    """Choose a provider, give the billing address, pay with a card that works."""
    shopper.post("/api/checkout/payment-method/", {"payment_provider_id": str(account.id)})
    shopper.post("/api/checkout/billing-address/", BILLING)
    created = shopper.request_payment()
    intent = PaymentIntent.objects.get(pk=created["intent_id"])
    shopper.confirm(intent, "good")
    return intent


class TestTrialBoughtThroughCheckout:
    @pytest.fixture
    def subscription(self, shopper, plan, token, gateway):
        line = _subscribe(shopper, plan, token)
        assert line.unit_price == Money(0, "USD")
        shopper.post("/api/checkout/billing-address/", BILLING)
        shopper.post("/api/checkout/complete/")
        return CustomerSubscription.objects.get()

    def test_trial_costs_nothing_at_checkout(self, subscription, gateway):
        order = Order.objects.get()
        assert order.total_amount.amount == Decimal("0.00")
        assert order.payment_status == "paid"
        assert order.items.get().total_price.amount == Decimal("0.00")
        assert gateway.taken == []

    def test_card_is_saved_for_the_charge_at_trial_end(self, subscription, token):
        assert subscription.payment_token == token
        assert subscription.status == "trial"
        assert subscription.trial_end_date is not None
        # The trial is the first period, and nothing is due before it ends
        assert subscription.current_period_end == subscription.trial_end_date
        assert subscription.next_billing_date == subscription.trial_end_date

    def test_nothing_is_charged_during_the_trial(self, subscription, gateway):
        _sweeps()
        assert gateway.taken == []
        subscription.refresh_from_db()
        assert subscription.status == "trial"

    def test_trial_is_charged_once_when_it_ends(self, subscription, gateway):
        trial_end = _trial_ends(subscription)

        _sweeps()
        _sweeps()

        assert gateway.taken == [CYCLE]
        subscription.refresh_from_db()
        assert subscription.status == "active"
        assert subscription.billing_cycle_count == 1
        # The paid year starts when the trial ended
        assert subscription.current_period_start == trial_end
        assert subscription.next_billing_date > timezone.now() + timedelta(days=360)


def test_mixed_cart_charges_only_the_products_their_shipping_and_tax(
    shopper,
    plan,
    token,
    gateway,
    product,  # noqa: F811
    method,  # noqa: F811
    providers,  # noqa: F811
    customer_user,
):
    """A $50 product and a trial of a physical subscription box, shipped together."""
    TaxRate.objects.create(name="Oregon", country="US", rate=Decimal("0.1000"))
    shopper.add(product)
    box = _trial_product(plan, digital=False, weight=Decimal("1.0"))
    _subscribe(shopper, plan, token, product=box)
    shopper.deliver_to(ADDRESS, method)

    intent = shopper.start_payment(providers[0][0])

    # The product, flat-rate shipping, and tax on the product: nothing for the trial
    assert intent.amount.amount == Decimal("50.00") + Decimal("5.99") + Decimal("5.00")
    shopper.confirm(intent, "good")
    order = Order.objects.get()
    assert order.payment_status == "paid"
    assert order.items.get(product=box).total_price.amount == Decimal("0.00")
    assert order.tax_amount.amount == Decimal("5.00")
    subscription = CustomerSubscription.objects.get()
    assert (subscription.status, subscription.product) == ("trial", box)

    _sweeps()
    assert gateway.taken == []
    _trial_ends(subscription)
    _sweeps()
    assert gateway.taken == [CYCLE]


def test_line_priced_at_a_full_cycle_is_priced_again_and_starts_with_its_trial(
    shopper,
    plan,
    token,
    gateway,
    providers,  # noqa: F811
):
    """A cart line priced by 1.9.1 at a full cycle is not charged at that price any more.

    Placing the order prices the cart again, so the customer is told the price
    changed and the line goes back to the trial price. Paying then starts the trial.
    """
    line = _subscribe(shopper, plan, token)
    CartItem.objects.filter(pk=line.pk).update(unit_price=CYCLE, base_unit_price=CYCLE)

    shopper.post("/api/checkout/payment-method/", {"payment_provider_id": str(providers[0][0].id)})
    shopper.post("/api/checkout/billing-address/", BILLING)
    refused = shopper.request_payment(expect=(400,))
    assert "Prices in your cart changed" in refused["message"]
    assert not PaymentIntent.objects.exists()
    assert CartItem.objects.get(pk=line.pk).unit_price == Money(0, "USD")

    intent = _pay_without_shipping(shopper, providers[0][0])

    assert intent.amount.amount == Decimal("0.00")
    subscription = CustomerSubscription.objects.get()
    assert subscription.trial_end_date is not None
    _sweeps()
    assert gateway.taken == []


def test_order_noted_before_the_update_starts_without_a_trial(customer_user, plan, token, gateway):
    """An unpaid order placed by 1.9.1 charged a full cycle: once paid, no trial follows."""
    noted = {
        "product_id": _trial_product(plan).pk,
        "variant_id": None,
        "subscription_plan_id": str(plan.pk),
        "pricing_tier_id": str(plan.get_default_tier().pk),
        "payment_token_id": token.pk,
        "quantity": 1,
    }
    order = OrderFactory(user=customer_user, payment_status="unpaid", metadata={ORDERED: [noted]})

    order.payment_status = "paid"
    order.save()

    subscription = CustomerSubscription.objects.get()
    assert (subscription.status, subscription.trial_end_date) == ("active", None)


def test_reduced_trial_price_is_charged_at_checkout(shopper, plan, token, gateway, providers):  # noqa: F811
    plan.trial_price = Money(Decimal("9.99"), "USD")
    plan.save()
    line = _subscribe(shopper, plan, token)
    assert line.unit_price == Money(Decimal("9.99"), "USD")

    intent = _pay_without_shipping(shopper, providers[0][0])

    assert intent.amount.amount == Decimal("9.99")
    subscription = CustomerSubscription.objects.get()
    assert subscription.status == "trial"
    _trial_ends(subscription)
    _sweeps()
    assert gateway.taken == [CYCLE]


def test_cart_shows_what_each_cycle_costs_after_the_trial(shopper, plan, token):
    tier = plan.get_default_tier()
    tier.discount_percentage = Decimal("10.00")
    tier.save()
    _subscribe(shopper, plan, token)

    item = shopper.client.get("/api/cart/").json()["items"][0]

    assert Decimal(str(item["unit_price"])) == Decimal("0.00")
    assert Decimal(str(item["subscription_unit_price"])) == Decimal("216.00")


def test_plan_without_a_trial_charges_its_first_cycle_at_checkout(shopper, token):
    plan = SubscriptionPlanFactory(trial_period_days=0)
    PlanPricingTierFactory(plan=plan, annual=True)
    line = _subscribe(shopper, plan, token)
    assert line.unit_price == Money(CYCLE, "USD")


def test_one_time_purchase_never_joins_a_trial_line_at_sign_in(site_settings, customer_user, plan):
    box = _trial_product(plan)
    signed_in = CartFactory(user=customer_user)
    CartItemFactory(
        cart=signed_in,
        product=box,
        is_subscription=True,
        subscription_plan=plan,
        pricing_tier=plan.get_default_tier(),
        unit_price=Decimal("0.00"),
    )
    browsing = CartFactory(user=None, session_key="guest-session")
    CartItemFactory(cart=browsing, product=box, unit_price=CYCLE)

    CartService.merge_carts(browsing, signed_in)

    lines = {line.is_subscription: line for line in signed_in.items.all()}
    assert set(lines) == {True, False}
    assert (lines[True].quantity, lines[True].unit_price.amount) == (1, Decimal("0.00"))
    assert (lines[False].quantity, lines[False].unit_price.amount) == (1, CYCLE)


# --- subscriptions charged at checkout and again at trial end, up to 1.9.1 ---------------------


def _bought_by_1_9_1(*, trial_ended, charged_again=False, order_status="paid"):
    """A trial subscription whose checkout order charged a full cycle, as 1.9.1 did."""
    plan = SubscriptionPlanFactory(trial_period_days=TRIAL)
    product = ProductFactory(price=CYCLE, digital=True)  # noqa: F811
    order = OrderFactory(payment_status=order_status, total_amount=CYCLE)
    OrderItemFactory(order=order, product=product)
    now = timezone.now()
    trial_end = now - timedelta(days=1) if trial_ended else now + timedelta(days=3)
    subscription = CustomerSubscriptionFactory(
        user=order.user,
        plan=plan,
        pricing_tier=PlanPricingTierFactory(plan=plan, annual=True),
        product=product,
        originating_order=order,
        status="active" if charged_again else "trial",
        current_period_start=now - timedelta(days=TRIAL),
        current_period_end=now + timedelta(days=300),
        next_billing_date=trial_end,
        trial_end_date=trial_end,
    )
    if charged_again:
        BillingCycleLogFactory(
            subscription=subscription,
            cycle_number=1,
            billing_date=trial_end,
            base_amount=Money(CYCLE, "USD"),
            total_amount=Money(CYCLE, "USD"),
            order=OrderFactory(user=order.user, payment_status="paid"),
        )
    return subscription


def test_trials_charged_at_checkout_and_again_are_listed_for_refund():
    twice = _bought_by_1_9_1(trial_ended=True, charged_again=True)
    running = _bought_by_1_9_1(trial_ended=False)
    _bought_by_1_9_1(trial_ended=True, charged_again=True, order_status="refunded")

    rows = {row["subscription_id"]: row for row in list_trials_charged_at_checkout()}

    assert set(rows) == {str(twice.subscription_id), str(running.subscription_id)}
    row = rows[str(twice.subscription_id)]
    assert row["state"] == CHARGED_TWICE
    assert row["order_number"] == twice.originating_order.order_number
    assert row["customer_email"] == twice.user.email
    assert row["checkout_amount"] == Money(CYCLE, "USD")
    assert row["trial_end_amount"] == Money(CYCLE, "USD")
    assert row["trial_end_order_number"]
    assert rows[str(running.subscription_id)]["state"] == TRIAL_RUNNING


def test_trial_priced_at_checkout_since_the_update_is_not_listed():
    subscription = _bought_by_1_9_1(trial_ended=True, charged_again=True)
    order = subscription.originating_order
    order.items.update(unit_price=Decimal("0.00"), total_price=Decimal("0.00"))
    assert list_trials_charged_at_checkout() == []

    # A reduced trial price is charged at checkout, and noted as the trial's
    order.items.update(unit_price=Decimal("9.99"), total_price=Decimal("9.99"))
    noted = {"result": str(subscription.subscription_id), TRIAL_DAYS: TRIAL}
    Order.objects.filter(pk=order.pk).update(metadata={ORDERED: [noted]})
    assert list_trials_charged_at_checkout() == []


def test_listing_command_changes_nothing():
    twice = _bought_by_1_9_1(trial_ended=True, charged_again=True)
    _bought_by_1_9_1(trial_ended=False)
    before = (
        Order.objects.count(),
        BillingCycleLog.objects.count(),
        list(Order.objects.values_list("payment_status", flat=True)),
    )

    out = StringIO()
    call_command("list_trials_charged_twice", stdout=out)
    csv_out = StringIO()
    call_command("list_trials_charged_twice", "--csv", "--charged-twice-only", stdout=csv_out)

    assert twice.originating_order.order_number in out.getvalue()
    assert "1 subscription(s) charged twice, 1 still in a trial" in out.getvalue()
    rows = list(csv.reader(StringIO(csv_out.getvalue())))
    assert rows[0][:3] == ["state", "subscription_id", "customer_email"]
    assert len(rows) == 2 and rows[1][0] == CHARGED_TWICE
    after = (
        Order.objects.count(),
        BillingCycleLog.objects.count(),
        list(Order.objects.values_list("payment_status", flat=True)),
    )
    assert after == before
