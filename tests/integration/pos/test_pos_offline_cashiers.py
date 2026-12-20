"""
Offline sales are recorded under the cashier who made them, whoever uploads them.

The till records the cashier of each offline sale and uploads it under them, also when
another cashier is signed in by then (a change of shift). A sale the store has already
recorded is accepted again without doing anything twice.
"""

import uuid

import pytest
from django.utils import timezone

from tests.factories import UserFactory
from tests.helpers import assert_pos_success

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

URL = "/api/pos/sync/offline-transactions/"


def _sale(terminal, cashier_id, product, local_id=None):
    price = product.price.amount
    return {
        "local_id": local_id or f"offline-{uuid.uuid4().hex[:12]}",
        "terminal_uuid": str(terminal.uuid),
        "cashier_id": cashier_id,
        "items": [{"product_id": product.id, "quantity": 1, "unit_price": str(price)}],
        "payments": [{"method": "cash", "amount": str(price)}],
        "voucher_codes": [],
        "created_at": timezone.now().isoformat(),
    }


def _upload(pos_client, sale):
    return assert_pos_success(pos_client.post(URL, {"transactions": [sale]}, format="json"))


class TestAnotherCashiersSale:
    def test_is_recorded_under_them_and_the_uploader_kept(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        pos_manager_user,
        product_with_stock,
        open_shift,
        manager_open_shift,
    ):
        from orders.models import Order

        sale = _sale(pos_terminal, pos_manager_user.id, product_with_stock)

        data = _upload(pos_client, sale)

        assert (data["processed"], data["failed"], data["errors"]) == (1, 0, [])
        order = Order.objects.get(external_id=sale["local_id"])
        assert order.cashier == pos_manager_user
        assert order.metadata["uploaded_by"]["id"] == pos_staff_user.id
        # Its payment counts in the shift it was made in, and staff see who uploaded it
        assert order.pos_payments.get().shift == manager_open_shift
        assert order.order_notes.filter(note__contains="uploaded by").exists()

    def test_own_sale_names_no_uploader(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from orders.models import Order

        sale = _sale(pos_terminal, pos_staff_user.id, product_with_stock)

        _upload(pos_client, sale)

        assert "uploaded_by" not in Order.objects.get(external_id=sale["local_id"]).metadata

    @pytest.mark.parametrize("who", ["unknown", "inactive", "no_role"])
    def test_without_till_access_is_still_recorded_and_flagged(
        self,
        who,
        pos_client,
        pos_terminal,
        pos_staff_user,
        pos_manager_user,
        product_with_stock,
        open_shift,
    ):
        """The sale is paid and the goods gone: refusing it would lose it for good."""
        from orders.models import Order

        if who == "unknown":
            cashier_id = 987654
        elif who == "inactive":
            pos_manager_user.is_active = False
            pos_manager_user.save(update_fields=["is_active"])
            cashier_id = pos_manager_user.id
        else:
            cashier_id = UserFactory(is_staff=True).id
        sale = _sale(pos_terminal, cashier_id, product_with_stock)

        data = _upload(pos_client, sale)

        assert (data["processed"], data["failed"]) == (1, 0)
        assert "OFFLINE_CASHIER_UNVERIFIED" in {w["code"] for w in data["warnings"]}
        assert Order.objects.filter(external_id=sale["local_id"]).exists()

    def test_from_a_till_they_are_not_assigned_to_is_recorded_and_flagged(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        pos_manager_user,
        product_with_stock,
        open_shift,
    ):
        pos_terminal.assigned_users.add(pos_staff_user)
        sale = _sale(pos_terminal, pos_manager_user.id, product_with_stock)

        data = _upload(pos_client, sale)

        assert (data["processed"], data["failed"]) == (1, 0)
        assert "OFFLINE_CASHIER_UNVERIFIED" in {w["code"] for w in data["warnings"]}


class TestPaidSalesOfThingsRemovedSince:
    def test_a_sale_from_a_till_deactivated_since_is_recorded_and_flagged(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from orders.models import Order

        sale = _sale(pos_terminal, pos_staff_user.id, product_with_stock)
        pos_terminal.is_active = False
        pos_terminal.save(update_fields=["is_active"])

        data = _upload(pos_client, sale)

        assert (data["processed"], data["failed"]) == (1, 0)
        assert "OFFLINE_TERMINAL_INACTIVE" in {w["code"] for w in data["warnings"]}
        assert Order.objects.filter(external_id=sale["local_id"]).exists()

    def test_a_sale_of_a_variant_deleted_since_is_recorded_and_flagged(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from orders.models import Order

        sale = _sale(pos_terminal, pos_staff_user.id, product_with_stock)
        sale["items"][0]["variant_id"] = 987654

        data = _upload(pos_client, sale)

        assert (data["processed"], data["failed"]) == (1, 0)
        assert "OFFLINE_VARIANT_DELETED" in {w["code"] for w in data["warnings"]}
        assert Order.objects.filter(external_id=sale["local_id"]).exists()


class TestSaleSentAgain:
    def test_is_answered_as_accepted_and_recorded_once(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from orders.models import Order

        sale = _sale(pos_terminal, pos_staff_user.id, product_with_stock, local_id="sent-twice")
        first = _upload(pos_client, sale)
        assert first["already_recorded"] == []

        again = pos_client.post(URL, {"transactions": [sale]}, format="json")

        assert again.status_code == 200
        assert again.json() == {
            "success": True,
            "processed": 1,
            "failed": 0,
            "errors": [],
            "warnings": [],
            "already_recorded": ["sent-twice"],
        }
        assert Order.objects.filter(external_id="sent-twice").count() == 1


class TestWhatTheServerCannotCheckOffline:
    def test_an_offline_discount_standing_on_an_approval_is_flagged_and_names_the_approver(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        pos_manager_user,
        manager_discount_config,
        product_with_stock,
        open_shift,
    ):
        from orders.models import Order

        sale = _sale(pos_terminal, pos_staff_user.id, product_with_stock)
        sale["items"][0]["manual_discount"] = {
            "percent": "10",
            "amount": str(product_with_stock.price.amount / 10),
            "approved_by_id": pos_manager_user.id,
        }
        sale["payments"][0]["amount"] = str(product_with_stock.price.amount * 9 / 10)

        data = _upload(pos_client, sale)

        assert "OFFLINE_APPROVAL_UNVERIFIED" in {w["code"] for w in data["warnings"]}
        order = Order.objects.get(external_id=sale["local_id"])
        assert order.metadata["offline_approvals"] == [
            {"approved_by_id": pos_manager_user.id, "scope": "item"}
        ]

    def test_a_sale_uploaded_under_another_cashiers_name_is_flagged(
        self,
        pos_client,
        pos_terminal,
        pos_manager_user,
        product_with_stock,
        open_shift,
        manager_open_shift,
    ):
        sale = _sale(pos_terminal, pos_manager_user.id, product_with_stock)

        data = _upload(pos_client, sale)

        assert "OFFLINE_CASHIER_NAMED" in {w["code"] for w in data["warnings"]}

    def test_a_sale_of_an_unknown_cashier_is_booked_to_no_shift(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from orders.models import Order

        sale = _sale(pos_terminal, 99999999, product_with_stock)

        data = _upload(pos_client, sale)

        codes = {w["code"] for w in data["warnings"]}
        order = Order.objects.get(external_id=sale["local_id"])
        assert "SALE_SHIFT_UNVERIFIED" in codes
        assert order.pos_payments.get().shift is None

    def test_a_cashiers_own_sale_raises_neither_flag(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        data = _upload(pos_client, _sale(pos_terminal, pos_staff_user.id, product_with_stock))

        assert data["warnings"] == []
