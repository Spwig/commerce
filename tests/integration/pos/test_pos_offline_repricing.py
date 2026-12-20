"""
Offline till sales are priced as the till prices a sale online, and never refused for money.

The upload used to require payments to equal the sum of the lines, so a sale with a voucher,
or with tax added to its prices, was refused with a 400 on every upload and never reached
the store. Now the sale is priced server-side (lines, less vouchers under their rules and
limits, plus tax) and any difference is recorded for staff.
"""

import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from tests.factories import TaxRateFactory, VoucherFactory
from tests.helpers import assert_pos_success

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

URL = "/api/pos/sync/offline-transactions/"


def _upload(
    pos_client,
    terminal,
    cashier,
    product,
    payments,
    voucher_codes=None,
    local_id=None,
    created_at=None,
    **extra,
):
    transaction = {
        "local_id": local_id or f"offline-{uuid.uuid4().hex[:12]}",
        "terminal_uuid": str(terminal.uuid),
        "cashier_id": cashier.id,
        "items": [
            {"product_id": product.id, "quantity": 2, "unit_price": str(product.price.amount)}
        ],
        "payments": payments,
        "created_at": (created_at or timezone.now()).isoformat(),
        **extra,
    }
    if voucher_codes is not None:
        transaction["voucher_codes"] = voucher_codes
    response = pos_client.post(URL, {"transactions": [transaction]}, format="json")
    return assert_pos_success(response), transaction["local_id"]


@pytest.fixture
def cashier_may_take_off_twenty_percent(pos_staff_user):
    """The cashier's role lets them give up to 20% off (pos_discount_max_percent)."""
    from django.core.cache import cache

    from staff_roles.models import StaffRole

    StaffRole.objects.filter(group__name="POS Cashiers").update(
        pos_permissions={"pos_access": True, "pos_discount_max_percent": 20}
    )
    cache.clear()


@pytest.fixture
def long_shift(open_shift):
    """The cashier's shift has been open for 90 days, so it covers sales made long ago."""
    from pos_app.models import POSShift

    POSShift.objects.filter(pk=open_shift.pk).update(started_at=timezone.now() - timedelta(days=90))
    return open_shift


@pytest.fixture
def moved_to_1_9_2_an_hour_ago():
    """The store moved to 1.9.2 an hour ago."""
    from unittest import mock

    since = timezone.now() - timedelta(hours=1)
    with mock.patch("pos_api.views.sync.offline_format_2_since", return_value=since):
        yield since


def _order(local_id):
    from orders.models import Order

    return Order.objects.get(external_id=local_id, channel="pos")


class TestOfflineSalesArePricedLikeOnline:
    def test_voucher_sale_is_paid_and_its_use_recorded(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from vouchers.models import VoucherUsage

        voucher = VoucherFactory(
            code="OFF10", discount_type="percentage", discount_value=Decimal("10.00")
        )
        lines = product_with_stock.price.amount * 2
        paid = lines - lines / 10

        data, local_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            [{"method": "cash", "amount": str(paid)}],
            voucher_codes=["OFF10"],
        )

        assert (data["processed"], data["failed"], data["warnings"]) == (1, 0, [])
        order = _order(local_id)
        assert order.payment_status == "paid"
        assert order.discount_amount.amount == lines / 10
        assert order.total_amount.amount == paid
        voucher.refresh_from_db()
        assert voucher.current_uses == 1
        assert VoucherUsage.objects.get(voucher=voucher).order == order

    def test_sale_with_tax_on_top_is_paid(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        TaxRateFactory(country="US", rate=Decimal("0.1000"))
        lines = product_with_stock.price.amount * 2
        with_tax = lines + lines / 10

        data, local_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            [{"method": "card", "amount": str(with_tax)}],
            voucher_codes=[],
        )

        assert (data["processed"], data["failed"], data["warnings"]) == (1, 0, [])
        order = _order(local_id)
        assert order.payment_status == "paid"
        assert order.tax_amount.amount == lines / 10
        assert order.total_amount.amount == with_tax

    def test_voucher_over_its_cap_leaves_the_sale_owing_its_discount(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from vouchers.models import VoucherUsage

        voucher = VoucherFactory(
            code="ONCE10",
            discount_type="percentage",
            discount_value=Decimal("10.00"),
            max_uses_total=1,
            current_uses=1,
        )
        lines = product_with_stock.price.amount * 2
        discount = lines / 10

        data, local_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            [{"method": "cash", "amount": str(lines - discount)}],
            voucher_codes=["ONCE10"],
        )

        assert (data["processed"], data["failed"]) == (1, 0)
        codes = [warning["code"] for warning in data["warnings"]]
        assert codes == ["VOUCHER_LIMIT", "PAYMENT_SHORTFALL"]
        order = _order(local_id)
        assert order.payment_status == "partially_paid"
        assert order.total_amount.amount == lines
        assert order.amount_paid.amount == lines - discount
        assert order.order_notes.filter(note__contains="ONCE10").exists()
        voucher.refresh_from_db()
        assert voucher.current_uses == 1
        assert not VoucherUsage.objects.filter(voucher=voucher).exists()

    def test_overpaid_sale_is_paid_and_the_refund_pointed_out(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        lines = product_with_stock.price.amount * 2

        data, local_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            [{"method": "card", "amount": str(lines + 7)}],
        )

        assert [warning["code"] for warning in data["warnings"]] == ["OVERPAYMENT"]
        order = _order(local_id)
        assert order.payment_status == "paid"
        assert "Refund" in order.order_notes.get().note

    def test_short_sale_from_the_new_till_is_kept_part_paid(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        """The till says which vouchers it applied, so an unexplained shortfall is owed."""
        lines = product_with_stock.price.amount * 2

        data, local_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            [{"method": "cash", "amount": str(lines - 5)}],
            voucher_codes=[],
        )

        assert [warning["code"] for warning in data["warnings"]] == ["PAYMENT_SHORTFALL"]
        order = _order(local_id)
        assert order.payment_status == "partially_paid"
        assert order.amount_paid.amount == lines - 5

    def test_short_sale_from_an_older_till_counts_its_discount_as_given(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        product_with_stock,
        open_shift,
        cashier_may_take_off_twenty_percent,
        moved_to_1_9_2_an_hour_ago,
        long_shift,
    ):
        """An older till sent no voucher codes: its shortfall is a discount it never told.

        Made before the store moved to 1.9.2, uploaded within 30 days of it, and no more
        than the cashier may take off (5 of 50 is 10%).
        """
        from vouchers.models import VoucherUsage

        lines = product_with_stock.price.amount * 2

        data, local_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            [{"method": "cash", "amount": str(lines - 5)}],
            created_at=moved_to_1_9_2_an_hour_ago - timedelta(days=2),
        )

        assert [warning["code"] for warning in data["warnings"]] == ["UNRECORDED_DISCOUNT"]
        order = _order(local_id)
        assert order.payment_status == "paid"
        assert order.total_amount.amount == order.amount_paid.amount == lines - 5
        assert order.discount_amount.amount == 5
        assert "voucher not recorded" in order.order_notes.get().note
        assert not VoucherUsage.objects.exists()

    def test_rounding_by_the_till_is_not_owed(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        lines = product_with_stock.price.amount * 2

        data, local_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            [{"method": "cash", "amount": str(lines - Decimal("0.01"))}],
        )

        assert data["warnings"] == []
        assert _order(local_id).payment_status == "paid"

    def test_repeated_upload_records_the_sale_and_its_voucher_once(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from orders.models import Order
        from vouchers.models import VoucherUsage

        voucher = VoucherFactory(
            code="TWICE10", discount_type="percentage", discount_value=Decimal("10.00")
        )
        lines = product_with_stock.price.amount * 2
        payments = [{"method": "cash", "amount": str(lines - lines / 10)}]

        for _attempt in range(2):
            data, local_id = _upload(
                pos_client,
                pos_terminal,
                pos_staff_user,
                product_with_stock,
                payments,
                voucher_codes=["TWICE10"],
                local_id="offline-repeat-1",
            )
            assert (data["processed"], data["failed"]) == (1, 0)

        assert Order.objects.filter(external_id="offline-repeat-1").count() == 1
        voucher.refresh_from_db()
        assert voucher.current_uses == 1
        assert VoucherUsage.objects.filter(voucher=voucher).count() == 1


class TestOfflineSaleWarningsLast:
    def test_gift_card_sold_offline_is_flagged_for_staff_to_issue(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        from tests.factories import ProductFactory

        gift_card = ProductFactory(
            product_type="gift_card", status="published", price=Decimal("50.00")
        )

        data, local_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            gift_card,
            [{"method": "cash", "amount": "100.00"}],
            voucher_codes=[],
        )

        assert [warning["code"] for warning in data["warnings"]] == ["GIFT_CARD_NOT_ISSUED"]
        assert "Issue them by hand" in _order(local_id).order_notes.get().note

    def test_a_repeated_upload_gives_the_first_warnings_again(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        lines = product_with_stock.price.amount * 2
        payments = [{"method": "cash", "amount": str(lines - 5)}]

        first, local_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            payments,
            voucher_codes=[],
            local_id="offline-warned-1",
        )
        again, _local_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            payments,
            voucher_codes=[],
            local_id="offline-warned-1",
        )

        assert [warning["code"] for warning in first["warnings"]] == ["PAYMENT_SHORTFALL"]
        assert again["already_recorded"] == ["offline-warned-1"]
        assert again["warnings"] == first["warnings"]
        assert _order(local_id).order_notes.count() == 1


class TestOfflineGiftCardAllowance:
    def test_a_card_that_paid_less_leaves_its_share_to_the_next_card(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift
    ):
        """$100 sale: $40 of gift card products, two $50 gift card payments, the first empty."""
        from djmoney.money import Money

        from catalog.models import GiftCard
        from tests.factories import ProductFactory

        gift_card_product = ProductFactory(
            product_type="gift_card", status="published", price=Decimal("40.00")
        )
        other = ProductFactory(status="published", price=Decimal("60.00"))
        empty, funded = (
            GiftCard.objects.create(
                product=gift_card_product,
                initial_value=Money(Decimal(value), "USD"),
                current_balance=Money(Decimal(balance), "USD"),
                is_active=True,
            )
            for value, balance in (("50.00", "50.00"), ("100.00", "100.00"))
        )
        # Spent: a new card can't be created at zero, it opens at its initial value
        GiftCard.objects.filter(pk=empty.pk).update(current_balance=Decimal("0.00"))
        transaction = {
            "local_id": "offline-allowance-1",
            "terminal_uuid": str(pos_terminal.uuid),
            "cashier_id": pos_staff_user.id,
            "items": [
                {"product_id": gift_card_product.id, "quantity": 1, "unit_price": "40.00"},
                {"product_id": other.id, "quantity": 1, "unit_price": "60.00"},
            ],
            "payments": [
                {"method": "gift_card", "amount": "50.00", "gift_card_code": empty.code},
                {"method": "gift_card", "amount": "50.00", "gift_card_code": funded.code},
            ],
            "voucher_codes": [],
            "created_at": timezone.now().isoformat(),
        }

        data = assert_pos_success(
            pos_client.post(URL, {"transactions": [transaction]}, format="json")
        )

        assert data["processed"] == 1, data
        order = _order("offline-allowance-1")
        # The funded card pays its whole 50, within the 60 of non-gift-card lines
        funded.refresh_from_db()
        assert funded.current_balance.amount == Decimal("50.00")
        assert order.amount_paid.amount == Decimal("50.00")
        assert order.payment_status == "partially_paid"


class TestOlderTillDiscountBounds:
    """An older till's unrecorded discount is taken at its word only within bounds."""

    def _short_sale(self, pos_client, terminal, cashier, product, created_at, short=5):
        lines = product.price.amount * 2
        return _upload(
            pos_client,
            terminal,
            cashier,
            product,
            [{"method": "cash", "amount": str(lines - short)}],
            created_at=created_at,
        )

    def test_more_than_the_cashier_may_take_off_waits_for_a_manager(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        product_with_stock,
        open_shift,
        cashier_may_take_off_twenty_percent,
        moved_to_1_9_2_an_hour_ago,
        long_shift,
    ):
        data, local_id = self._short_sale(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            moved_to_1_9_2_an_hour_ago - timedelta(days=1),
            short=15,  # 30% of 50
        )

        assert [w["code"] for w in data["warnings"]] == ["PAYMENT_SHORTFALL", "UNRECORDED_DISCOUNT"]
        order = _order(local_id)
        assert order.payment_status == "partially_paid"
        assert order.order_notes.filter(note__contains="a manager should accept").exists()

    def test_a_sale_made_after_the_move_waits_for_a_manager(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        product_with_stock,
        open_shift,
        cashier_may_take_off_twenty_percent,
        moved_to_1_9_2_an_hour_ago,
    ):
        data, local_id = self._short_sale(
            pos_client, pos_terminal, pos_staff_user, product_with_stock, timezone.now()
        )

        assert _order(local_id).payment_status == "partially_paid"

    def test_an_upload_more_than_30_days_after_the_move_waits_for_a_manager(
        self,
        pos_client,
        pos_terminal,
        pos_staff_user,
        product_with_stock,
        open_shift,
        cashier_may_take_off_twenty_percent,
        long_shift,
    ):
        from unittest import mock

        since = timezone.now() - timedelta(days=31)
        with mock.patch("pos_api.views.sync.offline_format_2_since", return_value=since):
            data, local_id = self._short_sale(
                pos_client,
                pos_terminal,
                pos_staff_user,
                product_with_stock,
                since - timedelta(days=1),
            )

        assert _order(local_id).payment_status == "partially_paid"

    def test_a_till_that_uploads_format_2_cant_send_a_later_old_format_sale(
        self, pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift, long_shift
    ):
        lines = product_with_stock.price.amount * 2
        paid = [{"method": "cash", "amount": str(lines)}]
        _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            paid,
            voucher_codes=[],
            format=2,
        )

        data, local_id = _upload(pos_client, pos_terminal, pos_staff_user, product_with_stock, paid)

        assert (data["processed"], data["failed"]) == (0, 1)

        # One made before the till moved to format 2 still goes through
        earlier, earlier_id = _upload(
            pos_client,
            pos_terminal,
            pos_staff_user,
            product_with_stock,
            paid,
            created_at=timezone.now() - timedelta(days=1),
        )
        assert (earlier["processed"], earlier["failed"]) == (1, 0)
