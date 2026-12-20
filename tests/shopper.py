"""
A customer's browser driving the storefront API, and a payment gateway that keeps
count of what it was asked to charge.

For tests that check what a shopper can and cannot buy through the same requests
the storefront makes: the cart API, the checkout API and the payment-intent API.
The gateway stands in for the provider behind every payment account, so "nothing
was charged" can be asserted as "the gateway was never asked", not only as a status.
"""

import itertools
from contextlib import contextmanager
from decimal import Decimal
from unittest import mock

from rest_framework.test import APIClient

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"

US_ADDRESS = {
    "name": "Sam Shopper",
    "address1": "500 Market St",
    "city": "Portland",
    "state": "OR",
    "postal_code": "97201",
    "country": "US",
    "phone": "+1 503 555 0100",
}

GB_ADDRESS = {
    "name": "Sam Shopper",
    "address1": "10 Downing Street",
    "city": "London",
    "state": "Greater London",
    "postal_code": "SW1A 2AA",
    "country": "GB",
    "phone": "+44 20 7946 0000",
}

RETURN_URLS = {
    "return_url": "https://shop.test/en/checkout/return/",
    "cancel_url": "https://shop.test/en/checkout/",
}


class FakeGateway:
    """A payment provider that records every payment it is asked to create."""

    capabilities = {"reliable_payment_status": True}
    _ids = itertools.count(1)

    def __init__(self):
        self.requested = []  # amounts it was asked to charge

    def get_supported_currencies(self):
        return ["USD", "EUR", "GBP"]

    def create_payment_intent_for_checkout(self, amount, **kwargs):
        key = f"pi_shopper_{next(self._ids)}"
        self.requested.append(Decimal(str(amount)))
        return {
            "success": True,
            "provider_intent_id": key,
            "client_secret": f"{key}_secret",
            "checkout_url": "",
            "status": "requires_payment_method",
        }

    def retrieve_payment_intent(self, intent_id):
        return {"success": True, "status": "requires_payment_method", "error": None}

    def cancel_payment_intent(self, intent_id, **kwargs):
        return {"success": True, "status": "canceled"}


@contextmanager
def fake_gateway():
    """Put one FakeGateway behind every payment provider account. Yields it."""
    gateway = FakeGateway()
    with (
        mock.patch(
            "payment_providers.models.PaymentProviderAccount.get_provider_instance",
            return_value=gateway,
        ),
        mock.patch(
            "payment_providers.services.payment_orchestration_service.ProviderRegistry.get_provider"
        ),
    ):
        yield gateway


class Shopper:
    """A customer's browser, making the requests the storefront's own pages make."""

    def __init__(self, user=None, email="sam@example.com"):
        self.client = APIClient()
        self.user = user
        self.email = user.email if user else email
        if user:
            self.client.force_login(user, backend=MODEL_BACKEND)

    def sign_in(self, user):
        """Sign in from this browser, as the login page does: the guest cart follows."""
        self.client.force_login(user, backend=MODEL_BACKEND)
        self.user = user
        self.email = user.email

    # --- raw requests

    def post(self, path, data=None, expect=(200, 201)):
        response = self.client.post(path, data or {}, format="json")
        assert response.status_code in expect, (path, response.status_code, response.content)
        return response

    def patch(self, path, data, expect=(200,)):
        response = self.client.patch(path, data, format="json")
        assert response.status_code in expect, (path, response.status_code, response.content)
        return response

    def delete(self, path, expect=(200, 204)):
        response = self.client.delete(path)
        assert response.status_code in expect, (path, response.status_code, response.content)
        return response

    # --- the cart

    def add(self, product, quantity=1, expect=(200,), **options):
        return self.post(
            "/api/cart/add/",
            {"product_id": product.id, "quantity": quantity, **options},
            expect=expect,
        )

    def cart(self):
        response = self.client.get("/api/cart/")
        assert response.status_code == 200, response.content
        return response.json()

    def line_for(self, product):
        """The id of the cart line holding ``product``."""
        for item in self.cart()["items"]:
            if item["product"]["id"] == product.id:
                return item["id"]
        raise AssertionError(f"{product.name} is not in the cart")

    def set_quantity(self, product, quantity):
        return self.patch(f"/api/cart/items/{self.line_for(product)}/", {"quantity": quantity})

    def remove(self, product):
        return self.delete(f"/api/cart/items/{self.line_for(product)}/")

    # --- the mini-cart (the drawer every page shows)

    def mini_cart(self):
        response = self.client.get("/api/cart/get/")
        assert response.status_code == 200, response.content
        return response.json()

    def mini_set_quantity(self, product, quantity):
        return self.post(
            "/api/cart/update/",
            {"item_id": self.line_for(product), "quantity": quantity},
            expect=(200,),
        )

    def mini_remove(self, product):
        return self.post("/api/cart/remove/", {"item_id": self.line_for(product)}, expect=(200,))

    def apply_voucher(self, code, expect=(200,)):
        return self.post("/api/cart/apply-voucher/", {"code": code}, expect=expect)

    # --- checkout

    def contact(self, email=None):
        return self.post("/api/checkout/contact/", {"email": email or self.email})

    def ship_to(self, address=US_ADDRESS, method=None):
        self.post("/api/checkout/shipping-address/", {**address, "email": self.email})
        if method is not None:
            self.choose_shipping(method)

    def choose_shipping(self, method, expect=(200,)):
        return self.post(
            "/api/checkout/shipping-method/", {"shipping_method_id": method.id}, expect=expect
        )

    def bill_same_as_shipping(self):
        return self.post(
            "/api/checkout/billing-address/", {"same_as_shipping": True, "email": self.email}
        )

    def bill_to(self, address=US_ADDRESS):
        return self.post(
            "/api/checkout/billing-address/",
            {"same_as_shipping": False, **address, "email": self.email},
        )

    def choose_provider(self, account, expect=(200,)):
        return self.post(
            "/api/checkout/payment-method/",
            {"payment_provider_id": str(account.id)},
            expect=expect,
        )

    def validate(self):
        """POST /api/checkout/validate/: returns (is_valid, [errors])."""
        body = self.post("/api/checkout/validate/").json()
        return body["is_valid"], body["errors"]

    def pay(self, account=None, expect=(201, 400)):
        """
        "Continue to payment": ask for a payment with ``account``, else the one chosen.

        This places the order and asks the provider for the payment. Returns the response.
        """
        data = dict(RETURN_URLS)
        if account is not None:
            data["provider_id"] = str(account.id)
        return self.post("/api/payments/intents/", data, expect=expect)

    def complete(self, expect=(201, 400)):
        """Place an order with nothing left to pay (gift cards cover it)."""
        return self.post("/api/checkout/complete/", expect=expect)

    def hold_gift_card(self, card, expect=(200,)):
        return self.post("/api/checkout/tenders/gift-card/", {"code": card.code}, expect=expect)
