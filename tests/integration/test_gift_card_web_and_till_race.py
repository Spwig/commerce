"""
A web checkout and a till sale racing for the last of a gift card can't both spend it.

A web checkout holds the card's value while the customer pays; the till takes it at
once. Both lock the card's row before they look at what it has, so whichever comes
second waits for the first and then sees what is left. Before the till counted the
holds, it waited for the lock and then took the whole balance anyway, and the web
order was paid without its gift card money.
"""

import threading
import time
from decimal import Decimal

import pytest
from django.db import connection, transaction
from djmoney.money import Money

from catalog.models import GiftCard
from catalog.services.gift_card_service import GiftCardService
from catalog.services.gift_card_tender_service import (
    GiftCardTenderError,
    GiftCardTenderService,
    InsufficientGiftCardBalance,
)
from payment_providers.models import PaymentTransaction
from tests.factories import CheckoutSessionFactory, OrderFactory, ProductFactory

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


def _wait_until_a_session_waits_for_a_lock(timeout=20.0):
    """Block until another connection to this database is waiting on a lock."""
    deadline = time.monotonic() + timeout
    with connection.cursor() as cursor:
        while time.monotonic() < deadline:
            # Read inside a transaction, the activity view is a snapshot unless cleared
            cursor.execute("SELECT pg_stat_clear_snapshot()")
            cursor.execute(
                "SELECT count(*) FROM pg_stat_activity "
                "WHERE datname = current_database() AND wait_event_type = 'Lock' "
                "AND pid <> pg_backend_pid()"
            )
            if cursor.fetchone()[0]:
                return True
            time.sleep(0.02)
    return False


def _race(first, second):
    """
    Run ``first`` in a transaction that stays open until ``second`` waits on its lock.

    Each returns True when it spent the card. Returns both results.
    """
    first_has_the_card = threading.Event()
    results = {}
    errors = []

    def run_first():
        try:
            with transaction.atomic():
                results["first"] = first()
                first_has_the_card.set()
                assert _wait_until_a_session_waits_for_a_lock()
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
            first_has_the_card.set()
        finally:
            connection.close()

    def run_second():
        try:
            assert first_has_the_card.wait(timeout=20)
            results["second"] = second()
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=run_first), threading.Thread(target=run_second)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == []
    return results["first"], results["second"]


@pytest.fixture
def card(site_settings):
    return GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card", status="published"),
        initial_value=Money(Decimal("50.00"), "USD"),
        recipient_email="recipient@example.test",
        is_active=True,
    )


@pytest.fixture
def web_checkout(site_settings):
    return CheckoutSessionFactory()


def _web_holds(session, card):
    def hold():
        try:
            GiftCardTenderService.authorize_for_session(
                session, card.code, amount=Money(Decimal("50.00"), "USD")
            )
            return True
        except (GiftCardTenderError, InsufficientGiftCardBalance):
            return False

    return hold


def _till_takes(card):
    def take():
        ok, _message = GiftCardService.deduct_balance(card.code, Decimal("50.00"))
        return ok

    return take


def _live_holds(card):
    return PaymentTransaction.objects.filter(
        gift_card=card, transaction_type="authorize", status="authorized"
    )


def test_till_waiting_on_a_web_hold_does_not_take_the_held_value(card, web_checkout):
    web, till = _race(_web_holds(web_checkout, card), _till_takes(card))

    assert (web, till) == (True, False)
    card.refresh_from_db()
    assert card.current_balance.amount == Decimal("50.00")
    hold = _live_holds(card).get()

    # And the web order gets its money when it is paid
    order = OrderFactory(total_amount=Decimal("50.00"), payment_status="unpaid")
    PaymentTransaction.objects.filter(pk=hold.pk).update(order=order)
    (capture,) = GiftCardTenderService.capture_for_order(order)
    assert capture.amount == Money(Decimal("50.00"), "USD")
    card.refresh_from_db()
    assert card.current_balance.amount == Decimal("0.00")


def test_web_checkout_waiting_on_a_till_sale_cannot_hold_what_it_took(card, web_checkout):
    till, web = _race(_till_takes(card), _web_holds(web_checkout, card))

    assert (till, web) == (True, False)
    card.refresh_from_db()
    assert card.current_balance.amount == Decimal("0.00")
    assert not _live_holds(card).exists()
