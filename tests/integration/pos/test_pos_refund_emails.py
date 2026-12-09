"""Customers hear of refunds at the till, full or partial."""

from decimal import Decimal

import pytest

from email_system.models import EmailOutbox
from tests.factories import OrderFactory, OrderItemFactory
from tests.integration.test_order_placed import _template

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.pos]


@pytest.fixture(autouse=True)
def mail(email_account, django_site):
    for template_type in ("order_confirmation", "refund_notification"):
        _template(template_type, django_site)


def _emails():
    return list(EmailOutbox.objects.filter(template_type="refund_notification"))


@pytest.fixture
def sale(pos_terminal, pos_manager_user, manager_open_shift, site_settings):
    """Two units sold at the till."""

    def sale(**fields):
        order = OrderFactory(
            channel="pos",
            pos_terminal=pos_terminal,
            cashier=pos_manager_user,
            payment_status="paid",
            subtotal=Decimal("20.00"),
            tax_amount=Decimal("0"),
            shipping_cost=Decimal("0"),
            total_amount=Decimal("20.00"),
            **fields,
        )
        return OrderItemFactory(order=order, quantity=2, unit_price=Decimal("10.00"))

    return sale


@pytest.fixture
def refund_at_till(pos_manager_client, django_capture_on_commit_callbacks):
    def refund_at_till(item, quantity=None):
        data = {"refund_type": "full", "refund_method": "cash", "reason": "damaged"}
        if quantity:
            data |= {
                "refund_type": "partial",
                "items": [{"order_item_id": item.id, "quantity": quantity}],
            }
        with django_capture_on_commit_callbacks(execute=True):
            answer = pos_manager_client.post(
                f"/api/pos/orders/{item.order_id}/refund/", data, format="json"
            )
        assert answer.status_code == 200, answer.content

    return refund_at_till


@pytest.mark.parametrize("quantity, amount", [(None, "20.00"), (1, "10.00")])
def test_refund_at_the_till(sale, refund_at_till, quantity, amount):
    refund_at_till(sale(), quantity)
    (email,) = _emails()
    assert f"USD {amount}" in email.text_body
    assert "Cash" in email.text_body
    assert "business days" not in email.text_body


def test_part_of_a_walk_in_sale_is_not_reported_to_the_cashier(
    sale, refund_at_till, pos_manager_user
):
    """Without a customer, the till puts the cashier on the order."""
    refund_at_till(sale(user=pos_manager_user), 1)
    assert _emails() == []
