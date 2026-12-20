"""
Staff changing an order's customer to an email address.

The order page's "Guest Checkout" option looks the email up
(orders.utils.find_or_create_customer_for_email): in any letter case, a full
account whose owner confirmed the address before a checkout guest, without failing when several accounts share
the address (checkout leaves a guest beside the account the customer makes
later). With no match it makes a checkout guest the way checkout does: a
``guest_`` username and no password.
"""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from accounts.services.email_ownership import confirm_email
from tests.factories import OrderFactory, UserFactory

pytestmark = [pytest.mark.django_db]

User = get_user_model()
MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


@pytest.fixture
def staff_client(client, admin_user):
    client.force_login(admin_user, backend=MODEL_BACKEND)
    return client


@pytest.fixture
def order(db):
    return OrderFactory(status="processing")


def change_customer_to(client, order, email):
    resp = client.post(
        reverse("orders:admin-order-customer-update", args=[order.pk]),
        {"customer_type": "guest", "guest_email": email, "guest_phone": ""},
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )
    order.refresh_from_db()
    return resp


def full_account(email, username, days_ago=30):
    """A customer's own account, whose owner confirmed the address."""
    user = UserFactory(username=username, email=email)
    User.objects.filter(pk=user.pk).update(date_joined=timezone.now() - timedelta(days=days_ago))
    confirm_email(user)
    return user


def checkout_guest(email, suffix):
    """An account checkout makes for a customer who did not sign up."""
    return User.objects.create_user(username=f"guest_{suffix}", email=email, password=None)


def test_email_finds_the_customers_account_in_any_letter_case(staff_client, order):
    jane = full_account("Jane.Doe@Example.test", "jane")
    accounts_before = User.objects.count()

    resp = change_customer_to(staff_client, order, "jane.doe@example.TEST")

    assert resp.status_code == 200, resp.content
    assert resp.json()["success"] is True
    assert order.user == jane
    assert User.objects.count() == accounts_before


def test_full_account_is_chosen_over_a_newer_checkout_guest(staff_client, order):
    jane = full_account("Jane.Doe@example.test", "jane", days_ago=60)
    # Joined today, after the account, and spelled exactly as staff type it
    checkout_guest("jane.doe@example.test", "a1b2c3")

    resp = change_customer_to(staff_client, order, "jane.doe@example.test")

    assert resp.status_code == 200, resp.content
    assert order.user == jane


def test_several_accounts_sharing_the_email_never_fail_the_change(staff_client, order):
    """Exactly the same address on a guest and two accounts used to raise and give a 500."""
    email = "jane.doe@example.test"
    first = full_account(email, "jane-old", days_ago=90)
    second = full_account(email, "jane-new", days_ago=10)
    checkout_guest(email, "d4e5f6")
    accounts_before = User.objects.count()

    resp = change_customer_to(staff_client, order, email)

    assert resp.status_code == 200, resp.content
    assert resp.json()["success"] is True
    assert order.user in (first, second)
    assert User.objects.count() == accounts_before


def test_existing_checkout_guest_is_reused(staff_client, order):
    guest = checkout_guest("walk.in@example.test", "g7h8i9")
    accounts_before = User.objects.count()

    resp = change_customer_to(staff_client, order, "Walk.In@Example.test")

    assert resp.status_code == 200, resp.content
    assert order.user == guest
    assert User.objects.count() == accounts_before


def test_unknown_email_gets_a_new_passwordless_checkout_guest(staff_client, order):
    UserFactory(username="someone", email="someone.else@example.test")
    accounts_before = User.objects.count()

    resp = change_customer_to(staff_client, order, "new.buyer@example.test")

    assert resp.status_code == 200, resp.content
    assert User.objects.count() == accounts_before + 1
    guest = order.user
    assert guest.email.lower() == "new.buyer@example.test"
    assert guest.username.startswith("guest_")
    assert not guest.has_usable_password()
    assert order.email == "new.buyer@example.test"


def test_new_checkout_guest_is_found_again_in_another_letter_case(staff_client, order):
    change_customer_to(staff_client, order, "new.buyer@example.test")
    guest = order.user
    other_order = OrderFactory(status="processing")

    resp = change_customer_to(staff_client, other_order, "NEW.BUYER@example.test")

    assert resp.status_code == 200, resp.content
    assert other_order.user == guest
    assert User.objects.filter(email__iexact="new.buyer@example.test").count() == 1


@pytest.mark.parametrize(
    "look_alike, typed",
    [("ſtaff@example.test", "staff@example.test"), ("admın@example.test", "admin@example.test")],
    ids=["long-s", "dotless-i"],
)
def test_email_never_finds_an_account_whose_address_only_looks_alike(
    staff_client, order, look_alike, typed
):
    """Upper-cased, "ſ" is "S" and "ı" is "I"; the addresses are still different."""
    other = full_account(look_alike, "look-alike")
    if not User.objects.filter(email__iexact=typed, pk=other.pk).exists():
        pytest.skip("this database does not pair these characters case-insensitively")

    resp = change_customer_to(staff_client, order, typed)

    assert resp.status_code == 200, resp.content
    assert order.user != other
    assert order.user.username.startswith("guest_")
    assert order.user.email == typed
