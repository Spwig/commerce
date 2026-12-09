"""
Payments that are under way, or never finished, while the customer or staff go on.

The customer may have authorized a payment that the store captures later, owe the money
for an order placed by bank transfer, or change the cart before the first payment
arrives. None of these may undo the order, and nothing may be given away.
"""

import itertools
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.utils import timezone

from cart.models import CartItem, CheckoutSession
from catalog.models import BundleItem, LicenseKey, StockReservation
from catalog.services.stock_reservation import StockReservationService
from email_system.models import EmailOutbox
from orders.models import Order, OrderNote, OrderPlacement
from orders.services.order_release import release_forgotten_stock
from orders.services.order_service import OrderService
from orders.services.placement import order_placed
from payment_providers.models import PaymentIntent, PaymentTransaction
from payment_providers.services.checkout_attempts import (
    Closing,
    begin_confirmation,
    close_payment,
    give_up_payment,
)
from payment_providers.services.payment_orchestration_service import PaymentOrchestrationService
from payment_providers.services.tender_holds import detach_holds
from payment_providers.services.webhook_service import PaymentNotSyncedError, WebhookService
from payment_providers.tasks import cancel_abandoned_orders
from tests.factories import (
    ComponentRegistryFactory,
    OrderFactory,
    PaymentProviderAccountFactory,
    ProductFactory,
)
from tests.integration.test_order_placed import _template
from tests.integration.test_payment_retry import (  # noqa: F401
    ADDRESS,
    FakeProvider,
    _account_that_cannot_cancel,
    _other_product,
    _pay,
    _stock,
    _uses,
    browser,
    method,
    product,
    providers,
    request_limits,
    shopper,
    voucher,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.checkout]

MARK_PLACED = "payment_providers.services.payment_orchestration_service.PaymentOrchestrationService._mark_placed"


def _expire():
    PaymentIntent.objects.update(expires_at=timezone.now() - timedelta(hours=1))


def _cart(shopper):
    return [
        (i["product"]["id"], i["quantity"])
        for i in shopper.client.get("/api/cart/").json()["items"]
    ]


def _use_component(accounts, slug):
    accounts[0].component = ComponentRegistryFactory(slug=slug)
    accounts[0].save(update_fields=["component"])


class TestAuthorizedPayments:
    """The store captures the money when it ships. Until then the order is "unpaid"."""

    @pytest.fixture
    def authorized(self, shopper, providers):
        accounts, fakes = providers
        intent = shopper.start_payment(accounts[0])
        payment = fakes[accounts[0].pk].payments[intent.provider_intent_id]
        payment["status"] = "authorized"
        return intent, payment

    def test_task_leaves_the_authorization_alone(self, authorized):
        _expire()
        assert cancel_abandoned_orders() == {"cancelled": 0}
        assert authorized[1]["status"] == "authorized"
        assert Order.objects.get().status == "pending"

    def test_next_purchase_leaves_the_authorization_alone(
        self, shopper, providers, authorized, warehouse
    ):
        other = _other_product(warehouse, Decimal("10.00"))
        shopper.add(other)
        # The store hears of the authorization only now, and the page shows the old amount
        message = shopper.request_payment(expect=(400,))["message"]
        due = CheckoutSession.objects.get().amount_due
        assert "no longer in your cart" in message and str(due) in message
        second = _pay(shopper, providers[0][1])
        assert second.amount == due
        assert [i.product for i in second.order.items.all()] == [other]
        assert authorized[1]["status"] == "authorized"
        authorized[0].order.refresh_from_db()
        assert authorized[0].order.status == "pending"

    @pytest.mark.parametrize("status", ["authorized", "processing"])
    def test_items_leave_the_cart_when_the_customer_has_finished(
        self, shopper, authorized, product, status
    ):
        """Nobody should order the same again because it is still in the cart."""
        intent, payment = authorized
        payment["status"] = status
        with shopper.run_on_commit(execute=True):
            shopper.client.get(f"/api/payments/intents/{intent.pk}/")
        assert _cart(shopper) == []
        assert _stock(product) == [(5, 1)]
        payment["status"] = "succeeded"
        PaymentOrchestrationService.verify_and_sync_payment_status(
            PaymentIntent.objects.get(pk=intent.pk)
        )
        assert Order.objects.get().payment_status == "paid"

    def test_task_records_an_authorization_nobody_has_told_us_about(
        self, shopper, providers, authorized
    ):
        """The customer closed the page, and the provider's status is not reliable."""
        accounts, fakes = providers
        fakes[accounts[0].pk].capabilities = {}
        _expire()
        with shopper.run_on_commit(execute=True):
            assert cancel_abandoned_orders() == {"cancelled": 0}
        authorized[0].refresh_from_db()
        assert authorized[0].status == "authorized"
        assert OrderPlacement.objects.filter(order=authorized[0].order).exists()

    def test_cancelled_order_is_not_confirmed_first(self, authorized):
        assert OrderService.cancel_by_staff(authorized[0].order)
        assert not OrderPlacement.objects.exists()

    def _webhook(self, intent, event_type, data=None):
        assert WebhookService._handle_payment_intent_event(
            intent.provider_account, intent.provider_intent_id, event_type, data or {}
        )
        intent.refresh_from_db()

    def test_webhook_about_an_authorization_places_the_order(self, authorized):
        intent, _ = authorized
        self._webhook(intent, "payment_intent.requires_capture")
        assert intent.status == "authorized"
        assert OrderPlacement.objects.filter(order=intent.order).exists()

    def test_authorization_with_another_card_after_a_decline(self, providers, authorized):
        """Also if the provider's "paid" is not reliable: "authorized" means one thing."""
        accounts, fakes = providers
        fakes[accounts[0].pk].capabilities = {}
        intent, _ = authorized
        PaymentOrchestrationService.handle_payment_failure(intent, "card_declined", "Declined")
        self._webhook(intent, "payment_intent.requires_capture")
        assert intent.status == "authorized"
        assert OrderPlacement.objects.filter(order=intent.order).exists()

    def test_webhook_is_delivered_again_if_the_provider_cannot_be_asked(
        self, providers, authorized
    ):
        accounts, fakes = providers
        fakes[accounts[0].pk].capabilities = {}
        fakes[accounts[0].pk].reachable = False
        with pytest.raises(PaymentNotSyncedError):
            self._webhook(authorized[0], "payment_intent.requires_capture")

    @pytest.mark.parametrize("recorded", ["authorized", "requires_payment_method"])
    def test_payment_that_failed_during_the_status_check_is_not_placed(
        self, providers, authorized, recorded
    ):
        accounts, fakes = providers
        intent, _ = authorized
        PaymentIntent.objects.update(status=recorded)
        intent.refresh_from_db()

        def answer(intent_id):
            PaymentOrchestrationService.handle_payment_failure(
                PaymentIntent.objects.get(), "card_declined", "Declined"
            )
            return {"success": True, "status": "authorized"}

        fakes[accounts[0].pk].retrieve_payment_intent = answer
        PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        assert PaymentIntent.objects.get().status == "failed"
        assert not OrderPlacement.objects.exists()

    @pytest.mark.parametrize("reliable", [True, False])
    @pytest.mark.parametrize("now", ["requires_payment_method", "failed", "canceled"])
    def test_old_webhook_about_an_authorization_proves_nothing(
        self, providers, authorized, now, reliable
    ):
        """It arrives after the payment has failed. Placing the order could send a licence key."""
        accounts, fakes = providers
        intent, payment = authorized
        fakes[accounts[0].pk].capabilities = {"reliable_payment_status": reliable}
        PaymentOrchestrationService.handle_payment_failure(intent, "card_declined", "Declined")
        payment["status"] = now
        self._webhook(intent, "payment_intent.requires_capture")
        assert intent.status == "failed"
        assert not OrderPlacement.objects.exists()

    @pytest.mark.parametrize(
        "status,provider_status",
        [("processing", "requires_capture"), ("authorized", "AUTHORISED")],
    )
    def test_status_check_notices_an_authorization_it_had_recorded_before(
        self, providers, authorized, status, provider_status
    ):
        """Recorded by a version that did not know yet what it means."""
        accounts, fakes = providers
        intent, _ = authorized
        PaymentIntent.objects.update(status=status)
        fakes[accounts[0].pk].retrieve_payment_intent = lambda intent_id: {
            "success": True,
            "status": status,
            "provider_status": provider_status,
        }
        intent.refresh_from_db()
        PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        assert OrderPlacement.objects.filter(order=intent.order).exists()

    @pytest.mark.parametrize("recorded", ["authorized", "requires_payment_method"])
    @pytest.mark.parametrize("voided", [True, False])
    def test_order_cancelled_during_the_status_check_is_not_placed(
        self, providers, authorized, recorded, voided
    ):
        """The provider answers "authorized", and staff cancel before we act on it."""
        accounts, fakes = providers
        intent, _ = authorized
        fakes[accounts[0].pk].can_cancel = voided
        PaymentIntent.objects.update(status=recorded)
        intent.refresh_from_db()
        assert intent.order.status == "pending"  # what the check has read

        def answer(intent_id):
            del fakes[accounts[0].pk].retrieve_payment_intent
            assert OrderService.cancel_by_staff(Order.objects.get())
            return {"success": True, "status": "authorized"}

        fakes[accounts[0].pk].retrieve_payment_intent = answer
        PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        assert Order.objects.get().status == "cancelled"
        assert not OrderPlacement.objects.exists()

    @pytest.mark.parametrize("event", ["requires_capture", "requires_action"])
    def test_late_event_does_not_undo_a_settled_payment(self, authorized, event):
        intent, payment = authorized
        payment["status"] = "succeeded"
        PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        self._webhook(intent, f"payment_intent.{event}")
        assert intent.status == "succeeded"

    @pytest.mark.parametrize(
        "status,at_provider", [("authorized", "canceled"), ("processing", "processing")]
    )
    def test_cancelling_the_order_gives_reserved_money_back(
        self, authorized, voucher, status, at_provider
    ):
        """A bank debit that is on its way cannot be stopped. Then the code stays used."""
        intent, payment = authorized
        payment["status"] = status
        assert OrderService.cancel_by_staff(intent.order)
        assert payment["status"] == at_provider
        assert intent.order.status == "cancelled"

    def test_the_payment_page_cannot_undo_the_authorization(self, shopper, authorized):
        """The order has been confirmed to the customer, maybe with a licence key."""
        intent, payment = authorized
        shopper.post(f"/api/payments/intents/{intent.pk}/cancel/", expect=(400,))
        assert payment["status"] == "authorized"

    @pytest.mark.parametrize(
        "answer,placed",
        [
            ({"status": "authorized"}, True),
            ({"status": "processing", "payment_method_type": "sepa_debit"}, True),
            ({"status": "processing", "payment_method_type": "card"}, False),  # for a moment
            ({"status": "processing", "payment_method_type": None}, False),
            # Stripe with manual capture
            ({"status": "processing", "provider_status": "requires_capture"}, True),
            ({"status": "processing", "raw_response": {"status": "requires_capture"}}, True),
            ({"status": "requires_payment_method"}, False),
            ({"status": "requires_action", "requires_action": True}, False),
            ({"status": ""}, False),
        ],
    )
    def test_order_counts_as_placed_once_the_customer_has_finished(
        self, shopper, providers, answer, placed
    ):
        accounts, fakes = providers
        intent = shopper.start_payment(accounts[0])
        fakes[accounts[0].pk].retrieve_payment_intent = lambda intent_id: {
            "success": True,
            **answer,
        }
        with mock.patch(MARK_PLACED) as mark_placed:
            PaymentOrchestrationService.verify_and_sync_payment_status(intent)
        assert mark_placed.called is placed


@pytest.mark.parametrize("status", ["processing", "authorized"])
def test_licence_key_waits_for_the_money_and_the_confirmation_does_not(
    shopper, providers, product, status
):
    """A bank debit takes days and can fail. The key must not be out by then."""
    product.requires_license = True
    product.license_generation_trigger = "on_order"
    product.save()
    accounts, fakes = providers
    intent = shopper.start_payment(accounts[0])
    payment = fakes[accounts[0].pk].payments[intent.provider_intent_id]
    confirmations = []

    def confirm(sender, order, **kwargs):
        confirmations.append(order)

    order_placed.connect(confirm)
    try:
        for now in (status, status, "succeeded"):
            assert not LicenseKey.objects.exists()
            payment["status"] = now
            with shopper.run_on_commit(execute=True):
                shopper.client.get(f"/api/payments/intents/{intent.pk}/")
            assert confirmations == [intent.order]  # once
    finally:
        order_placed.disconnect(confirm)
    assert LicenseKey.objects.count() == 1


class TestPaymentThatFailsAfterAll:
    """A bank debit comes back days later. The customer's cart is long empty."""

    @pytest.fixture
    def debit(self, shopper, providers, voucher):
        """A payment in progress, and what its provider knows about it."""
        accounts, fakes = providers
        intent = shopper.start_payment(accounts[0])
        payment = fakes[accounts[0].pk].payments[intent.provider_intent_id]
        payment["status"] = "processing"
        self._check(shopper)
        return intent, payment

    def _check(self, shopper):
        with shopper.run_on_commit(execute=True):
            PaymentOrchestrationService.verify_and_sync_payment_status(PaymentIntent.objects.get())

    def _later(self, **time):
        """Let the payment have been in progress for this long."""
        since = timezone.now() - timedelta(**time)
        intent = PaymentIntent.objects.get()
        if "in_progress_since" in intent.metadata:
            intent.merge_metadata(in_progress_since=since.isoformat())
        PaymentIntent.objects.update(updated_at=since, created_at=since)
        Order.objects.update(created_at=since)

    # Stripe's word for it is "requires_payment_method": it could be tried in another way
    @pytest.mark.parametrize("status", ["requires_payment_method", "failed", "canceled"])
    @pytest.mark.parametrize("days", [3, 20])
    def test_voucher_and_stock_can_be_used_again_at_once(
        self, shopper, debit, voucher, product, status, days
    ):
        self._later(days=days)
        debit[1]["status"] = status
        self._check(shopper)
        assert Order.objects.get().status == "cancelled"
        assert (_uses(voucher), _stock(product)) == (0, [(5, 0)])
        assert debit[1]["status"] == "canceled"  # closed there too

    @pytest.mark.parametrize(
        "slug,came_to_nothing", [("revolut", True), ("square", False), ("test_gateway", False)]
    )
    def test_created_means_different_things(
        self, shopper, providers, debit, voucher, slug, came_to_nothing
    ):
        """Square says so while the money is on its way, and the test gateway after a restart."""
        _use_component(providers[0], slug)
        self._later(days=3)
        debit[1]["status"] = "created"
        self._check(shopper)
        with shopper.run_on_commit(execute=True):
            cancel_abandoned_orders()
        order = Order.objects.get()
        assert (order.status == "cancelled", _uses(voucher)) == (
            came_to_nothing,
            0 if came_to_nothing else 1,
        )
        if slug == "square":
            assert close_payment(order.payment_intents.get()) is Closing.PROCESSING

    @pytest.mark.parametrize("reliable", [True, False])
    @pytest.mark.parametrize("status", ["requires_payment_method", "canceled"])
    def test_task_notices_it_if_no_webhook_arrives(
        self, shopper, providers, debit, voucher, status, reliable
    ):
        accounts, fakes = providers
        fakes[accounts[0].pk].capabilities = {"reliable_payment_status": reliable}
        self._later(days=3)
        debit[1]["status"] = status
        with shopper.run_on_commit(execute=True):
            cancel_abandoned_orders()
        assert (Order.objects.get().status, _uses(voucher)) == ("cancelled", 0)

    @pytest.mark.parametrize("reliable", [True, False])
    def test_task_notices_money_that_has_arrived(self, shopper, providers, debit, reliable):
        """Unless "paid" can also mean that the money is still on its way."""
        accounts, fakes = providers
        fakes[accounts[0].pk].capabilities = {"reliable_payment_status": reliable}
        self._later(days=3)
        debit[1]["status"] = "succeeded"
        with shopper.run_on_commit(execute=True):
            cancel_abandoned_orders()
        assert (Order.objects.get().payment_status == "paid") is reliable

    def test_payment_still_on_its_way_is_left_alone(self, shopper, debit, voucher):
        self._later(days=3)
        with shopper.run_on_commit(execute=True):
            cancel_abandoned_orders()
        assert (Order.objects.get().status, _uses(voucher)) == ("pending", 1)
        assert debit[1]["status"] == "processing"

    def test_order_that_staff_deal_with_stays(self, shopper, debit, voucher, admin_user):
        OrderNote.objects.create(order=Order.objects.get(), author=admin_user, note="Called them")
        self._later(days=3)
        debit[1]["status"] = "requires_payment_method"
        self._check(shopper)
        assert (Order.objects.get().status, _uses(voucher)) == ("pending", 1)

    @pytest.mark.parametrize("days", [0, 3])
    def test_customer_and_staff_are_told(self, shopper, debit, email_account, django_site, days):
        """The order had been confirmed. A bank debit fails for good, however quickly."""
        for name in ("order_confirmation", "order_cancelled"):
            _template(name, django_site)
        self._later(days=days)
        debit[1]["status"] = "requires_payment_method"
        self._check(shopper)
        order = Order.objects.get()
        assert order.status == "cancelled"
        email = EmailOutbox.objects.get(template_type="order_cancelled")
        assert email.to_email == order.email
        assert "the payment failed" in order.order_notes.get().note


class TestCardThatIsProcessedForAMoment:
    """A page asks just while the provider works on a card, which it may then decline."""

    @pytest.fixture
    def card(self, shopper, providers, voucher):
        accounts, fakes = providers
        fakes[accounts[0].pk].method = "card"
        intent = shopper.start_payment(accounts[0])
        payment = fakes[accounts[0].pk].payments[intent.provider_intent_id]
        payment["status"] = "processing"
        self._ask(shopper, intent)
        assert PaymentIntent.objects.get().status == "processing"
        return intent, payment

    def _ask(self, shopper, intent):
        with shopper.run_on_commit(execute=True):
            return shopper.client.get(f"/api/payments/intents/{intent.pk}/").json()

    def _later(self, **time):
        since = (timezone.now() - timedelta(**time)).isoformat()
        PaymentIntent.objects.order_by("created_at").first().merge_metadata(in_progress_since=since)
        PaymentIntent.objects.update(updated_at=timezone.now() - timedelta(**time))

    def test_decline_leaves_everything_as_it_was(self, shopper, card, voucher, product):
        intent, payment = card
        assert _cart(shopper) and not OrderPlacement.objects.exists()
        payment["status"] = "requires_payment_method"
        assert self._ask(shopper, intent)["status"] == "requires_payment_method"
        assert _cart(shopper) and not OrderPlacement.objects.exists()
        intent.refresh_from_db()
        shopper.confirm(intent, "good")  # the same form, another card
        assert Order.objects.get().payment_status == "paid"
        assert (_uses(voucher), _stock(product), _cart(shopper)) == (1, [(5, 1)], [])

    def test_no_other_payment_meanwhile(self, shopper, card, warehouse):
        shopper.add(_other_product(warehouse, Decimal("10.00")))
        assert "being completed" in shopper.request_payment(expect=(400,))["message"]
        assert Order.objects.count() == 1

    @pytest.mark.parametrize("asked_by", ["page", "task"])
    def test_customer_has_finished_if_it_takes_longer(self, shopper, card, asked_by):
        self._later(minutes=3)
        if asked_by == "page":
            self._ask(shopper, card[0])
        else:
            with shopper.run_on_commit(execute=True):
                cancel_abandoned_orders()
        assert _cart(shopper) == []
        assert OrderPlacement.objects.exists()

    @pytest.mark.parametrize("asked_by", ["page", "next purchase"])
    def test_customer_has_finished_if_the_provider_says_created(
        self, shopper, providers, card, warehouse, asked_by
    ):
        """Square says so while a payment is pending. The next purchase must be possible."""
        _use_component(providers[0], "square")
        card[1]["status"] = "created"
        self._later(minutes=3)
        other = _other_product(warehouse, Decimal("10.00"))
        shopper.add(other)
        if asked_by == "page":
            self._ask(shopper, card[0])
        else:
            assert "no longer in your cart" in shopper.request_payment(expect=(400,))["message"]
        assert _cart(shopper) == [(other.pk, 1)]
        _pay(shopper, providers[0][1])
        card[0].order.refresh_from_db()
        assert (card[0].order.status, card[0].order.payment_status) == ("pending", "unpaid")

    def test_customer_has_finished_although_paid_may_not_mean_paid_yet(
        self, shopper, providers, card
    ):
        """They closed the page, and the provider's "paid" is not reliable."""
        accounts, fakes = providers
        fakes[accounts[0].pk].capabilities = {}
        card[1]["status"] = "succeeded"
        self._later(minutes=3)
        with shopper.run_on_commit(execute=True):
            cancel_abandoned_orders()
        assert _cart(shopper) == []
        assert OrderPlacement.objects.exists()
        assert Order.objects.get().payment_status == "unpaid"

    @pytest.mark.parametrize("status", ["requires_payment_method", "failed"])
    def test_decline_after_that_leaves_time_to_try_again(self, shopper, card, voucher, status):
        intent, payment = card
        self._later(minutes=3)
        self._ask(shopper, intent)
        payment["status"] = status
        self._ask(shopper, intent)
        assert (Order.objects.get().status, _uses(voucher)) == ("pending", 1)
        if status == "requires_payment_method":
            intent.refresh_from_db()
            shopper.confirm(intent, "good")
            assert Order.objects.get().payment_status == "paid"
            return
        self._later(hours=2)
        with shopper.run_on_commit(execute=True):
            assert cancel_abandoned_orders() == {"cancelled": 1}
        assert _uses(voucher) == 0


class TestDeclinedCard:
    def test_declined_card_leaves_the_order_for_another_try(self, shopper, providers, voucher):
        intent = shopper.start_payment(providers[0][0])
        shopper.confirm(intent, "declined")
        assert intent.status == "failed"
        assert (Order.objects.get().status, _uses(voucher)) == ("pending", 1)


class TestOfflineOrders:
    """Bank transfer or cash: the order is complete once it is placed."""

    @pytest.fixture
    def offline(self, providers):
        accounts, fakes = providers

        class Offline(FakeProvider):
            def create_payment_intent_for_checkout(self, amount, **kwargs):
                return {"success": True, "provider_intent_id": "", "status": "created"}

        fakes[accounts[0].pk] = Offline()
        return accounts

    def test_next_purchase_leaves_the_order_alone(
        self, shopper, offline, product, method, warehouse
    ):
        with mock.patch(MARK_PLACED) as mark_placed:
            first = shopper.start_payment(offline[0]).order
        mark_placed.assert_called_once_with(first)
        assert _cart(shopper) == []

        shopper.add(_other_product(warehouse, Decimal("10.00")))
        shopper.deliver_to(ADDRESS, method)
        second = _pay(shopper, offline[1]).order
        first.refresh_from_db()
        assert first != second and first.status == "pending"
        assert _stock(product) == [(5, 1)]

    def test_order_from_before_the_update_is_left_alone(self, shopper, offline, product, warehouse):
        """Its cart and checkout were kept then."""
        with mock.patch(
            "payment_providers.services.payment_orchestration_service.is_offline",
            return_value=False,
        ):
            first = shopper.start_payment(offline[0]).order
        assert _cart(shopper)
        shopper.empty_cart()
        shopper.add(_other_product(warehouse, Decimal("10.00")))
        _pay(shopper, offline[1])
        first.refresh_from_db()
        assert (first.status, _stock(product)) == ("pending", [(5, 1)])

    def test_double_click_places_one_order(self, shopper, offline):
        session = CheckoutSession.objects.get()
        first = shopper.start_payment(offline[0])
        ok, again, _ = PaymentOrchestrationService.create_payment_intent(
            session, offline[0], "https://e.test/r", "https://e.test/c"
        )
        assert ok and again == first

    def test_task_leaves_the_order_alone(self, shopper, offline):
        shopper.start_payment(offline[0])
        _expire()
        assert cancel_abandoned_orders() == {"cancelled": 0}


@pytest.mark.parametrize("second", [0, 1], ids=["same provider", "other provider"])
def test_razorpay_order_with_a_declined_card_can_be_paid_again(shopper, providers, second):
    """Its component up to 1.0.0 reports "processing" from the first declined card on."""
    accounts, fakes = providers
    _use_component(accounts, "razorpay")
    provider = fakes[accounts[0].pk]
    shopper.start_payment(accounts[0])
    waiting = provider.retrieve_payment_intent
    provider.retrieve_payment_intent = lambda intent_id: {
        **waiting(intent_id),
        "status": "processing",
        "provider_status": "attempted",
    }
    shopper.start_payment(accounts[second])
    assert not PaymentIntent.objects.filter(status="processing").exists()


class TestCartChangedBeforeThePaymentArrives:
    def _arrives(self, intent, providers, run_on_commit):
        accounts, fakes = providers
        fakes[accounts[0].pk].pay_in_browser(intent.provider_intent_id)
        with run_on_commit(execute=True):
            PaymentOrchestrationService.verify_and_sync_payment_status(
                PaymentIntent.objects.get(pk=intent.pk)
            )
        order = Order.objects.get()
        assert order.payment_status == "paid"
        return order

    def test_added_item_stays_in_the_cart_with_its_units(
        self, shopper, providers, warehouse, product, django_capture_on_commit_callbacks
    ):
        intent = shopper.start_payment(providers[0][0])
        extra = _other_product(warehouse, Decimal("10.00"))
        shopper.add(extra, quantity=2)
        self._arrives(intent, providers, django_capture_on_commit_callbacks)
        assert _cart(shopper) == [(extra.pk, 2)]
        assert (_stock(product), _stock(extra)) == ([(5, 1)], [(5, 2)])
        assert StockReservation.objects.get().quantity == 2

    def test_more_of_the_same_item_leaves_the_rest_in_the_cart(
        self, shopper, providers, product, django_capture_on_commit_callbacks
    ):
        intent = shopper.start_payment(providers[0][0])
        shopper.add(product, quantity=2)
        assert _cart(shopper) == [(product.pk, 3)]
        self._arrives(intent, providers, django_capture_on_commit_callbacks)
        assert _cart(shopper) == [(product.pk, 2)]
        assert _stock(product) == [(5, 3)]  # one for the order, two for the cart

    def test_bought_item_leaves_the_cart_although_the_rest_is_sold_out(
        self, shopper, providers, product, django_capture_on_commit_callbacks
    ):
        intent = shopper.start_payment(providers[0][0])
        shopper.add(product, quantity=2)
        StockReservationService.release_reservation(CartItem.objects.get())  # expired
        product.stock_items.update(on_hand=1)
        self._arrives(intent, providers, django_capture_on_commit_callbacks)
        assert _cart(shopper) == [(product.pk, 2)]
        assert _stock(product) == [(1, 1)]

    @pytest.mark.parametrize("on_hand", [20, 4], ids=["plenty", "rest is sold out"])
    def test_bought_bundles_leave_the_cart_with_their_parts(
        self, shopper, providers, warehouse, on_hand, django_capture_on_commit_callbacks
    ):
        bundle = ProductFactory(
            product_type="bundle", status="published", price=Decimal("30.00"), track_inventory=False
        )
        part = _other_product(warehouse, Decimal("10.00"))
        part.stock_items.update(on_hand=20)
        BundleItem.objects.create(bundle=bundle, component_product=part, quantity=2)
        shopper.add(bundle, quantity=2)
        intent = shopper.start_payment(providers[0][0])
        for product_id, quantity in ((bundle.pk, 3), (part.pk, 6)):  # one more
            CartItem.objects.filter(product=product_id).update(quantity=quantity)
        assert StockReservationService.reserve_stock(CartItem.objects.get(product=part), 6)[0]
        if on_hand == 4:
            for item in CartItem.objects.all():
                StockReservationService.release_reservation(item)  # expired
            part.stock_items.update(on_hand=on_hand)

        self._arrives(intent, providers, django_capture_on_commit_callbacks)
        left = {i.product_id: i.quantity for i in CartItem.objects.all()}
        assert left == {bundle.pk: 1, part.pk: 2}
        # Four for the order, and two for the cart if its reservation is still there
        assert _stock(part) == [(on_hand, 4 if on_hand == 4 else 6)]

    def test_payment_counts_even_if_the_cart_cannot_be_cleared(
        self, shopper, providers, django_capture_on_commit_callbacks
    ):
        intent = shopper.start_payment(providers[0][0])
        with mock.patch(
            "payment_providers.services.checkout_attempts._empty_cart", side_effect=ValueError
        ):
            self._arrives(intent, providers, django_capture_on_commit_callbacks)
        assert _cart(shopper)

    def test_used_voucher_is_gone_from_the_cart(
        self, shopper, providers, voucher, warehouse, django_capture_on_commit_callbacks
    ):
        intent = shopper.start_payment(providers[0][0])
        shopper.add(_other_product(warehouse, Decimal("10.00")))
        self._arrives(intent, providers, django_capture_on_commit_callbacks)
        session = CheckoutSession.objects.get()
        assert not session.cart.applied_vouchers.exists()
        assert (session.discount_amount.amount, session.subtotal.amount) == (0, Decimal("10.00"))

    def test_item_with_a_new_note_has_been_bought(
        self, shopper, providers, django_capture_on_commit_callbacks
    ):
        intent = shopper.start_payment(providers[0][0])
        CartItem.objects.update(notes="please wrap it")
        self._arrives(intent, providers, django_capture_on_commit_callbacks)
        assert _cart(shopper) == []


def test_other_purchase_while_a_provider_is_down(shopper, providers, warehouse, product, voucher):
    """With other items and another provider. The first order keeps what it holds."""
    accounts, fakes = providers
    first = shopper.start_payment(accounts[0]).order
    fakes[accounts[0].pk].reachable = False
    shopper.client.delete("/api/cart/remove-voucher/ONCE/")
    shopper.empty_cart()
    shopper.add(_other_product(warehouse, Decimal("10.00")))
    _pay(shopper, accounts[1])
    first.refresh_from_db()
    assert (first.status, _uses(voucher), _stock(product)) == ("pending", 1, [(5, 1)])


def test_gift_card_stays_with_the_payment_in_progress(
    shopper, providers, warehouse, django_capture_on_commit_callbacks
):
    from tests.integration.test_checkout_session_tenders import _card

    accounts, fakes = providers
    card = _card(ProductFactory(product_type="gift_card", status="published"), "20.00")
    shopper.post("/api/checkout/tenders/gift-card/", {"code": card.code})
    first = shopper.start_payment(accounts[0])
    payment = fakes[accounts[0].pk].payments[first.provider_intent_id]
    payment["status"] = "processing"
    shopper.add(_other_product(warehouse, Decimal("10.00")))

    # The page still shows 20.00 less. Nobody pays more than they have seen.
    message = shopper.request_payment(expect=(400,))["message"]
    due = CheckoutSession.objects.get().total_amount
    assert "being used for your earlier order" in message and str(due) in message
    second = _pay(shopper, accounts[1])
    assert second.amount == due

    payment["status"] = "succeeded"
    with django_capture_on_commit_callbacks(execute=True):
        PaymentOrchestrationService.verify_and_sync_payment_status(
            PaymentIntent.objects.get(pk=first.pk)
        )
    first.order.refresh_from_db()
    card.refresh_from_db()
    assert first.order.payment_status == "paid"
    assert card.current_balance.amount == 0


@pytest.mark.parametrize("slug", ["square", "paypal_checkout", "stripe"])
@pytest.mark.parametrize("minutes", [0, 3])
def test_no_second_payment_while_the_first_is_being_confirmed(
    shopper, providers, voucher, method, warehouse, slug, minutes
):
    """Whatever the customer changes, and however long the provider takes."""
    accounts, fakes = providers
    provider = fakes[accounts[0].pk]
    _account_that_cannot_cancel(fakes, accounts, slug)
    first = shopper.start_payment(accounts[0])
    shopper.add(_other_product(warehouse, Decimal("10.00")))
    answers = []

    def meanwhile():
        later = timezone.now() + timedelta(minutes=minutes)
        with mock.patch("payment_providers.services.checkout_attempts.timezone.now") as now:
            now.return_value = later
            answers.append(shopper.request_payment(expect=(201, 400)))

    provider.during_confirm = meanwhile
    shopper.confirm(first, "good")
    assert "being completed right now" in answers[0].get("message", ""), answers
    assert (Order.objects.get().payment_status, _uses(voucher)) == ("paid", 1)


@pytest.mark.parametrize("asked_by", ["page", "task"])
@pytest.mark.parametrize(
    "declined_first,reliable,recorded",
    [
        (True, True, True),
        (True, False, False),  # such a "paid" can also mean declined
        (False, False, True),
        (False, True, True),
    ],
)
def test_money_for_a_replaced_payment_that_could_not_be_closed(
    shopper, providers, method, asked_by, declined_first, reliable, recorded
):
    """The customer pays on the first page after all, and no webhook arrives."""
    accounts, fakes = providers
    provider = fakes[accounts[0].pk]
    provider.capabilities = {"reliable_payment_status": reliable}
    _account_that_cannot_cancel(fakes, accounts, "square")
    first = shopper.start_payment(accounts[0])
    if declined_first:
        shopper.confirm(first, "declined")
    shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
    shopper.start_payment(accounts[1])
    provider.pay_in_browser(first.provider_intent_id)
    with shopper.run_on_commit(execute=True):
        if asked_by == "page":
            shopper.client.get(f"/api/payments/intents/{first.pk}/")
        else:
            PaymentIntent.objects.update(updated_at=timezone.now() - timedelta(hours=7))
            cancel_abandoned_orders()
    first.order.refresh_from_db()
    assert (first.order.payment_status == "paid") is recorded
    assert first.order.order_notes.exists() is recorded


class TestNoteAboutAConfirmation:
    """It keeps the customer from paying twice. No other change to the payment may lose it."""

    def test_payment_handed_out_again_while_it_is_being_confirmed(self, shopper, providers):
        """The customer clicks "pay", and another tab asks for the payment."""
        accounts, fakes = providers
        provider = fakes[accounts[0].pk]
        _account_that_cannot_cancel(fakes, accounts, "paypal_checkout")
        intent = shopper.start_payment(accounts[0])
        ask = provider.retrieve_payment_intent

        def meanwhile(intent_id):
            assert begin_confirmation(PaymentIntent.objects.get(pk=intent.pk))
            return ask(intent_id)

        provider.retrieve_payment_intent = meanwhile
        shopper.request_payment()
        intent.refresh_from_db()
        assert intent.metadata["confirmations"] == 1
        assert len(intent.metadata["confirming"]) == 1
        assert close_payment(intent) is Closing.CONFIRMING

    @pytest.mark.parametrize("change", ["give up", "gift card"])
    def test_change_based_on_an_older_copy(self, shopper, providers, change):
        intent = shopper.start_payment(providers[0][0])
        del intent.metadata["tendered_amount"]
        intent.save()
        older = PaymentIntent.objects.select_related("order").get(pk=intent.pk)
        assert begin_confirmation(intent)
        if change == "give up":
            give_up_payment(older)
        else:
            with mock.patch.object(PaymentIntent.objects, "filter") as found:
                found.return_value.select_related.return_value = [older]
                detach_holds(PaymentTransaction.objects.none())
        intent.refresh_from_db()
        assert intent.metadata["confirmations"] == 1
        assert {"give up": "still_payable", "gift card": "tendered_amount"}[change] in (
            intent.metadata
        )


class TestConfirmationWithoutAnAnswer:
    """PayPal can finish taking the money minutes after our request has timed out."""

    DECLINED = {
        "success": False,
        "status": "failed",
        "error": {"code": "confirmation_failed", "message": "Not completed"},
    }

    @pytest.fixture
    def first(self, shopper, providers, voucher):
        accounts, fakes = providers
        _account_that_cannot_cancel(fakes, accounts, "paypal_checkout")
        return shopper.start_payment(accounts[0])

    @pytest.mark.parametrize(
        "answer,seconds,known",
        [
            (TimeoutError(), 0, False),
            ({**DECLINED, "outcome_unknown": True}, 0, False),
            (DECLINED, 30, False),  # components that do not say so: their timeout
            (DECLINED, 2, True),
        ],
    )
    def test_second_order_waits_until_the_first_is_decided(
        self, shopper, providers, voucher, method, first, answer, seconds, known
    ):
        accounts, fakes = providers
        payment = fakes[accounts[0].pk].payments[first.provider_intent_id]
        with (
            mock.patch.object(
                FakeProvider,
                "confirm_payment_intent",
                side_effect=answer if isinstance(answer, Exception) else [answer],
            ),
            mock.patch(
                "payment_providers.services.payment_orchestration_service.time.monotonic",
                side_effect=itertools.count(0, seconds),
            ),
        ):
            shopper.confirm(first, "good")
        shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
        if known:
            shopper.request_payment(expect=(201,))
            return
        assert "being completed" in shopper.request_payment(expect=(400,))["message"]

        payment["status"] = "succeeded"  # PayPal has finished
        later = timezone.now() + timedelta(minutes=6)
        with mock.patch("payment_providers.services.checkout_attempts.timezone.now") as now:
            now.return_value = later
            assert shopper.request_payment(expect=(400,))["already_paid"]
        assert (Order.objects.get().payment_status, _uses(voucher)) == ("paid", 1)


class TestAbandonedOrders:
    @pytest.fixture
    def order(self, shopper, providers):
        order = shopper.start_payment(providers[0][0]).order
        _expire()
        return order

    def _left_alone(self, order):
        assert cancel_abandoned_orders() == {"cancelled": 0}
        order.refresh_from_db()
        assert order.status == "pending"

    def test_order_that_staff_set_back_to_pending(self, order):
        assert OrderService.cancel_by_staff(order)
        Order.objects.update(status="pending", payment_status="unpaid")
        self._left_alone(order)

    def _form_of(self, providers, handler):
        """Let the first provider have a form in the store, or none (cash, bank transfer)."""
        with_form = providers[0][0].component_id

        def get_manifest(component):
            if component.pk == with_form:
                return {"frontend": {"checkout_handler": handler} if handler else {}}

        return mock.patch(
            "component_updates.models.ComponentRegistry.get_manifest",
            autospec=True,
            side_effect=get_manifest,
        )

    @pytest.mark.parametrize("slug", ["stripe", "square"])
    def test_payment_that_only_has_a_form_in_the_store(
        self, shopper, providers, order, product, slug
    ):
        """Like Square's embedded form: no secret and no page. Square cannot cancel it."""
        accounts, fakes = providers
        _use_component(accounts, slug)
        fakes[accounts[0].pk].can_cancel = slug != "square"
        PaymentIntent.objects.update(client_secret="", checkout_url="")
        with self._form_of(providers, "checkout-handler.js"):
            assert cancel_abandoned_orders() == {"cancelled": 1}
        assert _stock(product) == [(5, 0)]

    def test_square_payment_that_was_sent_can_still_be_completed(self, shopper, providers, order):
        """Square keeps it pending, and still says that the order is new."""
        accounts, fakes = providers
        _use_component(accounts, "square")
        fakes[accounts[0].pk].can_cancel = False
        pending = {"success": False, "requires_action": True, "action": {"type": "verify_buyer"}}
        with mock.patch.object(FakeProvider, "confirm_payment_intent", return_value=pending):
            shopper.confirm(order.payment_intents.get(), "good")
        fakes[accounts[0].pk].payments[order.payment_intents.get().provider_intent_id]["status"] = (
            "created"
        )
        PaymentIntent.objects.update(client_secret="", checkout_url="")
        with self._form_of(providers, "checkout-handler.js"):
            self._left_alone(order)
            assert close_payment(order.payment_intents.get()) is Closing.OPEN

    def test_square_payment_link_can_still_be_paid(self, shopper, providers, order):
        accounts, fakes = providers
        _account_that_cannot_cancel(fakes, accounts, "square")
        PaymentIntent.objects.update(client_secret="", checkout_url="https://square.test/pay")
        with self._form_of(providers, "checkout-handler.js"):
            self._left_alone(order)

    def test_bank_transfers_do_not_hold_up_the_others(self, providers, order):
        """However many there are. They are newer, so they would come first."""
        accounts, _ = providers
        bank = PaymentProviderAccountFactory(component=ComponentRegistryFactory(slug="bank"))
        online = order.payment_intents.get()
        transfers = OrderFactory.create_batch(4, status="pending", payment_status="unpaid")
        for number, transfer in enumerate(transfers):
            PaymentIntent.objects.create(
                order=transfer,
                provider_account=bank,
                provider_intent_id=f"transfer-{number}",
                amount=online.amount,
                status="created",
                metadata=online.metadata,
                expires_at=online.expires_at,
            )
        with (
            mock.patch("payment_providers.tasks.ORDERS_PER_RUN", 2),
            mock.patch(
                "component_updates.models.ComponentRegistry.get_manifest",
                autospec=True,
                side_effect=lambda component: {"slug": component.slug},
            ),
        ):
            assert cancel_abandoned_orders() == {"cancelled": 1}
        assert set(Order.objects.filter(status="pending")) == set(transfers)

    @pytest.mark.parametrize("by", ["status", "note"])
    def test_order_that_staff_accept_while_the_provider_is_asked(
        self, shopper, providers, order, product, admin_user, by
    ):
        provider = providers[1][providers[0][0].pk]
        cancel = provider.cancel_payment_intent

        def meanwhile(intent_id):
            if by == "status":
                Order.objects.update(status="processing")
            else:
                OrderNote.objects.create(order=order, author=admin_user, note="They called")
            return cancel(intent_id)

        provider.cancel_payment_intent = meanwhile
        assert cancel_abandoned_orders() == {"cancelled": 0}
        order.refresh_from_db()
        assert order.status == ("processing" if by == "status" else "pending")
        assert _stock(product) == [(5, 1)]

    def test_order_that_staff_have_written_a_note_on(self, order, admin_user):
        OrderNote.objects.create(order=order, author=admin_user, note="Will pay by phone")
        self._left_alone(order)

    def test_order_that_staff_have_changed_in_the_app(self, order, admin_user):
        from admin_api.services.audit_service import AuditService

        AuditService.log_order_status_change(admin_user, order, "processing", "pending")
        self._left_alone(order)

    def test_orders_that_cannot_be_closed_do_not_hold_up_newer_ones(self, order):
        Order.objects.update(created_at=timezone.now() - timedelta(days=15))
        self._left_alone(order)
        Order.objects.update(created_at=timezone.now() - timedelta(days=2))
        assert cancel_abandoned_orders() == {"cancelled": 1}

    def test_paypal_order_that_paypal_has_forgotten(
        self, shopper, providers, voucher, product, order
    ):
        """It deletes orders nobody approved. We never confirmed it, so it was never charged."""
        accounts, fakes = providers
        _account_that_cannot_cancel(fakes, accounts, "paypal_checkout")
        fakes[accounts[0].pk].reachable = False
        assert cancel_abandoned_orders() == {"cancelled": 1}
        assert _stock(product) == [(5, 0)]

    def test_paypal_payment_from_before_confirmations_were_counted(self, shopper, providers, order):
        accounts, fakes = providers
        _account_that_cannot_cancel(fakes, accounts, "paypal_checkout")
        fakes[accounts[0].pk].reachable = False
        intent = order.payment_intents.get()
        del intent.metadata["contents"]
        intent.save()
        self._left_alone(order)

    def test_paypal_order_that_may_have_been_charged(self, shopper, providers, order):
        accounts, fakes = providers
        _account_that_cannot_cancel(fakes, accounts, "paypal_checkout")
        fakes[accounts[0].pk].reachable = False
        with mock.patch.object(FakeProvider, "confirm_payment_intent", side_effect=TimeoutError):
            shopper.confirm(order.payment_intents.get(), "good")
        self._left_alone(order)


def test_payment_arrives_just_before_the_customer_asks_for_another(shopper, providers):
    """The webhook has settled the order and removed the checkout."""
    accounts, fakes = providers
    session = CheckoutSession.objects.get()
    first = shopper.start_payment(accounts[0])
    fakes[accounts[0].pk].pay_in_browser(first.provider_intent_id)
    PaymentOrchestrationService.verify_and_sync_payment_status(first)
    ok, intent, message = PaymentOrchestrationService.create_payment_intent(
        session, accounts[0], "https://e.test/r", "https://e.test/c"
    )
    assert (ok, intent.order) == (False, first.order)
    assert "went through" in message


class TestStockOfReplacedOrders:
    @pytest.mark.parametrize("steps", [[3], [2, 3]], ids=["at once", "step by step"])
    def test_all_of_the_last_units_after_a_decline(self, shopper, providers, product, steps):
        accounts, _ = providers
        product.stock_items.update(on_hand=3)
        shopper.confirm(shopper.start_payment(accounts[0]), "declined")
        for quantity in steps:
            item = shopper.client.get("/api/cart/").json()["items"][0]["id"]
            answer = shopper.client.patch(
                f"/api/cart/items/{item}/", {"quantity": quantity}, format="json"
            )
            assert answer.status_code == 200, answer.content
        _pay(shopper, accounts[0])
        assert _stock(product) == [(3, 3)]

    def test_product_that_is_no_longer_tracked(self, shopper, providers, product, method):
        accounts, _ = providers
        product.track_inventory = False
        product.save()
        before = _stock(product)
        shopper.start_payment(accounts[0])
        shopper.deliver_to({**ADDRESS, "address1": "2 Corrected Street"}, method)
        held = _stock(product)
        shopper.request_payment()
        assert not StockReservation.objects.exists()
        assert _stock(product) == held and held[0][0] == before[0][0]

    def test_units_the_new_cart_does_not_need_are_free_afterwards(
        self, shopper, providers, product, warehouse
    ):
        accounts, _ = providers
        shopper.start_payment(accounts[0])
        other = _other_product(warehouse, Decimal("10.00"))
        shopper.empty_cart()
        shopper.add(other)
        _pay(shopper, accounts[0])
        assert (_stock(product), _stock(other)) == ([(5, 0)], [(5, 1)])

    def test_units_are_released_later_if_the_server_stopped_in_between(
        self, shopper, providers, product, warehouse
    ):
        accounts, _ = providers
        first = shopper.start_payment(accounts[0]).order
        shopper.empty_cart()
        shopper.add(_other_product(warehouse, Decimal("10.00")))
        with mock.patch("orders.services.order_release.release_stock_of_order"):
            shopper.request_payment()
        assert _stock(product) == [(5, 1)]
        assert release_forgotten_stock() == 0  # not while the request may still be running
        Order.objects.filter(pk=first.pk).update(updated_at=timezone.now() - timedelta(hours=1))
        assert release_forgotten_stock() == 1
        assert _stock(product) == [(5, 0)]
        assert release_forgotten_stock() == 0
