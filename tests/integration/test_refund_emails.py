"""Customers hear of every refund once, when the money has gone back."""

import re
import threading

import pytest
from django.db import connections
from django.template import Engine
from django.urls import reverse
from djmoney.money import Money
from rest_framework.test import APIClient

from email_system.management.commands.seed_email_templates import LANGUAGE_CODES
from email_system.models import EmailOutbox
from email_system.services.template_renderer import TemplateRenderer
from email_system.signals import refund_notification_context
from orders.models import Order, Refund, ReturnRequest
from orders.services.tender_refund_allocator import RefundUnclear
from payment_providers.models import PaymentTransaction
from tests.factories import ProductFactory
from tests.integration.test_order_placed import _template
from tests.integration.test_payment_retry import (  # noqa: F401  (fixtures)
    ADDRESS,
    FakeProvider,
    _pay,
    browser,
    method,
    product,
    providers,
    request_limits,
    shopper,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture(autouse=True)
def mail(email_account, django_site):
    for template_type in ("order_confirmation", "refund_notification", "return_refund_processed"):
        _template(template_type, django_site)


@pytest.fixture(autouse=True)
def provider_refunds(monkeypatch):
    """Let the provider give money back. Put "down" in the list to make it refuse."""
    problems = []

    def refund(self, transaction_id, amount=None, reason=None, metadata=None):
        if problems:
            return {"success": False, "message": "Provider is down"}
        return {"success": True, "provider_refund_id": f"re_{metadata['refund_id']}"[:100]}

    monkeypatch.setattr(FakeProvider, "refund", refund, raising=False)
    return problems


@pytest.fixture
def order(shopper, providers, method):
    """An order of 50.00 plus delivery, paid by card."""
    _pay(shopper, providers[0][0])
    order = Order.objects.get()
    PaymentTransaction.objects.filter(order=order).update(
        payment_method_type="card", payment_method_last4="4242"
    )
    return order


@pytest.fixture
def give_back(django_capture_on_commit_callbacks):
    """Refund an amount the way the admin does. Returns the refund."""

    def give_back(order, amount=None, **fields):
        refund = Refund.objects.create(
            order=order,
            refund_type="partial" if amount else "full",
            reason="customer_request",
            status="processing",
            total_amount=Money(amount, "USD") if amount else order.total_amount,
            **fields,
        )
        with django_capture_on_commit_callbacks(execute=True):
            refund.execute()
        return refund

    return give_back


@pytest.fixture
def set_refunded(django_capture_on_commit_callbacks):
    """Staff set the status of the order by hand."""

    def set_refunded(order):
        order = Order.objects.get(pk=order.pk)
        order.status = "refunded"
        with django_capture_on_commit_callbacks(execute=True):
            order.save()

    return set_refunded


def _emails(template_type="refund_notification"):
    return list(EmailOutbox.objects.filter(template_type=template_type).order_by("queued_at"))


def test_full_refund(order, give_back):
    give_back(order)
    (email,) = _emails()
    assert email.to_email == order.email
    for body in (email.html_body, email.text_body):
        assert f"USD {order.total_amount.amount}" in body
        assert "4242" in body
        assert "5-7 business days" in body


def test_each_partial_refund(order, give_back):
    give_back(order, "10.00")
    give_back(order, "5.50")
    first, second = _emails()
    assert "USD 10.00" in first.text_body and "USD 5.50" not in first.text_body
    assert "USD 5.50" in second.text_body and "USD 10.00" not in second.text_body


def test_refund_to_gift_card_and_card(shopper, providers, give_back):
    from tests.integration.test_checkout_session_tenders import _card

    card = _card(ProductFactory(product_type="gift_card", status="published"), "20.00")
    shopper.post("/api/checkout/tenders/gift-card/", {"code": card.code})
    _pay(shopper, providers[0][0])
    order = Order.objects.get()
    give_back(order)
    (email,) = _emails()
    rest = order.total_amount.amount - 20
    for body in (email.html_body, email.text_body):
        assert re.search(r"Gift Card\W+USD 20\.00", body)
        assert re.search(rf"USD {rest}", body)


def test_nothing_waits_for_the_bank_if_it_goes_to_a_gift_card(order):
    refund = Refund(order=order, total_amount=Money("20.00", "USD"))
    parts = [{"tender_type": "gift_card", "amount": Money("20.00", "USD"), "last4": ""}]
    context = refund_notification_context(refund, "en", parts)
    _subject, html, text = TemplateRenderer().render("refund_notification", context, "en")
    assert "business days" not in html + text


def test_running_it_again_sends_nothing(order, give_back, django_capture_on_commit_callbacks):
    refund = give_back(order)
    with django_capture_on_commit_callbacks(execute=True):
        refund.execute()
        Refund.objects.get(pk=refund.pk).execute()
    assert len(_emails()) == 1


def test_failed_refund_sends_nothing_and_the_retry_does(
    order, provider_refunds, give_back, django_capture_on_commit_callbacks
):
    provider_refunds.append("down")
    with pytest.raises(RefundUnclear):
        give_back(order)
    refund = Refund.objects.get()
    assert refund.status == "processing"
    assert _emails() == []

    provider_refunds.clear()
    with django_capture_on_commit_callbacks(execute=True):
        refund.execute()
    assert len(_emails()) == 1


def test_status_change_after_a_refund_sends_no_second_email(order, give_back, set_refunded):
    give_back(order)
    set_refunded(order)
    assert len(_emails()) == 1


def test_status_set_by_hand_without_a_refund_sends_one(order, set_refunded):
    set_refunded(order)
    set_refunded(order)
    (email,) = _emails()
    assert f"USD {order.total_amount.amount}" in email.text_body


def test_old_refunds(order, set_refunded, django_capture_on_commit_callbacks):
    """Refunds from before the upgrade were not announced. Only a status change does that."""
    old = Refund.objects.create(
        order=order, reason="damaged", status="completed", total_amount=Money("12.00", "USD")
    )
    with django_capture_on_commit_callbacks(execute=True):
        old.execute()
        old.save()
    assert _emails() == []
    set_refunded(order)
    (email,) = _emails()
    assert "USD 12.00" in email.text_body


def test_refund_from_the_merchant_app(order, admin_user, django_capture_on_commit_callbacks):
    client = APIClient()
    client.force_authenticate(admin_user)
    with django_capture_on_commit_callbacks(execute=True):
        answer = client.post(
            reverse("admin_api:initiate_refund", args=[order.order_number]),
            {"amount": "10.00", "reason": "Broken cap"},
            format="json",
        )
    assert answer.status_code == 200, answer.content
    (email,) = _emails()
    assert "USD 10.00" in email.text_body


def test_return_is_announced_when_the_money_goes_back(
    order, customer_user, django_capture_on_commit_callbacks
):
    request = ReturnRequest.objects.create(
        order=order, user=customer_user, reason="damaged", items_json=[], status="inspected"
    )
    with django_capture_on_commit_callbacks(execute=True):
        refund = request.process_refund({"total_amount": Money("30.00", "USD")})
    assert _emails("return_refund_processed") == []

    with django_capture_on_commit_callbacks(execute=True):
        refund.execute()
    (email,) = _emails("return_refund_processed")
    assert "USD 30.00" in email.text_body
    assert _emails() == []


# --- The template ---


@pytest.mark.parametrize("language", ["en", *LANGUAGE_CODES])
def test_refund_email_in_every_language(order, django_site, language, monkeypatch):
    _template("refund_notification", django_site, None if language == "en" else language)
    monkeypatch.setattr(Engine.get_default(), "string_if_invalid", "MISSING(%s)")
    refund = Refund(order=order, total_amount=Money("30.00", "USD"), reason="damaged")
    parts = [
        {"tender_type": "wallet", "amount": Money("10.00", "USD"), "last4": ""},
        {"tender_type": "gateway", "amount": Money("20.00", "USD"), "last4": "4242"},
    ]
    context = refund_notification_context(refund, language, parts)
    _subject, html, text = TemplateRenderer().render("refund_notification", context, language)
    for body in (html, text):
        assert re.findall(r"MISSING\((?!theme)[^)]*\)", body) == []
        for expected in ("USD 30.00", "USD 10.00", "USD 20.00", "4242", "5-7"):
            assert expected in body


@pytest.mark.django_db(transaction=True)
def test_two_clicks_at_the_same_moment_send_one_email(order, monkeypatch):
    refund = Refund.objects.create(
        order=order, reason="damaged", status="processing", total_amount=Money("10.00", "USD")
    )
    copies = [Refund.objects.get(pk=refund.pk) for _ in range(4)]
    together = threading.Barrier(len(copies))

    def click(copy):
        try:
            together.wait()
            copy.execute()
        finally:
            connections.close_all()

    threads = [threading.Thread(target=click, args=[copy]) for copy in copies]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(_emails()) == 1
    assert PaymentTransaction.objects.filter(transaction_type="refund").count() == 1
