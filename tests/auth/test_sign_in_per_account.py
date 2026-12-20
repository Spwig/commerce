"""Wrong passwords are limited per account, whatever address the client claims."""

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client

from core.services import sign_in_limits

pytestmark = pytest.mark.django_db

SIGN_INS = [
    ("/api/accounts/login/", "username"),
    ("/api/admin/auth/login/", "email"),
    ("/api/pos/auth/login/", "email"),
]
EMAIL = "owner@shop.test"


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def owner():
    return get_user_model().objects.create_user("owner", EMAIL, "right-password-1", is_staff=True)


def _try(url, field, password, number=0, address="198.51.100.7", **extra):
    data = {field: EMAIL, "password": password, "device_id": "d1", **extra}
    return Client(REMOTE_ADDR=address).post(
        url, data, content_type="application/json", HTTP_X_FORWARDED_FOR=f"203.0.113.{number}"
    )


@pytest.mark.parametrize(("url", "field"), SIGN_INS)
def test_a_made_up_address_for_each_try_does_not_buy_more_tries(url, field, owner):
    # X-Forwarded-For is not the address: the limit per address (5 a minute on the app's
    # and the till's sign-in) or the one per account and address (10) stops these.
    codes = [_try(url, field, f"guess-{n}", n).status_code for n in range(11)]
    assert codes[-1] == 429


def test_an_extra_field_does_not_buy_more_tries(owner):
    url, field = SIGN_INS[0]
    codes = [
        _try(url, field, f"guess-{n}", n, email=f"x{n}@other.test").status_code for n in range(11)
    ]
    assert codes[-1] == 429


@pytest.mark.parametrize(("url", "field"), SIGN_INS)
def test_signing_in_correctly_does_not_count(url, field, owner):
    # Each from its own address: the limits per address are not what this is about
    for n in range(12):
        _try(url, field, "right-password-1", n, address=f"198.51.100.{n}")
    for n in range(9):
        _try(url, field, "wrong", n, address="198.51.100.200")
    assert _try(url, field, "right-password-1", address="198.51.100.201").status_code != 429


def test_wrong_passwords_from_elsewhere_do_not_lock_out_the_owner_quickly(owner):
    url, field = SIGN_INS[0]
    for n in range(10):
        Client(REMOTE_ADDR=f"192.0.2.{n}").post(
            url, {field: EMAIL, "password": "wrong"}, content_type="application/json"
        )
    assert _try(url, field, "right-password-1").status_code != 429


def test_guessing_from_many_addresses_is_limited_too(owner, monkeypatch):
    monkeypatch.setattr(sign_in_limits, "PER_ACCOUNT", ((3600, 20),))
    url, field = SIGN_INS[0]
    codes = [
        Client(REMOTE_ADDR=f"192.0.2.{n}")
        .post(url, {field: EMAIL, "password": "wrong"}, content_type="application/json")
        .status_code
        for n in range(21)
    ]
    assert codes[-1] == 429


@pytest.mark.parametrize("body", [[1, 2], "text", 5])
def test_a_body_that_is_not_an_object_is_refused_cleanly(body):
    response = Client().post("/api/accounts/login/", body, content_type="application/json")
    assert response.status_code == 400
