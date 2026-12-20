"""Gift card work at the till has permissions of its own, and its errors and admin hide codes."""

import pytest
from django.contrib import admin
from django.core.cache import cache

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _role_with(**flags):
    from staff_roles.models import StaffRole

    StaffRole.objects.filter(group__name="POS Cashiers").update(
        pos_permissions={"pos_access": True, **flags}
    )
    cache.clear()


@pytest.fixture
def gift_card_product(product_with_stock):
    product_with_stock.product_type = "gift_card"
    product_with_stock.save(update_fields=["product_type"])
    return product_with_stock


class TestGiftCardPermissions:
    def test_selling_a_gift_card_needs_the_issue_permission(
        self, pos_client, gift_card_product, open_shift
    ):
        _role_with(pos_gift_card_issue=False)

        response = pos_client.post(
            "/api/pos/cart/items/", {"product_id": gift_card_product.id, "quantity": 1}
        )

        assert response.status_code == 403

    def test_a_cashier_with_the_issue_permission_can_sell_a_gift_card(
        self, pos_client, gift_card_product, open_shift
    ):
        _role_with(pos_gift_card_issue=True)

        response = pos_client.post(
            "/api/pos/cart/items/", {"product_id": gift_card_product.id, "quantity": 1}
        )

        assert response.status_code != 403

    def test_checking_a_balance_needs_the_balance_permission(self, pos_client):
        _role_with(pos_gift_card_balance=False)

        response = pos_client.post("/api/pos/checkout/gift-card/balance/", {"code": "ABCD-1234"})

        assert response.status_code == 403


class TestPaymentRecordShowsNoGiftCardCode:
    def test_the_admin_payment_row_shows_only_the_last_four_characters(self):
        from pos_app.admin import POSPaymentInline
        from pos_app.models import POSPayment

        inline = POSPaymentInline(POSPayment, admin.site)
        payment = POSPayment(gift_card_code="GIFT-SECRET-WXYZ")

        shown = inline.gift_card(payment)

        assert shown.endswith("WXYZ")
        assert "SECRET" not in shown
        assert "gift_card_code" not in inline.fields
        assert set(inline.fields) <= set(inline.readonly_fields)
