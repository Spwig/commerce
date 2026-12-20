"""
Error reports never carry keys or decrypted passwords to Sentry.

Sentry attaches each stack frame's local variables to an error. In the code that encrypts,
decrypts and rotates keys, those are the keys and passwords themselves. The ``before_send``
hook drops the local variables of frames in those modules and keeps everyone else's.

Events here are made by the real sentry-sdk client, with a transport that keeps them in
memory instead of sending them.
"""

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
import sentry_sdk
from cryptography.fernet import Fernet
from sentry_sdk.transport import Transport

from core.sentry_privacy import drop_private_frame_variables, is_private_module
from core.services.secret_key_rotation import rotate_secret_key

ROOT = Path(__file__).resolve().parents[2]

# Made up for these tests.
NEW_KEY = "sentry-test-new-key-" + "z9y8x7w6v5" * 4
DECRYPTED_PASSWORD = "sentry-test-decrypted-password"
ORDINARY_VALUE = "an-ordinary-local-value"


class _KeepEvents(Transport):
    def __init__(self):
        super().__init__()
        self.events = []

    def capture_envelope(self, envelope):
        event = envelope.get_event()
        if event is not None:
            self.events.append(event)


def _capture(raise_error, *, before_send):
    """Report the error ``raise_error`` raises, and return the event Sentry would send."""
    transport = _KeepEvents()
    client = sentry_sdk.Client(
        dsn="https://public@sentry.invalid/1",
        transport=transport,
        before_send=before_send,
        default_integrations=False,
        include_local_variables=True,
        enable_backpressure_handling=False,
    )
    try:
        with sentry_sdk.isolation_scope() as scope:
            scope.set_client(client)
            try:
                raise_error()
            except Exception:
                sentry_sdk.capture_exception()
    finally:
        client.close()
    [event] = transport.events
    return event


def _frames(event):
    return [
        frame
        for value in event["exception"]["values"]
        for frame in (value.get("stacktrace") or {}).get("frames", [])
    ]


def _fail_rotating_to_new_key():
    ordinary = ORDINARY_VALUE  # noqa: F841 -- a local of a frame outside the key code
    rotate_secret_key([], NEW_KEY)  # raises ValueError, with NEW_KEY in its locals


def _fail_decrypting_after_a_password_was_decrypted():
    from payment_providers.utils.encryption import decrypt_credentials, encrypt_credentials

    ordinary = ORDINARY_VALUE  # noqa: F841
    credentials = encrypt_credentials({"api_key": DECRYPTED_PASSWORD})
    # A second secret this key can't read: the first one is decrypted when this fails.
    credentials["secret_key"] = {
        "encrypted": True,
        "value": Fernet(Fernet.generate_key()).encrypt(b"other").decode(),
    }
    decrypt_credentials(credentials)


@pytest.mark.parametrize(
    "raise_error, secret",
    [
        (_fail_rotating_to_new_key, NEW_KEY),
        (_fail_decrypting_after_a_password_was_decrypted, DECRYPTED_PASSWORD),
    ],
    ids=["rotation", "decryption"],
)
class TestBeforeSend:
    def test_without_the_hook_the_secret_is_in_the_report(self, raise_error, secret):
        """Shows the event really carries local variables, so the next test means something."""
        event = _capture(raise_error, before_send=None)
        assert secret in json.dumps(event)

    def test_the_hook_keeps_the_secret_out_of_the_report(self, raise_error, secret):
        event = _capture(raise_error, before_send=drop_private_frame_variables)
        assert secret not in json.dumps(event)

    def test_frames_in_key_code_lose_their_variables(self, raise_error, secret):
        frames = _frames(_capture(raise_error, before_send=drop_private_frame_variables))
        private = [frame for frame in frames if is_private_module(frame.get("module"))]
        assert private
        assert all("vars" not in frame for frame in private)

    def test_other_frames_keep_their_variables(self, raise_error, secret):
        frames = _frames(_capture(raise_error, before_send=drop_private_frame_variables))
        [ours] = [frame for frame in frames if frame.get("function") == raise_error.__name__]
        assert ORDINARY_VALUE in json.dumps(ours.get("vars"))


def test_the_decryption_report_covers_the_cryptography_library_too(settings):
    event = _capture(
        _fail_decrypting_after_a_password_was_decrypted,
        before_send=drop_private_frame_variables,
    )
    modules = {frame.get("module") for frame in _frames(event)}
    assert "payment_providers.utils.encryption" in modules
    assert any(module.startswith("cryptography.") for module in modules if module)


@pytest.mark.parametrize(
    "module, private",
    [
        ("core.services.secret_key_rotation", True),
        ("core.management.commands.rotate_secret_key", True),
        ("enterprise_sso.models", True),
        ("shipping.utils.encryption", True),
        ("cryptography.fernet", True),
        ("orders.views", False),
        ("core.services.secret_key_rotation_report", False),
        ("", False),
        (None, False),
    ],
)
def test_which_modules_count_as_key_code(module, private):
    assert is_private_module(module) is private


def test_events_without_frames_pass_through_unchanged():
    event = {"message": "no stack trace", "exception": {"values": [{"type": "ValueError"}]}}
    assert drop_private_frame_variables(json.loads(json.dumps(event)), {}) == event


def test_settings_install_the_hook_when_sentry_is_on():
    probe = textwrap.dedent(
        """
        import os

        import sentry_sdk

        import core.settings
        from core.sentry_privacy import drop_private_frame_variables

        options = sentry_sdk.get_client().options
        print(
            "installed" if options["before_send"] is drop_private_frame_variables else "missing",
            flush=True,  # os._exit skips the flush, and a pipe is block-buffered
        )
        os._exit(0)  # send nothing on the way out
        """
    )
    environment = {
        **os.environ,
        "SENTRY_DSN": "https://public@sentry.invalid/1",
        "DEBUG": "True",
    }
    environment.pop("DJANGO_SETTINGS_MODULE", None)
    result = subprocess.run(
        [sys.executable, "-c", probe],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.strip().splitlines()[-1] == "installed"
