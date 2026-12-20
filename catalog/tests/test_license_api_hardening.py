"""
The anonymous licence API against someone holding a key they should not abuse.

Anyone with a key can call validate, activate, deactivate and info. Against the
first round of fixes they could:

- grow a device record without end by repeating activations with new details
  (and make activation fail with a NUL character),
- use a pool key, or a key tied to no product, as a key for any product,
- read every device identifier on the key, and so deactivate the other devices
  as often as they liked,
- start a fresh rate-limit count with every request by changing X-Forwarded-For.
"""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient

from catalog.models import LicenseActivation, LicenseKey, LicensePool
from tests.factories import OrderItemFactory, ProductFactory, UserFactory

pytestmark = [pytest.mark.django_db]


@pytest.fixture(autouse=True)
def _fresh_counters():
    """Rate limits and the daily deactivation count live in the cache."""
    cache.clear()
    yield
    cache.clear()


def _post(name, payload, **extra):
    return APIClient().post(reverse(name), payload, format="json", **extra)


def _activate(key, device, **payload):
    return _post(
        "catalog_api:license-activate", {"key": key.key, "device_fingerprint": device, **payload}
    )


def _deactivate(key, device):
    return _post("catalog_api:license-deactivate", {"key": key.key, "device_fingerprint": device})


def _validate(key, **payload):
    return _post("catalog_api:license-validate", {"key": key.key, **payload})


def _info(key):
    return _post("catalog_api:license-info", {"key": key.key})


def _stored_info(key, device):
    return LicenseActivation.objects.get(license_key=key, device_identifier=device).device_info


# ---------------------------------------------------------------------------
# Device details
# ---------------------------------------------------------------------------


def test_a_repeat_activation_does_not_change_the_stored_device_details():
    key = LicenseKey.objects.create(max_activations=1)
    _activate(key, "laptop", device_info={"os": "Windows 11"})

    repeat = _activate(key, "laptop", device_info={"os": "changed", "extra": "x" * 200})

    assert repeat.status_code == 200, repeat.content
    assert repeat.json()["message"] == "Device already activated"
    assert _stored_info(key, "laptop") == {"os": "Windows 11"}


def test_a_new_device_stores_its_details_and_a_returning_device_replaces_them():
    key = LicenseKey.objects.create(max_activations=1)
    assert (
        _activate(key, "laptop", device_info={"os": "Windows 10", "build": 19045}).status_code
        == 200
    )
    assert _stored_info(key, "laptop") == {"os": "Windows 10", "build": 19045}
    assert _deactivate(key, "laptop").status_code == 200

    returning = _activate(key, "laptop", device_info={"os": "Windows 11"})

    assert returning.status_code == 200, returning.content
    assert _stored_info(key, "laptop") == {"os": "Windows 11"}  # replaced, not merged


def test_device_details_at_the_limits_are_accepted():
    details = {f"k{n:02d}": "v" * 150 for n in range(20)}
    details["k00"] = "v" * 255
    key = LicenseKey.objects.create(max_activations=1)

    response = _activate(key, "laptop", device_info=details)

    assert response.status_code == 200, response.content
    assert _stored_info(key, "laptop") == details


TOO_MANY_ENTRIES = {f"k{n}": n for n in range(21)}
# Under 4096 characters, over 4096 bytes once encoded: the limit is on UTF-8 bytes
OVER_4_KB_OF_UTF8 = {f"k{n}": "€" * 200 for n in range(8)}

UNACCEPTABLE_DEVICE_INFO = {
    "over 20 entries": TOO_MANY_ENTRIES,
    "over 4 KB of UTF-8": OVER_4_KB_OF_UTF8,
    "over 4 KB of ASCII": {f"k{n}": "v" * 250 for n in range(17)},
    "a nested object": {"os": {"name": "macOS"}},
    "a list value": {"cores": [1, 2, 3, 4]},
    "text over 255 characters": {"hostname": "h" * 256},
    "a name over 255 characters": {"n" * 256: "value"},
    "a NUL in text": {"hostname": "pc\u0000name"},
    "a NUL in a name": {"host\u0000name": "pc"},
    "a list": ["macOS", "14.2"],
    "text": "macOS 14.2",
    "a number": 14,
}


def test_the_utf8_case_really_is_under_4096_characters_and_over_4096_bytes():
    import json

    encoded = json.dumps(OVER_4_KB_OF_UTF8, ensure_ascii=False)
    assert len(encoded) < 4096 < len(encoded.encode("utf-8"))


@pytest.mark.parametrize(
    "device_info", UNACCEPTABLE_DEVICE_INFO.values(), ids=UNACCEPTABLE_DEVICE_INFO
)
def test_unacceptable_device_details_are_refused_by_the_public_api(device_info):
    key = LicenseKey.objects.create(max_activations=1)

    response = _activate(key, "laptop", device_info=device_info)

    assert response.status_code == 400, response.content
    assert response.json()["success"] is False
    assert "device_info" in response.json()["errors"]
    assert not LicenseActivation.objects.filter(license_key=key).exists()


# ---------------------------------------------------------------------------
# A key is for one product
# ---------------------------------------------------------------------------


@pytest.fixture
def products():
    return ProductFactory(), ProductFactory()


def test_a_pool_key_is_valid_only_for_its_pools_product(products):
    own, other = products
    pool = LicensePool.objects.create(name="Launch keys", product=own, total_keys=1)
    key = LicenseKey.objects.create(license_pool=pool)

    wrong = _validate(key, product_id=other.pk)
    right = _validate(key, product_id=own.pk)

    assert wrong.status_code == 200
    assert wrong.json()["valid"] is False
    assert wrong.json()["license_info"] is None
    assert right.json()["valid"] is True
    assert right.json()["license_info"]["product_id"] == own.pk


def test_a_key_tied_to_no_product_is_valid_for_no_product(products):
    key = LicenseKey.objects.create()

    with_product = _validate(key, product_id=products[0].pk)
    without_product = _validate(key)

    assert with_product.json()["valid"] is False
    assert with_product.json()["license_info"] is None
    assert without_product.json()["valid"] is True
    assert without_product.json()["license_info"]["product_id"] is None


def test_an_order_key_is_valid_only_for_the_product_bought(products):
    item = OrderItemFactory(product__digital=True)
    key = LicenseKey.objects.create(order_item=item)

    assert _validate(key, product_id=item.product_id).json()["valid"] is True
    assert _validate(key, product_id=products[0].pk).json()["valid"] is False
    assert _info(key).json()["product_id"] == item.product_id


@pytest.mark.parametrize("bound_to", ["pool", "nothing"])
def test_activating_for_another_product_is_refused_without_the_keys_details(products, bound_to):
    own, other = products
    if bound_to == "pool":
        pool = LicensePool.objects.create(name="Launch keys", product=own, total_keys=1)
        key = LicenseKey.objects.create(license_pool=pool, max_activations=2)
    else:
        key = LicenseKey.objects.create(max_activations=2)

    response = _activate(key, "laptop", product_id=other.pk)

    assert response.status_code == 400, response.content
    body = response.json()
    assert body["success"] is False
    assert body["message"] == "License key is not valid for this product"
    assert body["license_info"] is None
    assert not LicenseActivation.objects.filter(license_key=key).exists()


def test_activating_for_the_keys_own_product_succeeds_and_names_it(products):
    own, _other = products
    pool = LicensePool.objects.create(name="Launch keys", product=own, total_keys=1)
    key = LicenseKey.objects.create(license_pool=pool)

    response = _activate(key, "laptop", product_id=own.pk)

    assert response.status_code == 200, response.content
    assert response.json()["license_info"]["product_id"] == own.pk


# ---------------------------------------------------------------------------
# What a key holder sees: counts, and only their own device
# ---------------------------------------------------------------------------


def _all_names(data):
    if isinstance(data, dict):
        for name, value in data.items():
            yield name
            yield from _all_names(value)
    elif isinstance(data, list):
        for item in data:
            yield from _all_names(item)


def test_public_responses_carry_counts_and_never_list_the_keys_devices():
    key = LicenseKey.objects.create(max_activations=3)
    assert _activate(key, "office-pc").status_code == 200

    activated = _activate(key, "laptop")
    validated = _validate(key)
    info = _info(key)
    deactivated = _deactivate(key, "laptop")

    for response in (activated, validated, info, deactivated):
        assert response.status_code == 200, response.content
        assert "activations" not in set(_all_names(response.json()))
        assert "office-pc" not in response.content.decode()  # the other device stays unknown

    for license_info in (
        activated.json()["license_info"],
        validated.json()["license_info"],
        info.json(),
    ):
        assert license_info["current_activations"] == 2
        assert license_info["max_activations"] == 3
        assert license_info["remaining_activations"] == 1
    assert deactivated.json()["license_info"]["current_activations"] == 1

    # The caller gets its own activation back, and no one else's
    assert activated.json()["activation"]["device_identifier"] == "laptop"
    assert "laptop" not in validated.content.decode()
    assert "laptop" not in info.content.decode()


# ---------------------------------------------------------------------------
# The daily deactivation cap
# ---------------------------------------------------------------------------


def _switch_off_and_on(key, device, times):
    codes = []
    for _ in range(times):
        codes.append(_deactivate(key, device).status_code)
        _activate(key, device)
    return codes


def test_public_deactivations_are_capped_at_twice_the_device_limit_per_day():
    key = LicenseKey.objects.create(max_activations=2)
    _activate(key, "laptop")

    codes = _switch_off_and_on(key, "laptop", 4)
    capped = _deactivate(key, "laptop")

    assert codes == [200, 200, 200, 200]
    assert capped.status_code == 429, capped.content
    assert capped.json()["success"] is False
    assert "today" in capped.json()["message"]
    # Nothing was deactivated past the cap
    assert LicenseActivation.objects.get(license_key=key, device_identifier="laptop").is_active
    key.refresh_from_db()
    assert key.current_activations == 1


def test_the_cap_is_per_key():
    capped = LicenseKey.objects.create(max_activations=1)
    other = LicenseKey.objects.create(max_activations=1)
    for key in (capped, other):
        _activate(key, "laptop")
    _switch_off_and_on(capped, "laptop", 2)

    assert _deactivate(capped, "laptop").status_code == 429
    assert _deactivate(other, "laptop").status_code == 200


def test_the_cap_starts_again_on_the_next_utc_day():
    key = LicenseKey.objects.create(max_activations=1)
    late = datetime(2026, 12, 11, 23, 58, tzinfo=UTC)

    with patch("catalog.models.timezone.now", return_value=late):
        _activate(key, "laptop")
        assert _switch_off_and_on(key, "laptop", 2) == [200, 200]
        assert _deactivate(key, "laptop").status_code == 429

    with patch("catalog.models.timezone.now", return_value=late + timedelta(minutes=3)):
        assert _deactivate(key, "laptop").status_code == 200


def test_the_owners_account_is_not_capped():
    owner = UserFactory()
    key = LicenseKey.objects.create(max_activations=1, user=owner)
    _activate(key, "laptop")
    _switch_off_and_on(key, "laptop", 2)
    assert _deactivate(key, "laptop").status_code == 429  # the public cap is reached

    account = APIClient()
    account.force_authenticate(user=owner)
    url = reverse("digital-product-license-deactivate", kwargs={"license_id": key.pk})
    activate_url = reverse("digital-product-license-activate", kwargs={"license_id": key.pk})
    codes = []
    for _ in range(4):
        codes.append(account.post(url, {"device_identifier": "laptop"}, format="json").status_code)
        account.post(activate_url, {"device_identifier": "laptop"}, format="json")

    assert codes == [200, 200, 200, 200]


# ---------------------------------------------------------------------------
# The licence API's own rate limit
# ---------------------------------------------------------------------------


def _validate_from(key, **request_meta):
    """Validate, sent with the given address and headers."""
    return _post("catalog_api:license-validate", {"key": key.key}, **request_meta)


CHECKS_A_MINUTE = 120  # validate and info
DEVICE_CHANGES_A_MINUTE = 30  # activate and deactivate


def _activate_from(key, **request_meta):
    """Activate the same device, sent with the given address and headers."""
    return _post(
        "catalog_api:license-activate",
        {"key": key.key, "device_fingerprint": "laptop"},
        **request_meta,
    )


def test_activations_past_30_a_minute_from_one_address_are_throttled_whatever_headers_say():
    key = LicenseKey.objects.create()

    codes = [
        _activate_from(
            key,
            REMOTE_ADDR="198.51.100.10",
            HTTP_X_FORWARDED_FOR=f"203.0.113.{n}",
            HTTP_X_REAL_IP=f"203.0.114.{n}",
        ).status_code
        for n in range(DEVICE_CHANGES_A_MINUTE + 1)
    ]

    assert codes[:DEVICE_CHANGES_A_MINUTE] == [200] * DEVICE_CHANGES_A_MINUTE
    assert codes[DEVICE_CHANGES_A_MINUTE] == 429
    # The count is the address's, not everyone's
    assert _activate_from(key, REMOTE_ADDR="198.51.100.11").status_code == 200


def test_checks_past_120_a_minute_from_one_address_are_throttled_whatever_headers_say():
    key = LicenseKey.objects.create()

    codes = [
        _validate_from(
            key,
            REMOTE_ADDR="198.51.100.12",
            HTTP_X_FORWARDED_FOR=f"203.0.113.{n % 250}",
        ).status_code
        for n in range(CHECKS_A_MINUTE + 1)
    ]

    assert codes[:CHECKS_A_MINUTE] == [200] * CHECKS_A_MINUTE
    assert codes[CHECKS_A_MINUTE] == 429
    assert _validate_from(key, REMOTE_ADDR="198.51.100.13").status_code == 200


@pytest.mark.parametrize(
    ("endpoint", "limited"),
    [
        ("catalog_api:license-activate", True),
        ("catalog_api:license-deactivate", True),
        ("catalog_api:license-validate", False),
        ("catalog_api:license-info", False),
    ],
)
def test_activate_and_deactivate_share_their_limit_and_checks_have_their_own(endpoint, limited):
    key = LicenseKey.objects.create()
    for _ in range(DEVICE_CHANGES_A_MINUTE):
        assert _activate_from(key, REMOTE_ADDR="198.51.100.20").status_code == 200

    response = _post(
        endpoint,
        {"key": key.key, "device_fingerprint": "laptop"},
        REMOTE_ADDR="198.51.100.20",
    )

    assert (response.status_code == 429) is limited, response.content


@pytest.mark.parametrize(
    ("endpoint", "limited"),
    [
        ("catalog_api:license-validate", True),
        ("catalog_api:license-info", True),
        ("catalog_api:license-activate", False),
    ],
)
def test_validate_and_info_share_their_limit(endpoint, limited):
    key = LicenseKey.objects.create()
    for _ in range(CHECKS_A_MINUTE):
        assert _validate_from(key, REMOTE_ADDR="198.51.100.21").status_code == 200

    response = _post(
        endpoint,
        {"key": key.key, "device_fingerprint": "laptop"},
        REMOTE_ADDR="198.51.100.21",
    )

    assert (response.status_code == 429) is limited, response.content
