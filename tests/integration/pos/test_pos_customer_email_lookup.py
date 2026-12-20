"""
Finding a walk-in's account by email at the till (POST /api/pos/customers/).

Checkout normally leaves two accounts with one email: the guest a customer's first
orders went to, and the full account they made later. The lookup used a
case-sensitive ``.get(email=...)``, so that legitimate state answered the cashier
with a 500, and the same email in other letters made a duplicate customer.

Anyone can register an account with someone else's email without confirming it, so
the till must only hand a walk-in's sales to an account that confirmed the address,
then to the records nobody can sign in to: the customer's checkout guest, then an
earlier walk-in.
"""

import re
import uuid
from datetime import timedelta

import pytest
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount
from django.contrib.auth import get_user_model
from django.utils import timezone

from orders.models import Order
from tests.factories import UserFactory
from tests.helpers import assert_pos_success

User = get_user_model()

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.pos]

CREATE_URL = "/api/pos/customers/"
CART_ADD_URL = "/api/pos/cart/items/"
CASH_URL = "/api/pos/checkout/cash/"
SEARCH_URL = "/api/pos/customers/search/"
SYNC_CUSTOMERS_URL = "/api/pos/sync/customers/"
SYNC_OFFLINE_URL = "/api/pos/sync/offline-transactions/"
EMAIL = "shopper@example.com"


def _confirm_email(user):
    """The account's owner followed the confirmation link: the till only uses such accounts."""
    from allauth.account.models import EmailAddress

    EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)


def _guest(email):
    """A checkout guest: a guest_ username and no password."""
    guest = User.objects.create_user(
        username=f"guest_{uuid.uuid4().hex[:12]}", email=email, first_name="Guest"
    )
    guest.set_unusable_password()
    guest.save(update_fields=["password"])
    return guest


@pytest.mark.parametrize(
    "account_email, guest_email, typed",
    [
        ("shopper@example.com", "shopper@example.com", "shopper@example.com"),
        ("Shopper@Example.com", "shopper@example.com", "SHOPPER@EXAMPLE.COM"),
        ("Shopper@Example.com", "shopper@example.com", "shopper@example.com"),
    ],
    ids=["same letters", "typed in capitals", "typed like the guest"],
)
def test_a_walk_ins_email_shared_by_a_guest_and_a_full_account_finds_the_full_account(
    pos_client, account_email, guest_email, typed
):
    account = UserFactory(
        username="shopper", email=account_email, first_name="Registered", is_staff=False
    )
    _confirm_email(account)
    _guest(guest_email)  # newer than the full account
    accounts_before = User.objects.count()

    response = pos_client.post(CREATE_URL, {"email": typed, "first_name": "Walk-In"})

    data = assert_pos_success(response, http_status=200)
    assert data["is_existing"] is True
    assert data["customer"]["id"] == account.pk
    assert data["customer"]["first_name"] == "Registered"
    assert User.objects.count() == accounts_before


def test_a_walk_ins_email_in_other_letters_finds_the_existing_customer(pos_client):
    account = UserFactory(username="shopper", email="shopper@example.com", is_staff=False)
    _confirm_email(account)

    response = pos_client.post(
        CREATE_URL, {"email": "Shopper@Example.COM", "first_name": "Walk-In"}
    )

    data = assert_pos_success(response, http_status=200)
    assert data["customer"]["id"] == account.pk
    assert (
        not User.objects.filter(email__iexact="shopper@example.com").exclude(pk=account.pk).exists()
    )


def test_a_new_walk_in_whose_email_starts_with_guest_is_not_made_a_guest(pos_client):
    response = pos_client.post(
        CREATE_URL, {"email": "guest_walkin@example.com", "first_name": "Wally"}
    )

    data = assert_pos_success(response, http_status=201)
    assert data["is_existing"] is False
    walk_in = User.objects.get(pk=data["customer"]["id"])
    assert walk_in.email == "guest_walkin@example.com"
    assert not walk_in.username.lower().startswith("guest_")


def test_a_new_walk_in_whose_email_is_already_a_username_still_gets_an_account(pos_client):
    """Another account can have the email as its username but a different email."""
    UserFactory(username="taken@example.com", email="someone.else@example.com")

    response = pos_client.post(CREATE_URL, {"email": "taken@example.com", "first_name": "Tara"})

    data = assert_pos_success(response, http_status=201)
    walk_in = User.objects.get(pk=data["customer"]["id"])
    assert walk_in.email == "taken@example.com"
    assert walk_in.username == "taken@example.com1"


# ============================================================
# Only an account that confirmed the address gets the sale
# ============================================================


def _sell_to(pos_client, product, customer_id):
    """Ring up one item for the customer and take cash. Returns the order."""
    added = pos_client.post(CART_ADD_URL, {"product_id": product.pk, "quantity": 1})
    assert added.status_code in (200, 201), added.content
    paid = assert_pos_success(
        pos_client.post(CASH_URL, {"amount_tendered": "100.00", "customer_id": customer_id})
    )
    return Order.objects.get(order_number=paid["order"]["order_number"])


@pytest.mark.parametrize("confirmation", [None, "pending"], ids=["no address record", "pending"])
def test_an_email_only_an_unconfirmed_account_uses_gets_its_own_walk_in_and_the_sale(
    pos_client, open_shift, product_with_stock, confirmation
):
    stranger = UserFactory(username="stranger", email=EMAIL, first_name="Stranger")
    if confirmation == "pending":
        EmailAddress.objects.create(user=stranger, email=EMAIL, primary=True, verified=False)

    first = pos_client.post(CREATE_URL, {"email": "Shopper@Example.com", "first_name": "Sam"})
    created = assert_pos_success(first, http_status=201)
    walk_in = User.objects.get(pk=created["customer"]["id"])
    order = _sell_to(pos_client, product_with_stock, walk_in.pk)
    second = pos_client.post(CREATE_URL, {"email": EMAIL, "first_name": "Sam"})

    assert created["is_existing"] is False
    assert walk_in.pk != stranger.pk
    assert created["customer"]["first_name"] == "Sam"
    assert not walk_in.has_usable_password()
    assert order.user_id == walk_in.pk
    reused = assert_pos_success(second, http_status=200)
    assert reused["is_existing"] is True
    assert reused["customer"]["id"] == walk_in.pk
    assert set(User.objects.filter(email__iexact=EMAIL)) == {stranger, walk_in}
    assert not Order.objects.filter(user=stranger).exists()


def _confirmed_account(email):
    account = UserFactory(username="confirmed", email=email, is_staff=False)
    _confirm_email(account)
    return account


def _walk_in(email):
    """A walk-in the till made earlier: nobody can sign in to it."""
    walk_in = User.objects.create_user(username=f"pos_walkin_{uuid.uuid4().hex[:8]}", email=email)
    walk_in.set_unusable_password()
    walk_in.save(update_fields=["password"])
    return walk_in


def _unconfirmed_account(email):
    return UserFactory(username="unconfirmed", email=email, is_staff=False)


def _guest_named_with_password(email):
    """Registered with a guest_ name before 1.9.2: someone can sign in with a password."""
    return UserFactory(username="guest_with_password", email=email, is_staff=False)


def _guest_named_with_social_login(email):
    """Made by social sign-up before 1.9.2: no password, but its owner signs in."""
    account = User.objects.create_user(username="guest_with_social_login", email=email)
    account.set_unusable_password()
    account.save(update_fields=["password"])
    SocialAccount.objects.create(user=account, provider="google", uid="uid-social")
    return account


KINDS = {
    "confirmed account": _confirmed_account,
    "guest": _guest,
    "walk-in": _walk_in,
    "unconfirmed account": _unconfirmed_account,
    "guest_ name with a password": _guest_named_with_password,
    "guest_ name with a social login": _guest_named_with_social_login,
}
EMAIL_SPELLINGS = ["shopper@example.com", "Shopper@Example.com", "SHOPPER@example.com"]


@pytest.mark.parametrize(
    "oldest_first, chosen",
    [
        (["confirmed account", "guest", "walk-in"], "confirmed account"),
        (["guest", "walk-in"], "guest"),
        (["walk-in", "unconfirmed account"], "walk-in"),
        (["guest", "unconfirmed account"], "guest"),
        (["guest", "guest_ name with a password"], "guest"),
        (["walk-in", "guest_ name with a password"], "walk-in"),
        (["guest", "guest_ name with a social login"], "guest"),
        (["walk-in", "guest_ name with a social login"], "walk-in"),
        (["unconfirmed account"], None),
        (["guest_ name with a password"], None),
        (["guest_ name with a social login"], None),
    ],
)
def test_the_till_ranks_the_records_that_share_a_walk_ins_email(pos_client, oldest_first, chosen):
    """Confirmed account, then checkout guest, then earlier walk-in, whatever their age.

    An account someone can sign in to that never confirmed the address is never chosen,
    and an old guest_ account someone can sign in to ranks with those, never as a guest.
    """
    start = timezone.now() - timedelta(days=30)
    records = {}
    for age, kind in enumerate(oldest_first):
        record = KINDS[kind](EMAIL_SPELLINGS[age % len(EMAIL_SPELLINGS)])
        User.objects.filter(pk=record.pk).update(date_joined=start + timedelta(days=age))
        records[kind] = record
    accounts_before = User.objects.count()

    response = pos_client.post(CREATE_URL, {"email": "Shopper@EXAMPLE.com", "first_name": "Sam"})

    if chosen is None:
        data = assert_pos_success(response, http_status=201)
        assert data["is_existing"] is False
        assert data["customer"]["id"] not in {record.pk for record in records.values()}
    else:
        data = assert_pos_success(response, http_status=200)
        assert data["is_existing"] is True
        assert data["customer"]["id"] == records[chosen].pk
        assert User.objects.count() == accounts_before


# ============================================================
# Search, offline sync and sales skip accounts that never confirmed their email
# ============================================================


def _named_shopper(kind, email):
    """A record of the given kind whose first name is Shopper."""
    if kind == "confirmed account":
        account = UserFactory(username="confirmed", email=email, is_staff=False)
        _confirm_email(account)
    elif kind == "unconfirmed account":
        account = UserFactory(username="unconfirmed", email=email, is_staff=False)
    elif kind == "unconfirmed social login":
        account = _guest_named_with_social_login(email)
        account.username = "social_login"
        account.save(update_fields=["username"])
    elif kind == "account without email":
        account = UserFactory(username="no_email", email="", is_staff=False)
    elif kind == "guest":
        account = _guest(email)
    elif kind == "walk-in":
        account = _walk_in(email)
    else:
        raise AssertionError(kind)
    User.objects.filter(pk=account.pk).update(first_name="Shopper")
    return account


LISTED = ["confirmed account", "guest", "walk-in", "account without email"]
LEFT_OUT = ["unconfirmed account", "unconfirmed social login"]


def _one_of_each_kind():
    return {
        kind: _named_shopper(kind, f"{kind.replace(' ', '.')}@example.com")
        for kind in LISTED + LEFT_OUT
    }


def test_customer_search_leaves_out_accounts_that_never_confirmed_their_email(pos_client):
    records = _one_of_each_kind()

    data = assert_pos_success(pos_client.get(SEARCH_URL, {"q": "Shopper"}))

    found = {result["id"] for result in data["results"]}
    assert found == {records[kind].pk for kind in LISTED}


def test_offline_customer_sync_leaves_out_accounts_that_never_confirmed_their_email(pos_client):
    records = _one_of_each_kind()

    data = assert_pos_success(pos_client.get(SYNC_CUSTOMERS_URL))

    synced = {result["id"] for result in data["results"]}
    assert {records[kind].pk for kind in LISTED} <= synced
    assert not synced & {records[kind].pk for kind in LEFT_OUT}


def _sell_offline(pos_client, terminal, cashier, product, customer_id):
    """Upload one sale the till took while offline. Returns the order."""
    from decimal import Decimal

    local_id = f"offline-{uuid.uuid4().hex[:12]}"
    price = product.price.amount
    uploaded = pos_client.post(
        SYNC_OFFLINE_URL,
        {
            "transactions": [
                {
                    "local_id": local_id,
                    "terminal_uuid": str(terminal.uuid),
                    "cashier_id": cashier.pk,
                    "customer_id": customer_id,
                    "items": [{"product_id": product.pk, "quantity": 1, "unit_price": str(price)}],
                    "payments": [
                        {
                            "method": "cash",
                            "amount": str(price),
                            "amount_tendered": str(price + Decimal("5.00")),
                        }
                    ],
                    "created_at": timezone.now().isoformat(),
                }
            ]
        },
        format="json",
    )
    data = assert_pos_success(uploaded)
    assert data["processed"] == 1, data
    return Order.objects.get(external_id=local_id, channel="pos")


@pytest.fixture
def sell(pos_client, pos_terminal, pos_staff_user, product_with_stock, open_shift):
    """Ring up a sale for customer_id at the till, online or uploaded after being offline."""

    def sale(channel, customer_id):
        if channel == "checkout":
            return _sell_to(pos_client, product_with_stock, customer_id)
        return _sell_offline(
            pos_client, pos_terminal, pos_staff_user, product_with_stock, customer_id
        )

    return sale


CHANNELS = ["checkout", "offline upload"]


@pytest.mark.parametrize("channel", CHANNELS)
@pytest.mark.parametrize("stores_record", ["confirmed account", "guest", "walk-in", None], ids=str)
@pytest.mark.parametrize("named", ["unconfirmed account", "unconfirmed social login"])
def test_a_sale_naming_an_unconfirmed_account_goes_to_the_stores_record_for_the_email(
    sell, channel, stores_record, named
):
    record = KINDS[stores_record]("Shopper@Example.com") if stores_record else None
    if named == "unconfirmed account":
        stranger = UserFactory(
            username="stranger", email=EMAIL, first_name="Stan", last_name="Ranger"
        )
    else:
        stranger = _guest_named_with_social_login(EMAIL)
        User.objects.filter(pk=stranger.pk).update(first_name="Stan", last_name="Ranger")
        stranger.refresh_from_db()

    order = sell(channel, stranger.pk)

    assert order.user_id != stranger.pk
    assert not Order.objects.filter(user=stranger).exists()
    if record is not None:
        assert order.user_id == record.pk
    else:
        walk_in = order.user
        assert walk_in.email.lower() == EMAIL
        assert (walk_in.first_name, walk_in.last_name) == ("Stan", "Ranger")
        assert not walk_in.has_usable_password()
        assert not SocialAccount.objects.filter(user=walk_in).exists()
        assert not walk_in.is_staff


@pytest.mark.parametrize("channel", CHANNELS)
@pytest.mark.parametrize("named", ["staff account", "account without email", "confirmed account"])
def test_a_sale_naming_a_staff_member_or_a_trusted_account_goes_to_it(sell, channel, named):
    if named == "staff account":
        account = UserFactory(username="staffer", email=EMAIL, is_staff=True)  # unconfirmed
    elif named == "account without email":
        account = UserFactory(username="no_email", email="", is_staff=False)
    else:
        account = _confirmed_account(EMAIL)
    _guest(EMAIL)  # the store also has a guest for the email

    order = sell(channel, account.pk)

    assert order.user_id == account.pk


# ============================================================
# Customers who confirm their email after the till's last sync
# ============================================================


def _backdate(account, when):
    """Pretend the account joined, and its profile last changed, at ``when``."""
    from accounts.models import CustomerProfile

    User.objects.filter(pk=account.pk).update(date_joined=when)
    CustomerProfile.objects.filter(user=account).update(updated_at=when)


def _synced_since(pos_client, cursor):
    """The customers the till's incremental sync sends after its last sync at ``cursor``."""
    data = assert_pos_success(pos_client.get(SYNC_CUSTOMERS_URL, {"since": cursor.isoformat()}))
    return {result["id"] for result in data["results"]}


def _confirm_through_the_emailed_link(account):
    from allauth.account.models import EmailConfirmationHMAC
    from django.test import Client

    pending = EmailAddress.objects.get(user=account, email=account.email)
    Client().post(f"/accounts/confirm-email/{EmailConfirmationHMAC(pending).key}/")


def _save_as_confirmed(account):
    """As the admin does: the pending address is saved with verified ticked."""
    pending = EmailAddress.objects.get(user=account, email=account.email)
    pending.verified = True
    pending.save()


def _add_a_confirmed_address(account):
    EmailAddress.objects.create(user=account, email=account.email, primary=True, verified=True)


def _confirm_email_service(account):
    """confirm_email(): updates a pending address with a queryset update, or adds one."""
    from accounts.services.email_ownership import confirm_email

    confirm_email(account)


# (way of confirming, whether a pending address exists first)
CONFIRMATIONS = {
    "emailed link": (_confirm_through_the_emailed_link, True),
    "saved as confirmed": (_save_as_confirmed, True),
    "new confirmed address": (_add_a_confirmed_address, False),
    "confirm_email updates the pending address": (_confirm_email_service, True),
    "confirm_email adds the address": (_confirm_email_service, False),
}


@pytest.mark.usefixtures("django_site")
@pytest.mark.parametrize("had_profile", [False, True], ids=["no profile", "old profile"])
@pytest.mark.parametrize("confirmation", CONFIRMATIONS)
def test_a_customer_who_confirms_their_email_after_the_last_sync_reaches_the_till(
    pos_client, confirmation, had_profile
):
    from accounts.models import CustomerProfile

    confirm, pending_first = CONFIRMATIONS[confirmation]
    customer = UserFactory(username="late_confirmer", email=EMAIL, is_staff=False)
    if pending_first:
        EmailAddress.objects.create(user=customer, email=EMAIL, primary=True, verified=False)
    if had_profile:
        CustomerProfile.objects.create(user=customer)
    _backdate(customer, timezone.now() - timedelta(days=2))
    last_sync = timezone.now() - timedelta(days=1)
    assert customer.pk not in _synced_since(pos_client, last_sync)  # left out, unconfirmed

    confirm(customer)

    assert EmailAddress.objects.filter(user=customer, email=EMAIL, verified=True).exists()
    assert customer.pk in _synced_since(pos_client, last_sync)
    profile = CustomerProfile.objects.get(user=customer)
    assert profile.updated_at >= last_sync


def test_a_customer_still_unconfirmed_stays_off_the_till_when_their_profile_changes(pos_client):
    from accounts.models import CustomerProfile

    customer = UserFactory(username="unconfirmed", email=EMAIL, is_staff=False)
    EmailAddress.objects.create(user=customer, email=EMAIL, primary=True, verified=False)
    CustomerProfile.objects.create(user=customer)
    _backdate(customer, timezone.now() - timedelta(days=2))
    last_sync = timezone.now() - timedelta(days=1)

    CustomerProfile.objects.get(user=customer).save()  # e.g. a new phone number
    EmailAddress.objects.get(user=customer).save()  # saved, still unconfirmed

    assert customer.pk not in _synced_since(pos_client, last_sync)


def test_a_walk_ins_profile_change_after_the_last_sync_reaches_the_till(pos_client):
    from accounts.models import CustomerProfile

    walk_in = _walk_in(EMAIL)
    CustomerProfile.objects.create(user=walk_in, phone="+1 555 0100")
    _backdate(walk_in, timezone.now() - timedelta(days=2))
    last_sync = timezone.now() - timedelta(days=1)
    assert walk_in.pk not in _synced_since(pos_client, last_sync)

    profile = CustomerProfile.objects.get(user=walk_in)
    profile.phone = "+1 555 0199"
    profile.save()

    assert walk_in.pk in _synced_since(pos_client, last_sync)


# ============================================================
# A walk-in's username, whatever its email
# ============================================================


USERNAME_LENGTH = User._meta.get_field("username").max_length


def _email_of_length(length, starts_with=""):
    domain = "@example.com"
    return starts_with + "x" * (length - len(starts_with) - len(domain)) + domain


def _assert_store_made_walk_in_name(walk_in):
    from accounts.services.guest_accounts import reserved_username_prefix

    assert len(walk_in.username) <= USERNAME_LENGTH
    assert reserved_username_prefix(walk_in.username) is None


@pytest.mark.parametrize("starts_with", ["", "guest_", "pos_walkin_", "GUEST_"])
def test_a_walk_in_whose_email_is_as_long_as_a_username_gets_a_name_that_fits(
    pos_client, starts_with
):
    email = _email_of_length(USERNAME_LENGTH, starts_with)

    response = pos_client.post(CREATE_URL, {"email": email, "first_name": "Lengthy"})

    data = assert_pos_success(response, http_status=201)
    walk_in = User.objects.get(pk=data["customer"]["id"])
    assert walk_in.email == email
    _assert_store_made_walk_in_name(walk_in)
    assert not walk_in.has_usable_password()


@pytest.mark.parametrize("starts_with", ["", "guest_", "pos_walkin_"])
def test_a_sale_making_a_walk_in_from_an_email_longer_than_a_username_succeeds(sell, starts_with):
    """A stranger's unconfirmed account can carry any email up to 254 characters."""
    email = _email_of_length(200, starts_with)
    stranger = UserFactory(username="stranger", email=email)

    order = sell("checkout", stranger.pk)

    walk_in = order.user
    assert walk_in.pk != stranger.pk
    assert walk_in.email == email
    _assert_store_made_walk_in_name(walk_in)


@pytest.mark.parametrize(
    "taken, email, expected",
    [
        ("taken@example.com", "taken@example.com", "taken@example.com1"),
        ("Taken@Example.com", "taken@example.com", "taken@example.com1"),
        ("user_guest_x@example.com", "guest_x@example.com", "user_guest_x@example.com1"),
    ],
    ids=["same name", "name in other case", "kept form of a reserved email"],
)
def test_a_walk_in_whose_name_is_taken_gets_a_number(pos_client, taken, email, expected):
    UserFactory(username=taken, email="someone.else@example.com")

    response = pos_client.post(CREATE_URL, {"email": email, "first_name": "Tara"})

    data = assert_pos_success(response, http_status=201)
    assert User.objects.get(pk=data["customer"]["id"]).username == expected


def test_a_long_walk_in_name_that_is_taken_is_numbered_within_the_limit(pos_client):
    email = _email_of_length(USERNAME_LENGTH)
    UserFactory(username=email, email="someone.else@example.com")

    response = pos_client.post(CREATE_URL, {"email": email, "first_name": "Lengthy"})

    data = assert_pos_success(response, http_status=201)
    username = User.objects.get(pk=data["customer"]["id"]).username
    assert len(username) == USERNAME_LENGTH
    assert username == email[: USERNAME_LENGTH - 1] + "1"


def test_a_walk_in_without_an_email_gets_a_walk_in_name(pos_client):
    first = assert_pos_success(pos_client.post(CREATE_URL, {"first_name": "Anon"}), 201)
    second = assert_pos_success(pos_client.post(CREATE_URL, {"first_name": "Anon"}), 201)

    names = {User.objects.get(pk=data["customer"]["id"]).username for data in (first, second)}
    assert len(names) == 2
    assert all(re.fullmatch(r"pos_walkin_[0-9a-f]{8}", name) for name in names)
