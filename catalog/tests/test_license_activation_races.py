"""
Parallel requests to the public licence API, each on its own database connection.

Against 1.9.1, twelve parallel activations of a one-device key left several
devices active, and the stored device count fell behind the records. These
tests send the requests from real threads at the same moment.
"""

import threading
import time
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.db import connection
from django.urls import reverse
from rest_framework.test import APIClient

from catalog.models import LicenseActivation, LicenseKey, WebhookSubscription

pytestmark = pytest.mark.django_db(transaction=True)  # each thread must see the others' commits


@pytest.fixture(autouse=True)
def _fresh_throttle_counters():
    """All the threads share one address and its per-minute limit."""
    cache.clear()
    yield
    cache.clear()


def _at_once(*calls):
    """Run the calls in threads released together; return their results in order."""
    results = [None] * len(calls)
    errors = []
    start = threading.Barrier(len(calls))

    def run(index, call):
        try:
            start.wait(timeout=30)
            results[index] = call()
        except Exception as exc:  # noqa: BLE001 - reported below
            errors.append(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=run, args=pair) for pair in enumerate(calls)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)
    assert not any(thread.is_alive() for thread in threads)
    assert errors == []
    return results


def _post(name, payload):
    response = APIClient().post(reverse(name), payload, format="json")
    return response.status_code, response.json()


def _activate(key, device):
    return lambda: _post("catalog_api:license-activate", {"key": key, "device_fingerprint": device})


def _deactivate(key, device):
    return lambda: _post(
        "catalog_api:license-deactivate", {"key": key, "device_fingerprint": device}
    )


def _active_rows(key):
    return LicenseActivation.objects.filter(license_key=key, is_active=True)


@pytest.fixture
def slow_activation_writes():
    """Make recording a device slow, as on a busy database.

    That widens the gap between checking the limit and recording the device,
    so a request that does not wait for the others is caught every time.
    """
    save = LicenseActivation.save

    def slow_save(activation, *args, **kwargs):
        time.sleep(0.2)
        return save(activation, *args, **kwargs)

    with patch.object(LicenseActivation, "save", slow_save):
        yield


@pytest.mark.parametrize("database", ["normal", "slow"])
def test_parallel_activations_of_different_devices_leave_one_device_on_a_one_device_key(
    request, database
):
    if database == "slow":
        request.getfixturevalue("slow_activation_writes")
    key = LicenseKey.objects.create(max_activations=1)

    results = _at_once(*(_activate(key.key, f"device-{n}") for n in range(12)))

    statuses = sorted(code for code, _ in results)
    assert statuses == [200] + [400] * 11
    refusals = [body["message"] for code, body in results if code == 400]
    assert set(refusals) == {"Maximum activations (1) reached"}
    winner = next(body["activation"]["device_identifier"] for code, body in results if code == 200)
    assert list(_active_rows(key).values_list("device_identifier", flat=True)) == [winner]
    key.refresh_from_db()
    assert key.current_activations == 1


def test_one_device_activating_several_times_at_once_is_recorded_and_announced_once():
    """Client software that starts several processes at once, each activating."""
    WebhookSubscription.objects.create(
        name="Licence server",
        url="https://licences.example.com/hook",
        secret="hook-secret",
        events=["license.activated"],
    )
    key = LicenseKey.objects.create(max_activations=1)

    with patch("catalog.services.webhook_dispatcher.deliver_license_webhook") as task:
        results = _at_once(*(_activate(key.key, "laptop") for _ in range(6)))

    assert [code for code, _ in results] == [200] * 6
    messages = sorted(body["message"] for _, body in results)
    assert messages == ["Device already activated"] * 5 + ["License activated successfully"]
    assert LicenseActivation.objects.filter(license_key=key).count() == 1
    key.refresh_from_db()
    assert key.current_activations == 1
    events = [call.args[1]["event"] for call in task.delay.call_args_list]
    assert events == ["license.activated"]


def test_parallel_activations_never_exceed_a_larger_limit():
    key = LicenseKey.objects.create(max_activations=3)

    results = _at_once(*(_activate(key.key, f"device-{n}") for n in range(10)))

    assert sorted(code for code, _ in results) == [200] * 3 + [400] * 7
    assert _active_rows(key).count() == 3
    key.refresh_from_db()
    assert key.current_activations == 3


def test_devices_switching_on_and_off_in_parallel_keep_the_stored_count_exact():
    """Each device activates, deactivates and activates again, all at the same time."""
    devices = [f"device-{n}" for n in range(6)]
    key = LicenseKey.objects.create(max_activations=len(devices))

    def on_off_on(device):
        return [
            _activate(key.key, device)(),
            _deactivate(key.key, device)(),
            _activate(key.key, device)(),
        ]

    results = _at_once(*(lambda d=device: on_off_on(d) for device in devices))

    assert [code for steps in results for code, _ in steps] == [200] * (3 * len(devices))
    assert set(_active_rows(key).values_list("device_identifier", flat=True)) == set(devices)
    assert LicenseActivation.objects.filter(license_key=key).count() == len(devices)
    key.refresh_from_db()
    assert key.current_activations == len(devices)


def test_parallel_deactivations_and_activations_keep_the_count_and_the_limit():
    key = LicenseKey.objects.create(max_activations=2, current_activations=2)
    for device in ("old-0", "old-1"):
        LicenseActivation.objects.create(license_key=key, device_identifier=device)
    newcomers = [f"new-{n}" for n in range(6)]

    results = _at_once(
        _deactivate(key.key, "old-0"),
        _deactivate(key.key, "old-1"),
        *(_activate(key.key, device) for device in newcomers),
    )

    deactivations, activations = results[:2], results[2:]
    assert [code for code, _ in deactivations] == [200, 200]
    assert {code for code, _ in activations} <= {200, 400}
    admitted = {
        body["activation"]["device_identifier"] for code, body in activations if code == 200
    }
    active = set(_active_rows(key).values_list("device_identifier", flat=True))
    assert active == admitted
    assert len(active) <= 2
    key.refresh_from_db()
    assert key.current_activations == len(active)
