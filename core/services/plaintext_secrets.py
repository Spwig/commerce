"""Encrypt secrets that were saved in plain text because EMAIL_ENCRYPTION_KEY was missing.

EMAIL_ENCRYPTION_KEY encrypts saved email, SMS and social account passwords and SSO client
secrets. Stores installed from source had no such key before 1.9.2. The email, SMS and
social helpers refused to save then, but the SSO client secret was stored in plain text.
Once the store has a key, this encrypts whatever is still in plain text.

One transaction, rows locked. Values already encrypted are left alone, so running it again
changes nothing. Values encrypted with some other key are left as they are and counted.
Only counts are reported, never values.
"""

from __future__ import annotations

import base64
import binascii
import json
from dataclasses import dataclass, field

from cryptography.fernet import Fernet, InvalidToken
from django.db import transaction

from core.services.secret_key_rotation import (
    FieldResult,
    database_ready,
    missing_columns,
    model_or_none,
)

# How a field holds its value in plain text.
JSON_OBJECT = "json"  # credentials: encrypt_credentials() encrypts json.dumps(dict)
TEXT = "text"  # the secret itself, as bytes

# Every field encrypted with EMAIL_ENCRYPTION_KEY.
EMAIL_KEY_FIELDS = (
    ("email_system", "EmailAccount", "credentials", JSON_OBJECT),
    ("sms_system", "SMSProviderAccount", "credentials", JSON_OBJECT),
    ("blog", "SocialConnectorAccount", "credentials", JSON_OBJECT),
    ("enterprise_sso", "SSOProviderConfig", "oidc_client_secret_encrypted", TEXT),
)

FERNET_OVERHEAD = 1 + 8 + 16 + 32  # version, timestamp, IV, HMAC


@dataclass
class EncryptionReport:
    """Counts of what was encrypted. Never holds a key or a value."""

    database_ready: bool = True
    dry_run: bool = False
    fields: list[FieldResult] = field(default_factory=list)

    @property
    def encrypted(self) -> int:
        return sum(result.rotated for result in self.fields)

    @property
    def unreadable(self) -> int:
        return sum(result.unreadable for result in self.fields)


def looks_like_fernet_token(value: bytes) -> bool:
    """Whether ``value`` has the shape of a Fernet token, whichever key made it."""
    try:
        raw = base64.urlsafe_b64decode(value)
    except (binascii.Error, ValueError):
        return False
    return (
        len(raw) >= FERNET_OVERHEAD + 16
        and (len(raw) - FERNET_OVERHEAD) % 16 == 0
        and raw[0] == 0x80
        and raw[1:4] == b"\x00\x00\x00"  # a timestamp in seconds, far below 2**40
    )


def encrypt_plaintext_secrets(email_key, *, dry_run: bool = False) -> EncryptionReport:
    """Encrypt the plain-text values in fields meant to be encrypted with EMAIL_ENCRYPTION_KEY."""
    fernet = Fernet(email_key)  # raises ValueError for a malformed key
    report = EncryptionReport(dry_run=dry_run)
    with transaction.atomic():
        if not database_ready():
            report.database_ready = False
            return report
        for app_label, model_name, field_name, kind in EMAIL_KEY_FIELDS:
            report.fields.append(_encrypt_field(app_label, model_name, field_name, kind, fernet))
        if dry_run:
            transaction.set_rollback(True)
    return report


def _encrypt_field(app_label, model_name, field_name, kind, fernet) -> FieldResult:
    result = FieldResult(f"{app_label}.{model_name}.{field_name}")
    model = model_or_none(app_label, model_name)
    if model is None:
        result.skipped = "app not installed"
        return result
    result.skipped = missing_columns(model, field_name)
    if result.skipped:
        return result

    rows = model._base_manager.order_by().select_for_update().values_list("pk", field_name)
    for pk, stored in rows:
        value = bytes(stored) if stored else b""
        if not value:
            continue
        try:
            fernet.decrypt(value)
            result.current += 1
            continue
        except InvalidToken:
            pass
        if looks_like_fernet_token(value) or not _is_plaintext(value, kind):
            result.unreadable += 1  # encrypted with another key, or not a value we know
            continue
        model._base_manager.filter(pk=pk).update(**{field_name: fernet.encrypt(value)})
        result.rotated += 1
    return result


def _is_plaintext(value: bytes, kind) -> bool:
    if kind == TEXT:
        return True
    try:
        return isinstance(json.loads(value.decode()), dict)
    except (UnicodeDecodeError, ValueError):
        return False
