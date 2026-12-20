"""
The till spends only what web checkouts have not reserved on a gift card.

A web checkout places a hold on a gift card while the customer pays, and the card
is debited when the order is paid. The till used to ignore those holds: it showed
and took the card's whole balance, so the web order's capture then failed and the
order stayed paid without its gift card money.

- ``validate_card`` shows the available balance: the balance less live holds.
- ``deduct_balance`` refuses to take more than that.
- ``adjust_balance`` refuses to take a card below what is held on it.
- ``deduct_up_to`` (offline sales) never goes negative, leaves the holds alone, and
  takes nothing from a card that is missing, deactivated, expired or in another
  currency.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone
from djmoney.money import Money

from catalog.models import GiftCard, GiftCardTransaction
from catalog.services.gift_card_service import GiftCardService
from catalog.services.gift_card_tender_service import GiftCardTenderService
from payment_providers.models import PaymentTransaction
from tests.factories import CheckoutSessionFactory, OrderFactory, ProductFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _card(value="100.00", currency="USD", **fields):
    return GiftCard.objects.create(
        product=ProductFactory(product_type="gift_card", status="published"),
        initial_value=Money(Decimal(value), currency),
        recipient_email="recipient@example.test",
        is_active=True,
        **fields,
    )


def _web_hold(card, amount):
    """A web checkout's hold on ``card``, placed the way checkout places it."""
    return GiftCardTenderService.authorize_for_session(
        CheckoutSessionFactory(),
        card.code,
        amount=Money(Decimal(amount), card.current_balance.currency),
    )


def _balance(card):
    card.refresh_from_db()
    return card.current_balance.amount


class TestValidateCard:
    def test_till_is_shown_the_balance_less_web_holds(self):
        card = _card("100.00")
        _web_hold(card, "70.00")

        assert GiftCardService.validate_card(card.code) == (True, Decimal("30.00"))

    def test_till_is_shown_the_whole_balance_when_nothing_is_held(self):
        card = _card("100.00")

        assert GiftCardService.validate_card(card.code) == (True, Decimal("100.00"))

    def test_released_hold_is_the_tills_to_spend_again(self):
        card = _card("100.00")
        hold = _web_hold(card, "70.00")
        PaymentTransaction.objects.filter(pk=hold.pk).update(status="voided")

        assert GiftCardService.validate_card(card.code) == (True, Decimal("100.00"))

    def test_fully_held_card_shows_nothing_available_never_a_negative(self):
        card = _card("100.00")
        _web_hold(card, "100.00")
        # The stored balance fell below the hold (spent before this fix): never negative
        GiftCard.objects.filter(pk=card.pk).update(current_balance=Decimal("40.00"))

        assert GiftCardService.validate_card(card.code) == (True, Decimal("0"))


class TestBalanceLookup:
    def test_balance_page_shows_what_the_card_can_still_spend(self):
        card = _card("100.00")
        _web_hold(card, "70.00")

        info = GiftCardService.check_balance(card.code)

        assert info["current_balance"]["amount"] == "100.00"
        assert info["available_balance"] == {"amount": "30.00", "currency": "USD"}
        assert info["held_amount"] == {"amount": "70.00", "currency": "USD"}

    def test_balance_lookup_api_returns_what_can_be_spent(self, client, site_settings):
        card = _card("100.00")
        _web_hold(card, "30.00")

        response = client.post(
            "/api/catalog/gift-cards/check-balance/",
            {"code": card.code},
            content_type="application/json",
        )

        assert response.status_code == 200, response.content
        data = response.json()
        assert data["current_balance"]["amount"] == "100.00"
        assert data["available_balance"]["amount"] == "70.00"
        assert data["held_amount"]["amount"] == "30.00"

    def test_nothing_held_shows_the_whole_balance_as_available(self):
        card = _card("100.00")

        info = GiftCardService.check_balance(card.code)

        assert Decimal(info["available_balance"]["amount"]) == Decimal("100.00")
        assert Decimal(info["held_amount"]["amount"]) == Decimal("0")

    def test_balance_page_has_a_line_for_what_is_reserved(self, client, site_settings):
        from django.urls import reverse

        page = client.get(reverse("catalog:gift_card_balance"))

        assert page.status_code == 200
        content = page.content.decode()
        assert 'id="gc-reserved"' in content
        assert "Reserved for an order in progress:" in content


class TestDeductBalance:
    def test_till_cannot_take_value_a_web_checkout_holds(self):
        card = _card("100.00")
        _web_hold(card, "70.00")

        ok, message = GiftCardService.deduct_balance(card.code, Decimal("40.00"))

        assert ok is False
        assert "30.00" in str(message), message
        assert _balance(card) == Decimal("100.00")
        assert not GiftCardTransaction.objects.filter(gift_card=card).exists()

    def test_till_can_take_what_is_not_held(self):
        card = _card("100.00")
        hold = _web_hold(card, "70.00")

        ok, message = GiftCardService.deduct_balance(card.code, Decimal("30.00"))

        assert ok is True, message
        assert _balance(card) == Decimal("70.00")
        assert GiftCardService.validate_card(card.code) == (True, Decimal("0.00"))
        # And the web checkout's hold is still there for its order
        hold.refresh_from_db()
        assert hold.status == "authorized"

    def test_web_order_is_charged_after_the_till_took_the_rest(self):
        """The hold the till left alone is still on the card when the web order is paid."""
        card = _card("100.00")
        hold = _web_hold(card, "70.00")
        assert GiftCardService.deduct_balance(card.code, Decimal("30.00"))[0]

        order = OrderFactory(total_amount=Decimal("70.00"), payment_status="unpaid")
        PaymentTransaction.objects.filter(pk=hold.pk).update(order=order)
        captures = GiftCardTenderService.capture_for_order(order)

        assert [c.amount.amount for c in captures] == [Decimal("70.00")]
        assert _balance(card) == Decimal("0.00")


class TestAdjustBalance:
    def test_staff_cannot_take_a_card_below_what_is_held_on_it(self):
        card = _card("100.00")
        _web_hold(card, "70.00")

        with pytest.raises(ValidationError):
            card.adjust_balance(Money(Decimal("-31.00"), "USD"), reason="correction")

        assert _balance(card) == Decimal("100.00")
        assert not GiftCardTransaction.objects.filter(
            gift_card=card, transaction_type="adjustment"
        ).exists()

    def test_staff_can_take_off_what_is_not_held(self):
        card = _card("100.00")
        _web_hold(card, "70.00")

        card.adjust_balance(Money(Decimal("-30.00"), "USD"), reason="correction")

        assert _balance(card) == Decimal("70.00")

    def test_staff_can_top_up_a_card_whose_balance_is_all_held(self):
        card = _card("100.00")
        _web_hold(card, "100.00")

        card.adjust_balance(Money(Decimal("5.00"), "USD"), reason="goodwill")

        assert _balance(card) == Decimal("105.00")


class TestDeductUpTo:
    def test_takes_the_whole_amount_when_the_card_covers_it(self):
        card = _card("100.00")
        order = OrderFactory()

        taken, ledger, problem = GiftCardService.deduct_up_to(
            card.code, Money(Decimal("40.00"), "USD"), order=order, notes="offline sale"
        )

        assert taken == Money(Decimal("40.00"), "USD")
        assert problem == ""
        assert ledger.order == order
        assert ledger.amount == Money(Decimal("-40.00"), "USD")
        assert _balance(card) == Decimal("60.00")

    def test_takes_what_the_card_has_and_says_so(self):
        card = _card("15.00")

        taken, ledger, problem = GiftCardService.deduct_up_to(
            card.code, Money(Decimal("40.00"), "USD")
        )

        assert taken == Money(Decimal("15.00"), "USD")
        assert ledger is not None
        assert "15.00" in str(problem)
        assert _balance(card) == Decimal("0.00")

    def test_leaves_web_holds_alone(self):
        card = _card("100.00")
        hold = _web_hold(card, "70.00")

        taken, _ledger, problem = GiftCardService.deduct_up_to(
            card.code, Money(Decimal("50.00"), "USD")
        )

        assert taken == Money(Decimal("30.00"), "USD")
        assert problem
        assert _balance(card) == Decimal("70.00")
        hold.refresh_from_db()
        assert hold.status == "authorized"

    def test_never_takes_a_card_below_zero(self):
        card = _card("100.00")
        _web_hold(card, "100.00")
        GiftCard.objects.filter(pk=card.pk).update(current_balance=Decimal("10.00"))

        taken, ledger, problem = GiftCardService.deduct_up_to(
            card.code, Money(Decimal("25.00"), "USD")
        )

        assert taken == Money(Decimal("0"), "USD")
        assert ledger is None
        assert problem
        assert _balance(card) == Decimal("10.00")

    def test_finds_a_card_typed_in_lower_case(self):
        card = _card("100.00")

        taken, _ledger, problem = GiftCardService.deduct_up_to(
            card.code.lower(), Money(Decimal("25.00"), "USD")
        )

        assert (taken.amount, problem) == (Decimal("25.00"), "")
        assert _balance(card) == Decimal("75.00")

    @pytest.mark.parametrize(
        "unusable, words",
        [
            ("missing", "no gift card"),
            ("deactivated", "deactivated"),
            ("expired", "expired"),
            ("other_currency", "EUR"),
        ],
    )
    def test_unusable_card_gives_nothing(self, unusable, words):
        card = _card("100.00", currency="EUR" if unusable == "other_currency" else "USD")
        code = card.code
        if unusable == "missing":
            code = "GC-NONE-NONE-NONE"
        elif unusable == "deactivated":
            GiftCard.objects.filter(pk=card.pk).update(is_active=False)
        elif unusable == "expired":
            GiftCard.objects.filter(pk=card.pk).update(
                expires_at=timezone.now() - timedelta(minutes=1)
            )

        taken, ledger, problem = GiftCardService.deduct_up_to(code, Money(Decimal("25.00"), "USD"))

        assert taken == Money(Decimal("0"), "USD")
        assert ledger is None
        assert words in str(problem), problem
        assert _balance(card) == Decimal("100.00")
        assert not GiftCardTransaction.objects.filter(gift_card=card).exists()
