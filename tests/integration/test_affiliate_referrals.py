"""
An affiliate earns a commission only for customers who came through their link.

The customer's own click is recorded when they place the order. Nothing is worked out
later, when staff complete it: their browser may have clicked links too, and so have
hundreds of other people.
"""

import threading
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.db import connections
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from affiliate.attribution import AttributionEngine
from affiliate.models import Affiliate, Click, Commission, Link, OrderReferral, Program
from catalog.models import Product
from orders.models import Order
from tests.factories import (
    OrderFactory,
    ProductFactory,
    StockItemFactory,
    UserFactory,
    VoucherFactory,
)
from tests.integration.test_payment_retry import (  # noqa: F401  (fixtures)
    ADDRESS,
    _pay,
    browser,
    method,
    product,
    providers,
    request_limits,
    shopper,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]


def _link(name="Partner", percent="20.00"):
    program = Program.objects.create(
        name=name,
        merchant=UserFactory(),
        commission_type="percentage",
        commission_value=Decimal(percent),
        cookie_lifetime_days=30,
        status="active",
    )
    affiliate = Affiliate.objects.create(user=UserFactory(), status="active")
    return Link.objects.create(
        affiliate=affiliate, program=program, destination_url="https://shop.test/"
    )


@pytest.fixture
def link():
    return _link()


def _follow(client, link):
    """Click an affiliate's link, and return the click."""
    answer = client.get(reverse("affiliate:track", args=[link.link_code]))
    assert answer.status_code == 302
    return Click.objects.latest("clicked_at")


@pytest.fixture
def complete(django_capture_on_commit_callbacks):
    """Staff set an order to delivered."""

    def complete(order):
        order = Order.objects.get(pk=order.pk)
        order.status = "delivered"
        with django_capture_on_commit_callbacks(execute=True):
            order.save()

    return complete


def _buy(shopper, providers):
    return _pay(shopper, providers[0][0]).order


# --- Whose click it is ---


def test_customer_who_came_through_a_link(shopper, providers, link, complete):
    click = _follow(shopper.client, link)
    order = _buy(shopper, providers)
    assert Commission.objects.count() == 0
    complete(order)
    commission = Commission.objects.get()
    assert (commission.order, commission.affiliate) == (order, link.affiliate)
    assert (commission.click, commission.status) == (click, "pending")
    assert commission.amount == Decimal("10.00")  # 20% of 50.00, without delivery


# --- How much it earns ---


def test_commission_is_on_the_price_after_the_voucher(shopper, providers, link, complete):
    VoucherFactory(code="HALF", discount_value=Decimal("50.00"))
    _follow(shopper.client, link)
    shopper.post("/api/cart/apply-voucher/", {"code": "HALF"})

    order = _buy(shopper, providers)
    complete(order)

    assert order.discount_amount.amount == Decimal("25.00")
    assert Commission.objects.get().amount == Decimal("5.00")  # 20% of 25.00


def test_commission_is_on_the_sale_price(shopper, product, providers, link, complete):
    Product.objects.filter(pk=product.pk).update(sale_type="amount_off", sale_value=20)
    shopper.empty_cart()
    shopper.add(product)
    _follow(shopper.client, link)

    order = _buy(shopper, providers)
    complete(order)

    assert order.subtotal.amount == Decimal("30.00")  # instead of 50.00
    assert Commission.objects.get().amount == Decimal("6.00")


def test_voucher_larger_than_the_goods_earns_nothing_extra(link):
    order = OrderFactory(subtotal=Decimal("20.00"), discount_amount=Decimal("30.00"))
    engine = AttributionEngine(order)
    assert engine._calculate_commission_amount(link.program, order) == Decimal("0.00")


# --- Whose click it is, continued ---


def test_someone_elses_click_earns_nothing(shopper, providers, link, complete):
    _follow(APIClient(), link)
    complete(_buy(shopper, providers))
    assert Commission.objects.count() == 0


def test_click_of_the_staff_member_who_completes_the_order_earns_nothing(
    shopper, providers, link, admin_user, client
):
    order = _buy(shopper, providers)
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    _follow(client, link)
    client.post(
        reverse("admin:orders_order_change", args=[order.pk]),
        {"_action": "change_status", "action": "change_status", "new_status": "delivered"},
    )
    complete_again = Order.objects.get(pk=order.pk)
    complete_again.status = "delivered"
    complete_again.save()
    assert Commission.objects.count() == 0


def test_customer_who_signs_in_after_the_click(
    product, method, providers, link, complete, customer_user, django_capture_on_commit_callbacks
):
    from tests.integration.test_payment_retry import Shopper

    shopper = Shopper(django_capture_on_commit_callbacks)
    _follow(shopper.client, link)
    shopper.client.force_login(customer_user, backend="django.contrib.auth.backends.ModelBackend")
    shopper.add(product)
    shopper.deliver_to(ADDRESS, method)
    complete(_buy(shopper, providers))
    assert Commission.objects.get().affiliate == link.affiliate


@pytest.mark.parametrize("cookie", ["made-up", "", "x" * 5000])
def test_made_up_cookie(shopper, providers, link, complete, cookie):
    _follow(APIClient(), link)
    shopper.client.cookies[f"aff_{link.program_id}"] = cookie
    shopper.client.cookies["aff_"] = cookie
    complete(_buy(shopper, providers))
    assert Commission.objects.count() == 0


# --- Which click counts ---


def test_last_click_earns_the_only_commission(shopper, providers, link, complete):
    other = _link("Other partner")
    _follow(shopper.client, link)
    _follow(shopper.client, other)
    complete(_buy(shopper, providers))
    assert Commission.objects.get().affiliate == other.affiliate


def test_click_after_the_order(shopper, providers, link, complete):
    order = _buy(shopper, providers)
    _follow(shopper.client, link)
    complete(order)
    assert Commission.objects.count() == 0


@pytest.mark.parametrize("days, earns", [(29, 1), (31, 0)])
def test_lifetime_of_the_click(shopper, providers, link, complete, days, earns):
    click = _follow(shopper.client, link)
    Click.objects.filter(pk=click.pk).update(clicked_at=timezone.now() - timedelta(days=days))
    complete(_buy(shopper, providers))
    assert Commission.objects.count() == earns


def test_order_that_is_delivered_after_the_lifetime(shopper, providers, link, complete):
    """What counts is when the customer ordered."""
    _follow(shopper.client, link)
    order = _buy(shopper, providers)
    Click.objects.update(clicked_at=timezone.now() - timedelta(days=400))
    call_command("cleanup_expired_clicks")
    assert Click.objects.count() == 0
    complete(order)
    commission = Commission.objects.get()
    assert (commission.affiliate, commission.click) == (link.affiliate, None)


def _switch_off(link, what):
    if what == "link":
        Link.objects.filter(pk=link.pk).update(is_active=False)
    elif what == "program":
        Program.objects.filter(pk=link.program_id).update(status="paused")
    else:
        Affiliate.objects.filter(pk=link.affiliate_id).update(status="suspended")


@pytest.mark.parametrize("what", ["link", "program", "affiliate"])
def test_switched_off_before_the_order(shopper, providers, link, complete, what):
    _follow(shopper.client, link)
    _switch_off(link, what)
    complete(_buy(shopper, providers))
    assert Commission.objects.count() == 0


@pytest.mark.parametrize("what, earns", [("link", 1), ("program", 1), ("affiliate", 0)])
def test_switched_off_after_the_order(shopper, providers, link, complete, what, earns):
    _follow(shopper.client, link)
    order = _buy(shopper, providers)
    _switch_off(link, what)
    complete(order)
    assert Commission.objects.count() == earns


# --- Every way to order ---


def test_order_that_replaces_another_one(shopper, providers, link, complete, warehouse, method):
    _follow(shopper.client, link)
    shopper.start_payment(providers[0][0])
    another = ProductFactory(price=Decimal("30.00"), status="published")
    StockItemFactory(product=another, warehouse=warehouse, on_hand=5)
    shopper.add(another)
    shopper.deliver_to(ADDRESS, method)
    order = _buy(shopper, providers)
    assert Order.objects.count() == 2
    complete(order)
    assert Commission.objects.get().amount == Decimal("16.00")


def test_order_paid_with_a_gift_card(shopper, link, complete):
    from tests.integration.test_checkout_session_tenders import _card

    _follow(shopper.client, link)
    card = _card(ProductFactory(product_type="gift_card", status="published"), "500.00")
    shopper.post("/api/checkout/tenders/gift-card/", {"code": card.code})
    shopper.post(
        "/api/checkout/billing-address/", {"same_as_shipping": True, "email": shopper.email}
    )
    shopper.post("/api/checkout/complete/")
    order = Order.objects.get()
    assert order.payment_status == "paid"
    complete(order)
    assert Commission.objects.get().affiliate == link.affiliate


def test_orders_made_without_a_checkout(link, client, admin_user, complete):
    """The till, renewals, imports, and drafts that staff create in their own browser."""
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    _follow(client, link)
    client.post(reverse("admin:orders_order_add"))
    draft = Order.objects.get()
    for order in (draft, OrderFactory(), OrderFactory(channel="pos", payment_status="paid")):
        complete(order)
    assert Commission.objects.count() == 0


def test_order_is_placed_even_if_the_referral_cannot_be_recorded(
    shopper, providers, link, monkeypatch
):
    def fail(order, request):
        OrderReferral.objects.create(order=order, link_id=None)

    monkeypatch.setattr("affiliate.attribution.record_referral", fail)
    _follow(shopper.client, link)
    assert _buy(shopper, providers).payment_status == "paid"
    assert OrderReferral.objects.count() == 0


# --- One commission for an order ---


def test_refund_takes_the_commission_back(shopper, providers, link, complete):
    _follow(shopper.client, link)
    order = _buy(shopper, providers)
    complete(order)
    order = Order.objects.get(pk=order.pk)
    order.status = "refunded"
    order.save()
    assert Commission.objects.get().status == "rejected"


def test_completing_it_again(shopper, providers, link, complete):
    _follow(shopper.client, link)
    order = _buy(shopper, providers)
    complete(order)
    complete(order)
    assert Commission.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_two_people_complete_it_at_the_same_moment():
    link = _link()
    order = OrderFactory()
    OrderReferral.objects.create(order=order, link=link)
    together = threading.Barrier(5)

    def complete():
        try:
            together.wait()
            AttributionEngine(order).process_order()
        finally:
            connections.close_all()

    threads = [threading.Thread(target=complete) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert Commission.objects.count() == 1


# --- Commissions from before ---


def test_merchants_can_find_commissions_without_a_recorded_click(
    shopper, providers, link, complete, client, admin_user
):
    _follow(shopper.client, link)
    complete(_buy(shopper, providers))
    recorded = Commission.objects.get()
    old = Commission.objects.create(
        affiliate=link.affiliate, program=link.program, order=OrderFactory(), amount=Decimal("5.80")
    )
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    for value, expected in (("yes", recorded), ("no", old)):
        answer = client.get(reverse("admin:affiliate_commission_changelist"), {"own_click": value})
        assert list(answer.context["cl"].queryset) == [expected]
