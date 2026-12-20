"""
The public licence API: activating and deactivating a key on a device.

Client software calls these endpoints anonymously with the licence key and a
device identifier. Against 1.9.1:

- a device that already held the key got a 500 when it activated again,
- a device that had been deactivated got a 500 when it activated again,
- deactivating left ``deactivated_at`` empty,
- the activation webhooks were never delivered,
- the responses showed every device's IP address and the details it sent to
  anyone holding the key.

These tests drive the HTTP endpoints and check what was stored.
"""

from datetime import timedelta
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from catalog.models import LicenseActivation, LicenseKey, WebhookSubscription

pytestmark = [pytest.mark.django_db]

LIMIT_MESSAGE = "Maximum activations ({}) reached"


@pytest.fixture(autouse=True)
def _fresh_throttle_counters():
    """These endpoints are throttled per address; start each test with a clean count."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def client():
    return APIClient()


def _key(**fields):
    fields.setdefault("max_activations", 1)
    return LicenseKey.objects.create(**fields)


def _activate(client, key, device, **extra):
    payload = {"key": key.key, "device_fingerprint": device}
    payload.update(extra.pop("payload", {}))
    return client.post(reverse("catalog_api:license-activate"), payload, format="json", **extra)


def _deactivate(client, key, device):
    return client.post(
        reverse("catalog_api:license-deactivate"),
        {"key": key.key, "device_fingerprint": device},
        format="json",
    )


def _active_devices(key):
    return set(
        LicenseActivation.objects.filter(license_key=key, is_active=True).values_list(
            "device_identifier", flat=True
        )
    )


def _stored_count(key):
    key.refresh_from_db()
    return key.current_activations


# ---------------------------------------------------------------------------
# Activating again
# ---------------------------------------------------------------------------


def test_a_device_that_already_holds_the_key_can_activate_again_on_a_full_licence(client):
    key = _key(max_activations=1)
    assert _activate(client, key, "laptop").status_code == 200

    response = _activate(client, key, "laptop")

    assert response.status_code == 200, response.content
    body = response.json()
    assert body["success"] is True
    assert body["message"] == "Device already activated"
    assert body["activation"]["device_identifier"] == "laptop"
    assert body["license_info"]["current_activations"] == 1
    assert LicenseActivation.objects.filter(license_key=key).count() == 1
    assert _stored_count(key) == 1


def test_activating_again_does_not_use_another_slot(client):
    key = _key(max_activations=2)
    for _ in range(3):
        assert _activate(client, key, "laptop").status_code == 200

    second = _activate(client, key, "desktop")

    assert second.status_code == 200, second.content
    assert second.json()["message"] == "License activated successfully"
    assert _active_devices(key) == {"laptop", "desktop"}
    assert _stored_count(key) == 2


def test_a_deactivated_device_activates_again_reusing_its_record(client):
    key = _key(max_activations=1)
    _activate(client, key, "laptop")
    original = LicenseActivation.objects.get(license_key=key, device_identifier="laptop")
    assert _deactivate(client, key, "laptop").status_code == 200

    response = _activate(client, key, "laptop")

    assert response.status_code == 200, response.content
    assert response.json()["message"] == "License activated successfully"
    records = list(LicenseActivation.objects.filter(license_key=key))
    assert [record.pk for record in records] == [original.pk]
    assert records[0].is_active is True
    assert records[0].deactivated_at is None
    assert _stored_count(key) == 1


def test_a_deactivated_device_is_refused_once_another_device_took_its_slot(client):
    key = _key(max_activations=1)
    _activate(client, key, "laptop")
    _deactivate(client, key, "laptop")
    assert _activate(client, key, "desktop").status_code == 200

    response = _activate(client, key, "laptop")

    assert response.status_code == 400, response.content
    assert response.json()["success"] is False
    assert response.json()["message"] == LIMIT_MESSAGE.format(1)
    assert _active_devices(key) == {"desktop"}
    assert LicenseActivation.objects.filter(license_key=key).count() == 2


# ---------------------------------------------------------------------------
# The device limit
# ---------------------------------------------------------------------------


def test_a_new_device_is_refused_at_the_limit_with_the_limit_message(client):
    key = _key(max_activations=2)
    _activate(client, key, "laptop")
    _activate(client, key, "desktop")

    response = _activate(client, key, "tablet")

    assert response.status_code == 400, response.content
    body = response.json()
    assert body["success"] is False
    assert body["message"] == LIMIT_MESSAGE.format(2)
    assert body["license_info"]["current_activations"] == 2
    assert not LicenseActivation.objects.filter(device_identifier="tablet").exists()
    assert _stored_count(key) == 2


def test_the_limit_is_checked_against_active_devices_not_a_stale_stored_count(client):
    """A count left too high by the old race must not lock buyers out."""
    key = _key(max_activations=1, current_activations=1)  # no device actually holds it

    response = _activate(client, key, "laptop")

    assert response.status_code == 200, response.content
    assert _active_devices(key) == {"laptop"}
    assert _stored_count(key) == 1


# ---------------------------------------------------------------------------
# Deactivating
# ---------------------------------------------------------------------------


def test_deactivating_records_when_and_frees_the_slot(client):
    key = _key(max_activations=1)
    _activate(client, key, "laptop")
    before = timezone.now()

    response = _deactivate(client, key, "laptop")

    after = timezone.now()
    assert response.status_code == 200, response.content
    assert response.json()["license_info"]["current_activations"] == 0
    record = LicenseActivation.objects.get(license_key=key, device_identifier="laptop")
    assert record.is_active is False
    assert record.deactivated_at is not None
    assert before <= record.deactivated_at <= after
    assert _stored_count(key) == 0

    assert _activate(client, key, "desktop").status_code == 200
    assert _active_devices(key) == {"desktop"}


def test_deactivating_a_device_that_does_not_hold_the_key_is_not_found(client):
    key = _key(max_activations=2)
    _activate(client, key, "laptop")
    _deactivate(client, key, "laptop")

    again = _deactivate(client, key, "laptop")
    stranger = _deactivate(client, key, "never-seen")

    assert again.status_code == 404
    assert stranger.status_code == 404
    assert _stored_count(key) == 0


# ---------------------------------------------------------------------------
# Keys that cannot be activated
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("key_status", ["revoked", "suspended"])
def test_a_key_that_is_not_active_is_refused(client, key_status):
    key = _key(max_activations=3, status=key_status)

    response = _activate(client, key, "laptop")

    assert response.status_code == 400, response.content
    assert response.json()["success"] is False
    assert response.json()["message"] == f"License is {key_status}"
    assert not LicenseActivation.objects.filter(license_key=key).exists()
    assert _stored_count(key) == 0


def test_an_expired_key_is_refused_and_saved_as_expired(client):
    key = _key(
        max_activations=3,
        is_lifetime=False,
        expires_at=timezone.now() - timedelta(days=1),
    )

    response = _activate(client, key, "laptop")

    assert response.status_code == 400, response.content
    assert response.json()["message"] == "License has expired"
    key.refresh_from_db()
    assert key.status == "expired"
    assert not LicenseActivation.objects.filter(license_key=key).exists()


def test_revoking_a_key_deactivates_its_devices_and_refuses_new_ones(client):
    key = _key(max_activations=2)
    _activate(client, key, "laptop")
    _activate(client, key, "desktop")

    key.revoke("chargeback")

    key.refresh_from_db()
    assert key.status == "revoked"
    assert key.current_activations == 0
    assert _active_devices(key) == set()
    assert not LicenseActivation.objects.filter(
        license_key=key, deactivated_at__isnull=True
    ).exists()
    assert _activate(client, key, "laptop").status_code == 400


def test_an_unknown_key_is_not_found(client):
    response = client.post(
        reverse("catalog_api:license-activate"),
        {"key": "NOT-A-REAL-KEY", "device_fingerprint": "laptop"},
        format="json",
    )

    assert response.status_code == 404
    assert response.json()["success"] is False


# ---------------------------------------------------------------------------
# What the public API shows about devices
# ---------------------------------------------------------------------------


def _every_key(data):
    if isinstance(data, dict):
        for name, value in data.items():
            yield name
            yield from _every_key(value)
    elif isinstance(data, list):
        for item in data:
            yield from _every_key(item)


def _assert_shows_no_device_ip_or_details(response, ip, detail):
    text = response.content.decode()
    assert ip not in text
    assert detail not in text
    names = set(_every_key(response.json()))
    assert "ip_address" not in names
    assert "device_info" not in names


def test_public_responses_never_show_a_devices_ip_address_or_details(client):
    ip, hostname = "203.0.113.77", "finance-laptop-7731"
    key = _key(max_activations=2)

    activated = _activate(
        client,
        key,
        "laptop",
        payload={"device_name": "Laptop", "device_info": {"hostname": hostname}},
        REMOTE_ADDR=ip,
    )
    again = _activate(client, key, "laptop", REMOTE_ADDR=ip)
    validated = client.post(
        reverse("catalog_api:license-validate"), {"key": key.key}, format="json"
    )
    info = client.post(reverse("catalog_api:license-info"), {"key": key.key}, format="json")

    for response in (activated, again, validated, info):
        assert response.status_code == 200, response.content
        _assert_shows_no_device_ip_or_details(response, ip, hostname)

    # The device gets its own activation back; the key shows counts, not a device list
    assert activated.json()["activation"]["device_identifier"] == "laptop"
    assert "activations" not in info.json()
    assert "activations" not in validated.json()["license_info"]
    assert info.json()["current_activations"] == 1

    deactivated = _deactivate(client, key, "laptop")
    assert deactivated.status_code == 200, deactivated.content
    _assert_shows_no_device_ip_or_details(deactivated, ip, hostname)
    assert "activations" not in deactivated.json()["license_info"]
    assert deactivated.json()["license_info"]["current_activations"] == 0

    # The merchant still has both
    record = LicenseActivation.objects.get(license_key=key, device_identifier="laptop")
    assert record.ip_address == ip
    assert record.device_info == {"hostname": hostname}


def test_refusals_never_show_a_devices_ip_address_or_details(client):
    ip, hostname = "203.0.113.78", "reception-pc-0042"
    key = _key(max_activations=1)
    _activate(
        client, key, "laptop", payload={"device_info": {"hostname": hostname}}, REMOTE_ADDR=ip
    )

    refused = _activate(client, key, "desktop")

    assert refused.status_code == 400
    assert "activations" not in refused.json()["license_info"]
    assert "laptop" not in refused.content.decode()
    _assert_shows_no_device_ip_or_details(refused, ip, hostname)


# ---------------------------------------------------------------------------
# Webhooks
# ---------------------------------------------------------------------------


@pytest.fixture
def webhook_deliveries():
    """Every webhook payload queued for delivery, in order."""
    WebhookSubscription.objects.create(
        name="Licence server",
        url="https://licences.example.com/hook",
        secret="hook-secret",
        events=["license.activated", "license.deactivated"],
    )
    with patch("catalog.services.webhook_dispatcher.deliver_license_webhook") as task:
        yield lambda: [call.args[1] for call in task.delay.call_args_list]


def _events(payloads):
    return [(p["event"], p["device"]["fingerprint"]) for p in payloads]


def test_a_new_device_is_announced_once_and_only_after_commit(
    client, webhook_deliveries, django_capture_on_commit_callbacks
):
    key = _key(max_activations=2)

    with django_capture_on_commit_callbacks(execute=True):
        assert _activate(client, key, "laptop").status_code == 200
        assert webhook_deliveries() == []  # nothing before the activation commits

    payloads = webhook_deliveries()
    assert _events(payloads) == [("license.activated", "laptop")]
    assert payloads[0]["license"]["key"] == key.key
    assert payloads[0]["license"]["current_activations"] == 1


def test_repeat_activations_and_refusals_are_not_announced(
    client, webhook_deliveries, django_capture_on_commit_callbacks
):
    key = _key(max_activations=1)
    revoked = _key(max_activations=1, status="revoked")

    with django_capture_on_commit_callbacks(execute=True):
        assert _activate(client, key, "laptop").status_code == 200
        assert _activate(client, key, "laptop").status_code == 200  # repeat
        assert _activate(client, key, "desktop").status_code == 400  # limit
        assert _activate(client, revoked, "laptop").status_code == 400  # revoked
        assert _deactivate(client, key, "never-seen").status_code == 404

    assert _events(webhook_deliveries()) == [("license.activated", "laptop")]


def test_deactivation_is_announced_and_a_returning_device_is_announced_again(
    client, webhook_deliveries, django_capture_on_commit_callbacks
):
    key = _key(max_activations=1)

    with django_capture_on_commit_callbacks(execute=True):
        _activate(client, key, "laptop")
        assert _deactivate(client, key, "laptop").status_code == 200
        assert _deactivate(client, key, "laptop").status_code == 404  # already off
        assert _activate(client, key, "laptop").status_code == 200

    payloads = webhook_deliveries()
    assert _events(payloads) == [
        ("license.activated", "laptop"),
        ("license.deactivated", "laptop"),
        ("license.activated", "laptop"),
    ]
    assert [p["license"]["current_activations"] for p in payloads] == [1, 0, 1]
