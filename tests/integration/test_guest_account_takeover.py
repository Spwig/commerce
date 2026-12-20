"""
Taking over a checkout guest's orders by registering with its email address.

Reported against 1.9.1. A guest who checks out gets an account with a ``guest_``
username and no password. The store treated any ``guest_`` username as such a guest,
the registration API let anyone choose one, and it checked for an existing email
case-sensitively. So an attacker who knew a customer's email could:

1. register ``guest_anything`` with the customer's address in other letters,
2. call the convert-guest API, which merged every guest with that email (any case)
   into the attacker's account, moving the customer's orders and addresses and
   deleting the customer's guest, and
3. receive the customer's later guest orders without doing anything, because
   checkout reused the newest ``guest_`` account with that email.

These tests come at it as the attacker and as the customer would: through the
registration and convert-guest APIs, a real guest checkout, the links the store
emails to guests, and the merchant's management commands. Accounts named
``guest_...`` that have a password stand for accounts registered before the fix,
which can still be in a store's database.
"""

import re
import uuid
from datetime import timedelta
from decimal import Decimal
from io import StringIO
from unittest import mock
from urllib.parse import urlsplit

import pytest
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount
from django.contrib.auth import get_user, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.management import call_command
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from djmoney.money import Money
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from accounts.services.account_creation_service import AccountCreationService
from accounts.services.email_ownership import owns_email
from catalog.models import GiftCard
from email_system.signals import order_confirmation_context
from orders.models import Address, Order
from tests.factories import AddressFactory, OrderFactory, ProductFactory, UserFactory

# Renders base.html without an active theme, for the guest pages.
from tests.integration.test_guest_account_conversion import guest_view_settings  # noqa: F401

User = get_user_model()

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.guest_account]

REGISTER_URL = "/api/accounts/register/"
CONVERT_GUEST_URL = "/api/accounts/convert-guest/"
SIGNUP_URL = "/accounts/signup/"

PASSWORD = "Sup3r-Secret-pw!42"
NEW_PASSWORD = "An0ther-Secret-pw!77"

VICTIM_EMAIL = "victim@example.com"
VICTIM_EMAIL_OTHER_CASE = "Victim@Example.com"


@pytest.fixture(autouse=True)
def _clean_cache():
    """Rate limits and throttles live in the cache, which outlives a test under --reuse-db."""
    cache.clear()
    yield
    cache.clear()


# ============================================================
# Helpers
# ============================================================


def _guest(email=VICTIM_EMAIL):
    """A guest exactly as checkout makes one: a guest_ username and no password."""
    guest = AccountCreationService.create_guest_user(email, "Vic", "Tim")
    assert guest.username.startswith("guest_") and not guest.has_usable_password()
    return guest


def _duplicate_guest(email):
    """
    One of several guests for one email, as checkout made them before it reused guests.

    Made directly: create_guest_user would return the existing guest instead.
    """
    guest = User.objects.create_user(
        username=f"guest_{uuid.uuid4().hex[:12]}", email=email, first_name="Vic"
    )
    guest.set_unusable_password()
    guest.save(update_fields=["password"])
    return guest


def _registered_before_the_fix(email=VICTIM_EMAIL_OTHER_CASE, username="guest_anything"):
    """What the registration API created for the attacker before the fix."""
    return UserFactory(username=username, email=email, password=PASSWORD)


def _signs_in_with_a_social_login(email=VICTIM_EMAIL_OTHER_CASE, username="guest_social"):
    """
    What social sign-up could create before the fix: a guest_ username and no password.

    Its owner signs in through the provider, so it is no guest.
    """
    user = User.objects.create_user(username=username, email=email)
    user.set_unusable_password()  # what allauth does for every social sign-up
    user.save(update_fields=["password"])
    SocialAccount.objects.create(user=user, provider="microsoft", uid=f"uid-{username}")
    return user


def _register(client, **overrides):
    payload = {
        "username": "new_customer",
        "email": "new.customer@example.com",
        "first_name": "New",
        "last_name": "Customer",
        "password": PASSWORD,
        "password_confirm": PASSWORD,
        **overrides,
    }
    return client.post(REGISTER_URL, payload, format="json")


def _token_client(user):
    client = APIClient()
    token, _created = Token.objects.get_or_create(user=user)
    client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    return client


def _uid_and_token(user):
    return urlsafe_base64_encode(force_bytes(user.pk)), default_token_generator.make_token(user)


def _user_of_link(path):
    """The account an emailed guest link opens."""
    uidb64 = path.rstrip("/").split("/")[-2]
    return User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))


def _order_ids(user):
    return set(Order.objects.filter(user=user).values_list("pk", flat=True))


def _address_ids(user):
    return set(Address.objects.filter(user=user).values_list("pk", flat=True))


def _database_snapshot():
    """Every account, order owner, address owner, email confirmation and social login, comparable."""
    return (
        list(
            User.objects.order_by("pk").values_list(
                "pk", "username", "email", "password", "is_active", "last_login"
            )
        ),
        list(Order.objects.order_by("pk").values_list("pk", "user_id", "email")),
        list(Address.objects.order_by("pk").values_list("pk", "user_id", "is_default")),
        list(
            EmailAddress.objects.order_by("pk").values_list(
                "pk", "user_id", "email", "verified", "primary"
            )
        ),
        list(SocialAccount.objects.order_by("pk").values_list("pk", "user_id", "provider", "uid")),
    )


@pytest.fixture
def place_guest_order(site_settings, django_site, warehouse, digital_product):
    """
    Check out as an anonymous browser through the storefront API and return the order.

    A gift card covers the total, so no payment gateway is needed. Completing the
    checkout is what gives the order its customer account (CheckoutService.create_order).
    """
    gift_card_product = ProductFactory(product_type="gift_card", status="published")

    def place(email):
        card = GiftCard.objects.create(
            product=gift_card_product,
            initial_value=Money(Decimal("100.00"), "USD"),
            recipient_email="gift@example.com",
            is_active=True,
        )
        browser = APIClient()
        steps = [
            ("/api/cart/add/", {"product_id": digital_product.pk, "quantity": 1}),
            ("/api/checkout/contact/", {"email": email, "first_name": "Vic", "last_name": "Tim"}),
            (
                "/api/checkout/billing-address/",
                {
                    "same_as_shipping": False,
                    "name": "Vic Tim",
                    "address1": "1 Customer Way",
                    "city": "Portland",
                    "state": "OR",
                    "postal_code": "97201",
                    "country": "US",
                    "email": email,
                },
            ),
            ("/api/checkout/tenders/gift-card/", {"code": card.code}),
        ]
        for url, data in steps:
            response = browser.post(url, data, format="json")
            assert response.status_code in (200, 201), (url, response.content)
        response = browser.post("/api/checkout/complete/", {}, format="json")
        assert response.status_code == 201, response.content
        return Order.objects.get(order_number=response.json()["order"]["order_number"])

    return place


# ============================================================
# Registration API
# ============================================================


class TestRegistration:
    @pytest.mark.parametrize("existing", ["guest", "registered"])
    @pytest.mark.parametrize(
        "typed", [VICTIM_EMAIL_OTHER_CASE, "VICTIM@EXAMPLE.COM", "  victim@example.com  "]
    )
    def test_registering_with_an_email_already_used_in_any_letter_case_is_refused(
        self, existing, typed
    ):
        if existing == "guest":
            _guest(VICTIM_EMAIL)
        else:
            UserFactory(username="victim", email=VICTIM_EMAIL)

        response = _register(APIClient(), username="someone_else", email=typed)

        assert response.status_code == 400, response.content
        assert "email" in response.json()["errors"]
        assert User.objects.filter(email__iexact=VICTIM_EMAIL).count() == 1
        assert not User.objects.filter(username="someone_else").exists()

    def test_registering_with_a_guests_email_in_other_case_and_a_guest_username_is_refused(
        self,
    ):
        """Step 2 of the reported attack, exactly as sent."""
        guest = _guest(VICTIM_EMAIL)

        response = _register(APIClient(), username="guest_anything", email=VICTIM_EMAIL_OTHER_CASE)

        assert response.status_code == 400, response.content
        assert not Token.objects.exists()
        assert list(User.objects.filter(email__iexact=VICTIM_EMAIL)) == [guest]

    def test_registration_stores_the_email_lower_cased_and_stripped(self):
        response = _register(APIClient(), email="  New.Customer@Example.COM ")

        assert response.status_code == 201, response.content
        assert User.objects.get(username="new_customer").email == "new.customer@example.com"

    @pytest.mark.parametrize(
        "username",
        ["guest_anything", "Guest_Anything", "GUEST_x", "pos_walkin_1a2b3c4d", "POS_Walkin_x"],
    )
    def test_registering_a_username_reserved_for_store_made_accounts_is_refused(self, username):
        response = _register(APIClient(), username=username)

        assert response.status_code == 400, response.content
        assert "username" in response.json()["errors"]
        assert not User.objects.filter(email__iexact="new.customer@example.com").exists()

    def test_a_normal_registration_still_works(self):
        client = APIClient()

        response = _register(client)

        assert response.status_code == 201, response.content
        user = User.objects.get(username="new_customer")
        assert user.email == "new.customer@example.com"
        assert user.check_password(PASSWORD)
        assert Token.objects.get(user=user).key == response.json()["data"]["token"]
        assert get_user(client) == user

    def test_registering_with_an_email_that_starts_with_guest_is_allowed(self):
        response = _register(APIClient(), username="bob", email="guest_bob@example.com")

        assert response.status_code == 201, response.content
        user = User.objects.get(email="guest_bob@example.com")
        assert user.username == "bob"
        assert user.has_usable_password()


# ============================================================
# Convert-guest API
# ============================================================


class TestConvertGuestApi:
    def test_a_guest_named_account_with_a_password_is_refused_and_nothing_moves(self):
        guest = _guest(VICTIM_EMAIL)
        guest_orders = {OrderFactory(user=guest).pk, OrderFactory(user=guest).pk}
        guest_addresses = {AddressFactory(user=guest).pk}
        attacker = _registered_before_the_fix()

        response = _token_client(attacker).post(
            CONVERT_GUEST_URL, {"password": NEW_PASSWORD}, format="json"
        )

        assert response.status_code == 400, response.content
        assert response.json()["success"] is False
        guest.refresh_from_db()
        assert not guest.has_usable_password()
        assert _order_ids(guest) == guest_orders
        assert _address_ids(guest) == guest_addresses
        attacker.refresh_from_db()
        assert attacker.username == "guest_anything"
        assert attacker.check_password(PASSWORD)
        assert not _order_ids(attacker) and not _address_ids(attacker)

    def test_a_registered_account_is_refused(self):
        customer = UserFactory(username="regular", email="regular@example.com", password=PASSWORD)

        response = _token_client(customer).post(
            CONVERT_GUEST_URL, {"password": NEW_PASSWORD}, format="json"
        )

        assert response.status_code == 400, response.content
        customer.refresh_from_db()
        assert customer.username == "regular"
        assert customer.check_password(PASSWORD)

    def test_nobody_signed_in_is_refused(self):
        _guest(VICTIM_EMAIL)

        response = APIClient().post(CONVERT_GUEST_URL, {"password": NEW_PASSWORD}, format="json")

        assert response.status_code == 401
        assert User.objects.get(email=VICTIM_EMAIL).username.startswith("guest_")


@pytest.mark.parametrize(
    "caller, expected_status",
    [
        (None, 401),
        ("guest", 400),
        ("registered account", 400),
        ("guest_ name with a password", 400),
        ("guest_ name with a social login", 400),
    ],
    ids=str,
)
def test_convert_guest_api_always_refuses_and_changes_nothing(caller, expected_status):
    """Guests turn their account into a full one from the emailed link, never here."""
    guest = _guest(VICTIM_EMAIL)
    OrderFactory(user=guest)
    AddressFactory(user=guest)
    other_guest = _duplicate_guest(VICTIM_EMAIL_OTHER_CASE)
    OrderFactory(user=other_guest)
    accounts = {
        "guest": guest,
        "registered account": UserFactory(username="regular", email=VICTIM_EMAIL),
        "guest_ name with a password": _registered_before_the_fix(),
        "guest_ name with a social login": _signs_in_with_a_social_login(),
    }
    client = _token_client(accounts[caller]) if caller else APIClient()
    before = _database_snapshot()

    response = client.post(
        CONVERT_GUEST_URL,
        {"password": NEW_PASSWORD, "password_confirm": NEW_PASSWORD},
        format="json",
    )

    assert response.status_code == expected_status, response.content
    assert response.json()["success"] is False
    assert _database_snapshot() == before


# ============================================================
# Guest checkout
# ============================================================


class TestGuestCheckout:
    def test_a_later_guest_checkout_reuses_the_customers_guest_not_a_guest_named_account_with_a_password(
        self, place_guest_order
    ):
        guest = _guest(VICTIM_EMAIL)
        first_order = OrderFactory(user=guest)
        attacker = _registered_before_the_fix()  # newer than the guest

        order = place_guest_order(VICTIM_EMAIL)

        assert order.user_id == guest.pk
        assert _order_ids(guest) == {first_order.pk, order.pk}
        assert not _order_ids(attacker)

    @pytest.mark.parametrize("typed", [VICTIM_EMAIL, "VICTIM@example.COM"])
    def test_a_guest_checkout_never_lands_on_a_guest_named_account_with_a_password(
        self, place_guest_order, typed
    ):
        attacker = _registered_before_the_fix()

        order = place_guest_order(typed)

        customer = order.user
        assert customer.pk != attacker.pk
        assert customer.username.startswith("guest_")
        assert not customer.has_usable_password()
        assert customer.email == VICTIM_EMAIL
        assert not _order_ids(attacker)

    def test_a_guest_checkout_never_lands_on_a_registered_account(self, place_guest_order):
        registered = UserFactory(username="victim", email=VICTIM_EMAIL_OTHER_CASE)

        order = place_guest_order(VICTIM_EMAIL)

        assert order.user_id != registered.pk
        assert not order.user.has_usable_password()
        assert not _order_ids(registered)

    def test_a_guest_named_account_that_signs_in_through_a_social_login_does_not_take_guest_orders(
        self, place_guest_order
    ):
        social = _signs_in_with_a_social_login()

        order = place_guest_order(VICTIM_EMAIL)

        assert order.user_id != social.pk
        assert not _order_ids(social)


# ============================================================
# Links emailed to guests
# ============================================================


@pytest.mark.usefixtures("django_site", "guest_view_settings")
class TestEmailedGuestLinks:
    def test_the_orders_link_of_an_account_with_a_password_shows_no_orders(self):
        attacker = _registered_before_the_fix()
        OrderFactory(user=attacker, order_number="ORD-HIDDEN-1")
        uid, token = _uid_and_token(attacker)
        url = reverse("accounts:guest_orders_view", kwargs={"uidb64": uid, "token": token})

        page = APIClient().get(url)
        converted = APIClient().post(
            url, {"password": NEW_PASSWORD, "password_confirm": NEW_PASSWORD}
        )

        assert page.status_code == 302
        assert page["Location"] == reverse("account_login")
        assert b"ORD-HIDDEN-1" not in page.content
        assert converted.status_code == 302
        attacker.refresh_from_db()
        assert attacker.check_password(PASSWORD)
        assert not owns_email(attacker)
        assert not EmailAddress.objects.filter(user=attacker).exists()

    def test_the_activation_link_of_an_account_with_a_password_does_not_confirm_its_email(self):
        attacker = _registered_before_the_fix()
        uid, token = _uid_and_token(attacker)
        url = reverse("accounts:activate_guest_account", kwargs={"uidb64": uid, "token": token})

        page = APIClient().get(url)
        converted = APIClient().post(
            url, {"password": NEW_PASSWORD, "password_confirm": NEW_PASSWORD}
        )

        assert page.status_code == 302
        assert converted.status_code == 302
        attacker.refresh_from_db()
        assert attacker.username == "guest_anything"
        assert attacker.check_password(PASSWORD)
        assert not owns_email(attacker)
        assert not EmailAddress.objects.filter(user=attacker).exists()

    def test_order_lookup_sends_the_link_for_the_customers_guest_not_a_guest_named_account_with_a_password(
        self, sent_links
    ):
        guest = _guest(VICTIM_EMAIL)
        OrderFactory(user=guest)
        attacker = _registered_before_the_fix()  # newer than the guest
        OrderFactory(user=attacker)

        APIClient().post(reverse("accounts:guest_order_lookup"), {"email": VICTIM_EMAIL})

        assert len(sent_links) == 1
        assert _user_of_link(urlsplit(sent_links[0]).path) == guest

    def test_order_lookup_sends_nothing_for_a_guest_named_account_with_a_password(self, sent_links):
        attacker = _registered_before_the_fix()
        OrderFactory(user=attacker)

        response = APIClient().post(reverse("accounts:guest_order_lookup"), {"email": VICTIM_EMAIL})

        assert response.status_code == 200
        assert sent_links == []


@pytest.fixture
def sent_links(monkeypatch):
    """The links in the emails sent while the test runs."""
    links = []

    def send(*args, context, **kwargs):
        links.append(context.get("activation_url") or context.get("reset_url"))
        return mock.Mock(status="sent")

    monkeypatch.setattr(
        "email_system.services.email_sender.EmailSendingService.send_template_email", send
    )
    return links


# ============================================================
# The legitimate path: a guest turns their orders into an account
# ============================================================


def _activation_link_from_order_email(order, client):
    return urlsplit(order_confirmation_context(order, "en")["activation_url"]).path


def _orders_link_from_lookup_email(order, client):
    links = []

    def send(*args, context, **kwargs):
        links.append(context["reset_url"])
        return mock.Mock(status="sent")

    with mock.patch(
        "email_system.services.email_sender.EmailSendingService.send_template_email", send
    ):
        client.post(reverse("accounts:guest_order_lookup"), {"email": order.user.email})
    assert len(links) == 1
    return urlsplit(links[0]).path


@pytest.mark.usefixtures("django_site", "guest_view_settings")
@pytest.mark.parametrize(
    "emailed_link", [_activation_link_from_order_email, _orders_link_from_lookup_email]
)
def test_a_guest_creating_an_account_from_the_emailed_link_keeps_all_their_guest_orders(
    emailed_link,
):
    older_guest = _duplicate_guest(VICTIM_EMAIL_OTHER_CASE)
    older_order = OrderFactory(user=older_guest)
    older_address = AddressFactory(user=older_guest)
    guest = _duplicate_guest(VICTIM_EMAIL)  # the newest real guest, which checkout reuses
    order = OrderFactory(user=guest)
    address = AddressFactory(user=guest)
    attacker = _registered_before_the_fix()
    attacker_order = OrderFactory(user=attacker)
    browser = APIClient()
    link = emailed_link(order, browser)
    assert _user_of_link(link) == guest

    response = browser.post(link, {"password": NEW_PASSWORD, "password_confirm": NEW_PASSWORD})

    assert response.status_code == 302
    assert response["Location"] == reverse("accounts:dashboard")
    guest.refresh_from_db()
    assert guest.check_password(NEW_PASSWORD)
    assert not guest.username.lower().startswith("guest_")
    assert owns_email(guest)
    assert get_user(browser) == guest
    assert _order_ids(guest) == {older_order.pk, order.pk}
    assert _address_ids(guest) == {older_address.pk, address.pk}
    assert not User.objects.filter(pk=older_guest.pk).exists()
    attacker.refresh_from_db()
    assert attacker.check_password(PASSWORD)
    assert _order_ids(attacker) == {attacker_order.pk}


def test_merging_guests_never_swallows_an_account_with_a_password():
    guest = _guest(VICTIM_EMAIL)
    attacker = _registered_before_the_fix()
    attacker_order = OrderFactory(user=attacker)

    stats = AccountCreationService.merge_guest_users(guest, [attacker])

    assert stats["users_deleted"] == 0
    assert User.objects.filter(pk=attacker.pk).exists()
    assert _order_ids(attacker) == {attacker_order.pk}
    assert not _order_ids(guest)


# ============================================================
# guest_ accounts that sign in through a social login
# ============================================================


class TestGuestNamedAccountWithASocialLogin:
    """Nobody can sign in to a guest; an account its owner reaches through a provider is no guest."""

    def test_it_cannot_be_converted_through_the_api(self):
        guest = _guest(VICTIM_EMAIL)
        guest_order = OrderFactory(user=guest)
        social = _signs_in_with_a_social_login()

        response = _token_client(social).post(
            CONVERT_GUEST_URL, {"password": NEW_PASSWORD}, format="json"
        )

        assert response.status_code == 400, response.content
        social.refresh_from_db()
        assert social.username == "guest_social"
        assert not social.has_usable_password()
        assert not _order_ids(social)
        assert _order_ids(guest) == {guest_order.pk}

    def test_it_cannot_be_converted_by_the_service(self):
        social = _signs_in_with_a_social_login()

        converted, _message = AccountCreationService.convert_guest_to_full_account(
            user=social, password=NEW_PASSWORD, send_confirmation_email=False
        )

        assert converted is False
        social.refresh_from_db()
        assert social.username == "guest_social"
        assert not social.has_usable_password()

    @pytest.mark.usefixtures("django_site", "guest_view_settings")
    @pytest.mark.parametrize("view_name", ["activate_guest_account", "guest_orders_view"])
    def test_its_emailed_links_do_not_convert_it_or_confirm_its_email(self, view_name):
        social = _signs_in_with_a_social_login()
        OrderFactory(user=social, order_number="ORD-SOCIAL-1")
        uid, token = _uid_and_token(social)
        url = reverse(f"accounts:{view_name}", kwargs={"uidb64": uid, "token": token})

        page = APIClient().get(url)
        converted = APIClient().post(
            url, {"password": NEW_PASSWORD, "password_confirm": NEW_PASSWORD}
        )

        assert page.status_code == 302
        assert b"ORD-SOCIAL-1" not in page.content
        assert converted.status_code == 302
        social.refresh_from_db()
        assert social.username == "guest_social"
        assert not social.has_usable_password()
        assert not owns_email(social)

    @pytest.mark.parametrize(
        "args", [["--execute"], ["--execute", f"--email={VICTIM_EMAIL_OTHER_CASE}"]]
    )
    def test_merge_duplicate_guests_never_merges_into_or_deletes_it(self, args):
        older_guest = _duplicate_guest(VICTIM_EMAIL_OTHER_CASE)
        older_order = OrderFactory(user=older_guest)
        guest = _duplicate_guest(VICTIM_EMAIL)
        order = OrderFactory(user=guest)
        social = _signs_in_with_a_social_login()  # the newest of the three
        social_order = OrderFactory(user=social)

        call_command("merge_duplicate_guests", *args, stdout=StringIO())

        assert _order_ids(social) == {social_order.pk}
        assert _order_ids(guest) == {older_order.pk, order.pk}
        assert not User.objects.filter(pk=older_guest.pk).exists()

    def test_converting_the_customers_real_guest_does_not_merge_it_in(self):
        guest = _guest(VICTIM_EMAIL)
        order = OrderFactory(user=guest)
        social = _signs_in_with_a_social_login()
        social_order = OrderFactory(user=social)

        converted, _message = AccountCreationService.convert_guest_to_full_account(
            user=guest, password=NEW_PASSWORD, send_confirmation_email=False
        )

        assert converted is True
        assert User.objects.filter(pk=social.pk).exists()
        assert _order_ids(social) == {social_order.pk}
        assert _order_ids(guest) == {order.pk}

    def test_a_later_guest_checkout_reuses_the_customers_guest_not_it(self, place_guest_order):
        guest = _guest(VICTIM_EMAIL)
        social = _signs_in_with_a_social_login()  # newer than the guest

        order = place_guest_order(VICTIM_EMAIL)

        assert order.user_id == guest.pk
        assert not _order_ids(social)


@pytest.mark.usefixtures("django_site")
@pytest.mark.parametrize(
    "customer, offered",
    [
        (lambda: _guest(VICTIM_EMAIL), True),
        (_registered_before_the_fix, False),
        (_signs_in_with_a_social_login, False),
    ],
    ids=["guest", "guest_ name with a password", "guest_ name with a social login"],
)
def test_the_order_confirmation_offers_the_activation_link_only_to_a_real_guest(customer, offered):
    order = OrderFactory(user=customer())

    context = order_confirmation_context(order, "en")

    assert ("activation_url" in context) is offered
    assert ("is_guest_order" in context) is offered


# ============================================================
# Creating an account at checkout next to a guest_ account that can sign in
# ============================================================


class TestCheckoutAccountCreationConflict:
    """A guest_ account someone can sign in to is a registered account, not a guest."""

    @pytest.mark.parametrize(
        "existing",
        [_registered_before_the_fix, _signs_in_with_a_social_login],
        ids=["guest_ name with a password", "guest_ name with a social login"],
    )
    def test_a_guest_named_account_that_can_sign_in_blocks_a_new_account_for_its_email(
        self, existing
    ):
        account = existing()

        created, _message, user = AccountCreationService.create_account_during_checkout(
            email=VICTIM_EMAIL, password=PASSWORD, send_confirmation=False
        )

        assert created is False
        assert user is None
        assert list(User.objects.filter(email__iexact=VICTIM_EMAIL)) == [account]

    def test_the_contact_step_refuses_it_too(self, digital_product, site_settings):
        site_settings.account_creation_timing = "during_checkout"
        site_settings.save(update_fields=["account_creation_timing"])
        account = _registered_before_the_fix()
        browser = APIClient()
        added = browser.post(
            "/api/cart/add/", {"product_id": digital_product.pk, "quantity": 1}, format="json"
        )
        assert added.status_code in (200, 201), added.content

        response = browser.post(
            "/api/checkout/contact/",
            {"email": VICTIM_EMAIL, "first_name": "Vic", "password": PASSWORD},
            format="json",
        )

        assert response.status_code == 400, response.content
        assert not get_user(browser).is_authenticated
        assert list(User.objects.filter(email__iexact=VICTIM_EMAIL)) == [account]

    def test_a_real_guest_does_not_block_it(self):
        guest = _guest(VICTIM_EMAIL)

        created, _message, user = AccountCreationService.create_account_during_checkout(
            email=VICTIM_EMAIL_OTHER_CASE, password=PASSWORD, send_confirmation=False
        )

        assert created is True
        assert user.pk != guest.pk


# ============================================================
# Customers whose email starts with guest_
# ============================================================


class TestEmailStartingWithGuest:
    """Such a customer still gets an account, just not one the store would take for a guest."""

    def test_creating_an_account_at_checkout_gives_a_username_without_the_guest_prefix(
        self, digital_product, site_settings
    ):
        site_settings.account_creation_timing = "during_checkout"
        site_settings.save(update_fields=["account_creation_timing"])
        browser = APIClient()
        added = browser.post(
            "/api/cart/add/", {"product_id": digital_product.pk, "quantity": 1}, format="json"
        )
        assert added.status_code in (200, 201), added.content

        response = browser.post(
            "/api/checkout/contact/",
            {"email": "guest_bob@example.com", "first_name": "Bob", "password": PASSWORD},
            format="json",
        )

        assert response.status_code == 200, response.content
        user = User.objects.get(email="guest_bob@example.com")
        assert not user.username.lower().startswith("guest_")
        assert user.check_password(PASSWORD)
        assert get_user(browser) == user  # signed in, like any new account

    def test_web_sign_up_gives_a_username_without_the_guest_prefix(self, client, django_site):
        response = client.post(
            SIGNUP_URL,
            {"email": "guest_bob@example.com", "password1": PASSWORD, "password2": PASSWORD},
        )

        assert response.status_code == 302, response.content
        user = User.objects.get(email="guest_bob@example.com")
        assert not user.username.lower().startswith("guest_")
        assert user.check_password(PASSWORD)


# ============================================================
# Management commands
# ============================================================


class TestFindSuspectGuestAccounts:
    def test_lists_a_guest_named_account_with_a_password_and_changes_nothing(self):
        guest = _guest(VICTIM_EMAIL)
        OrderFactory(user=guest)
        attacker = _registered_before_the_fix()
        OrderFactory(user=attacker)
        OrderFactory(user=attacker)
        customer = UserFactory(username="plain_customer", email="plain@example.com")
        before = _database_snapshot()
        out = StringIO()

        call_command("find_suspect_guest_accounts", stdout=out)

        output = out.getvalue()
        listed = [line for line in output.splitlines() if attacker.username in line]
        assert len(listed) == 1
        assert listed[0].split()[0] == str(attacker.pk)
        assert re.search(
            rf"\s2\s+{re.escape(attacker.username)} / {re.escape(attacker.email)}$", listed[0]
        )
        assert guest.username not in output
        assert customer.username not in output
        assert _database_snapshot() == before

    def test_lists_a_guest_named_account_with_a_social_login_and_shows_how_each_signs_in(self):
        guest = _guest(VICTIM_EMAIL)
        social = _signs_in_with_a_social_login()
        OrderFactory(user=social)
        with_password = _registered_before_the_fix()
        both = _registered_before_the_fix(username="guest_both", email="both@example.com")
        SocialAccount.objects.create(user=both, provider="google", uid="uid-both")
        regular_social = UserFactory(username="alice", email="alice@example.com")
        regular_social.set_unusable_password()
        regular_social.save(update_fields=["password"])
        SocialAccount.objects.create(user=regular_social, provider="google", uid="uid-alice")
        before = _database_snapshot()
        out = StringIO()

        call_command("find_suspect_guest_accounts", stdout=out)

        lines = out.getvalue().splitlines()
        assert any("Signs in with" in line for line in lines)

        def signs_in_with(user):
            rows = [
                match.group("how")
                for line in lines
                if (
                    match := re.search(
                        r"\s(?P<how>password\+social login|social login|password)\s+\d+\s+"
                        rf"{re.escape(user.username)} / {re.escape(user.email)}$",
                        line,
                    )
                )
            ]
            assert len(rows) <= 1, rows
            return rows[0] if rows else None

        assert signs_in_with(social) == "social login"
        assert signs_in_with(with_password) == "password"
        assert signs_in_with(both) == "password+social login"
        assert signs_in_with(guest) is None
        assert signs_in_with(regular_social) is None
        assert _database_snapshot() == before

    def test_lists_nobody_when_there_are_only_real_guests(self):
        guest = _guest(VICTIM_EMAIL)
        out = StringIO()

        call_command("find_suspect_guest_accounts", stdout=out)

        assert guest.username not in out.getvalue()
        assert User.objects.filter(pk=guest.pk, password=guest.password).exists()


def _possible_takeover_rows(output):
    """The second list of find_suspect_guest_accounts, keyed by "username / email"."""
    if "No other accounts show signs of having taken over guest orders." in output:
        return {}
    lines = output.splitlines()
    header = next(i for i, line in enumerate(lines) if "Email confirmed" in line)
    rows = {}
    for line in lines[header + 1 :]:
        match = re.match(
            r"\s*(?P<pk>\d+)\s+\S+ \S+\s+(?P<confirmed>yes|NO)\s+(?P<orders>\d+)\s+"
            r"(?P<who>\S+ / \S+): (?P<signs>.+)$",
            line,
        )
        if match:
            rows[match.group("who")] = match.groupdict()
    return rows


class TestFindPossibleGuestTakeovers:
    """The second list: accounts a takeover through the old convert-guest API would leave."""

    SIGNS = {
        "renamed": "username is the email in lower case",
        "order email": "order whose email differs only in letter case",
        "older order": "order placed before the account was created",
    }

    def _takeover_finished_before_the_fix(self, confirmed=False):
        """Renamed to its email in lower case, holding the guests' orders in other letters."""
        account = UserFactory(username="victim@example.com", email=VICTIM_EMAIL_OTHER_CASE)
        moved = OrderFactory(user=account, email=VICTIM_EMAIL)
        Order.objects.filter(pk=moved.pk).update(
            created_at=account.date_joined - timedelta(days=30)
        )
        if confirmed:
            EmailAddress.objects.create(
                user=account, email=account.email, primary=True, verified=True
            )
        return account

    def _list(self):
        out = StringIO()
        call_command("find_suspect_guest_accounts", stdout=out)
        return _possible_takeover_rows(out.getvalue())

    def test_lists_each_sign_of_a_finished_takeover_and_changes_nothing(self):
        renamed = UserFactory(username="renamed@example.com", email="Renamed@Example.com")
        order_email = UserFactory(username="order_email", email="order@example.com")
        OrderFactory(user=order_email, email="ORDER@example.com")
        older_order = UserFactory(username="older_order", email="older@example.com")
        old = OrderFactory(user=older_order)
        Order.objects.filter(pk=old.pk).update(
            created_at=older_order.date_joined - timedelta(days=3)
        )
        before = _database_snapshot()

        rows = self._list()

        assert set(rows) == {
            f"{account.username} / {account.email}"
            for account in (renamed, order_email, older_order)
        }
        expected_signs = {
            renamed: self.SIGNS["renamed"],
            order_email: self.SIGNS["order email"],
            older_order: self.SIGNS["older order"],
        }
        for account, sign in expected_signs.items():
            row = rows[f"{account.username} / {account.email}"]
            assert row["pk"] == str(account.pk)
            assert sign in row["signs"]
            assert [text for text in self.SIGNS.values() if text in row["signs"]] == [sign]
        assert _database_snapshot() == before

    @pytest.mark.parametrize("confirmed", [True, False], ids=["confirmed", "unconfirmed"])
    def test_shows_whether_the_account_confirmed_its_email(self, confirmed):
        account = self._takeover_finished_before_the_fix(confirmed=confirmed)

        row = self._list()[f"{account.username} / {account.email}"]

        assert row["confirmed"] == ("yes" if confirmed else "NO")
        assert all(text in row["signs"] for text in self.SIGNS.values())
        assert row["orders"] == "1"

    def test_leaves_out_imported_orders_older_than_the_account(self):
        from migration.models import MigrationJob

        account = UserFactory(username="imported_customer", email="imported@example.com")
        job = MigrationJob.objects.create(
            created_by=UserFactory(username="merchant", staff=True),
            platform="woocommerce",
            method="api",
        )
        imported = OrderFactory(user=account)
        Order.objects.filter(pk=imported.pk).update(
            created_at=account.date_joined - timedelta(days=300), migration_job=job
        )

        rows = self._list()

        assert f"{account.username} / {account.email}" not in rows

    def test_leaves_out_ordinary_accounts_guests_and_records_nobody_signs_in_to(self):
        ordinary = UserFactory(username="ordinary", email="ordinary@example.com")
        OrderFactory(user=ordinary)
        guest = _guest(VICTIM_EMAIL)
        OrderFactory(user=guest, email=VICTIM_EMAIL_OTHER_CASE)
        walk_in = User.objects.create_user(
            username="walkin@example.com", email="WalkIn@Example.com"
        )
        walk_in.set_unusable_password()
        walk_in.save(update_fields=["password"])
        guest_named = _registered_before_the_fix(email=VICTIM_EMAIL)
        OrderFactory(user=guest_named, email=VICTIM_EMAIL_OTHER_CASE)

        rows = self._list()

        listed = {who.split(" / ")[0] for who in rows}
        assert not listed & {ordinary.username, guest.username, walk_in.username}
        assert guest_named.username not in listed  # it is in the first list


class TestMergeDuplicateGuestsCommand:
    @pytest.mark.parametrize(
        "args", [["--execute"], ["--execute", f"--email={VICTIM_EMAIL_OTHER_CASE}"]]
    )
    def test_never_merges_into_or_deletes_an_account_with_a_password(self, args):
        older_guest = _duplicate_guest(VICTIM_EMAIL_OTHER_CASE)
        older_order = OrderFactory(user=older_guest)
        guest = _duplicate_guest(VICTIM_EMAIL)
        order = OrderFactory(user=guest)
        attacker = _registered_before_the_fix()  # the newest of the three
        attacker_order = OrderFactory(user=attacker)

        call_command("merge_duplicate_guests", *args, stdout=StringIO())

        attacker.refresh_from_db()
        assert attacker.username == "guest_anything"
        assert attacker.check_password(PASSWORD)
        assert _order_ids(attacker) == {attacker_order.pk}
        assert _order_ids(guest) == {older_order.pk, order.pk}
        assert not User.objects.filter(pk=older_guest.pk).exists()

    def test_a_lone_guest_and_an_account_with_a_password_are_not_duplicates(self):
        guest = _guest(VICTIM_EMAIL)
        order = OrderFactory(user=guest)
        attacker = _registered_before_the_fix()
        before = _database_snapshot()
        out = StringIO()

        call_command("merge_duplicate_guests", "--execute", stdout=out)

        assert "No duplicate guest users found" in out.getvalue()
        assert _database_snapshot() == before
        assert _order_ids(guest) == {order.pk}
        assert User.objects.filter(pk=attacker.pk).exists()


# ============================================================
# The reported attack, end to end
# ============================================================


def test_the_reported_guest_takeover_attack_no_longer_works(place_guest_order):
    # 1. The victim checks out as a guest and has an address on file.
    first_order = place_guest_order(VICTIM_EMAIL)
    victim = first_order.user
    assert victim.username.startswith("guest_") and not victim.has_usable_password()
    victim_address = AddressFactory(user=victim)

    # 2. The attacker registers guest_anything with the victim's email in other letters,
    #    then tries the other spellings and names that would get them an account.
    attacker_browser = APIClient()
    attempts = [
        {"username": "guest_anything", "email": VICTIM_EMAIL_OTHER_CASE},
        {"username": "mallory", "email": VICTIM_EMAIL_OTHER_CASE},
        {"username": "GUEST_anything", "email": "mallory@attacker.example"},
    ]
    for attempt in attempts:
        refused = _register(attacker_browser, **attempt)
        assert refused.status_code == 400, (attempt, refused.content)
    assert list(User.objects.filter(email__iexact=VICTIM_EMAIL)) == [victim]

    # 3. With the only account they can get, convert-guest moves nothing.
    registered = _register(attacker_browser, username="mallory", email="mallory@attacker.example")
    assert registered.status_code == 201, registered.content
    attacker = User.objects.get(username="mallory")
    token = registered.json()["data"]["token"]
    attacker_browser.credentials(HTTP_AUTHORIZATION=f"Token {token}")
    converted = attacker_browser.post(CONVERT_GUEST_URL, {"password": NEW_PASSWORD}, format="json")
    assert converted.status_code == 400, converted.content

    # 4. The victim's next guest checkout goes to the victim's guest.
    later_order = place_guest_order(VICTIM_EMAIL_OTHER_CASE)

    victim.refresh_from_db()
    assert not victim.has_usable_password()
    assert later_order.user_id == victim.pk
    assert _order_ids(victim) == {first_order.pk, later_order.pk}
    assert _address_ids(victim) == {victim_address.pk}
    assert not _order_ids(attacker) and not _address_ids(attacker)


def test_an_attackers_account_registered_before_the_fix_gets_nothing(place_guest_order):
    """The same attack, where step 2 already succeeded on an older version."""
    first_order = place_guest_order(VICTIM_EMAIL)
    victim = first_order.user
    victim_address = AddressFactory(user=victim)
    attacker = _registered_before_the_fix()

    converted = _token_client(attacker).post(
        CONVERT_GUEST_URL, {"password": NEW_PASSWORD}, format="json"
    )
    later_order = place_guest_order(VICTIM_EMAIL)
    call_command("merge_duplicate_guests", "--execute", stdout=StringIO())

    assert converted.status_code == 400, converted.content
    victim.refresh_from_db()
    assert not victim.has_usable_password()
    assert later_order.user_id == victim.pk
    assert _order_ids(victim) == {first_order.pk, later_order.pk}
    assert _address_ids(victim) == {victim_address.pk}
    assert not _order_ids(attacker) and not _address_ids(attacker)
    attacker.refresh_from_db()
    assert attacker.check_password(PASSWORD)
