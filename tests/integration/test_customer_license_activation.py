"""
Activating and deactivating licence keys from the customer's account.

Against 1.9.1 this path had the same race as the public licence API, refused
the same device activating again once every slot was taken, answered someone
else's key with a 500, put exception text in its 500s, and never told the
merchant's webhooks or licence providers about the devices it changed.
"""

import threading
import time
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from catalog.models import LicenseActivation, LicenseKey, LicenseProvider, WebhookSubscription
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.customers]

SECRET = "relation customer_secret_table: password=hunter2"


@pytest.fixture
def owner(customer_user):
    return customer_user


@pytest.fixture
def owner_client(owner):
    client = APIClient()
    client.force_authenticate(user=owner)
    return client


def _key(user, **fields):
    fields.setdefault("max_activations", 1)
    return LicenseKey.objects.create(user=user, **fields)


def _activate(client, key, device, **payload):
    return client.post(
        reverse("digital-product-license-activate", kwargs={"license_id": key.pk}),
        {"device_identifier": device, **payload},
        format="json",
    )


def _deactivate(client, key, device):
    return client.post(
        reverse("digital-product-license-deactivate", kwargs={"license_id": key.pk}),
        {"device_identifier": device},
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
# Activating
# ---------------------------------------------------------------------------


def test_the_same_device_activating_again_on_a_full_licence_succeeds(owner, owner_client):
    key = _key(owner, max_activations=1)
    assert _activate(owner_client, key, "laptop", device_info={"os": "macOS"}).status_code == 200

    response = _activate(owner_client, key, "laptop", device_info={"version": "14.2"})

    assert response.status_code == 200, response.content
    assert response.json()["success"] is True
    assert response.json()["data"]["device_identifier"] == "laptop"
    assert LicenseActivation.objects.filter(license_key=key).count() == 1
    assert _stored_count(key) == 1
    # A repeat only says the device is still there: the first details are kept as they were
    record = LicenseActivation.objects.get(license_key=key)
    assert record.device_info == {"os": "macOS"}


def test_a_second_device_on_a_full_licence_is_refused_with_the_reason(owner, owner_client):
    key = _key(owner, max_activations=1)
    _activate(owner_client, key, "laptop")

    response = _activate(owner_client, key, "desktop")

    assert response.status_code == 400, response.content
    assert response.json()["success"] is False
    assert "Maximum activations (1) reached" in response.json()["message"]
    assert _active_devices(key) == {"laptop"}
    assert _stored_count(key) == 1


@pytest.mark.parametrize(
    ("fields", "reason"),
    [
        ({"status": "revoked"}, "revoked"),
        ({"status": "suspended"}, "suspended"),
        ({"is_lifetime": False, "expires_at": timezone.now() - timedelta(days=1)}, "expired"),
    ],
    ids=["revoked", "suspended", "expired"],
)
def test_a_key_that_cannot_be_activated_is_refused_saying_why(owner, owner_client, fields, reason):
    key = _key(owner, max_activations=3, **fields)

    response = _activate(owner_client, key, "laptop")

    assert response.status_code == 400, response.content
    assert response.json()["success"] is False
    assert reason in response.json()["message"].lower()
    assert not LicenseActivation.objects.filter(license_key=key).exists()


def test_an_expired_key_is_saved_as_expired_when_refused(owner, owner_client):
    key = _key(owner, is_lifetime=False, expires_at=timezone.now() - timedelta(days=1))

    _activate(owner_client, key, "laptop")

    key.refresh_from_db()
    assert key.status == "expired"


def test_a_deactivated_device_activates_again_from_the_account(owner, owner_client):
    key = _key(owner, max_activations=1)
    _activate(owner_client, key, "laptop")
    original = LicenseActivation.objects.get(license_key=key)

    deactivated = _deactivate(owner_client, key, "laptop")
    assert deactivated.status_code == 200, deactivated.content
    assert deactivated.json()["activations_remaining"] == 1
    original.refresh_from_db()
    assert original.is_active is False
    assert original.deactivated_at is not None

    response = _activate(owner_client, key, "laptop")

    assert response.status_code == 200, response.content
    record = LicenseActivation.objects.get(license_key=key)
    assert record.pk == original.pk
    assert record.is_active is True
    assert record.deactivated_at is None
    assert _stored_count(key) == 1


# ---------------------------------------------------------------------------
# Someone else's key
# ---------------------------------------------------------------------------


def test_another_customers_key_is_not_found(owner, owner_client):
    key = _key(owner, max_activations=2)
    _activate(owner_client, key, "laptop")
    intruder = APIClient()
    intruder.force_authenticate(user=UserFactory())

    activated = _activate(intruder, key, "intruder-pc")
    deactivated = _deactivate(intruder, key, "laptop")

    assert activated.status_code == 404, activated.content
    assert deactivated.status_code == 404, deactivated.content
    assert _active_devices(key) == {"laptop"}
    assert _stored_count(key) == 1


def test_signed_out_visitors_cannot_activate_a_key(owner):
    key = _key(owner)

    response = _activate(APIClient(), key, "laptop")

    assert response.status_code in (401, 403)
    assert not LicenseActivation.objects.filter(license_key=key).exists()


# ---------------------------------------------------------------------------
# Unexpected errors
# ---------------------------------------------------------------------------


def _assert_no_exception_text(response):
    text = response.content.decode()
    assert "hunter2" not in text
    assert "customer_secret_table" not in text
    assert "RuntimeError" not in text
    assert response.json()["success"] is False
    assert response.json()["message"]


def test_an_unexpected_error_while_activating_does_not_reach_the_customer(owner, owner_client):
    key = _key(owner)

    with patch.object(LicenseKey, "activate_device", side_effect=RuntimeError(SECRET)):
        response = _activate(owner_client, key, "laptop")

    assert response.status_code == 500
    _assert_no_exception_text(response)


def test_an_unexpected_error_while_deactivating_does_not_reach_the_customer(owner, owner_client):
    key = _key(owner)
    _activate(owner_client, key, "laptop")

    with patch.object(LicenseKey, "deactivate_device", side_effect=RuntimeError(SECRET)):
        response = _deactivate(owner_client, key, "laptop")

    assert response.status_code == 500
    _assert_no_exception_text(response)


def test_an_unexpected_error_while_listing_licence_keys_does_not_reach_the_customer(
    owner, owner_client
):
    _key(owner)

    with patch("customers.serializers.LicenseKeySerializer", side_effect=RuntimeError(SECRET)):
        response = owner_client.get(reverse("digital-product-licenses"))

    assert response.status_code == 500
    _assert_no_exception_text(response)


# ---------------------------------------------------------------------------
# Telling the merchant's systems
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
        yield lambda: [
            (call.args[1]["event"], call.args[1]["device"]["fingerprint"])
            for call in task.delay.call_args_list
        ]


def test_a_device_activated_from_the_account_is_announced_after_commit(
    owner, owner_client, webhook_deliveries, django_capture_on_commit_callbacks
):
    key = _key(owner, max_activations=1)

    with django_capture_on_commit_callbacks(execute=True):
        assert _activate(owner_client, key, "laptop").status_code == 200
        assert webhook_deliveries() == []  # nothing before the activation commits

    assert webhook_deliveries() == [("license.activated", "laptop")]


def test_the_account_announces_new_returning_and_removed_devices_only(
    owner, owner_client, webhook_deliveries, django_capture_on_commit_callbacks
):
    key = _key(owner, max_activations=1)

    with django_capture_on_commit_callbacks(execute=True):
        assert _activate(owner_client, key, "laptop").status_code == 200
        assert _activate(owner_client, key, "laptop").status_code == 200  # repeat
        assert _activate(owner_client, key, "desktop").status_code == 400  # limit
        assert _deactivate(owner_client, key, "laptop").status_code == 200
        assert _deactivate(owner_client, key, "laptop").status_code == 404  # already off
        assert _activate(owner_client, key, "laptop").status_code == 200  # returning

    assert webhook_deliveries() == [
        ("license.activated", "laptop"),
        ("license.deactivated", "laptop"),
        ("license.activated", "laptop"),
    ]


def test_devices_changed_from_the_account_reach_the_licence_providers(
    owner, owner_client, django_capture_on_commit_callbacks
):
    LicenseProvider.objects.create(
        name="External licence server",
        provider_type="custom",
        api_endpoint="https://licences.example.com/api",
        api_key="provider-key",
        sync_on_activation=True,
        sync_on_deactivation=True,
    )
    key = _key(owner, max_activations=1)
    calls = []

    class _Adapter:
        def activate_device(self, license_key, device_identifier, device_info):
            calls.append(("activate", license_key.pk, device_identifier, device_info))

        def deactivate_device(self, license_key, device_identifier):
            calls.append(("deactivate", license_key.pk, device_identifier))

    class _Service:
        def __init__(self, provider):
            self.adapter = _Adapter()

    with (
        patch("catalog.services.license_device_events.LicenseProviderService", _Service),
        django_capture_on_commit_callbacks(execute=True),
    ):
        _activate(owner_client, key, "laptop", device_info={"os": "Windows"})
        _activate(owner_client, key, "laptop")  # repeat: not synced again
        _deactivate(owner_client, key, "laptop")

    assert calls == [
        ("activate", key.pk, "laptop", {"os": "Windows"}),
        ("deactivate", key.pk, "laptop"),
    ]


# ---------------------------------------------------------------------------
# Parallel requests
# ---------------------------------------------------------------------------


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("write_delay", [0, 0.2], ids=["normal", "slow-database"])
def test_parallel_account_activations_leave_one_device_on_a_one_device_key(owner, write_delay):
    """With a slow database the gap between checking the limit and recording the
    device is wide, so a request that does not wait for the others is caught every time."""
    key = _key(owner, max_activations=1)
    devices = [f"device-{n}" for n in range(8)]
    statuses = {}
    errors = []
    start = threading.Barrier(len(devices))
    save = LicenseActivation.save

    def slow_save(activation, *args, **kwargs):
        time.sleep(write_delay)
        return save(activation, *args, **kwargs)

    def activate(device):
        try:
            client = APIClient()
            client.force_authenticate(user=owner)
            start.wait(timeout=30)
            statuses[device] = _activate(client, key, device).status_code
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=activate, args=(device,)) for device in devices]
    with patch.object(LicenseActivation, "save", slow_save):
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=60)

    assert not any(thread.is_alive() for thread in threads)
    assert errors == []
    assert sorted(statuses.values()) == [200] + [400] * (len(devices) - 1)
    winner = next(device for device, code in statuses.items() if code == 200)
    assert _active_devices(key) == {winner}
    assert _stored_count(key) == 1
