"""Checkout contact endpoint (`POST /api/checkout/contact/`).

The contact step was reworked so the client persists the shopper's email
server-side and, when a password is supplied, an account is created and the
browser is logged in. ``checkout.js`` posts to ``/api/checkout/contact/``
(``endpoints.contact``), which maps to ``CheckoutViewSet.contact``.

Two things are exercised here:

1. That the URL is actually routed. ``CheckoutViewSet`` is NOT
   router-registered — every action is wired by hand in ``cart/urls.py`` — so
   an ``@action`` decorator alone routes nothing. At the time of writing the
   ``contact`` action has no path entry, so the endpoint the frontend calls
   404s. ``test_contact_url_is_routed`` documents that gap (xfail, strict).

2. That the logic behind the action is sound once wired: the underlying
   ``CheckoutService.ensure_checkout_user`` creates a real account when a
   password is given and only then, and the action persists the email
   into session metadata without ever storing the password.
"""

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user
from django.urls import reverse
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate

from accounts.services.account_creation_service import AccountCreationService
from admin_api.models import CustomerMessage
from cart.services.checkout_service import CheckoutService
from cart.views import CheckoutViewSet
from tests.factories import (
    CartFactory,
    CartItemFactory,
    OrderFactory,
    UserFactory,
    VoucherFactory,
)
from vouchers.models import GiftCard

pytestmark = [pytest.mark.django_db, pytest.mark.checkout, pytest.mark.integration]

CONTACT_URL = "/api/checkout/contact/"


@pytest.fixture
def digital_cart(customer_user, digital_product, site_settings):
    cart = CartFactory(user=customer_user)
    CartItemFactory(cart=cart, product=digital_product, quantity=1)
    return cart


def _attach_session(request):
    """Give a bare APIRequestFactory request a usable session."""
    from django.contrib.sessions.middleware import SessionMiddleware

    SessionMiddleware(lambda r: None).process_request(request)
    request.session.save()
    return request


class TestContactEndpointRouting:
    def test_contact_url_is_routed(self, auth_client, digital_cart):
        """The URL the frontend (checkout.js submitContact) POSTs to must not
        404. Regression guard: CheckoutViewSet is hand-wired in cart/urls.py, so
        an @action decorator alone routes nothing — the path must be explicit."""
        resp = auth_client.post(CONTACT_URL, {"email": "shopper@example.com"}, format="json")
        assert resp.status_code != 404, (
            "POST /api/checkout/contact/ is unreachable — checkout.js posts here."
        )


class TestContactActionLogic:
    """Drives CheckoutViewSet.contact directly (bypassing the missing route) so
    the action's own behaviour is verified regardless of the wiring gap."""

    def _call(self, user, data, authenticated=True):
        factory = APIRequestFactory()
        request = factory.post(CONTACT_URL, data, format="json")
        _attach_session(request)
        if authenticated:
            force_authenticate(request, user=user)
        view = CheckoutViewSet.as_view({"post": "contact"})
        return view(request)

    def test_email_required(self, customer_user, digital_cart):
        resp = self._call(customer_user, {})
        assert resp.status_code == 400
        assert "email" in str(resp.data).lower()

    def test_email_persisted_to_session_metadata(self, customer_user, digital_cart):
        resp = self._call(customer_user, {"email": "shopper@example.com"})
        assert resp.status_code == 200, resp.data
        session = CheckoutService.get_or_create_session(digital_cart)
        assert session.metadata.get("email") == "shopper@example.com"

    def test_password_never_stored_in_session(self, customer_user, digital_cart):
        """A password may ride along, but it must never be persisted on the
        session (the metadata is serialized back to the client)."""
        self._call(
            customer_user,
            {"email": "shopper@example.com", "password": "s3cret-passphrase"},
        )
        session = CheckoutService.get_or_create_session(digital_cart)
        assert "password" not in (session.metadata or {})
        assert "s3cret-passphrase" not in str(session.metadata or {})

    def test_name_persisted_to_session_metadata(self, customer_user, digital_cart):
        resp = self._call(
            customer_user,
            {"email": "shopper@example.com", "first_name": "Ada", "last_name": "Lovelace"},
        )
        assert resp.status_code == 200, resp.data
        session = CheckoutService.get_or_create_session(digital_cart)
        assert session.metadata.get("contact_name") == "Ada Lovelace"


class TestEnsureCheckoutUserAccountCreation:
    """The 'previously-dead' function the contact endpoint wires. A password
    (opt-in) must create a real, non-guest account; no password stays guest."""

    def _guest_cart(self, digital_product):
        # A cart with no user is the guest starting point.
        cart = CartFactory(user=None)
        CartItemFactory(cart=cart, product=digital_product, quantity=1)
        return cart

    def test_password_creates_real_account(self, digital_product, site_settings):
        site_settings.account_creation_timing = "during_checkout"
        site_settings.save(update_fields=["account_creation_timing"])
        cart = self._guest_cart(digital_product)
        session = CheckoutService.get_or_create_session(cart)

        ok, _msg = CheckoutService.ensure_checkout_user(
            session,
            {
                "email": "realuser@example.com",
                "first_name": "Real",
                "last_name": "User",
                "password": "a-strong-passphrase-123",
            },
        )
        assert ok
        cart.refresh_from_db()
        assert cart.user is not None
        assert not cart.user.username.startswith("guest_")
        assert cart.user.email == "realuser@example.com"
        # Password is hashed, never stored in plaintext.
        assert cart.user.password != "a-strong-passphrase-123"
        assert cart.user.check_password("a-strong-passphrase-123")

    def test_no_password_leaves_the_cart_with_the_browser(self, digital_product, site_settings):
        """Given to a guest user, the cart was not found again for the visitor."""
        site_settings.account_creation_timing = "during_checkout"
        site_settings.save(update_fields=["account_creation_timing"])
        cart = self._guest_cart(digital_product)
        session = CheckoutService.get_or_create_session(cart)

        ok, _msg = CheckoutService.ensure_checkout_user(
            session, {"email": "guestuser@example.com", "first_name": "Gwen"}
        )
        assert ok
        cart.refresh_from_db()
        assert cart.user is None

    def test_a_past_guests_orders_stay_private(self, digital_product, site_settings):
        """Anybody can type that guest's email and a password of their own."""
        site_settings.account_creation_timing = "during_checkout"
        site_settings.save(update_fields=["account_creation_timing"])
        guest = AccountCreationService.create_guest_user("gwen@example.com", "Gwen", "Guest")
        order = OrderFactory(user=guest)
        stranger = APIClient()
        added = stranger.post(
            "/api/cart/add/", {"product_id": digital_product.pk, "quantity": 1}, format="json"
        )
        assert added.status_code in (200, 201), added.content

        response = stranger.post(
            "/api/checkout/contact/",
            {"email": "Gwen@example.com", "password": "a-Long-pass-4-me"},
            format="json",
        )

        assert response.status_code == 200, response.content
        order.refresh_from_db()
        assert order.user == guest
        guest.refresh_from_db()
        assert not guest.has_usable_password()
        signed_in_as = get_user(stranger)
        assert signed_in_as.is_authenticated and signed_in_as != guest
        assert not signed_in_as.orders.exists()

    @pytest.mark.parametrize("confirmed", [False, True], ids=["typed only", "confirmed"])
    def test_what_was_sent_to_an_address_is_shown_once_it_is_confirmed(
        self, site_settings, confirmed
    ):
        """The portal and the gift card list trusted the address of any new account."""
        site_settings.account_creation_timing = "during_checkout"
        site_settings.save(update_fields=["account_creation_timing"])
        message = CustomerMessage.objects.create(
            name="Vera",
            email="Vera@example.com",
            subject="My order",
            message="My door code is 4711",
            reply_text="Thanks",
            status="replied",
        )
        code = VoucherFactory(code="LEGACYGIFT", discount_type="gift_card", discount_value=50)
        GiftCard.objects.create(
            voucher=code, recipient_email="Vera@example.com", purchased_by=UserFactory()
        )
        browser = APIClient()
        created = browser.post(
            "/api/checkout/contact/",
            {"email": "vera@example.com", "password": "a-Long-pass-4-me"},
            format="json",
        )
        assert created.status_code == 200, created.content
        user = get_user(browser)
        EmailAddress.objects.update_or_create(
            user=user, email=user.email, defaults={"verified": confirmed, "primary": True}
        )

        page = browser.get(reverse("accounts:message_detail", args=[message.pk]))
        listing = browser.get(reverse("accounts:message_list"))
        cards = browser.get("/api/vouchers/gift-cards/")

        assert cards.status_code == 200
        assert (b"4711" in page.content) is confirmed
        assert (b"My order" in listing.content) is confirmed
        assert (b"LEGACYGIFT" in cards.content) is confirmed
