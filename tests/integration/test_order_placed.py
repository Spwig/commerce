"""
What customers and merchants are told about a new order, and when.

Checkout creates the order, unpaid, when the payment form opens. Nobody may hear of it
before it is paid, or accepted without an online payment, and then they hear of it once.
"""

import re
import threading
from decimal import Decimal
from pathlib import Path
from unittest import mock

import pytest
from django.conf import settings
from django.db import connections, transaction
from django.template import Engine
from django.urls import reverse
from django.utils import timezone
from djmoney.money import Money
from rest_framework.test import APIClient

from catalog.models import Booking, BookingConfig, DigitalAsset, LicenseKey
from email_system.management.commands.seed_email_templates import (
    LANGUAGE_CODES,
    parse_markdown_template,
)
from email_system.models import EmailOutbox, EmailTemplate, EmailTemplateTranslation
from email_system.services.template_renderer import TemplateRenderer
from email_system.signals import order_confirmation_context
from orders.models import Order, OrderPlacement
from orders.services.order_service import OrderService
from orders.services.placement import mark_placed, order_placed
from payment_providers.models import PaymentIntent
from payment_providers.tasks import cancel_abandoned_orders
from shipping.signals import label_purchased, shipment_delivered
from tests.factories import (
    OrderFactory,
    OrderItemFactory,
    ProductFactory,
    StockItemFactory,
    UserFactory,
    VoucherFactory,
)
from tests.integration.test_payment_retry import (  # noqa: F401  (fixtures)
    ADDRESS,
    Shopper,
    _pay,
    browser,
    method,
    product,
    providers,
    request_limits,
    shopper,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

TEMPLATES = Path(settings.BASE_DIR) / "email_templates_for_translation"


def _template(template_type, site, language=None):
    """Put a template from the repository in the database, as a new store has it."""
    base, _created = EmailTemplate.objects.update_or_create(
        site=site,
        template_type=template_type,
        language_code="en",
        is_system=True,
        defaults=_content(f"{template_type}.md"),
    )
    if language:
        EmailTemplateTranslation.objects.update_or_create(
            template=base,
            language_code=language,
            defaults=_content(f"{template_type}.{language}.md"),
        )


def _content(filename):
    parsed = parse_markdown_template(str(TEMPLATES / filename))
    return {key: parsed[key] for key in ("subject", "html_content", "text_content")}


@pytest.fixture(autouse=True)
def mail(email_account, django_site):
    _template("order_confirmation", django_site)


def _confirmations():
    return list(EmailOutbox.objects.filter(template_type="order_confirmation"))


@pytest.fixture
def announced():
    """The numbers of the orders that order_placed was sent for."""
    numbers = []

    def note(sender, order, **kwargs):
        numbers.append(order.order_number)

    order_placed.connect(note)
    yield numbers
    order_placed.disconnect(note)


@pytest.fixture
def saved(django_capture_on_commit_callbacks):
    """Save an order and run what waits for the commit."""

    def save(order, **changes):
        for name, value in changes.items():
            setattr(order, name, value)
        with django_capture_on_commit_callbacks(execute=True):
            order.save()
        return order

    return save


@pytest.fixture
def unpaid(saved):
    """An order as checkout leaves it while the customer is paying."""
    return saved(OrderFactory.build(user=UserFactory(), status="pending", payment_status="unpaid"))


# --- In the checkout ---


def test_confirmation_is_sent_once_and_only_after_paying(shopper, providers, product):
    accounts, _ = providers
    VoucherFactory(code="TENOFF", currency="USD")
    shopper.post("/api/cart/apply-voucher/", {"code": "TENOFF"})

    intent = shopper.start_payment(accounts[0])
    assert _confirmations() == []

    shopper.confirm(intent, "good")
    (email,) = _confirmations()
    order = Order.objects.get()
    assert order.payment_status == "paid"
    assert order.order_number in email.subject
    for body in (email.html_body, email.text_body):
        assert product.name in body
        assert ADDRESS["address1"] in body
        assert f"-USD {order.discount_amount.amount}" in body
        assert "/accounts/activate-guest/" not in body

    # The confirmation page asks again
    shopper.client.get(f"/api/payments/intents/{intent.pk}/")
    assert len(_confirmations()) == 1


def test_guest_gets_a_working_link_to_create_an_account(
    product, method, providers, django_capture_on_commit_callbacks
):
    guest = Shopper(django_capture_on_commit_callbacks)
    guest.add(product)
    guest.deliver_to(ADDRESS, method)
    _pay(guest, providers[0][0])
    (email,) = _confirmations()
    path = re.search(r"(/[a-z-]+/account/activate-guest/\S+)", email.text_body).group(1)
    assert guest.client.get(path).status_code == 200
    password = "a-Long-pass-4-robin"
    guest.client.post(path, {"password": password, "password_confirm": password})
    customer = Order.objects.get().user
    assert customer.check_password(password)
    assert not customer.username.startswith("guest_")


def test_guests_can_look_up_their_orders(client):
    assert client.get(reverse("accounts:guest_order_lookup")).status_code == 200


def test_changed_cart_gives_one_confirmation_for_the_paid_order(
    shopper, providers, warehouse, method
):
    accounts, _ = providers
    shopper.start_payment(accounts[0])
    another = ProductFactory(price=Decimal("7.00"), status="published")
    StockItemFactory(product=another, warehouse=warehouse, on_hand=5)
    shopper.add(another)
    shopper.deliver_to(ADDRESS, method)
    _pay(shopper, accounts[0])

    paid = Order.objects.get(payment_status="paid")
    assert Order.objects.count() == 2
    (email,) = _confirmations()
    assert paid.order_number in email.subject
    assert another.name in email.html_body


def test_nothing_is_sent_for_an_abandoned_attempt(shopper, providers, announced):
    intent = shopper.start_payment(providers[0][0])
    PaymentIntent.objects.filter(pk=intent.pk).update(expires_at=timezone.now())
    with shopper.run_on_commit(execute=True):
        assert cancel_abandoned_orders() == {"cancelled": 1}
    assert Order.objects.get().status == "cancelled"
    assert EmailOutbox.objects.count() == 0
    assert announced == []


# --- Goods and booked times ---


@pytest.fixture
def licensed(product):
    """The product comes with a license key "when the order is created"."""
    product.requires_license = True
    product.license_generation_trigger = "on_order"
    product.save()
    return product


def test_license_keys_wait_for_the_online_payment(licensed, shopper, providers):
    intent = shopper.start_payment(providers[0][0])
    assert LicenseKey.objects.count() == 0
    shopper.confirm(intent, "good")
    assert LicenseKey.objects.count() == 1


def test_license_keys_wait_for_the_whole_payment(licensed, shopper, providers, saved):
    """Remove a gift card while paying, and the payment covers only a part of the order."""
    order = shopper.start_payment(providers[0][0]).order
    saved(order, payment_status="partially_paid")
    assert len(_confirmations()) == 1
    assert LicenseKey.objects.count() == 0
    saved(order, payment_status="paid")
    assert LicenseKey.objects.count() == 1


def test_license_keys_wait_until_an_authorized_payment_is_captured(
    licensed, shopper, providers, saved, django_capture_on_commit_callbacks
):
    """The customer can still cancel the order, and gets the money back."""
    order = shopper.start_payment(providers[0][0]).order
    with django_capture_on_commit_callbacks(execute=True):
        mark_placed(order)
    saved(order, status="processing")
    assert len(_confirmations()) == 1
    assert LicenseKey.objects.count() == 0


def test_license_keys_do_not_wait_for_a_bank_transfer(
    licensed, shopper, providers, saved, django_capture_on_commit_callbacks
):
    """The merchant chose "When order is placed" to send them before the money arrives."""
    intent = shopper.start_payment(providers[0][0])
    PaymentIntent.objects.filter(pk=intent.pk).update(
        client_secret="", checkout_url="", provider_intent_id=""
    )
    with django_capture_on_commit_callbacks(execute=True):
        mark_placed(intent.order)
    assert LicenseKey.objects.count() == 1
    with mock.patch("catalog.signals.send_digital_product_delivery_email") as deliver:
        saved(Order.objects.get(), payment_status="paid")
    assert LicenseKey.objects.count() == 1
    assert not deliver.called


def test_licensed_product_with_a_licensed_file_is_delivered_once(licensed, shopper, providers):
    """Both the payment and the placed order take care of its licenses."""
    DigitalAsset.objects.create(
        product=licensed, filename="manual.pdf", file_size=1, requires_license=True
    )
    with mock.patch("catalog.signals.send_digital_product_delivery_email") as deliver:
        _pay(shopper, providers[0][0])
    assert LicenseKey.objects.count() == 2
    deliver.assert_called_once()


def test_finishing_the_checkout_without_paying_gives_nothing_away(
    licensed, shopper, providers, announced, saved
):
    """Anyone can choose an online provider and skip the payment."""
    shopper.post("/api/checkout/payment-method/", {"payment_provider_id": str(providers[0][0].id)})
    shopper.post(
        "/api/checkout/billing-address/", {"same_as_shipping": True, "email": shopper.email}
    )
    shopper.post("/api/checkout/complete/")

    order = Order.objects.get()
    assert order.payment_status == "unpaid"
    assert LicenseKey.objects.count() == 0
    assert EmailOutbox.objects.count() == 0
    assert announced == []

    # Staff can still accept it
    saved(order, status="processing")
    assert LicenseKey.objects.count() == 1
    assert len(_confirmations()) == 1


def test_booking_emails_wait_until_the_order_is_placed(saved, unpaid):
    product = ProductFactory(product_type="booking")
    BookingConfig.objects.create(product=product)
    item = OrderItemFactory(order=unpaid, product=product)
    start = timezone.now() + timezone.timedelta(days=3)
    with (
        mock.patch(
            "catalog.services.booking_service.BookingLifecycleService.send_booking_email"
        ) as customer,
        mock.patch(
            "catalog.services.booking_service.BookingLifecycleService.send_admin_email"
        ) as merchant,
    ):
        from catalog.services.booking_service import BookingAvailabilityService

        booked, message, booking = BookingAvailabilityService.confirm_booking(
            item,
            {
                "start_datetime": start,
                "end_datetime": start + timezone.timedelta(hours=1),
                "customer_email": unpaid.email,
            },
        )
        assert booked, message
        assert not customer.called and not merchant.called
        assert Booking.objects.get().status == "confirmed"

        saved(unpaid, payment_status="paid")
        customer.assert_called_once_with(booking, "booking_confirmation")
        merchant.assert_called_once_with(booking, "admin_new_booking")


# --- When an order counts as placed ---


@pytest.mark.parametrize(
    "changes, placed",
    [
        ({"payment_status": "paid"}, True),
        ({"payment_status": "partially_paid"}, True),
        ({"status": "processing"}, True),
        ({"status": "shipped"}, True),
        ({"notes": "Called the customer"}, False),
        ({"payment_status": "failed"}, False),
        ({"status": "cancelled"}, False),
        ({"status": "cancelled", "payment_status": "paid"}, False),
    ],
    ids=str,
)
def test_what_places_an_order(unpaid, saved, announced, changes, placed):
    saved(unpaid, **changes)
    assert announced == ([unpaid.order_number] if placed else [])
    assert len(_confirmations()) == placed
    assert OrderPlacement.objects.filter(order=unpaid).exists() == placed


@pytest.mark.parametrize("action", ["mark_as_processing", "mark_as_shipped", "mark_as_delivered"])
def test_orders_that_staff_accept_together(
    unpaid, saved, announced, client, admin_user, django_capture_on_commit_callbacks, action
):
    placed = saved(OrderFactory.build(user=UserFactory(), status="pending", payment_status="paid"))
    announced.clear()
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    data = {"action": action, "_selected_action": [unpaid.pk, placed.pk], "_confirmed": "1"}
    with django_capture_on_commit_callbacks(execute=True):
        answer = client.post(reverse("admin:orders_order_changelist"), data)
    assert answer.status_code == 302
    unpaid.refresh_from_db()
    assert unpaid.status == action.removeprefix("mark_as_")
    assert announced == [unpaid.order_number]


@pytest.mark.parametrize("event", [label_purchased, shipment_delivered])
def test_order_that_is_accepted_by_shipping_it(
    unpaid, announced, django_capture_on_commit_callbacks, event
):
    shipment = mock.Mock(order=unpaid)
    with django_capture_on_commit_callbacks(execute=True):
        event.send(sender=None, shipment=shipment)
    assert announced == [unpaid.order_number]


def test_later_changes_do_not_send_it_again(unpaid, saved, announced):
    saved(unpaid, payment_status="partially_paid")
    saved(unpaid, payment_status="paid")
    saved(unpaid, status="processing")
    saved(unpaid, payment_status="unpaid")
    saved(unpaid, payment_status="paid")
    assert announced == [unpaid.order_number]


def test_saving_an_order_that_was_read_before_the_payment_does_not_send_it_again(
    unpaid, saved, announced
):
    read_earlier = Order.objects.get(pk=unpaid.pk)
    saved(unpaid, payment_status="paid")
    saved(read_earlier, notes="Saved by someone who did not see the payment")
    saved(Order.objects.get(pk=unpaid.pk), payment_status="paid")
    assert announced == [unpaid.order_number]


def test_payment_for_a_cancelled_order_is_confirmed_when_staff_reinstate_it(
    unpaid, saved, announced
):
    saved(unpaid, status="cancelled")
    saved(unpaid, payment_status="paid")
    assert announced == []
    saved(unpaid, status="pending")
    assert announced == [unpaid.order_number]


def test_rolled_back_order_is_not_announced(unpaid, announced, django_capture_on_commit_callbacks):
    with django_capture_on_commit_callbacks(execute=True):
        with pytest.raises(RuntimeError), transaction.atomic():
            unpaid.payment_status = "paid"
            unpaid.save()
            raise RuntimeError
    assert announced == []
    assert not OrderPlacement.objects.exists()


def test_order_that_is_paid_when_it_is_created(saved, announced):
    """The till and subscription renewals."""
    order = saved(
        OrderFactory.build(
            user=UserFactory(),
            payment_status="paid",
            channel="pos",
            shipping_address1="In-store purchase",
        )
    )
    assert announced == [order.order_number]
    (email,) = _confirmations()
    assert "In-store purchase" not in email.text_body


def test_sale_at_the_till_without_an_email_address(saved):
    saved(OrderFactory.build(user=None, email="", payment_status="paid"))
    assert EmailOutbox.objects.count() == 0


def test_old_orders_are_not_announced(saved, announced):
    """The upgrade records every existing order as placed, whatever its status is."""
    with mock.patch("orders.services.placement.place_order"):
        old = OrderFactory(status="pending", payment_status="unpaid")
    OrderPlacement.objects.get_or_create(order=old, defaults={"placed_at": old.created_at})
    announced.clear()
    saved(old, payment_status="paid")
    saved(old, status="processing")
    assert announced == []


def test_order_from_another_store_is_not_announced(saved, announced):
    order = OrderFactory.build(user=UserFactory(), payment_status="paid")
    order.copied_from_another_store = True
    saved(order)
    saved(Order.objects.get(pk=order.pk), status="shipped")
    assert announced == []
    assert order.placement.placed_at == order.created_at


@pytest.mark.django_db(transaction=True)
def test_two_reports_of_one_payment_send_one_confirmation(announced):
    order = OrderFactory(status="pending", payment_status="unpaid")
    together = threading.Barrier(5)

    def report():
        try:
            together.wait()
            mark_placed(order)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=report) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert announced == [order.order_number]


# --- What the emails say ---


@pytest.fixture
def order(unpaid):
    unpaid.discount_amount = Money("10.00", "USD")
    unpaid.total_amount = Money("104.87", "USD")
    unpaid.shipping_address2 = "Floor 3"
    unpaid.save()
    OrderItemFactory(order=unpaid, product_name="Rose oil", variant_name="30 ml", quantity=2)
    return unpaid


@pytest.mark.parametrize("language", ["en", *LANGUAGE_CODES])
def test_confirmation_in_every_language(order, django_site, language, monkeypatch):
    _template("order_confirmation", django_site, None if language == "en" else language)
    monkeypatch.setattr(Engine.get_default(), "string_if_invalid", "MISSING(%s)")
    context = order_confirmation_context(order, language)
    _subject, html, text = TemplateRenderer().render("order_confirmation", context, language)
    for body in (html, text):
        assert re.findall(r"MISSING\((?!theme)[^)]*\)", body) == []
        assert "Rose oil - 30 ml" in body
        assert "123 Main Street, Floor 3" in body
        assert "-USD 10.00" in body


def test_lines_without_a_value_are_left_out(order, django_site):
    order.discount_amount = Money(0, "USD")
    order.shipping_address1 = ""
    context = order_confirmation_context(order, "en")
    _subject, html, text = TemplateRenderer().render("order_confirmation", context, "en")
    for body in (html, text):
        assert "Discount" not in body
        assert "Estimated Delivery" not in body
        assert "Shipping Address" not in body


def test_templates_made_by_merchants_keep_working(order, django_site):
    """They were written for what used to be sent: the address as one text."""
    EmailTemplate.objects.create(
        site=django_site,
        template_type="order_confirmation",
        language_code="en",
        is_system=False,
        is_active=True,
        subject="Hello {{ customer_name }}",
        html_content="<mjml><mj-body><mj-section><mj-column><mj-text>{{ shipping_address }}, "
        "{{ order_total }}, {{ payment_method }}</mj-text></mj-column></mj-section></mj-body></mjml>",
        text_content="{{ shipping_address }}",
    )
    context = order_confirmation_context(order, "en")
    subject, html, text = TemplateRenderer().render("order_confirmation", context, "en")
    assert order.shipping_name in subject
    assert "123 Main Street, Floor 3, New York, NY 10001" in text
    assert "USD 104.87, Credit Card" in html


@pytest.mark.parametrize(
    "template_type, changes",
    [
        ("shipping_confirmation", {"status": "shipped"}),
        ("delivery_confirmation", {"status": "delivered"}),
        ("refund_notification", {"status": "refunded"}),
        ("admin_new_order", {"payment_status": "paid"}),
    ],
)
def test_other_order_emails_get_what_their_templates_use(
    order, saved, django_site, settings, monkeypatch, template_type, changes
):
    settings.ADMIN_ORDER_EMAIL = "owner@test.spwig.com"
    for name in {template_type, "order_confirmation"}:
        _template(name, django_site)
    monkeypatch.setattr(Engine.get_default(), "string_if_invalid", "MISSING(%s)")
    saved(order, **changes)
    email = EmailOutbox.objects.get(template_type=template_type)
    for body in (email.html_body, email.text_body):
        assert re.findall(r"MISSING\((?!theme)[^)]*\)", body) == []


# --- Cancelling ---


@pytest.mark.parametrize("was_placed", [True, False])
def test_customer_hears_of_a_cancellation_only_if_they_had_an_order(
    unpaid, saved, django_site, admin_user, was_placed
):
    _template("order_cancelled", django_site)
    if was_placed:
        mark_placed(unpaid)
    client = APIClient()
    client.force_authenticate(admin_user)
    answer = client.post(
        reverse("admin_api:cancel_order", args=[unpaid.order_number]),
        {"reason": "No stock"},
        format="json",
    )
    assert answer.status_code == 200, answer.content
    emails = EmailOutbox.objects.filter(template_type="order_cancelled")
    assert emails.count() == was_placed
    if was_placed:
        assert f"/checkout/confirmation/{unpaid.order_number}/" in emails.get().text_body


def test_cancelled_campaign_runs_once_and_only_for_placed_orders(saved, announced):
    with mock.patch("loyalty.signals._trigger_order_campaigns") as trigger:
        attempt = saved(OrderFactory.build(user=UserFactory(), status="pending"))
        OrderService.cancel_by_staff(attempt)
        assert not trigger.called

        order = saved(
            OrderFactory.build(user=UserFactory(), status="pending", payment_status="paid")
        )
        trigger.reset_mock()
        saved(order, status="cancelled")
        saved(order, notes="Told the customer")
        assert [call.args[0] for call in trigger.call_args_list] == ["order_cancelled"]


def test_first_order_journey_does_not_count_attempts(saved):
    customer = UserFactory()
    with (
        mock.patch("email_marketing.signals._has_active_journey", return_value=True),
        mock.patch("email_marketing.services.journeys.trigger_event") as trigger,
    ):
        for _attempt in range(2):
            saved(OrderFactory.build(user=customer, status="cancelled", payment_status="unpaid"))
        assert not trigger.called
        for _order in range(2):
            saved(OrderFactory.build(user=customer, status="pending", payment_status="paid"))
        events = [call.args[0] for call in trigger.call_args_list]
    assert events == ["order_placed", "first_order", "order_placed"]
