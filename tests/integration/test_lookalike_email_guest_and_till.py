"""
A look-alike address never shares another person's guest record or till customer.

PostgreSQL's case-insensitive match upper-cases both sides, and upper-casing pairs
some different letters: "ſ" (long s) becomes "S" and "ı" (dotless i) becomes "I".
So ``email__iexact`` finds ``ſam@shop.test`` when asked for ``sam@shop.test``.
Guest checkout and the till check every match again in Python, where the two stay
different, so orders never go to the look-alike's record.
"""

import pytest
from django.contrib.auth import get_user_model

from accounts.services.account_creation_service import AccountCreationService
from pos_api.views.customer import _find_customer_by_email

User = get_user_model()

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

LOOKALIKE = "ſam@shop.test"  # "ſam@shop.test"
REAL = "sam@shop.test"


def _database_pairs_the_lookalike():
    return User.objects.filter(email__iexact=REAL).exists()


def test_a_guest_checkout_never_reuses_a_lookalike_guest():
    lookalike_guest = AccountCreationService.create_guest_user(LOOKALIKE)
    if not _database_pairs_the_lookalike():
        pytest.skip("this database does not pair the look-alike letters")

    guest = AccountCreationService.create_guest_user(REAL)

    assert guest.pk != lookalike_guest.pk
    assert guest.email == REAL


def test_a_guest_checkout_still_reuses_its_own_guest_in_any_letter_case():
    first = AccountCreationService.create_guest_user(REAL)

    again = AccountCreationService.create_guest_user("Sam@Shop.Test")

    assert again.pk == first.pk


def test_the_till_never_finds_a_lookalike_customer():
    AccountCreationService.create_guest_user(LOOKALIKE)
    if not _database_pairs_the_lookalike():
        pytest.skip("this database does not pair the look-alike letters")

    assert _find_customer_by_email(REAL) is None


def test_the_till_still_finds_the_customers_own_guest_record():
    guest = AccountCreationService.create_guest_user(REAL)

    assert _find_customer_by_email("SAM@shop.test") == guest
