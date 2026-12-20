"""Fixtures for the affiliate programme tests."""

import pytest
from django.contrib.auth import get_user_model

from staff_roles.services import invalidate_user_cache
from tests.affiliate.providers import BUILT_IN, make_account, use_provider_classes
from tests.affiliate.support import make_affiliate, make_program

# Staff with exactly one role, and Celery dispatches recorded instead of sent.
from tests.rbac.conftest import no_background_work, staff_with_role  # noqa: F401


@pytest.fixture
def owner(db):
    """The store owner: a superuser."""
    user = get_user_model().objects.create_superuser(
        "store-owner", "owner@staff.test.invalid", "not-a-real-password"
    )
    invalidate_user_cache(user)
    return user


@pytest.fixture
def marketing_manager(staff_with_role):
    return staff_with_role("marketing-manager", {"marketing": "full"})


@pytest.fixture
def program(owner):
    """A program with no minimum payout."""
    return make_program(owner)


@pytest.fixture
def affiliate(program):
    """An approved affiliate who has not earned anything yet."""
    return make_affiliate("partner", program)


@pytest.fixture(autouse=True)
def built_in_providers(monkeypatch):
    """Payouts go through the providers that ship with Spwig, whatever components are installed."""
    use_provider_classes(monkeypatch, BUILT_IN)


@pytest.fixture
def paypal_account(db):
    return make_account("paypal", client_id="id", client_secret="secret")


@pytest.fixture
def airwallex_account(db):
    return make_account("airwallex", client_id="id", api_key="key")
