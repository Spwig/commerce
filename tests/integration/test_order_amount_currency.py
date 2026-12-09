"""
An order keeps every amount in its own currency.

A money field is two columns. Saving only the amount left the currency at the
model's default, so stores outside the US had "paid: USD 42.50" on an SGD order.
"""

import importlib
from datetime import timedelta
from decimal import Decimal

import pytest
from django.apps import apps
from django.utils import timezone
from djmoney.money import Money

from orders.models import Order
from payment_providers.models import PaymentIntent, PaymentTransaction
from payment_providers.services.payment_orchestration_service import PaymentOrchestrationService
from tests.factories import OrderFactory, PaymentProviderAccountFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

ZERO_BY_DEFAULT = (
    "tax_amount",
    "shipping_cost",
    "discount_amount",
    "gift_card_discount",
    "amount_paid",
    "amount_refunded",
)


def sgd(amount):
    return Money(Decimal(amount), "SGD")


@pytest.fixture
def order():
    """An unpaid SGD order whose other amounts were left at their defaults."""
    template = OrderFactory.build(user=None)
    return Order.objects.create(
        email=template.email, subtotal=sgd("42.50"), total_amount=sgd("42.50")
    )


def _intent(order, amount, **metadata):
    return PaymentIntent.objects.create(
        provider_account=PaymentProviderAccountFactory(),
        order=order,
        provider_intent_id=f"pi_{amount}",
        amount=sgd(amount),
        status="created",
        metadata=metadata,
        expires_at=timezone.now() + timedelta(hours=1),
    )


def test_new_order_starts_in_its_own_currency(order):
    saved = Order.objects.get(pk=order.pk)
    for name in ZERO_BY_DEFAULT:
        assert getattr(saved, name) == sgd("0"), name


def test_paying_an_order_records_its_currency(order):
    Order.objects.filter(pk=order.pk).update(amount_paid_currency="USD")  # as 1.9.0 left it
    assert PaymentOrchestrationService.handle_payment_success(_intent(order, "42.50"), {})[0]
    assert Order.objects.get(pk=order.pk).amount_paid == sgd("42.50")


def test_part_payments_add_up_outside_the_us(order):
    for amount in ("30.00", "12.50"):
        intent = _intent(order, amount, tendered_amount=str(Decimal("42.50") - Decimal(amount)))
        # A label left over from before the fix must not stop a payment being recorded
        Order.objects.filter(pk=order.pk).update(amount_paid_currency="USD")
        assert PaymentOrchestrationService.handle_payment_success(intent, {})[0]
    saved = Order.objects.get(pk=order.pk)
    assert (saved.payment_status, saved.amount_paid) == ("paid", sgd("42.50"))
    assert PaymentTransaction.objects.filter(order=order).count() == 2


@pytest.mark.parametrize("name", ["amount_paid", "amount_refunded", "gift_card_discount"])
def test_saving_an_amount_alone_saves_its_currency_too(order, name):
    Order.objects.filter(pk=order.pk).update(**{f"{name}_currency": "USD"})
    fresh = Order.objects.get(pk=order.pk)
    setattr(fresh, name, sgd("5.00"))
    fresh.save(update_fields=[name])
    assert getattr(Order.objects.get(pk=order.pk), name) == sgd("5.00")


def test_saving_other_fields_leaves_amounts_alone(order):
    stale = Order.objects.get(pk=order.pk)
    Order.objects.filter(pk=order.pk).update(
        amount_paid=Decimal("42.50"), amount_paid_currency="SGD"
    )
    stale.status = "processing"
    stale.save(update_fields=["status"])
    assert Order.objects.get(pk=order.pk).amount_paid == sgd("42.50")


def test_existing_orders_get_the_right_currency(order):
    """Only labels that are the model's default are corrected, and no amount changes."""
    us_order = OrderFactory(total_amount=Decimal("10"), total_amount_currency="USD")
    other = Order.objects.create(
        email=order.email, subtotal=sgd("1"), total_amount=sgd("1"), amount_paid=Money(1, "EUR")
    )
    Order.objects.filter(pk=order.pk).update(
        amount_paid=Decimal("42.50"),
        amount_paid_currency="USD",
        amount_refunded_currency="USD",
        gift_card_discount_currency="USD",
    )
    migration = importlib.import_module("orders.migrations.0006_order_amounts_in_order_currency")
    migration.use_order_currency(apps, None)

    fixed = Order.objects.get(pk=order.pk)
    assert fixed.amount_paid == sgd("42.50")
    assert fixed.amount_refunded == fixed.gift_card_discount == sgd("0")
    assert str(Order.objects.get(pk=us_order.pk).amount_paid.currency) == "USD"
    assert Order.objects.get(pk=other.pk).amount_paid == Money(1, "EUR")
