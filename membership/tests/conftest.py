"""Local conftest for membership/tests/.

Materialises the single-tenant core infrastructure (SiteSettings pk=1 and the
Django Site id=1) that several membership tests exercise indirectly — e.g. the
cart/pricing paths call ``SiteSettings.get_settings()``. Mirrors the cart and
referrals app conftests, since the root ``tests/conftest.py`` autouse fixtures
are not visible from app-level test packages.
"""

import pytest


@pytest.fixture(autouse=True)
def _membership_site_settings(db):
    from core.models import SiteSettings

    settings, _ = SiteSettings.objects.get_or_create(
        pk=1,
        defaults={
            "site_name": "Test Store",
            "admin_email": "admin@test.spwig.com",
            "default_currency": "USD",
            "default_language": "en",
        },
    )
    return settings


@pytest.fixture(autouse=True)
def _membership_django_site(db):
    from django.contrib.sites.models import Site

    site, _ = Site.objects.get_or_create(
        id=1, defaults={"domain": "localhost", "name": "Test Site"}
    )
    return site
