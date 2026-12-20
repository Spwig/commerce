"""Move what Spwig encrypts and signs with SECRET_KEY from an old key to a new one.

Saved provider passwords and the store's agent signing keys are Fernet-encrypted with a
key derived from SECRET_KEY (its SHA-256), and two records carry an HMAC made with it.
When SECRET_KEY changes they must be re-encrypted and re-signed, or the store can no
longer read them. Values encrypted with EMAIL_ENCRYPTION_KEY (email, SMS and social
accounts, single sign-on secrets) use a separate key and are not touched.

Everything happens in one transaction, with the rows locked. Values already on the new
key are left alone, so running it again changes nothing. Values that neither key can read
are left as they are and counted, never logged.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
from dataclasses import dataclass, field

from cryptography.fernet import Fernet, InvalidToken
from django.apps import apps
from django.db import connection, transaction
from django.db.models import TextField
from django.db.models.functions import Cast

# How a field keeps its encrypted values.
JSON_FIELDS = "json"  # {"name": {"encrypted": true, "value": "<token>"}, "other": "plain"}
TOKEN = "token"  # the whole value is one token (bytes)
PREFIXED = "prefixed"  # "fbenc:<token>" (form_builder.fields.EncryptedCharField)

FORM_BUILDER_PREFIX = "fbenc:"

# Every field that holds values encrypted with a key derived from SECRET_KEY. The
# encryption helpers are in each app's utils/encryption.py (catalog's has no callers).
ENCRYPTED_FIELDS = (
    ("payment_providers", "PaymentProviderAccount", "credentials_encrypted", JSON_FIELDS),
    ("payout_providers", "PayoutProviderAccount", "credentials_encrypted", JSON_FIELDS),
    ("pos_app", "POSTerminalProvider", "credentials_encrypted", JSON_FIELDS),
    ("management", "RemoteStorageDestination", "credentials_encrypted", JSON_FIELDS),
    ("shipping", "ProviderAccount", "credentials_encrypted", JSON_FIELDS),
    ("translations", "TranslationProviderAccount", "credentials_encrypted", JSON_FIELDS),
    ("exchange_rates", "ExchangeRateProviderAccount", "credentials", TOKEN),
    ("product_feeds", "FeedProviderAccount", "credentials", TOKEN),
    ("seo_generator", "SEOProviderAccount", "credentials", TOKEN),
    ("agentic", "AgentKey", "private_key_encrypted", TOKEN),
    ("form_builder", "Form", "recaptcha_secret_key", PREFIXED),
)

UNREADABLE = (InvalidToken, TypeError, ValueError)
CHAIN_BATCH = 1000


@dataclass
class FieldResult:
    """What happened to the encrypted values in one field."""

    label: str
    rotated: int = 0
    current: int = 0
    unreadable: int = 0
    skipped: str = ""


@dataclass
class SignatureResult:
    """What happened to one record signed with SECRET_KEY."""

    label: str
    status: str
    count: int = 0


@dataclass
class RotationReport:
    """Counts of what a rotation changed. Never holds a key or a value."""

    database_ready: bool = True
    dry_run: bool = False
    fields: list[FieldResult] = field(default_factory=list)
    signatures: list[SignatureResult] = field(default_factory=list)

    @property
    def rotated(self) -> int:
        return sum(result.rotated for result in self.fields)

    @property
    def unreadable(self) -> int:
        return sum(result.unreadable for result in self.fields)


def fernet_for(secret_key: str) -> Fernet:
    """The Fernet that the apps' encryption helpers derive from ``secret_key``."""
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(secret_key.encode()).digest()))


class _Keys:
    def __init__(self, old_keys, new_key):
        self.new = fernet_for(new_key)
        self.old = [fernet_for(key) for key in old_keys]

    def rotate(self, token: bytes) -> bytes | None:
        """Return ``token`` encrypted with the new key, or None when it already is.

        Raises one of UNREADABLE when no key can read it.
        """
        try:
            self.new.decrypt(token)
            return None
        except UNREADABLE:
            pass
        for old in self.old:
            try:
                plain = old.decrypt(token)
            except UNREADABLE:
                continue
            return self.new.encrypt_at_time(plain, old.extract_timestamp(token))
        raise InvalidToken


NOT_RESIGNED = "not checked (re-signed only with --resign)"


def rotate_secret_key(
    old_keys, new_key: str, *, dry_run: bool = False, resign: bool = False
) -> RotationReport:
    """Re-encrypt everything kept under an old SECRET_KEY with ``new_key``.

    With ``resign``, also re-sign the records signed with the old key. Only do that once,
    when the store first moves off the old key, or right after restoring a backup made
    while it ran on it: anyone who holds the old key can make a record that checks out
    with it, and re-signing would give that record the store's own signature.
    """
    old_keys = [key for key in dict.fromkeys(old_keys) if key and key != new_key]
    if not new_key or not old_keys:
        raise ValueError("Needs a new key and at least one different old key.")

    report = RotationReport(dry_run=dry_run)
    with transaction.atomic():
        if not database_ready():
            report.database_ready = False
            return report
        keys = _Keys(old_keys, new_key)
        for app_label, model_name, field_name, kind in ENCRYPTED_FIELDS:
            report.fields.append(_rotate_field(app_label, model_name, field_name, kind, keys))
        if resign:
            report.signatures.append(_resign_installation_fingerprint(old_keys, new_key))
            report.signatures.append(_resign_agent_event_chain(old_keys, new_key))
        else:
            report.signatures.append(SignatureResult("Installation fingerprint", NOT_RESIGNED))
            report.signatures.append(SignatureResult("Agent event chain", NOT_RESIGNED))
        if dry_run:
            transaction.set_rollback(True)
    return report


# =============================================================================
# The database as it is now: this runs before migrations on an upgrade
# =============================================================================


def database_ready() -> bool:
    """Whether the store's tables exist yet. A new install has nothing to move."""
    if "django_migrations" not in connection.introspection.table_names():
        return False
    with connection.cursor() as cursor:
        cursor.execute("SELECT EXISTS (SELECT 1 FROM django_migrations)")
        return cursor.fetchone()[0]


def missing_columns(model, *field_names) -> str:
    """Why these fields can't be read yet, or "" when their columns all exist."""
    table = model._meta.db_table
    if table not in connection.introspection.table_names():
        return "no table yet"
    with connection.cursor() as cursor:
        columns = {
            column.name for column in connection.introspection.get_table_description(cursor, table)
        }
    needed = [model._meta.get_field(name).column for name in field_names]
    return "" if all(column in columns for column in needed) else "no column yet"


def model_or_none(app_label, model_name):
    try:
        return apps.get_model(app_label, model_name)
    except LookupError:
        return None


# =============================================================================
# Encrypted values
# =============================================================================


def _rotate_field(app_label, model_name, field_name, kind, keys) -> FieldResult:
    result = FieldResult(f"{app_label}.{model_name}.{field_name}")
    model = model_or_none(app_label, model_name)
    if model is None:
        result.skipped = "app not installed"
        return result
    result.skipped = missing_columns(model, field_name)
    if result.skipped:
        return result

    # The base manager sees every row (soft-deleted ones too). Only this column is read,
    # and raw: a field that decrypts as it loads would hide what is stored.
    rows = model._base_manager.order_by().select_for_update()
    if kind == PREFIXED:
        rows = rows.annotate(stored=Cast(field_name, TextField())).values_list("pk", "stored")
    else:
        rows = rows.values_list("pk", field_name)

    rotate_value = {JSON_FIELDS: _rotate_json, TOKEN: _rotate_token, PREFIXED: _rotate_prefixed}
    for pk, stored in rows:
        new_value = rotate_value[kind](stored, keys, result)
        if new_value is not None:
            model._base_manager.filter(pk=pk).update(**{field_name: new_value})
    return result


def _rotate_one(token: bytes, keys, result):
    try:
        rotated = keys.rotate(token)
    except UNREADABLE:
        result.unreadable += 1
        return None
    if rotated is None:
        result.current += 1
    else:
        result.rotated += 1
    return rotated


def _rotate_json(stored, keys, result):
    if not isinstance(stored, dict):
        return None
    new_value = dict(stored)
    for name, item in stored.items():
        if not (isinstance(item, dict) and item.get("encrypted")):
            continue
        token = item.get("value")
        if not isinstance(token, str):
            result.unreadable += 1
            continue
        rotated = _rotate_one(token.encode(), keys, result)
        if rotated is not None:
            new_value[name] = {**item, "value": rotated.decode()}
    return new_value if new_value != stored else None


def _rotate_token(stored, keys, result):
    if not stored:
        return None
    return _rotate_one(bytes(stored), keys, result)


def _rotate_prefixed(stored, keys, result):
    if not stored or not stored.startswith(FORM_BUILDER_PREFIX):
        return None  # empty, or plaintext the field encrypts on its next save
    rotated = _rotate_one(stored[len(FORM_BUILDER_PREFIX) :].encode(), keys, result)
    return None if rotated is None else FORM_BUILDER_PREFIX + rotated.decode()


# =============================================================================
# Records signed with SECRET_KEY: re-signed only when the old key made the signature,
# so a record that had been altered stays detectable
# =============================================================================


def _resign_installation_fingerprint(old_keys, new_key) -> SignatureResult:
    """The installation date's HMAC, which the licence grace period trusts."""
    label = "Installation fingerprint"
    site_settings = model_or_none("core", "SiteSettings")
    columns = ("installed_at", "installation_fingerprint", "geocoder_installation_uuid")
    if missing := missing_columns(site_settings, *columns):
        return SignatureResult(label, f"skipped ({missing})")

    rows = site_settings._base_manager.order_by("pk").select_for_update().only(*columns)
    result = SignatureResult(label, "not signed")
    for row in rows:
        stored = row.installation_fingerprint
        if not row.installed_at or not stored:
            continue
        if hmac.compare_digest(stored, row.compute_installation_fingerprint(new_key)):
            result.status = "already on the new key"
        elif any(
            hmac.compare_digest(stored, row.compute_installation_fingerprint(key))
            for key in old_keys
        ):
            site_settings._base_manager.filter(pk=row.pk).update(
                installation_fingerprint=row.compute_installation_fingerprint(new_key)
            )
            result.status = "re-signed"
            result.count += 1
        else:
            result.status = "left as it is: it does not match the old key"
    return result


def _resign_agent_event_chain(old_keys, new_key) -> SignatureResult:
    """The agent activity log's hash chain (agentic.AgentEvent)."""
    label = "Agent event chain"
    agent_event = model_or_none("agentic", "AgentEvent")
    agentic_settings = model_or_none("agentic", "AgenticSettings")
    columns = ("chain_index", "event_type", "directory", "key_thumbprint", "detail")
    columns += ("created_at", "prev_hash", "entry_hash")
    if agent_event is None or agentic_settings is None:
        return SignatureResult(label, "skipped (app not installed)")
    settings_pk = agentic_settings._meta.pk.name
    if missing := missing_columns(agent_event, *columns) or missing_columns(
        agentic_settings, settings_pk
    ):
        return SignatureResult(label, f"skipped ({missing})")

    # AgentEvent.append() takes this lock to add a row: nothing joins the chain meanwhile.
    list(agentic_settings._base_manager.select_for_update().filter(pk=1).values_list("pk"))
    events = agent_event._base_manager.order_by("chain_index").only(*columns)

    def chain(key):
        """Each event with the hashes it gets under ``key``, if the stored chain is intact."""
        prev_hash = agent_event._GENESIS_HASH
        for event in events.iterator(chunk_size=CHAIN_BATCH):
            entry_hash = agent_event._compute_hash(
                event.chain_index, prev_hash, _event_payload(agent_event, event), key
            )
            yield event, prev_hash, entry_hash
            prev_hash = entry_hash

    def verifies(key):
        return all(
            event.prev_hash == prev_hash and event.entry_hash == entry_hash
            for event, prev_hash, entry_hash in chain(key)
        )

    if not events.exists():
        return SignatureResult(label, "empty")
    if verifies(new_key):
        return SignatureResult(label, "already on the new key")
    if not any(verifies(key) for key in old_keys):
        return SignatureResult(label, "left as it is: it does not verify with the old key")

    result = SignatureResult(label, "re-signed")
    batch = []
    for event, prev_hash, entry_hash in chain(new_key):
        event.prev_hash, event.entry_hash = prev_hash, entry_hash
        batch.append(event)
        if len(batch) == CHAIN_BATCH:
            result.count += _save_hashes(agent_event, batch)
    result.count += _save_hashes(agent_event, batch)
    return result


def _event_payload(agent_event, event) -> dict:
    return agent_event._payload(
        event.event_type, event.directory, event.key_thumbprint, event.detail, event.created_at
    )


def _save_hashes(agent_event, batch) -> int:
    """Store new hashes. A bulk update skips AgentEvent.save(), which refuses all changes."""
    count = len(batch)
    if batch:
        agent_event._base_manager.bulk_update(batch, ["prev_hash", "entry_hash"])
        batch.clear()
    return count
