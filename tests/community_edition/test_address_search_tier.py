"""
Address search budgets follow the store's tier at the hosted address service.

Only Community stores fetch a usage report, which names the tier; a paid store's tier comes
from the edition in its licence, so it keeps its own limits however long the report has gone.
"""

import base64
import json

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from django.core.cache import cache

from address_autocomplete.services import tier_limits
from core.hosted_services import tiers, usage

pytestmark = pytest.mark.django_db


def _signed_licence(rsa_keypair, edition):
    private, _public = rsa_keypair
    licence = {
        "license_type": "standard",
        "edition": edition,
        "environment_type": "production",
        "is_active": True,
        "issued_to": f"{edition} store (test)",
        "issued_at": "2026-07-05T00:00:00Z",
        "expires_at": None,
        "hosting_type": "self_hosted",
        "major_version": 1,
        "license_key": f"{edition.upper()}-TEST",
        "entitlements": [{"slug": "edition", "value_type": "string", "value": edition}],
    }
    payload = json.dumps(licence, sort_keys=True).encode()
    signature = private.sign(
        payload,
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
        hashes.SHA256(),
    )
    return {"license": licence, "signature": base64.b64encode(signature).decode()}


@pytest.fixture
def store_with_licence(rsa_keypair, licence_manager, licence_file_path, monkeypatch, settings):
    """Install a signed licence of an edition, with no usage report or published limits."""
    settings.ADDRESS_AUTOCOMPLETE_CONFIG = {
        key: value
        for key, value in settings.ADDRESS_AUTOCOMPLETE_CONFIG.items()
        if key != "tier_limits"
    }
    monkeypatch.setattr("core.license.get_license_manager", lambda *a, **k: licence_manager)
    cache.delete(usage.CACHE_KEY)
    cache.delete(tiers.CACHE_KEY)

    def install(edition):
        licence_file_path.write_text(json.dumps(_signed_licence(rsa_keypair, edition)))
        assert licence_manager.get_edition() == edition
        return licence_manager

    yield install
    cache.delete(usage.CACHE_KEY)
    cache.delete(tiers.CACHE_KEY)


def test_a_pro_store_keeps_pro_limits_without_a_usage_report(store_with_licence):
    store_with_licence("pro")

    assert tier_limits() == {"per_minute": 200, "per_day": 10000}


def test_an_enterprise_store_has_no_daily_limit(store_with_licence):
    store_with_licence("enterprise")

    assert tier_limits() == {"per_minute": 2000, "per_day": None}


def test_a_community_store_gets_community_limits(store_with_licence):
    store_with_licence("community")

    assert tier_limits() == {"per_minute": 20, "per_day": 500}


def test_the_usage_refresh_skips_paid_stores_and_the_licence_still_decides(
    store_with_licence, monkeypatch
):
    from core.hosted_services.tasks import refresh_hosted_service_usage

    store_with_licence("pro")
    refreshed = []
    monkeypatch.setattr(
        "core.hosted_services.refresh_usage_snapshot", lambda: refreshed.append(True)
    )

    refresh_hosted_service_usage()

    assert refreshed == []  # Paid stores fetch no usage report
    assert tier_limits()["per_minute"] == 200


def test_the_usage_report_names_the_tier_the_service_applies(store_with_licence):
    # A Pro licence, but the service says it treats the store as Community (for example
    # while the store has no key from the licence server): the service's word counts
    store_with_licence("pro")
    cache.set(usage.CACHE_KEY, {"geocoder": {"tier": "community"}})

    assert tier_limits() == {"per_minute": 20, "per_day": 500}
