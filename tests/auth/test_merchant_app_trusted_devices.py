"""
Merchant app sign-in: "remember this device" follows the store's setting.

The store's "Allow Trusted Devices" switch and its duration apply to the Merchant
app as they do to the web: with the switch off, 2FA is asked at every sign-in and
no device is remembered, even one remembered before; with it on, a remembered
device lasts the store's period. The 2FA request itself (code, device id, pending
token) never reaches the logs.
"""

import itertools
import logging
from datetime import timedelta

import pytest
from django.test import Client
from django.utils import timezone

from core.models import TrustedDevice
from tests.auth.conftest import PASSWORD, TEST_TOTP_SECRET, forget_used_totp_codes, totp_code

LOGIN = "/api/admin/auth/login/"
VERIFY_2FA = "/api/admin/auth/verify-2fa/"
DEVICE = "app-device-trust-2c9e41"

_client_numbers = itertools.count(1)


def _post(url, data):
    # The app's sign-in endpoints allow 5 calls a minute per client address.
    client = Client(REMOTE_ADDR=f"198.18.0.{next(_client_numbers) % 250 + 1}")
    return client.post(url, data, content_type="application/json")


def password_step(user, device=DEVICE):
    resp = _post(
        LOGIN,
        {"email": user.email, "password": PASSWORD, "device_id": device, "device_name": "Phone"},
    )
    assert resp.status_code == 200, resp.content
    return resp.json()


def asks_for_2fa(body):
    """True if the password step asked for a code; otherwise it must have signed in."""
    if body.get("requires_2fa") is True:
        assert body["data"]["pending_token"]
        return True
    assert body["data"]["tokens"]["access_token"], body
    return False


def code_step(body, trust_device, device=DEVICE):
    resp = _post(
        VERIFY_2FA,
        {
            "pending_token": body["data"]["pending_token"],
            "code": totp_code(TEST_TOTP_SECRET),
            "device_id": device,
            "trust_device": trust_device,
        },
    )
    assert resp.status_code == 200, resp.content
    forget_used_totp_codes()
    return resp.json()


def _turn_trust(settings_row, on, days=None):
    settings_row.allow_trusted_devices = on
    if days is not None:
        settings_row.trusted_device_duration_days = days
    settings_row.save()


# ---------------------------------------------------------------------------
# Trusted devices turned off
# ---------------------------------------------------------------------------


def test_app_asks_for_2fa_every_time_and_remembers_nothing_when_trust_is_off(
    staff_totp, auth_settings
):
    _turn_trust(auth_settings, on=False)

    first = password_step(staff_totp)
    assert asks_for_2fa(first)
    signed_in = code_step(first, trust_device=True)
    assert signed_in["data"]["tokens"]["access_token"]

    assert not TrustedDevice.objects.filter(user=staff_totp).exists()
    assert asks_for_2fa(password_step(staff_totp))


def test_app_ignores_a_device_remembered_before_trust_was_turned_off(staff_totp, auth_settings):
    first = password_step(staff_totp)
    code_step(first, trust_device=True)
    assert not asks_for_2fa(password_step(staff_totp))  # remembered while trust was on

    _turn_trust(auth_settings, on=False)
    assert asks_for_2fa(password_step(staff_totp))

    _turn_trust(auth_settings, on=True)
    assert not asks_for_2fa(password_step(staff_totp))


# ---------------------------------------------------------------------------
# Trusted devices turned on
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("days", [7, 90])
def test_app_remembers_a_device_for_the_stores_trusted_device_period(
    staff_totp, auth_settings, days
):
    _turn_trust(auth_settings, on=True, days=days)

    before = timezone.now()
    code_step(password_step(staff_totp), trust_device=True)
    after = timezone.now()

    device = TrustedDevice.objects.get(user=staff_totp, is_revoked=False)
    assert before + timedelta(days=days) <= device.expires_at <= after + timedelta(days=days)
    assert not asks_for_2fa(password_step(staff_totp))


def test_app_does_not_remember_a_device_unless_asked(staff_totp, auth_settings):
    code_step(password_step(staff_totp), trust_device=False)
    assert not TrustedDevice.objects.filter(user=staff_totp).exists()
    assert asks_for_2fa(password_step(staff_totp))


# ---------------------------------------------------------------------------
# The 2FA request is not logged
# ---------------------------------------------------------------------------


def test_app_2fa_request_body_is_not_logged(staff_totp, auth_settings, caplog):
    caplog.set_level(logging.DEBUG)
    secret_code = "918273"
    secret_device = "device-id-that-must-not-be-logged-5d1f"

    # A malformed request (no pending token) that carries a code and a device id
    malformed = _post(VERIFY_2FA, {"code": secret_code, "device_id": secret_device})
    assert malformed.status_code == 400
    # ...and a complete, successful one
    pending = password_step(staff_totp, device=secret_device)["data"]["pending_token"]
    good_code = totp_code(TEST_TOTP_SECRET)
    ok = _post(
        VERIFY_2FA, {"pending_token": pending, "code": good_code, "device_id": secret_device}
    )
    assert ok.status_code == 200, ok.content

    logged = "\n".join(r.getMessage() for r in caplog.records)
    assert "pending_token" in logged  # the refusal is logged, by field name only
    for secret in (secret_code, secret_device, pending, good_code):
        assert secret not in logged
