"""
Which account a purchase on spwig.com goes to (Spwig HQ only).

The licence, renewal, hosted-plan and marketplace checkouts gave a purchase to the
first non-guest_ account with the buyer's email. Anyone can register any email
without confirming it, so a stranger who did so first received the licence, and for
a hosted plan the subscription, the saved card and the store's management.

Now the purchase goes to the signed-in buyer; otherwise to an account that confirmed
the email; otherwise to the email's checkout guest. The HQ dashboard lists a licence
bought with an email only for an account that confirmed it, and the emailed ghost
activation confirms the address.

These apps load only when SPWIG_IS_HQ is set; elsewhere the module is skipped.
"""

import uuid
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.conf import settings

if not getattr(settings, "SPWIG_IS_HQ", False):
    pytest.skip("Spwig HQ apps are not installed (SPWIG_IS_HQ is off)", allow_module_level=True)

from allauth.account.models import EmailAddress  # noqa: E402
from allauth.socialaccount.models import SocialAccount  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.contrib.auth.models import AnonymousUser  # noqa: E402
from django.contrib.auth.tokens import default_token_generator  # noqa: E402
from django.core.cache import cache  # noqa: E402
from django.utils import timezone  # noqa: E402
from django.utils.encoding import force_bytes  # noqa: E402
from django.utils.http import urlsafe_base64_encode  # noqa: E402
from djmoney.money import Money  # noqa: E402
from rest_framework.authtoken.models import Token  # noqa: E402
from rest_framework.test import APIClient  # noqa: E402

from accounts.services.account_creation_service import AccountCreationService  # noqa: E402
from accounts.services.email_ownership import owns_email  # noqa: E402
from accounts.services.guest_accounts import is_guest_account  # noqa: E402
from license_checkout.models import (  # noqa: E402
    HostedCheckoutRequest,
    HostedPlan,
    LicenseCheckoutRequest,
    LicenseProduct,
)
from tests.factories import OrderFactory, UserFactory  # noqa: E402

User = get_user_model()

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.guest_account]

PASSWORD = "Sup3r-Secret-pw!42"
BUYER_EMAIL = "buyer@example.com"
BUYER_EMAIL_OTHER_CASE = "Buyer@Example.com"


@pytest.fixture(autouse=True)
def _no_outbound_calls_or_throttles():
    cache.clear()
    with (
        mock.patch(
            "core.api.throttling.MarketplaceCheckoutThrottle.allow_request", return_value=True
        ),
        mock.patch("geoip.providers.spwig.SpwigProvider.lookup", return_value=None),
    ):
        yield
    cache.clear()


# ============================================================
# Accounts
# ============================================================


def _confirm(account):
    EmailAddress.objects.create(user=account, email=account.email, primary=True, verified=True)
    return account


def _registered_first_by_a_stranger(email=BUYER_EMAIL_OTHER_CASE):
    """Someone registered the buyer's email, with a password, and never confirmed it."""
    return UserFactory(username="stranger", email=email)


def _social_login_never_confirmed(email=BUYER_EMAIL_OTHER_CASE):
    account = User.objects.create_user(username="social_stranger", email=email)
    account.set_unusable_password()
    account.save(update_fields=["password"])
    SocialAccount.objects.create(user=account, provider="microsoft", uid="uid-stranger")
    return account


def _guest_named_with_a_password(email=BUYER_EMAIL_OTHER_CASE):
    return UserFactory(username="guest_stranger", email=email)


UNCONFIRMED = [
    _registered_first_by_a_stranger,
    _social_login_never_confirmed,
    _guest_named_with_a_password,
]
UNCONFIRMED_IDS = ["password", "social login", "guest_ name with a password"]


# ============================================================
# account_for_purchase
# ============================================================


class TestAccountForPurchase:
    def test_a_signed_in_buyer_gets_the_purchase_whatever_email_they_type(self):
        buyer = UserFactory(username="signed_in", email="own@example.com")
        _confirm(UserFactory(username="other", email=BUYER_EMAIL))

        account = AccountCreationService.account_for_purchase(BUYER_EMAIL, "B Uyer", buyer)

        assert account == buyer

    def test_a_signed_out_buyers_purchase_goes_to_the_account_that_confirmed_the_email(self):
        stranger = _registered_first_by_a_stranger()
        owner = _confirm(UserFactory(username="owner", email=BUYER_EMAIL))

        account = AccountCreationService.account_for_purchase(
            BUYER_EMAIL_OTHER_CASE, "B Uyer", AnonymousUser()
        )

        assert account == owner
        assert account != stranger

    @pytest.mark.parametrize("stranger_kind", UNCONFIRMED, ids=UNCONFIRMED_IDS)
    def test_an_account_that_never_confirmed_the_email_never_gets_it(self, stranger_kind):
        stranger = stranger_kind()

        account = AccountCreationService.account_for_purchase(BUYER_EMAIL, "Bea Uyer", None)

        assert account != stranger
        assert is_guest_account(account)
        assert account.email == BUYER_EMAIL
        assert (account.first_name, account.last_name) == ("Bea", "Uyer")

    def test_otherwise_the_emails_checkout_guest_is_reused(self):
        guest = AccountCreationService.create_guest_user(BUYER_EMAIL, "Bea", "Uyer")

        account = AccountCreationService.account_for_purchase(BUYER_EMAIL_OTHER_CASE, "", None)

        assert account == guest


# ============================================================
# The four checkouts
# ============================================================


@pytest.fixture
def payment_provider(db, admin_user):
    from component_updates.models import ComponentRegistry
    from payment_providers.models import PaymentProviderAccount

    component, _ = ComponentRegistry.objects.get_or_create(
        slug="airwallex",
        component_type="payment_provider",
        defaults={"name": "Airwallex", "current_version": "1.0.0", "author": "Spwig"},
    )
    return PaymentProviderAccount.objects.create(
        component=component,
        user=admin_user,
        is_active=True,
        connection_status="connected",
        checkout_mode="hosted",
    )


BILLING = {
    "billing_country": "DE",
    "billing_address": "1 Buyer Street",
    "billing_city": "Berlin",
    "billing_postal_code": "10115",
}


def _licence(client, email, **overrides):
    LicenseProduct.objects.get_or_create(
        slug="core-licence",
        defaults={
            "name": "Core licence",
            "product_type": LicenseProduct.ProductType.LICENSE,
            "price": Money(Decimal("99.00"), "USD"),
        },
    )
    payload = {"product_slug": "core-licence", "email": email, "name": "Bea Uyer", **BILLING}
    return client.post("/api/license-checkout/checkout/", {**payload, **overrides}, format="json")


def _renewal(client, email, **overrides):
    LicenseProduct.objects.get_or_create(
        slug="maintenance-renewal",
        defaults={
            "name": "Maintenance renewal",
            "product_type": LicenseProduct.ProductType.ADDON,
            "price": Money(Decimal("49.00"), "USD"),
        },
    )
    renewal_info = {
        "renewal_price": "49.00",
        "currency": "USD",
        "upgrade_required": False,
        "product_type": "core",
        "base_product_name": "Core",
    }
    payload = {"license_key": "LIC-RENEW-0001", "email": email, "name": "Bea Uyer", **BILLING}
    with mock.patch("license_checkout.views.get_renewal_info", return_value=renewal_info):
        return client.post("/api/license-checkout/renew/", {**payload, **overrides}, format="json")


def _hosted(client, email, **overrides):
    HostedPlan.objects.get_or_create(
        slug="starter",
        defaults={
            "name": "Starter",
            "monthly_price": Money(Decimal("29.00"), "EUR"),
            "annual_price": Money(Decimal("24.00"), "EUR"),
            "infra_tier": HostedPlan.InfraTier.SHARED,
        },
    )
    payload = {
        "plan_slug": "starter",
        "billing_interval": "monthly",
        "store_name": "Buyer Store",
        "store_slug": f"buyer-{uuid.uuid4().hex[:8]}",
        "region": "eu-central",
        "admin_password": PASSWORD,
        "email": email,
        "name": "Bea Uyer",
        **BILLING,
        **overrides,
    }
    return client.post("/api/license-checkout/hosted-checkout/", payload, format="json")


def _marketplace(client, email, **overrides):
    token_data = {
        "component": {
            "id": 42,
            "slug": "test-component",
            "name": "Test Component",
            "price": "29.99",
            "currency": "USD",
        },
        "merchant_email": email,
        "merchant_name": "Bea Uyer",
        "license_key": "LIC-XXXX-YYYY",
        "return_url": "https://shop.example.com/admin/marketplace/",
    }
    payload = {"purchase_token": str(uuid.uuid4()), "email": email, "name": "Bea Uyer", **overrides}
    with mock.patch("marketplace_checkout.views.validate_purchase_token", return_value=token_data):
        return client.post("/api/marketplace/checkout/", payload, format="json")


CHECKOUTS = {
    "licence": _licence,
    "renewal": _renewal,
    "hosted": _hosted,
    "marketplace": _marketplace,
}
SIGNED_IN_CHECKOUTS = ["licence", "hosted"]  # the others take no sign-in


@pytest.fixture
def start_checkout(site_settings, django_site, payment_provider):
    """
    Start a checkout over HTTP. Returns the response and the new checkout session.

    The session is None when an earlier checkout was handed back instead. The payment
    provider is not called: a payment with an order for the session's cart user stands in.
    """
    from payment_providers.models import PaymentIntent

    def start(checkout, email, client=None, **overrides):
        sessions = []

        def create_payment_intent(*args, **kwargs):
            session = kwargs.get("checkout_session") or args[0]
            sessions.append(session)
            intent = PaymentIntent.objects.create(
                order=OrderFactory(user=session.cart.user),  # as the real call places one
                checkout_session=session,
                provider_account=payment_provider,
                provider_intent_id=f"pi_test_{uuid.uuid4().hex[:12]}",
                checkout_url="https://pay.example/checkout",
                status="created",
                amount=session.total_amount,
                expires_at=timezone.now() + timedelta(hours=1),
            )
            return True, intent, None

        subscription_provider = mock.Mock()
        subscription_provider.create_customer.return_value = {"customer_id": ""}
        with (
            mock.patch(
                "payment_providers.services.payment_orchestration_service."
                "PaymentOrchestrationService.create_payment_intent",
                side_effect=create_payment_intent,
            ),
            mock.patch(
                "subscriptions.provider_base.get_provider", return_value=subscription_provider
            ),
        ):
            response = CHECKOUTS[checkout](client or APIClient(), email, **overrides)
        assert response.status_code in (200, 201, 409), (checkout, response.content)
        assert len(sessions) <= 1, sessions
        return response, (sessions[0] if sessions else None)

    return start


@pytest.fixture
def buy(start_checkout):
    """Run a new checkout and return the account its cart, and so its order, belongs to."""

    def purchase(checkout, email, client=None):
        response, session = start_checkout(checkout, email, client)
        assert response.status_code == 201, (checkout, response.content)
        assert session is not None
        return session.cart.user

    return purchase


@pytest.mark.parametrize("checkout", CHECKOUTS)
@pytest.mark.parametrize("stranger_kind", UNCONFIRMED, ids=UNCONFIRMED_IDS)
def test_a_stranger_who_registered_the_email_first_gets_nothing(buy, checkout, stranger_kind):
    stranger = stranger_kind()

    account = buy(checkout, BUYER_EMAIL)

    assert account != stranger
    assert is_guest_account(account)
    assert account.email == BUYER_EMAIL


@pytest.mark.parametrize("checkout", CHECKOUTS)
def test_a_signed_out_buyers_purchase_goes_to_their_confirmed_account(buy, checkout):
    _registered_first_by_a_stranger()
    owner = _confirm(UserFactory(username="owner", email=BUYER_EMAIL))

    account = buy(checkout, BUYER_EMAIL_OTHER_CASE)

    assert account == owner


@pytest.mark.parametrize("checkout", CHECKOUTS)
def test_without_a_confirmed_account_the_purchase_goes_to_the_emails_guest(buy, checkout):
    guest = AccountCreationService.create_guest_user(BUYER_EMAIL, "Bea", "Uyer")

    account = buy(checkout, BUYER_EMAIL_OTHER_CASE)

    assert account == guest


@pytest.mark.parametrize("checkout", SIGNED_IN_CHECKOUTS)
def test_a_signed_in_buyer_gets_their_own_purchase(buy, checkout):
    buyer = UserFactory(username="signed_in", email="own@example.com")
    _confirm(UserFactory(username="owner", email=BUYER_EMAIL))
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=buyer).key}")

    account = buy(checkout, BUYER_EMAIL, client)

    assert account == buyer


# ============================================================
# Handing back an earlier checkout
# ============================================================


def _signed_in(account):
    client = APIClient()
    token, _created = Token.objects.get_or_create(user=account)
    client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    return client


class TestLicenceCheckoutReuse:
    """An unpaid licence checkout is handed back only to the buyer who started it."""

    def test_a_signed_in_users_checkout_with_the_buyers_email_is_not_handed_to_the_buyer(
        self, start_checkout
    ):
        someone = UserFactory(username="someone", email="someone@example.com")
        first, first_session = start_checkout("licence", BUYER_EMAIL, _signed_in(someone))
        assert first_session.cart.user == someone

        second, second_session = start_checkout("licence", BUYER_EMAIL)

        assert second.status_code == 201, second.content
        assert second.json()["payment_intent_id"] != first.json()["payment_intent_id"]
        buyer = second_session.cart.user
        assert buyer != someone
        assert is_guest_account(buyer)
        assert buyer.email == BUYER_EMAIL

    def test_a_signed_in_user_typing_the_buyers_email_does_not_take_the_buyers_checkout(
        self, start_checkout
    ):
        first, first_session = start_checkout("licence", BUYER_EMAIL)
        someone = UserFactory(username="someone", email="someone@example.com")

        second, second_session = start_checkout("licence", BUYER_EMAIL, _signed_in(someone))

        assert second.status_code == 201, second.content
        assert second.json()["payment_intent_id"] != first.json()["payment_intent_id"]
        assert second_session.cart.user == someone
        assert first_session.cart.user != someone

    def test_the_same_signed_out_buyer_gets_their_checkout_back(self, start_checkout):
        first, _session = start_checkout("licence", BUYER_EMAIL)

        second, second_session = start_checkout("licence", BUYER_EMAIL_OTHER_CASE)

        assert second.status_code == 200, second.content
        assert second_session is None
        assert second.json()["payment_intent_id"] == first.json()["payment_intent_id"]

    def test_the_same_signed_in_buyer_gets_their_checkout_back(self, start_checkout):
        buyer = UserFactory(username="buyer", email="own@example.com")
        first, _session = start_checkout("licence", BUYER_EMAIL, _signed_in(buyer))

        second, second_session = start_checkout("licence", BUYER_EMAIL, _signed_in(buyer))

        assert second.status_code == 200, second.content
        assert second_session is None
        assert second.json()["payment_intent_id"] == first.json()["payment_intent_id"]

    def test_a_checkout_started_signed_out_is_not_handed_to_a_signed_in_buyer(self, start_checkout):
        owner = _confirm(UserFactory(username="owner", email=BUYER_EMAIL))
        first, first_session = start_checkout("licence", BUYER_EMAIL)
        assert first_session.cart.user == owner

        second, second_session = start_checkout("licence", BUYER_EMAIL, _signed_in(owner))

        assert second.status_code == 201, second.content
        assert second.json()["payment_intent_id"] != first.json()["payment_intent_id"]
        assert second_session.cart.user == owner

    def test_a_checkout_whose_order_belongs_to_another_account_is_not_handed_back(
        self, start_checkout
    ):
        first, first_session = start_checkout("licence", BUYER_EMAIL)
        guest = first_session.cart.user
        owner = _confirm(UserFactory(username="owner", email=BUYER_EMAIL))

        second, second_session = start_checkout("licence", BUYER_EMAIL)

        assert second.status_code == 201, second.content
        assert second.json()["payment_intent_id"] != first.json()["payment_intent_id"]
        assert second_session.cart.user == owner != guest


STORE_SLUG = "buyer-store"


def _store_name_check_finds_no_pending_checkout():
    """
    Let a second hosted checkout for the same store name past the store-name check.

    Over HTTP a store name with a pending checkout is refused (409) before any earlier
    checkout is looked for, so the hand-back rules are tested with that check finding
    nothing. Every other query runs unchanged.
    """
    real_filter = HostedCheckoutRequest.objects.filter

    def filter_(*args, **kwargs):
        if "store_slug" in kwargs and "status__in" in kwargs:
            return real_filter(*args, **kwargs).none()
        return real_filter(*args, **kwargs)

    return mock.patch.object(HostedCheckoutRequest.objects, "filter", side_effect=filter_)


class TestHostedCheckoutReuse:
    """
    An unpaid hosted-plan checkout is handed back only to the buyer who started it, for
    the same plan terms and the admin password they chose.
    """

    def _start_and_leave_pending(self, start_checkout, email=BUYER_EMAIL, client=None):
        response, session = start_checkout("hosted", email, client, store_slug=STORE_SLUG)
        assert response.status_code == 201, response.content
        # A started checkout moves on to payment_processing; the hand-back rules apply to
        # one still pending with its payment, so put it in that state.
        HostedCheckoutRequest.objects.filter(pk=response.json()["checkout_request_id"]).update(
            status=HostedCheckoutRequest.Status.PENDING
        )
        return response, session

    def test_over_http_a_second_checkout_for_the_same_store_name_is_refused(self, start_checkout):
        first, _session = start_checkout("hosted", BUYER_EMAIL, store_slug=STORE_SLUG)

        second, second_session = start_checkout("hosted", BUYER_EMAIL, store_slug=STORE_SLUG)

        assert first.status_code == 201
        assert second.status_code == 409, second.content
        assert second_session is None
        assert HostedCheckoutRequest.objects.filter(store_slug=STORE_SLUG).count() == 1

    def test_the_same_buyer_gets_their_checkout_back(self, start_checkout):
        first, _session = self._start_and_leave_pending(start_checkout)

        with _store_name_check_finds_no_pending_checkout():
            second, second_session = start_checkout(
                "hosted", BUYER_EMAIL_OTHER_CASE, store_slug=STORE_SLUG
            )

        assert second.status_code == 200, second.content
        assert second_session is None
        assert second.json()["checkout_request_id"] == first.json()["checkout_request_id"]

    @pytest.mark.parametrize(
        "change",
        [
            "another admin password",
            "annual billing",
            "POS add-on",
            "signed in this time",
            "the email now has a confirmed account",
        ],
    )
    def test_any_difference_gets_a_new_checkout(self, start_checkout, change):
        owner = None
        if change == "signed in this time":
            owner = _confirm(UserFactory(username="owner", email=BUYER_EMAIL))
        first, first_session = self._start_and_leave_pending(start_checkout)
        overrides = {"store_slug": STORE_SLUG}
        client = None
        if change == "another admin password":
            overrides["admin_password"] = "An0ther-Admin-pw!9"
        elif change == "annual billing":
            overrides["billing_interval"] = "annual"
        elif change == "POS add-on":
            overrides["pos_addon"] = True
        elif change == "signed in this time":
            client = _signed_in(owner)
        else:
            owner = _confirm(UserFactory(username="owner", email=BUYER_EMAIL))

        with _store_name_check_finds_no_pending_checkout():
            second, second_session = start_checkout("hosted", BUYER_EMAIL, client, **overrides)

        assert second.status_code == 201, second.content
        assert second.json()["checkout_request_id"] != first.json()["checkout_request_id"]
        assert second_session is not None
        if owner is not None:
            assert second_session.cart.user == owner


class TestMarketplaceCheckoutReuse:
    """A marketplace checkout is handed back only to the buyer whose email started it."""

    def test_the_same_purchase_token_with_another_email_gets_a_new_checkout(self, start_checkout):
        token = str(uuid.uuid4())
        first, first_session = start_checkout("marketplace", BUYER_EMAIL, purchase_token=token)
        first_buyer = first_session.cart.user

        second, second_session = start_checkout(
            "marketplace", "other.buyer@example.com", purchase_token=token
        )

        assert second.status_code == 201, second.content
        assert second.json()["payment_intent_id"] != first.json()["payment_intent_id"]
        assert second_session.cart.user.email == "other.buyer@example.com"
        assert second_session.cart.user != first_buyer
        first_session.cart.refresh_from_db()
        assert first_session.cart.user == first_buyer

    def test_the_same_buyer_gets_their_checkout_back(self, start_checkout):
        token = str(uuid.uuid4())
        first, _session = start_checkout("marketplace", BUYER_EMAIL, purchase_token=token)

        second, second_session = start_checkout(
            "marketplace", BUYER_EMAIL_OTHER_CASE, purchase_token=token
        )

        assert second.status_code == 200, second.content
        assert second_session is None
        assert second.json()["payment_intent_id"] == first.json()["payment_intent_id"]


# ============================================================
# The HQ dashboard's licence list
# ============================================================


def _completed_licence(key, email, user=None, order=None):
    product, _ = LicenseProduct.objects.get_or_create(
        slug="core-licence",
        defaults={
            "name": "Core licence",
            "product_type": LicenseProduct.ProductType.LICENSE,
            "price": Money(Decimal("99.00"), "USD"),
        },
    )
    return LicenseCheckoutRequest.objects.create(
        license_product=product,
        email=email,
        user=user,
        order=order,
        status=LicenseCheckoutRequest.Status.COMPLETED,
        license_key=key,
    )


def _listed_licence_keys(account):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=account).key}")
    with mock.patch(
        "accounts.api_views_hq._fetch_license_from_update_server",
        side_effect=lambda key: {"license_key": key, "license_type": "core", "is_active": True},
    ):
        response = client.get("/api/hq/account/licenses/")
    assert response.status_code == 200, response.content
    return {item["license_key"] for item in response.json()["data"]}


@pytest.mark.parametrize("confirmed", [False, True], ids=["unconfirmed", "confirmed"])
def test_the_licence_list_matches_purchases_by_email_only_once_the_email_is_confirmed(
    site_settings, confirmed
):
    account = UserFactory(username="holder", email=BUYER_EMAIL)
    if confirmed:
        _confirm(account)
    _completed_licence("KEY-BY-EMAIL", BUYER_EMAIL_OTHER_CASE)
    _completed_licence("KEY-SIGNED-IN", "someone.else@example.com", user=account)
    _completed_licence(
        "KEY-OWN-ORDER", "someone.else@example.com", order=OrderFactory(user=account)
    )
    _completed_licence("KEY-OTHERS", "someone.else@example.com", order=OrderFactory())

    keys = _listed_licence_keys(account)

    expected = {"KEY-SIGNED-IN", "KEY-OWN-ORDER"} | ({"KEY-BY-EMAIL"} if confirmed else set())
    assert keys == expected


# ============================================================
# Ghost activation from the emailed link
# ============================================================


ACTIVATE_URL = "/api/hq/account/activate/"


def _activation_payload(account):
    return {
        "uidb64": urlsafe_base64_encode(force_bytes(account.pk)),
        "token": default_token_generator.make_token(account),
        "password": PASSWORD,
        "password_confirm": PASSWORD,
    }


def test_ghost_activation_confirms_the_email(site_settings, django_site):
    ghost = AccountCreationService.create_guest_user(BUYER_EMAIL, "Bea", "Uyer")
    assert not owns_email(ghost)

    response = APIClient().post(ACTIVATE_URL, _activation_payload(ghost), format="json")

    assert response.status_code == 200, response.content
    ghost.refresh_from_db()
    assert ghost.check_password(PASSWORD)
    assert owns_email(ghost)
    assert not ghost.username.lower().startswith("guest_")


def test_ghost_activation_that_fails_confirms_nothing(site_settings, django_site):
    ghost = AccountCreationService.create_guest_user(BUYER_EMAIL, "Bea", "Uyer")

    with mock.patch.object(
        AccountCreationService,
        "convert_guest_to_full_account",
        return_value=(False, "Failed to create account. Please try again."),
    ):
        response = APIClient().post(ACTIVATE_URL, _activation_payload(ghost), format="json")

    assert response.status_code == 400
    ghost.refresh_from_db()
    assert not owns_email(ghost)
    assert not EmailAddress.objects.filter(user=ghost).exists()


@pytest.mark.parametrize("account_kind", UNCONFIRMED, ids=UNCONFIRMED_IDS)
def test_ghost_activation_of_an_account_someone_can_sign_in_to_confirms_nothing(
    site_settings, django_site, account_kind
):
    account = account_kind(BUYER_EMAIL)
    password_before = account.password

    response = APIClient().post(ACTIVATE_URL, _activation_payload(account), format="json")

    assert response.status_code == 400
    account.refresh_from_db()
    assert account.password == password_before
    assert not owns_email(account)
