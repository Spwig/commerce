"""Shared set-up for the request-gate tests.

The gates (admin access, hosted account status, licence, activation, maintenance,
restore pause, management log, page builder mode) must hold however the store is
reached: on the plain path, under a market (``/nz/en/...``), under a deployment
subpath (``SUBPATH=/shop``), or both. Every test here goes through the Django test
client and the store's real ``MIDDLEWARE`` list.

Only plain fixtures live here, plus one autouse fixture that resets the script
prefix (see below).
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import Client
from django.urls import set_script_prefix

from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache

# More than one auth backend is configured; force_login() without one counts as
# SSO. The password backend is the ordinary staff sign-in.
MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
PASSWORD = "gate-test-password-1"


@pytest.fixture(autouse=True)
def _script_prefix_starts_clean():
    """MarketMiddleware folds ``/nz`` into the thread's script prefix. The WSGI
    handler resets it on every request; the test client does not, so a market
    request would leak ``/nz/`` into the reverse() of whatever runs next."""
    set_script_prefix("/")
    yield
    set_script_prefix("/")


@pytest.fixture
def market(db):
    """A default market (served without a prefix) and New Zealand at ``/nz/``."""
    from catalog.models import SalesRegion

    cache.clear()  # market slugs are cached
    SalesRegion.objects.create(name="Global", code="GLB", default_currency="USD", priority=100)
    nz = SalesRegion.objects.create(
        name="New Zealand", code="NZ", slug="nz", default_currency="NZD", priority=50
    )
    yield nz
    cache.clear()


@pytest.fixture
def subpath(settings):
    """A store installed at ``example.com/shop/`` (the installer's SUBPATH)."""
    settings.FORCE_SCRIPT_NAME = "/shop"
    return "/shop"


@pytest.fixture
def hosted_account(monkeypatch):
    """Factory: make this a Spwig-hosted store whose subscription has ``status``.

    Patched on the class, so the licence-manager singleton is restored after the
    test, whichever instance the code under test holds.
    """
    from core.license import LicenseManager

    def _set(status):
        monkeypatch.setattr(LicenseManager, "is_spwig_hosted", lambda self: True)
        monkeypatch.setattr(LicenseManager, "get_account_status", lambda self: status)

    return _set


def _staff_member(username, *, can_access_admin, categories):
    user = get_user_model().objects.create_user(
        username, f"{username}@staff.test.invalid", PASSWORD, is_staff=True
    )
    group = Group.objects.create(name=f"gates-{username}")
    StaffRole.objects.create(
        group=group,
        display_name=f"Gate test role: {username}",
        can_access_admin=can_access_admin,
        can_access_pos=not can_access_admin,
        permission_categories=categories,
    )
    user.groups.add(group)
    # Role lookups are cached by user pk in the shared cache, which is not
    # rolled back between tests.
    invalidate_user_cache(user)
    return user


@pytest.fixture
def till_staff(db):
    """Staff whose only role works the till: no admin access."""
    return _staff_member("till-only", can_access_admin=False, categories={})


@pytest.fixture
def staff_member(db):
    """Factory: staff who may enter the admin, with the given permission categories."""

    def _make(username, categories):
        return _staff_member(username, can_access_admin=True, categories=categories)

    return _make


@pytest.fixture
def owner(db):
    user = get_user_model().objects.create_superuser(
        "gates-owner", "gates-owner@staff.test.invalid", PASSWORD
    )
    invalidate_user_cache(user)
    return user


@pytest.fixture
def signed_in():
    """Factory: a test client signed in as ``user`` with a password sign-in."""

    def _make(user):
        client = Client()
        client.force_login(user, backend=MODEL_BACKEND)
        return client

    return _make
