"""
Till sales earn loyalty points once they are paid in full, on what was paid for their goods.

A till sale is written as paid before its lines, and its points used to be awarded on that
first save: on the whole subtotal, gift cards included, whatever was paid. The till then
awarded them a second time. An offline upload that paid nothing, or a sale left part paid,
earned as if it had been paid; a walk-in sale earned for the cashier it is recorded under.
"""

import uuid
from decimal import Decimal

import pytest
from django.utils import timezone

from loyalty.models import LoyaltyMember, LoyaltyRule, LoyaltyTransaction
from loyalty.services import award_order_points
from orders.services.refund_totals import set_payment_status
from tests.factories import OrderFactory, OrderItemFactory, ProductFactory, UserFactory
from tests.helpers import assert_pos_success

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.pos]

CART_ADD_URL = "/api/pos/cart/items/"
CASH_URL = "/api/pos/checkout/cash/"
SYNC_OFFLINE_URL = "/api/pos/sync/offline-transactions/"


@pytest.fixture(autouse=True)
def rules(db):
    """A point a dollar, and ten points for each item bought."""
    return [
        LoyaltyRule.objects.create(
            name="A point a dollar",
            rule_type=LoyaltyRule.TYPE_SPEND_BASED,
            points_rate=Decimal("1.00"),
        ),
        LoyaltyRule.objects.create(
            name="Ten an item",
            rule_type=LoyaltyRule.TYPE_ITEM_BASED,
            points_rate=Decimal("10"),
        ),
    ]


@pytest.fixture
def customer(db):
    """A loyalty member who confirmed their email, so the till sells to their account."""
    from allauth.account.models import EmailAddress

    user = UserFactory()
    EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
    LoyaltyMember.objects.get_or_create(customer=user, defaults={"is_active": True})
    return user


@pytest.fixture
def gift_card_product(db):
    return ProductFactory(name="Gift card", price=Decimal("30.00"), product_type="gift_card")


def _earned(user):
    """The points a user has earned with orders, one number per earn transaction."""
    return list(
        LoyaltyTransaction.objects.filter(
            member__customer=user,
            related_object_type="order",
            transaction_type=LoyaltyTransaction.TYPE_EARN,
        ).values_list("points", flat=True)
    )


def _offline_sale(terminal, cashier, customer, lines, paid, **fields):
    """An offline sale as the till uploads it: lines are (product, quantity, unit price)."""
    return {
        "local_id": f"offline-{uuid.uuid4().hex[:12]}",
        "terminal_uuid": str(terminal.uuid),
        "cashier_id": cashier.id,
        "customer_id": customer.id,
        "items": [
            {"product_id": product.id, "quantity": quantity, "unit_price": str(price)}
            for product, quantity, price in lines
        ],
        "payments": [{"method": "cash", "amount": str(paid), "amount_tendered": str(paid)}],
        "created_at": timezone.now().isoformat(),
        **fields,
    }


def test_till_sale_paid_in_cash_earns_once_and_the_till_shows_the_points(
    pos_client, open_shift, product_with_stock, customer, django_capture_on_commit_callbacks
):
    assert_pos_success(
        pos_client.post(CART_ADD_URL, {"product_id": product_with_stock.id, "quantity": 2})
    )

    with django_capture_on_commit_callbacks(execute=True):
        data = assert_pos_success(
            pos_client.post(
                CASH_URL,
                {"amount_tendered": "50.00", "customer_id": customer.id},
                format="json",
            )
        )

    # 50 spent, two items
    assert _earned(customer) == [70]
    assert data["loyalty_points_earned"] == 70


def test_walk_in_till_sale_earns_the_cashier_nothing(
    pos_client, pos_staff_user, open_shift, product_with_stock, django_capture_on_commit_callbacks
):
    # A cashier who joined the programme, for example by opening its page
    LoyaltyMember.objects.get_or_create(customer=pos_staff_user, defaults={"is_active": True})
    assert_pos_success(
        pos_client.post(CART_ADD_URL, {"product_id": product_with_stock.id, "quantity": 1})
    )

    with django_capture_on_commit_callbacks(execute=True):
        data = assert_pos_success(pos_client.post(CASH_URL, {"amount_tendered": "25.00"}))

    # The sale is recorded under the cashier, who did not buy anything
    assert data["order"]
    assert _earned(pos_staff_user) == []


def test_till_sale_left_part_paid_earns_nothing_until_it_is_paid_in_full(
    pos_terminal, pos_staff_user, product_with_stock, customer, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        order = OrderFactory(
            pos_order=True,
            pos_terminal=pos_terminal,
            cashier=pos_staff_user,
            user=customer,
            status="processing",
            payment_status="partially_paid",
            subtotal=Decimal("50.00"),
            tax_amount=Decimal("0"),
            shipping_cost=Decimal("0"),
            total_amount=Decimal("50.00"),
            amount_paid=Decimal("20.00"),
        )
        OrderItemFactory(order=order, product=product_with_stock, quantity=2)
    # The till asks for the points of every sale it completes, paid or not
    assert award_order_points(order) is None
    assert _earned(customer) == []

    with django_capture_on_commit_callbacks(execute=True):
        assert set_payment_status(order, "paid")

    assert _earned(customer) == [70]


@pytest.mark.parametrize(
    "price, fields",
    [
        # An older till, which did not say which vouchers it took
        (Decimal("25.00"), {}),
        (Decimal("25.00"), {"voucher_codes": []}),
        # Nothing to pay: no money for the spend, and still none for the items
        (Decimal("0.00"), {}),
    ],
    ids=["older-till", "current-till", "free-lines"],
)
def test_offline_sale_that_paid_nothing_earns_nothing(
    pos_client,
    pos_terminal,
    pos_staff_user,
    open_shift,
    product_with_stock,
    customer,
    price,
    fields,
    django_capture_on_commit_callbacks,
):
    sale = _offline_sale(
        pos_terminal, pos_staff_user, customer, [(product_with_stock, 2, price)], 0, **fields
    )

    with django_capture_on_commit_callbacks(execute=True):
        pos_client.post(SYNC_OFFLINE_URL, {"transactions": [sale]}, format="json")

    assert _earned(customer) == []


def test_offline_sale_paid_in_full_earns_on_its_lines_once_they_are_recorded(
    pos_client,
    pos_terminal,
    pos_staff_user,
    open_shift,
    product_with_stock,
    gift_card_product,
    customer,
    django_capture_on_commit_callbacks,
):
    from orders.models import Order

    lines = [(product_with_stock, 2, Decimal("25.00")), (gift_card_product, 1, Decimal("30.00"))]
    sale = _offline_sale(
        pos_terminal, pos_staff_user, customer, lines, Decimal("80.00"), voucher_codes=[]
    )

    with django_capture_on_commit_callbacks(execute=True):
        data = assert_pos_success(
            pos_client.post(SYNC_OFFLINE_URL, {"transactions": [sale]}, format="json")
        )
    assert data["processed"] == 1
    assert Order.objects.get(external_id=sale["local_id"]).payment_status == "paid"

    # 50 spent on goods and two items; the gift card earns when it is spent
    assert _earned(customer) == [70]
