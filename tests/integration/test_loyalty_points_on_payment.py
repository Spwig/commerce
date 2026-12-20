"""
An order earns loyalty points once it is paid in full, on what was paid for its goods.

Points used to be awarded on the first save of an order with the status "processing", before
its lines existed and whatever its payment said, on the whole subtotal. So an order accepted
before it was paid, or left part paid, earned on money nobody had paid, and a voucher or a
gift card line earned as if it had been paid for.

Till sales and offline uploads are covered in tests/integration/pos/test_pos_loyalty_points.py.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import transaction
from django.utils import timezone
from djmoney.money import Money

from loyalty.models import LoyaltyBalance, LoyaltyMember, LoyaltyRule, LoyaltyTransaction
from orders.services.refund_totals import lock_for_refund, record_refunded, set_payment_status
from tests.factories import (
    CheckoutSessionFactory,
    OrderFactory,
    OrderItemFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
    UserFactory,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

TAX = Decimal("8.00")
SHIPPING = Decimal("5.00")


@pytest.fixture(autouse=True)
def a_point_a_dollar(db):
    """The programme gives one point for each dollar spent."""
    return LoyaltyRule.objects.create(
        name="A point a dollar",
        rule_type=LoyaltyRule.TYPE_SPEND_BASED,
        points_rate=Decimal("1.00"),
    )


@pytest.fixture
def customer(db):
    user = UserFactory()
    # Customers are enrolled when their account is made; make sure of it
    LoyaltyMember.objects.get_or_create(customer=user, defaults={"is_active": True})
    return user


@pytest.fixture
def pay(django_capture_on_commit_callbacks):
    """Mark an order paid as staff do, and run what happens once that is committed."""

    def pay(order, status="paid"):
        with django_capture_on_commit_callbacks(execute=True):
            assert set_payment_status(order, status)
        order.refresh_from_db()

    return pay


def _order(customer, lines, discount=Decimal("0"), status="pending"):
    """
    An unpaid web order for some lines, with tax and shipping on top.

    Args:
        customer: Who it is for
        lines: (price, product_type) of each line
        discount: Discounts on the whole order, vouchers for example
        status: The order's status
    """
    subtotal = sum((price for price, _ in lines), Decimal("0"))
    order = OrderFactory(
        user=customer,
        status=status,
        payment_status="unpaid",
        subtotal=subtotal,
        discount_amount=discount,
        tax_amount=TAX,
        shipping_cost=SHIPPING,
        total_amount=subtotal - discount + TAX + SHIPPING,
        amount_paid=Decimal("0"),
    )
    for price, product_type in lines:
        OrderItemFactory(
            order=order, product=ProductFactory(price=price, product_type=product_type)
        )
    return order


def _earned(order):
    """The points an order has earned, one number per earn transaction."""
    return list(
        LoyaltyTransaction.objects.filter(
            related_object_type="order",
            related_object_id=str(order.pk),
            transaction_type=LoyaltyTransaction.TYPE_EARN,
        ).values_list("points", flat=True)
    )


def _available(customer):
    return LoyaltyBalance.objects.get(member__customer=customer).available_points


def test_order_earns_nothing_while_it_is_unpaid_or_part_paid_even_once_accepted(
    customer, django_capture_on_commit_callbacks
):
    order = _order(customer, [(Decimal("100.00"), "simple")])

    with django_capture_on_commit_callbacks(execute=True):
        # The merchant accepts an order paid by bank transfer before the money is in
        order.status = "processing"
        order.save()
        assert _earned(order) == []

        order.payment_status = "partially_paid"
        order.amount_paid = Money(Decimal("50.00"), "USD")
        order.save()

    assert _earned(order) == []


def test_order_paid_in_full_earns_on_its_goods_less_its_discount(customer, pay):
    order = _order(customer, [(Decimal("100.00"), "simple")], discount=Decimal("10.00"))

    pay(order)

    # 100 of goods less 10 of discount; tax and shipping do not earn
    assert _earned(order) == [90]
    assert _available(customer) == 90


def test_order_paid_online_earns_once(customer, django_capture_on_commit_callbacks):
    """The payment and the order becoming paid both award: the order still earns once."""
    from payment_providers.models import PaymentIntent
    from payment_providers.services.payment_orchestration_service import (
        PaymentOrchestrationService,
    )

    order = _order(customer, [(Decimal("100.00"), "simple")], discount=Decimal("10.00"))
    intent = PaymentIntent.objects.create(
        checkout_session=CheckoutSessionFactory(),
        provider_account=PaymentProviderAccountFactory(),
        order=order,
        provider_intent_id="pi_loyalty_on_payment",
        amount=order.total_amount,
        status="created",
        expires_at=timezone.now() + timedelta(hours=1),
    )

    with django_capture_on_commit_callbacks(execute=True):
        ok, message = PaymentOrchestrationService.handle_payment_success(
            intent, {"status": "succeeded", "payment_method_type": "card"}
        )
    assert ok, message

    order.refresh_from_db()
    assert order.payment_status == "paid"
    assert _earned(order) == [90]
    assert _available(customer) == 90


def test_half_price_voucher_earns_half_the_points(customer, pay):
    # A 50% voucher took 40 off 80 of goods
    order = _order(customer, [(Decimal("80.00"), "simple")], discount=Decimal("40.00"))

    pay(order)

    assert _earned(order) == [40]


def test_gift_card_line_earns_nothing(customer, pay):
    order = _order(customer, [(Decimal("60.00"), "simple"), (Decimal("50.00"), "gift_card")])

    pay(order)

    # The card earns when it is spent on goods
    assert _earned(order) == [60]


def test_order_that_becomes_paid_twice_earns_once(customer, pay):
    from loyalty.services import award_order_points

    order = _order(customer, [(Decimal("100.00"), "simple")])

    pay(order)
    pay(order, "unpaid")
    pay(order)
    again = award_order_points(order)

    assert _earned(order) == [100]
    assert again.points == 100
    assert _available(customer) == 100


def test_refund_after_the_award_takes_the_points_back(customer, pay):
    order = _order(customer, [(Decimal("100.00"), "simple")])
    pay(order)
    earned = LoyaltyTransaction.objects.get(related_object_id=str(order.pk))

    with transaction.atomic():
        assert record_refunded(lock_for_refund(order.pk), order.total_amount.amount)

    reversal = LoyaltyTransaction.objects.get(reversal_of=earned)
    assert reversal.points == -100
    assert _available(customer) == 0


def test_payment_that_is_rolled_back_earns_nothing(customer, django_capture_on_commit_callbacks):
    order = _order(customer, [(Decimal("100.00"), "simple")])

    with django_capture_on_commit_callbacks(execute=True):
        try:
            with transaction.atomic():
                order.payment_status = "paid"
                order.save()
                raise RuntimeError("the payment could not be recorded")
        except RuntimeError:
            pass

    assert _earned(order) == []


def test_cancelled_order_that_is_paid_late_earns_nothing(customer, pay):
    order = _order(customer, [(Decimal("100.00"), "simple")], status="cancelled")

    pay(order)

    assert _earned(order) == []


def test_sign_up_bonus_is_still_awarded_at_sign_up(db):
    LoyaltyRule.objects.create(
        name="Welcome",
        rule_type=LoyaltyRule.TYPE_ACTION_BASED,
        action_type=LoyaltyRule.ACTION_SIGNUP,
        points_rate=Decimal("50"),
    )

    user = UserFactory()

    bonus = LoyaltyTransaction.objects.get(member__customer=user)
    assert (bonus.transaction_type, bonus.points) == (LoyaltyTransaction.TYPE_EARN, 50)
    assert (bonus.related_object_type, bonus.related_object_id) == ("user", str(user.pk))
