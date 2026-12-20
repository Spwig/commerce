"""
Two tills charging the same two gift cards in opposite order don't deadlock.

A split payment used to lock and charge its gift cards in the order they were paid
with. Till one paying with cards A then B, and till two with B then A, each held one
card and waited for the other: the database broke the deadlock by failing one sale.
All the cards of a split are now locked first, in one order.
"""

import threading
import time
from decimal import Decimal
from unittest import mock

import pytest
from django.db import connection
from djmoney.money import Money
from rest_framework.test import APIClient

from catalog.models import GiftCard
from catalog.services.gift_card_service import GiftCardService
from orders.models import Order
from tests.factories import ProductFactory

pytestmark = [pytest.mark.integration, pytest.mark.pos, pytest.mark.django_db(transaction=True)]

SPLIT_URL = "/api/pos/checkout/split/"


def _wait_until_a_session_waits_for_a_lock(timeout=10.0):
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


def _card(value):
    return GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card", status="published"),
        initial_value=Money(Decimal(value), "USD"),
        recipient_email="recipient@example.test",
        is_active=True,
    )


def _till(token, terminal):
    client = APIClient()
    client.credentials(
        HTTP_AUTHORIZATION=f"Bearer {token.token}",
        HTTP_X_TERMINAL_UUID=str(terminal.uuid),
    )
    return client


def test_two_splits_with_the_same_cards_in_opposite_order_both_go_through(
    pos_access_token,
    pos_manager_access_token,
    pos_terminal,
    open_shift,
    manager_open_shift,
    product_no_inventory,
):
    """Not stock-tracked, so the two sales share no lock but their gift cards'."""
    one, two = _card("100.00"), _card("100.00")
    tills = {
        "till-one": (_till(pos_access_token, pos_terminal), [one, two]),
        "till-two": (_till(pos_manager_access_token, pos_terminal), [two, one]),
    }
    for client, _cards in tills.values():
        response = client.post("/api/pos/cart/items/", {"product_id": product_no_inventory.pk})
        assert response.status_code == 200, response.content

    real_deduct = GiftCardService.charge
    till_one_charged_a_card = threading.Event()

    def deduct(code, amount, order=None, notes=""):
        result = real_deduct(code, amount, order=order, notes=notes)
        if threading.current_thread().name == "till-one" and not till_one_charged_a_card.is_set():
            till_one_charged_a_card.set()
            # Keep the sale open, one card charged, until the other till waits on a lock
            _wait_until_a_session_waits_for_a_lock()
        return result

    responses, errors = {}, []

    def pay(name):
        client, cards = tills[name]
        try:
            responses[name] = client.post(
                SPLIT_URL,
                {
                    "payments": [
                        {"method": "gift_card", "amount": "6.25", "gift_card_code": card.code}
                        for card in cards
                    ]
                },
                format="json",
            )
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    with mock.patch.object(GiftCardService, "charge", deduct):
        first = threading.Thread(target=pay, args=("till-one",), name="till-one")
        first.start()
        till_one_charged_a_card.wait(timeout=20)
        second = threading.Thread(target=pay, args=("till-two",), name="till-two")
        second.start()
        for thread in (first, second):
            thread.join(timeout=60)

    assert not first.is_alive() and not second.is_alive()
    assert errors == []
    assert {name: r.status_code for name, r in responses.items()} == {
        "till-one": 200,
        "till-two": 200,
    }, {name: r.content for name, r in responses.items()}
    assert Order.objects.filter(channel="pos").count() == 2
    for card in (one, two):
        card.refresh_from_db()
        assert card.current_balance.amount == Decimal("87.50")
