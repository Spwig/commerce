"""
Reactivating a canceled platform-billed subscription never gives time nobody paid for.

Up to 1.9.1, cancel and reactivate started a new period from that day, uncharged, as
often as the customer liked. Now:

- inside the period it was canceled in, it carries on in that period: nothing is
  charged, no new period starts, and billing resumes when it was due;
- after that period, the next one is charged first, and it reactivates only if the
  charge goes through. A declined charge leaves it canceled, and that cycle cannot be
  tried again.

The money is counted by a fake gateway (``fake_gateway``); no real one is called.
"""

import threading
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import timezone
from djmoney.money import Money
from rest_framework.test import APIClient

from membership.models import Membership, MembershipTier
from orders.models import Order
from subscriptions.manager import SubscriptionManager
from subscriptions.models import BillingCycleLog, CustomerSubscription
from subscriptions.tests.fake_gateway import fake_gateway
from tests.factories import (
    BillingCycleLogFactory,
    CustomerSubscriptionFactory,
    OrderFactory,
    PaymentProviderAccountFactory,
    PaymentTokenFactory,
    PlanPricingTierFactory,
    ProductFactory,
    SubscriptionPlanFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]
real_commits = pytest.mark.django_db(transaction=True)  # for the other connection to see

PRICE = Decimal("40.00")


@pytest.fixture
def gateway():
    with fake_gateway() as gateway:
        yield gateway


def _paid_subscription(cycles_paid=1, billing_cycle="monthly", **kwargs):
    """A platform-billed subscription to a paid membership (monthly unless said
    otherwise), its checkout paid."""
    plan = SubscriptionPlanFactory(reactivation_period_days=30)
    MembershipTier.objects.create(
        name=f"Club {plan.pk}", slug=f"club-{plan.pk}", is_paid=True, subscription_plan=plan
    )
    product = ProductFactory(price=PRICE, is_subscription_enabled=True, subscription_plans=[plan])
    user = UserFactory()
    subscription = CustomerSubscriptionFactory(
        user=user,
        plan=plan,
        pricing_tier=PlanPricingTierFactory(plan=plan, billing_cycle=billing_cycle),
        product=product,
        originating_order=OrderFactory(user=user, payment_status="paid"),
        billing_cycle_count=cycles_paid,
        **kwargs,
    )
    for cycle in range(1, cycles_paid + 1):
        BillingCycleLogFactory(
            subscription=subscription, cycle_number=cycle, total_amount=Money(PRICE, "USD")
        )
    assert subscription.provider_mode == "fallback"
    return subscription


def _canceled_after_its_period():
    """Canceled 12 days ago, in a 30-day window; the period it had ended 10 days ago."""
    now = timezone.now()
    return _paid_subscription(
        status="canceled",
        cancellation_type="immediate",
        canceled_at=now - timedelta(days=12),
        reactivation_deadline=now + timedelta(days=18),
        current_period_start=now - timedelta(days=40),
        current_period_end=now - timedelta(days=10),
        next_billing_date=now - timedelta(days=10),
    )


def _client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _post(client, subscription, action, data=None):
    url = reverse(
        f"subscriptions_api:subscription-{action}",
        kwargs={"subscription_id": subscription.subscription_id},
    )
    return client.post(url, data or {}, format="json")


def _dates(subscription):
    subscription.refresh_from_db()
    return (
        subscription.current_period_start,
        subscription.current_period_end,
        subscription.next_billing_date,
    )


def _member(user):
    membership = Membership.objects.filter(customer=user).first()
    return membership is not None and membership.is_active_member


# --- inside the period it was canceled in ------------------------------------


def test_reactivation_inside_the_paid_period_charges_nothing_and_adds_no_time(gateway):
    """The 1.9.1 loop: cancel and reactivate, again and again, inside one period."""
    now = timezone.now()
    subscription = _paid_subscription(
        current_period_start=now - timedelta(days=10),
        current_period_end=now + timedelta(days=20),
        next_billing_date=now + timedelta(days=20),
    )
    dates = _dates(subscription)
    client = _client(subscription.user)

    for _ in range(3):
        canceled = _post(client, subscription, "cancel", {"immediately": True})
        assert canceled.status_code == 200, canceled.content
        assert canceled.json()["status"] == "canceled"
        reactivated = _post(client, subscription, "reactivate")
        assert reactivated.status_code == 200, reactivated.content
        assert reactivated.json()["status"] == "active"

    assert _dates(subscription) == dates
    assert subscription.status == "active"
    assert subscription.billing_cycle_count == 1
    assert gateway.attempts == []
    assert BillingCycleLog.objects.filter(subscription=subscription).count() == 1
    assert Order.objects.count() == 1  # only the first one


def test_reactivation_inside_a_trial_stays_in_the_trial(gateway):
    now = timezone.now()
    subscription = _paid_subscription(
        cycles_paid=0,
        status="trial",
        trial_end_date=now + timedelta(days=5),
        current_period_start=now - timedelta(days=9),
        current_period_end=now + timedelta(days=21),
        next_billing_date=now + timedelta(days=5),
    )
    dates = _dates(subscription)
    client = _client(subscription.user)

    assert _post(client, subscription, "cancel", {"immediately": True}).status_code == 200
    answer = _post(client, subscription, "reactivate")

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.status == "trial"
    assert subscription.trial_end_date > now  # not restarted, not ended
    assert _dates(subscription) == dates
    assert gateway.attempts == []


# --- after that period -------------------------------------------------------


def test_reactivation_after_the_period_charges_the_new_period_first(gateway):
    subscription = _canceled_after_its_period()
    before = timezone.now()

    answer = _post(_client(subscription.user), subscription, "reactivate")

    assert answer.status_code == 200, answer.content
    assert gateway.taken == [PRICE]
    subscription.refresh_from_db()
    assert subscription.status == "active"
    assert subscription.cancellation_type == "none"
    assert subscription.billing_cycle_count == 2
    # The new period starts now, and it is the one just paid for
    assert subscription.current_period_start >= before
    assert subscription.current_period_end > before + timedelta(days=27)
    assert subscription.next_billing_date == subscription.current_period_end
    cycle = subscription.billing_logs.get(cycle_number=2)
    assert cycle.status == "successful"
    assert cycle.total_amount == Money(PRICE, "USD")
    assert cycle.order.payment_status == "paid"
    assert _member(subscription.user)


def test_declined_charge_leaves_it_canceled_and_the_cycle_cannot_be_tried_again(gateway):
    subscription = _canceled_after_its_period()
    dates = _dates(subscription)
    token, deadline = subscription.payment_token_id, subscription.reactivation_deadline
    client = _client(subscription.user)
    gateway.declines = True

    declined = _post(client, subscription, "reactivate")

    assert declined.status_code == 400
    assert declined.json()["error"]
    assert gateway.attempts == [PRICE] and gateway.taken == []
    assert _dates(subscription) == dates
    assert subscription.status == "canceled"
    assert subscription.billing_cycle_count == 1
    assert (subscription.payment_token_id, subscription.reactivation_deadline) == (
        token,
        deadline,
    )
    assert not _member(subscription.user)

    # A good card next time does not reopen that cycle
    gateway.declines = False
    again = _post(client, subscription, "reactivate")

    assert again.status_code == 400
    assert len(gateway.attempts) == 1 and gateway.taken == []
    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert not _member(subscription.user)


def _declined_renewal(subscription, gateway):
    """The billing engine charges the due cycle, and the card is declined."""
    gateway.declines = True
    log = SubscriptionManager(subscription.payment_provider_account).process_billing_cycle(
        subscription
    )
    assert log.status == "failed"
    subscription.refresh_from_db()
    assert subscription.status == "past_due"


def test_declined_renewal_is_not_escaped_by_cancel_and_reactivate(gateway):
    """Past due, the customer cancels and reactivates to be rid of the unpaid cycle."""
    now = timezone.now()
    subscription = _paid_subscription(
        current_period_start=now - timedelta(days=31),
        current_period_end=now - timedelta(hours=1),
        next_billing_date=now - timedelta(hours=1),
    )
    _declined_renewal(subscription, gateway)
    client = _client(subscription.user)
    assert _post(client, subscription, "cancel", {"immediately": True}).status_code == 200

    answer = _post(client, subscription, "reactivate")

    assert answer.status_code == 400
    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert gateway.taken == []
    assert not _member(subscription.user)


def _canceled_as_the_trial_ended():
    """The trial ended an hour ago; the customer canceled before its first charge was tried."""
    now = timezone.now()
    subscription = _paid_subscription(
        cycles_paid=0,
        status="trial",
        trial_end_date=now - timedelta(hours=1),
        current_period_start=now - timedelta(days=14),
        current_period_end=now + timedelta(days=16),
        next_billing_date=now - timedelta(hours=1),
    )
    client = _client(subscription.user)
    assert _post(client, subscription, "cancel", {"immediately": True}).status_code == 200
    assert subscription.billing_logs.count() == 0
    return subscription, client


def test_reactivation_with_a_charge_due_charges_it_first(gateway):
    """Its period still runs, but its first charge is due: it is charged, not resumed."""
    subscription, client = _canceled_as_the_trial_ended()
    before = timezone.now()

    answer = _post(client, subscription, "reactivate")

    assert answer.status_code == 200, answer.content
    assert gateway.taken == [PRICE]
    subscription.refresh_from_db()
    assert subscription.status == "active"
    assert subscription.billing_cycle_count == 1
    assert subscription.billing_logs.get(cycle_number=1).status == "successful"
    # The next charge is a full period away from the one just made
    assert subscription.next_billing_date > before + timedelta(days=27)


def test_reactivation_with_a_charge_due_is_refused_when_the_charge_is_declined(gateway):
    subscription, client = _canceled_as_the_trial_ended()
    dates = _dates(subscription)
    gateway.declines = True

    answer = _post(client, subscription, "reactivate")

    assert answer.status_code == 400
    assert gateway.attempts == [PRICE] and gateway.taken == []
    assert _dates(subscription) == dates
    assert subscription.status == "canceled"
    assert not _member(subscription.user)


def test_reactivation_in_a_trial_longer_than_the_billing_interval_stays_in_the_trial(gateway):
    """A seven-day trial on a daily plan, on day two: its first period is already over,
    but nothing is due until the trial ends."""
    now = timezone.now()
    subscription = _paid_subscription(
        cycles_paid=0,
        billing_cycle="daily",
        status="trial",
        trial_end_date=now + timedelta(days=5),
        current_period_start=now - timedelta(days=2),
        current_period_end=now - timedelta(days=1),
        next_billing_date=now + timedelta(days=5),
    )
    dates = _dates(subscription)
    client = _client(subscription.user)
    assert _post(client, subscription, "cancel", {"immediately": True}).status_code == 200

    answer = _post(client, subscription, "reactivate")

    assert answer.status_code == 200, answer.content
    assert gateway.attempts == []
    assert _dates(subscription) == dates
    assert subscription.status == "trial"
    assert subscription.trial_end_date > now


@pytest.mark.parametrize(
    "paid_by, refund, charged",
    [
        ("first order", "refunded", True),
        ("renewal order", "refunded", True),
        # A partial refund (goodwill) leaves the period paid for: no new charge
        ("first order", "partially_refunded", False),
    ],
)
def test_reactivation_after_a_full_refund_charges_a_new_period(gateway, paid_by, refund, charged):
    """Canceled and refunded in full inside its period: that period is no longer paid,
    so reactivating charges a new one. Refunded in part, it carries on unpaid-for days
    neither charged nor lost."""
    now = timezone.now()
    subscription = _paid_subscription(
        cycles_paid=0 if paid_by == "first order" else 1,
        current_period_start=now - timedelta(days=10),
        current_period_end=now + timedelta(days=20),
        next_billing_date=now + timedelta(days=20),
    )
    if paid_by == "first order":
        order = subscription.originating_order
    else:
        order = OrderFactory(user=subscription.user, payment_status="paid")
        subscription.billing_logs.filter(cycle_number=1).update(order=order)
    dates = _dates(subscription)
    client = _client(subscription.user)
    assert _post(client, subscription, "cancel", {"immediately": True}).status_code == 200
    Order.objects.filter(pk=order.pk).update(payment_status=refund)
    before = timezone.now()

    answer = _post(client, subscription, "reactivate")

    assert answer.status_code == 200, answer.content
    subscription.refresh_from_db()
    assert subscription.status == "active"
    if charged:
        assert gateway.taken == [PRICE]
        assert subscription.current_period_start >= before  # a new period, paid for
        assert subscription.next_billing_date > before + timedelta(days=27)
    else:
        assert gateway.attempts == []
        assert _dates(subscription) == dates


def test_declined_first_charge_after_a_trial_is_not_escaped_by_cancel_and_reactivate(gateway):
    """A trial's period runs on past the trial end, where the first charge is due. A
    declined, due charge is not inside a paid period: reactivating is refused."""
    now = timezone.now()
    subscription = _paid_subscription(
        cycles_paid=0,
        status="trial",
        trial_end_date=now - timedelta(hours=1),
        current_period_start=now - timedelta(days=14),
        current_period_end=now + timedelta(days=16),
        next_billing_date=now - timedelta(hours=1),
    )
    _declined_renewal(subscription, gateway)
    client = _client(subscription.user)
    assert _post(client, subscription, "cancel", {"immediately": True}).status_code == 200

    answer = _post(client, subscription, "reactivate")

    assert answer.status_code == 400
    subscription.refresh_from_db()
    assert subscription.status == "canceled"
    assert gateway.taken == []
    assert not _member(subscription.user)


def test_second_reactivation_after_a_paid_one_is_refused(gateway):
    subscription = _canceled_after_its_period()
    client = _client(subscription.user)

    assert _post(client, subscription, "reactivate").status_code == 200
    dates = _dates(subscription)
    second = _post(client, subscription, "reactivate")

    assert second.status_code == 400
    assert gateway.taken == [PRICE]
    assert _dates(subscription) == dates
    assert subscription.billing_cycle_count == 2


@real_commits
def test_two_reactivations_at_once_charge_and_reactivate_once(gateway):
    subscription = _canceled_after_its_period()
    gateway.seconds_per_charge = 1  # the second request arrives while the first is charging
    start = threading.Barrier(2)
    outcomes, errors = [], []

    def reactivate():
        try:
            own = CustomerSubscription.objects.get(pk=subscription.pk)
            manager = SubscriptionManager(own.payment_provider_account)
            start.wait(timeout=30)
            try:
                manager.reactivate_subscription(own)
                outcomes.append("reactivated")
            except ValueError:
                outcomes.append("refused")
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=reactivate) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert not any(thread.is_alive() for thread in threads)

    assert errors == []
    assert sorted(outcomes) == ["reactivated", "refused"]
    assert gateway.taken == [PRICE]
    subscription.refresh_from_db()
    assert subscription.status == "active"
    assert subscription.billing_cycle_count == 2
    assert subscription.billing_logs.filter(status="successful").count() == 2


# --- the card it is charged to ------------------------------------------------


def test_card_from_another_provider_is_refused_and_nothing_is_charged(gateway):
    subscription = _canceled_after_its_period()
    other_account = PaymentProviderAccountFactory(subscribable=True)
    other_card = PaymentTokenFactory(user=subscription.user, provider_account=other_account)
    assert other_card.provider_account_id != subscription.payment_provider_account_id
    dates = _dates(subscription)

    answer = _post(
        _client(subscription.user),
        subscription,
        "reactivate",
        {"payment_token_id": str(other_card.token_id)},
    )

    assert answer.status_code == 400
    assert gateway.attempts == []
    assert _dates(subscription) == dates
    assert subscription.status == "canceled"
    assert subscription.payment_token_id != other_card.pk


def test_card_from_the_same_provider_can_be_used(gateway):
    """The control for the test above: a new card is fine when it is the provider's."""
    subscription = _canceled_after_its_period()
    new_card = PaymentTokenFactory(
        user=subscription.user, provider_account=subscription.payment_provider_account
    )

    answer = _post(
        _client(subscription.user),
        subscription,
        "reactivate",
        {"payment_token_id": str(new_card.token_id)},
    )

    assert answer.status_code == 200, answer.content
    assert gateway.taken == [PRICE]
    subscription.refresh_from_db()
    assert subscription.payment_token_id == new_card.pk
