"""
Being staff is not enough to use the store's REST APIs either.

Companion to ``test_staff_view_gates.py``. The admin pages for webhook endpoints,
shipping, vouchers, wallets and referrals are gated on a role category, but the
same rows can also be changed through ``/api/...``, and a signed-in staff member
can call those from the browser session. The APIs therefore ask for the same category
as the pages, not for ``is_staff``.

Each entry below is one API request plus a check of whether it had its effect, so
the same table proves the refusals and the positive controls.
"""

from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.urls import reverse
from django.utils import timezone
from djmoney.money import Money
from rest_framework.test import APIClient

from referrals.models import ReferralReward
from referrals.tests.factories import create_referral_reward
from shipping.models import ProviderAccount, Shipment
from tests.factories import (
    CarrierPresetFactory,
    ComponentRegistryFactory,
    OrderFactory,
    UserFactory,
)
from tests.rbac.conftest import MODEL_BACKEND
from vouchers.models import GiftCard, VoucherCode
from wallet.models import CustomerWallet, WalletTransaction
from wallet.services import WalletService
from webhooks.models import WebhookDelivery, WebhookEndpoint

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

MERCHANT_URL = "https://warehouse.example.com/hook"
OTHER_URL = "https://other.example.com/hook"
CUSTOMER_EMAIL = "jane.private@customer.test.invalid"
TRACKING_ID = "GATES-TRACK-1"


def _api_client(user):
    client = APIClient()
    client.force_login(user, backend=MODEL_BACKEND)
    return client


# ---------------------------------------------------------------------------
# /api/webhooks/
# ---------------------------------------------------------------------------


@pytest.fixture
def delivery(db):
    """One delivered event on the merchant's own endpoint."""
    endpoint = WebhookEndpoint.objects.create(
        name="Warehouse feed", url=MERCHANT_URL, events=["order.created"], secret="original-secret"
    )
    return WebhookDelivery.objects.create(
        endpoint=endpoint, event_type="order.created", payload={"email": CUSTOMER_EMAIL}
    )


# name -> (request, effect). ``effect`` gets the response and the delivery.
WEBHOOK_WRITES = {
    "subscribe a new URL to every event": (
        lambda c, d: c.post(
            "/api/webhooks/endpoints/",
            {"name": "New endpoint", "url": OTHER_URL, "events": ["*"]},
            format="json",
        ),
        lambda r, d: WebhookEndpoint.objects.filter(url=OTHER_URL).exists(),
    ),
    "repoint an existing endpoint": (
        lambda c, d: c.patch(
            f"/api/webhooks/endpoints/{d.endpoint_id}/", {"url": OTHER_URL}, format="json"
        ),
        lambda r, d: WebhookEndpoint.objects.filter(url=OTHER_URL).exists(),
    ),
    "rotate the signing secret": (
        lambda c, d: c.post(f"/api/webhooks/endpoints/{d.endpoint_id}/rotate-secret/"),
        lambda r, d: not WebhookEndpoint.objects.filter(secret="original-secret").exists(),
    ),
    "delete an endpoint": (
        lambda c, d: c.delete(f"/api/webhooks/endpoints/{d.endpoint_id}/"),
        lambda r, d: not WebhookEndpoint.objects.filter(pk=d.endpoint_id).exists(),
    ),
}
WEBHOOK_READS = {
    "list endpoints": (
        lambda c, d: c.get("/api/webhooks/endpoints/"),
        lambda r, d: MERCHANT_URL in r.content.decode(),
    ),
    "read a delivered payload": (
        lambda c, d: c.get(f"/api/webhooks/deliveries/{d.pk}/"),
        lambda r, d: CUSTOMER_EMAIL in r.content.decode(),
    ),
}
WEBHOOK_REQUESTS = {**WEBHOOK_WRITES, **WEBHOOK_READS}


@pytest.mark.parametrize("name", WEBHOOK_REQUESTS)
def test_content_only_staff_cannot_use_the_webhook_api(content_staff, delivery, name):
    send, took_effect = WEBHOOK_REQUESTS[name]

    response = send(_api_client(content_staff), delivery)

    assert not took_effect(response, delivery), f"HTTP {response.status_code}: it worked"
    assert response.status_code == 403


@pytest.mark.parametrize("name", WEBHOOK_REQUESTS)
def test_settings_view_role_can_read_but_not_write_through_the_webhook_api(
    staff_with_role, delivery, name
):
    send, took_effect = WEBHOOK_REQUESTS[name]
    viewer = staff_with_role("settings-viewer", {"settings": "view"})

    response = send(_api_client(viewer), delivery)

    allowed = name in WEBHOOK_READS
    assert took_effect(response, delivery) is allowed
    assert response.status_code == (200 if allowed else 403)


@pytest.mark.parametrize("name", WEBHOOK_REQUESTS)
@pytest.mark.parametrize("who", ["settings-full", "owner"])
def test_settings_full_role_and_owner_can_use_the_webhook_api(
    staff_with_role, owner, delivery, who, name
):
    send, took_effect = WEBHOOK_REQUESTS[name]
    user = owner if who == "owner" else staff_with_role("settings-manager", {"settings": "full"})

    response = send(_api_client(user), delivery)

    assert response.status_code in (200, 201, 204)
    assert took_effect(response, delivery)


# ---------------------------------------------------------------------------
# /api/shipping/
# ---------------------------------------------------------------------------


@pytest.fixture
def shipment(owner):
    """A provider connection owned by the store owner, and a customer's shipment."""
    component = ComponentRegistryFactory(
        component_type="shipping_provider", slug="gates-api-shipper", name="Gates API Shipper"
    )
    ProviderAccount.objects.create(
        component=component, user=owner, display_name="Gates API account", is_active=True
    )
    order = OrderFactory()
    return Shipment.objects.create(
        order=order,
        user=order.user,
        carrier_preset=CarrierPresetFactory(name="Gates API Carrier"),
        origin_country="US",
        dest_country="US",
        tracking_id=TRACKING_ID,
        status="in_transit",
    )


def _provider_url():
    return f"/api/shipping/providers/{ProviderAccount.objects.get().pk}/"


SHIPPING_READS = {"list provider connections", "list every customer's shipments"}
SHIPPING_REQUESTS = {
    "disable a provider": (
        lambda c, s: c.patch(_provider_url(), {"is_active": False}, format="json"),
        lambda r, s: ProviderAccount.objects.filter(is_active=False).exists(),
    ),
    "delete a provider": (
        lambda c, s: c.delete(_provider_url()),
        lambda r, s: not ProviderAccount.objects.exists(),
    ),
    "list provider connections": (
        lambda c, s: c.get("/api/shipping/providers/"),
        lambda r, s: "Gates API account" in r.content.decode(),
    ),
    "change a shipment": (
        lambda c, s: c.patch(
            f"/api/shipping/shipments/{s.pk}/", {"tracking_id": "HIJACKED"}, format="json"
        ),
        lambda r, s: Shipment.objects.filter(tracking_id="HIJACKED").exists(),
    ),
    "delete a shipment": (
        lambda c, s: c.delete(f"/api/shipping/shipments/{s.pk}/"),
        lambda r, s: not Shipment.objects.filter(pk=s.pk).exists(),
    ),
    "list every customer's shipments": (
        lambda c, s: c.get("/api/shipping/shipments/"),
        lambda r, s: TRACKING_ID in r.content.decode(),
    ),
}


@pytest.mark.parametrize("name", SHIPPING_REQUESTS)
def test_content_only_staff_cannot_use_the_shipping_api_on_other_peoples_records(
    content_staff, shipment, name
):
    """These endpoints also serve customers, who see their own records only, so
    an empty list or a 404 is as good a refusal as a 403."""
    send, took_effect = SHIPPING_REQUESTS[name]

    response = send(_api_client(content_staff), shipment)

    assert not took_effect(response, shipment), f"HTTP {response.status_code}: it worked"


@pytest.mark.parametrize("name", SHIPPING_REQUESTS)
def test_orders_view_role_can_read_but_not_write_through_the_shipping_api(
    staff_with_role, shipment, name
):
    send, took_effect = SHIPPING_REQUESTS[name]
    viewer = staff_with_role("shipping-viewer", {"orders": "view"})

    response = send(_api_client(viewer), shipment)

    allowed = name in SHIPPING_READS
    assert took_effect(response, shipment) is allowed
    assert response.status_code == (200 if allowed else 403)


@pytest.mark.parametrize("name", SHIPPING_REQUESTS)
@pytest.mark.parametrize("who", ["orders-full", "owner"])
def test_orders_full_role_and_owner_can_use_the_shipping_api(
    staff_with_role, owner, shipment, who, name
):
    send, took_effect = SHIPPING_REQUESTS[name]
    user = owner if who == "owner" else staff_with_role("shipping-manager", {"orders": "full"})

    response = send(_api_client(user), shipment)

    assert response.status_code in (200, 204)
    assert took_effect(response, shipment)


# ---------------------------------------------------------------------------
# Money: vouchers, gift cards, wallets, referral rewards
# ---------------------------------------------------------------------------


@pytest.fixture
def money(owner):
    """One of each, all belonging to the same customer."""
    jane = UserFactory(username="jane", email=CUSTOMER_EMAIL)
    # Not started yet, so customers cannot see it.
    VoucherCode.objects.create(
        code="LAUNCH-SECRET",
        name="Unannounced launch offer",
        discount_type="percentage",
        discount_value=Decimal("50.00"),
        start_date=timezone.now() + timedelta(days=30),
    )
    card_voucher = VoucherCode.objects.create(
        code="GC-JANE",
        name="Jane's gift card",
        discount_type="gift_card",
        discount_value=Decimal("0.00"),
        original_gift_card_value=Money(100, "USD"),
        gift_card_balance=Money(100, "USD"),
    )
    GiftCard.objects.create(voucher=card_voucher, purchased_by=jane, recipient_email=CUSTOMER_EMAIL)
    WalletService.credit(jane, Decimal("10.00"), "USD", "manual", "Opening balance")
    reward = create_referral_reward(customer=jane, status="pending")
    return SimpleNamespace(
        customer=jane,
        reward=reward,
        wallet=CustomerWallet.objects.get(customer=jane),
        blank_card_voucher=VoucherCode.objects.create(
            code="GC-BLANK", name="Blank card", discount_type="gift_card", discount_value=0
        ),
    )


# name -> (category, request, effect). "effect" gets the response and ``money``.
MONEY_READS = {
    "list unannounced vouchers": (
        "marketing",
        lambda c, m: c.get(reverse("vouchers_api:voucher-list")),
        lambda r, m: "LAUNCH-SECRET" in r.content.decode(),
    ),
    "list customers' gift cards": (
        "marketing",
        lambda c, m: c.get(reverse("vouchers_api:gift-card-list")),
        lambda r, m: "GC-JANE" in r.content.decode(),
    ),
    "list customers' wallets": (
        "payments",
        lambda c, m: c.get(reverse("wallet-list")),
        lambda r, m: CUSTOMER_EMAIL in r.content.decode(),
    ),
    "list customers' referral rewards": (
        "marketing",
        lambda c, m: c.get(reverse("referrals_api:reward-list")),
        lambda r, m: CUSTOMER_EMAIL in r.content.decode(),
    ),
}
MONEY_WRITES = {
    "create a 100% voucher": (
        "marketing",
        lambda c, m: c.post(
            reverse("vouchers_api:voucher-list"),
            {
                "code": "FREE100",
                "name": "Everything free",
                "discount_type": "percentage",
                "discount_value": "100.00",
                "application_scope": "cart",
            },
            format="json",
        ),
        lambda r, m: VoucherCode.objects.filter(code="FREE100").exists(),
    ),
    "create a gift card": (
        "marketing",
        lambda c, m: c.post(
            reverse("vouchers_api:gift-card-list"),
            {
                "voucher": m.blank_card_voucher.pk,
                "recipient_email": "me@example.com",
                "purchased_by": m.customer.pk,
            },
            format="json",
        ),
        lambda r, m: GiftCard.objects.filter(voucher=m.blank_card_voucher).exists(),
    ),
    "credit a wallet": (
        "payments",
        lambda c, m: c.post(
            reverse("wallet-adjust", args=[m.wallet.pk]),
            {
                "amount": "500.00",
                "direction": "increase",
                "currency": "USD",
                "description": "Correction",
            },
            format="json",
        ),
        lambda r, m: WalletTransaction.objects.filter(
            wallet=m.wallet, transaction_type="adjustment"
        ).exists(),
    ),
    # The approve/ and revoke/ actions answer 405 to everyone, because their
    # viewsets do not list POST; a PATCH is how a reward is actually released.
    "release a referral reward": (
        "marketing",
        lambda c, m: c.patch(
            reverse("referrals_api:reward-detail", args=[m.reward.pk]),
            {"status": "issued"},
            format="json",
        ),
        lambda r, m: ReferralReward.objects.get(pk=m.reward.pk).status == "issued",
    ),
}
MONEY_REQUESTS = {**MONEY_READS, **MONEY_WRITES}


@pytest.mark.parametrize("name", MONEY_REQUESTS)
def test_content_only_staff_cannot_read_or_move_customers_stored_value(content_staff, money, name):
    _category, send, took_effect = MONEY_REQUESTS[name]

    response = send(_api_client(content_staff), money)

    assert not took_effect(response, money), f"HTTP {response.status_code}: it worked"
    if name in MONEY_WRITES:
        assert response.status_code == 403


def test_content_only_staff_cannot_approve_a_referral(content_staff, money):
    attribution = money.reward.attribution

    response = _api_client(content_staff).patch(
        reverse("referrals_api:attribution-detail", args=[attribution.pk]),
        {"status": "approved"},
        format="json",
    )

    attribution.refresh_from_db()
    assert attribution.status == "pending"
    assert response.status_code == 403


@pytest.mark.parametrize("name", MONEY_REQUESTS)
@pytest.mark.parametrize("who", ["matching-category", "owner"])
def test_matching_category_and_owner_can_manage_stored_value(
    staff_with_role, owner, money, who, name
):
    category, send, took_effect = MONEY_REQUESTS[name]
    user = owner if who == "owner" else staff_with_role("money-manager", {category: "full"})

    response = send(_api_client(user), money)

    assert response.status_code in (200, 201), response.content
    assert took_effect(response, money)


@pytest.mark.parametrize("name", MONEY_REQUESTS)
def test_view_access_to_the_matching_category_reads_but_does_not_move_value(
    staff_with_role, money, name
):
    category, send, took_effect = MONEY_REQUESTS[name]
    viewer = staff_with_role("money-viewer", {category: "view"})

    response = send(_api_client(viewer), money)

    allowed = name in MONEY_READS
    assert took_effect(response, money) is allowed
    assert response.status_code == (200 if allowed else 403)


@pytest.mark.parametrize("name", MONEY_WRITES)
def test_customers_cannot_move_stored_value_even_their_own(money, name):
    _category, send, took_effect = MONEY_WRITES[name]

    response = send(_api_client(money.customer), money)

    assert not took_effect(response, money)
    assert response.status_code == 403


def test_customers_see_their_own_stored_value_and_nobody_elses(money, shipment):
    stranger = UserFactory(username="stranger")
    own = {
        reverse("vouchers_api:gift-card-list"): "GC-JANE",
        reverse("referrals_api:reward-list"): CUSTOMER_EMAIL,
        reverse("wallet-transactions"): "Opening balance",
    }

    for url, marker in own.items():
        assert marker in _api_client(money.customer).get(url).content.decode(), url
        foreign = _api_client(stranger).get(url)
        assert foreign.status_code == 200, url
        assert marker not in foreign.content.decode(), url

    shipments = reverse("shipping_api:shipment-list")
    assert TRACKING_ID in _api_client(shipment.order.user).get(shipments).content.decode()
    assert TRACKING_ID not in _api_client(stranger).get(shipments).content.decode()
