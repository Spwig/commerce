"""
One card reader payment pays for one sale, on the till it was raised for.

A reader payment's id used to be accepted again for any number of sales, and for a payment
raised on another till or in another currency.
"""

from decimal import Decimal
from unittest import mock

import pytest
from django.db import IntegrityError, transaction

from tests.helpers import assert_pos_success
from tests.integration.pos.test_pos_checkout import SPLIT_URL, _add_item_to_cart

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

LOOKUP = "pos_api.views.terminal_provider._get_provider_instance"
TERMINAL_URL = "/api/pos/checkout/terminal-card/"


def _reader(answer):
    reader = mock.MagicMock()
    reader.capture_payment_intent.return_value = answer
    return mock.patch(
        LOOKUP, return_value=(reader, mock.MagicMock(provider_key="stripe_terminal"), None)
    )


def _paid(terminal, amount="25.00", **extra):
    return {
        "success": True,
        "status": "succeeded",
        "amount": Decimal(amount),
        "currency": "USD",
        "metadata": {"terminal_uuid": str(terminal.uuid)},
        **extra,
    }


def test_a_reader_payment_pays_one_sale(pos_client, pos_terminal, open_shift, product_with_stock):
    from orders.models import Order

    _add_item_to_cart(pos_client, product_with_stock, quantity=1)
    with _reader(_paid(pos_terminal)):
        first = assert_pos_success(
            pos_client.post(TERMINAL_URL, {"provider_payment_id": "pi_once"}, format="json")
        )

        # The same sale sent again, its cart already cleared: answered with that sale
        again = pos_client.post(TERMINAL_URL, {"provider_payment_id": "pi_once"}, format="json")
        assert again.status_code == 200
        assert again.json()["already_recorded"] is True
        assert again.json()["order"]["order_number"] == first["order"]["order_number"]

        # Another sale paid with the same reader payment: refused
        _add_item_to_cart(pos_client, product_with_stock, quantity=1)
        other = pos_client.post(TERMINAL_URL, {"provider_payment_id": "pi_once"}, format="json")
        assert other.status_code == 409
        assert other.json()["error"]["code"] == "PAYMENT_ALREADY_USED"

        split = pos_client.post(
            SPLIT_URL,
            {
                "payments": [
                    {"method": "terminal_card", "amount": "25.00", "provider_payment_id": "pi_once"}
                ]
            },
            format="json",
        )
        assert split.status_code == 409

    assert Order.objects.filter(channel="pos").count() == 1


def test_one_split_cant_use_a_reader_payment_twice(pos_client, open_shift, product_with_stock):
    _add_item_to_cart(pos_client, product_with_stock, quantity=1)
    response = pos_client.post(
        SPLIT_URL,
        {
            "payments": [
                {"method": "terminal_card", "amount": "12.50", "provider_payment_id": "pi_twice"},
                {"method": "terminal_card", "amount": "12.50", "provider_payment_id": "pi_twice"},
            ]
        },
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "DUPLICATE_PAYMENT_ID"


@pytest.mark.parametrize(
    "answer",
    [{"metadata": {"terminal_uuid": "00000000-0000-0000-0000-000000000000"}}, {"currency": "EUR"}],
)
def test_a_payment_raised_for_another_till_or_currency_is_refused(
    answer, pos_client, pos_terminal, open_shift, product_with_stock
):
    from orders.models import Order

    _add_item_to_cart(pos_client, product_with_stock, quantity=1)
    with _reader(_paid(pos_terminal, **answer)):
        response = pos_client.post(TERMINAL_URL, {"provider_payment_id": "pi_x"}, format="json")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "PAYMENT_MISMATCH"
    assert not Order.objects.filter(channel="pos").exists()


def test_the_database_holds_one_payment_per_reader_payment(db):
    from pos_app.models import POSPayment
    from tests.factories import OrderFactory

    order = OrderFactory()
    POSPayment.objects.create(
        order=order, method="terminal_card", amount=Decimal("1"), provider_payment_id="pi_db"
    )
    POSPayment.objects.create(order=order, method="cash", amount=Decimal("1"))
    POSPayment.objects.create(order=order, method="cash", amount=Decimal("1"))  # "" repeats
    with pytest.raises(IntegrityError), transaction.atomic():
        POSPayment.objects.create(
            order=order, method="terminal_card", amount=Decimal("1"), provider_payment_id="pi_db"
        )
