"""
Device details and addresses recorded when a customer activates a licence from their account.

The account takes the same device details as the public licence API: a small,
flat object, stored for a new or returning device and left alone on a repeat.
The address stored is the visitor's real one, never what X-Forwarded-For says.
"""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from catalog.models import LicenseActivation, LicenseKey

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.customers]


@pytest.fixture
def key(customer_user):
    return LicenseKey.objects.create(user=customer_user, max_activations=1)


@pytest.fixture
def account(customer_user):
    client = APIClient()
    client.force_authenticate(user=customer_user)
    return client


def _activate(client, key, device, **extra):
    payload = {"device_identifier": device}
    payload.update(extra.pop("payload", {}))
    return client.post(
        reverse("digital-product-license-activate", kwargs={"license_id": key.pk}),
        payload,
        format="json",
        **extra,
    )


def _deactivate(client, key, device):
    return client.post(
        reverse("digital-product-license-deactivate", kwargs={"license_id": key.pk}),
        {"device_identifier": device},
        format="json",
    )


def _record(key, device):
    return LicenseActivation.objects.get(license_key=key, device_identifier=device)


UNACCEPTABLE_DEVICE_INFO = {
    "over 20 entries": {f"k{n}": n for n in range(21)},
    "over 4 KB of UTF-8": {f"k{n}": "€" * 200 for n in range(8)},
    "a nested object": {"os": {"name": "macOS"}},
    "a list value": {"cores": [1, 2]},
    "text over 255 characters": {"hostname": "h" * 256},
    "a name over 255 characters": {"n" * 256: "value"},
    "a NUL in text": {"hostname": "pc\u0000name"},
    "a NUL in a name": {"host\u0000name": "pc"},
    "a list": ["macOS", "14.2"],
    "text": "macOS 14.2",
    "a number": 14,
}


@pytest.mark.parametrize(
    "device_info", UNACCEPTABLE_DEVICE_INFO.values(), ids=UNACCEPTABLE_DEVICE_INFO
)
def test_unacceptable_device_details_are_refused_by_the_account(account, key, device_info):
    response = _activate(account, key, "laptop", payload={"device_info": device_info})

    assert response.status_code == 400, response.content
    assert response.json()["success"] is False
    assert "device_info" in response.json()["errors"]
    assert not LicenseActivation.objects.filter(license_key=key).exists()


def test_a_returning_device_replaces_its_details(account, key):
    _activate(account, key, "laptop", payload={"device_info": {"os": "macOS 13", "arch": "x86"}})
    assert _deactivate(account, key, "laptop").status_code == 200

    response = _activate(account, key, "laptop", payload={"device_info": {"os": "macOS 14"}})

    assert response.status_code == 200, response.content
    assert _record(key, "laptop").device_info == {"os": "macOS 14"}


def test_a_repeat_says_the_device_is_already_activated_and_keeps_its_details(account, key):
    first = _activate(account, key, "laptop", payload={"device_info": {"os": "macOS 14"}})

    repeat = _activate(account, key, "laptop", payload={"device_info": {"os": "other"}})

    assert first.json()["message"] == "License activated successfully"
    assert repeat.status_code == 200, repeat.content
    assert repeat.json()["message"] == "Device already activated"
    assert _record(key, "laptop").device_info == {"os": "macOS 14"}


def test_the_address_stored_is_the_visitors_not_x_forwarded_for(account, key):
    response = _activate(
        account,
        key,
        "laptop",
        REMOTE_ADDR="203.0.113.5",
        HTTP_X_FORWARDED_FOR="198.51.100.9, 10.0.0.1",
    )

    assert response.status_code == 200, response.content
    assert _record(key, "laptop").ip_address == "203.0.113.5"


def test_a_meaningless_x_forwarded_for_does_not_break_activation(account, key):
    response = _activate(
        account, key, "laptop", REMOTE_ADDR="203.0.113.6", HTTP_X_FORWARDED_FOR="not-an-ip"
    )

    assert response.status_code == 200, response.content
    assert _record(key, "laptop").ip_address == "203.0.113.6"
