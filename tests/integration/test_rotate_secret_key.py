"""
manage.py rotate_secret_key moves what a store encrypted and signed to a new SECRET_KEY.

Stores installed from source before 1.9.2 ran on a SECRET_KEY published in this repository.
Moving them to a key of their own must keep every saved provider password, the agent
signing keys and the form reCAPTCHA secret readable, and keep the installation fingerprint
and the agent event chain verifiable, without ever making a forged record look genuine.
"""

import io
from dataclasses import dataclass

import pytest
from cryptography.fernet import InvalidToken
from cryptography.hazmat.primitives import serialization
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from core.secret_key import (
    MIN_SECRET_KEY_LENGTH,
    PUBLISHED_COMPOSE_SECRET_KEY,
    PUBLISHED_SECRET_KEYS,
)
from core.services.secret_key_rotation import ENCRYPTED_FIELDS, rotate_secret_key

pytestmark = pytest.mark.django_db

# Made up for these tests: long enough, and not published anywhere else.
OLD_KEY = "rotation-test-old-key-" + "0123456789" * 4
NEW_KEY = "rotation-test-new-key-" + "9876543210" * 4
UNKNOWN_KEY = "rotation-test-unknown-key-" + "5432109876" * 4

PAYMENT_CREDENTIALS = {
    "secret_key": "sk_test_rotation_secret",
    "webhook_secret": "whsec_rotation_secret",
    "environment": "test",
}
SEO_CREDENTIALS = {"api_key": "seo-rotation-api-key"}
CAPTCHA_SECRET = "captcha-rotation-secret"
PLAIN_VALUES = (
    PAYMENT_CREDENTIALS["secret_key"],
    PAYMENT_CREDENTIALS["webhook_secret"],
    SEO_CREDENTIALS["api_key"],
    CAPTCHA_SECRET,
)


@pytest.fixture(autouse=True)
def _no_old_key_in_the_environment(monkeypatch, settings):
    monkeypatch.delenv("SPWIG_OLD_SECRET_KEY", raising=False)
    monkeypatch.delenv("SPWIG_OLD_SECRET_KEY_FILE", raising=False)
    # Payment credentials also decrypt with SECRET_KEY_FALLBACKS: none here, so a value
    # only reads back if it really is on the key under test.
    settings.SECRET_KEY_FALLBACKS = []


@dataclass
class StoreData:
    payment: int
    seo: int
    agent_key: object
    form: int
    agent_private_key: bytes


def _private_bytes(private_key):
    return private_key.private_bytes(
        serialization.Encoding.Raw,
        serialization.PrivateFormat.Raw,
        serialization.NoEncryption(),
    )


def _store_data(settings, key):
    """Save one value of each kind while the store runs on ``key``."""
    from agentic.identity.keys import generate_transport_key, load_private_key
    from form_builder.models import Form
    from payment_providers.utils.encryption import encrypt_credentials as encrypt_payment
    from seo_generator.models import SEOProviderAccount
    from seo_generator.utils.encryption import encrypt_credentials as encrypt_seo
    from tests.factories import PaymentProviderAccountFactory

    settings.SECRET_KEY = key
    payment = PaymentProviderAccountFactory(
        credentials_encrypted=encrypt_payment(PAYMENT_CREDENTIALS)
    )
    seo = SEOProviderAccount.objects.create(
        site_id=1,
        provider_key="deterministic",
        name="Rotation",
        credentials=encrypt_seo(SEO_CREDENTIALS),
    )
    agent_key = generate_transport_key()
    form = Form.objects.create(
        name="Rotation", slug="rotation", title="Rotation", recaptcha_secret_key=CAPTCHA_SECRET
    )
    form.delete()  # soft-deleted: hidden from Form.objects, still in the database
    return StoreData(
        payment=payment.pk,
        seo=seo.pk,
        agent_key=agent_key.pk,
        form=form.pk,
        agent_private_key=_private_bytes(load_private_key(agent_key)),
    )


def _sign_records(settings, key, events=3):
    """Stamp the installation date and log agent events while the store runs on ``key``."""
    from agentic.models import AgentEvent
    from core.models import SiteSettings

    settings.SECRET_KEY = key
    SiteSettings.objects.filter(pk=1).update(installed_at=None, installation_fingerprint="")
    SiteSettings.objects.get(pk=1).stamp_installation_date()
    for number in range(events):
        AgentEvent.append(AgentEvent.EVENT_AGENT_SEEN, detail={"number": number})
    assert SiteSettings.objects.get(pk=1).verify_installation_fingerprint()
    assert AgentEvent.verify_chain()


def _raw_form_secret(pk):
    """The stored column, before the field decrypts it."""
    from form_builder.models import Form

    column = Form._meta.get_field("recaptcha_secret_key").column
    with connection.cursor() as cursor:
        cursor.execute(
            f"SELECT {column} FROM {Form._meta.db_table} WHERE {Form._meta.pk.column} = %s",
            [pk],
        )
        return cursor.fetchone()[0]


def _stored(data):
    """Everything the rotation may change, exactly as it is in the database."""
    from agentic.models import AgentEvent, AgentKey
    from core.models import SiteSettings
    from payment_providers.models import PaymentProviderAccount
    from seo_generator.models import SEOProviderAccount

    return {
        "payment": PaymentProviderAccount.objects.values_list("credentials_encrypted", flat=True)
        .get(pk=data.payment)
        .copy(),
        "seo": bytes(
            SEOProviderAccount.objects.values_list("credentials", flat=True).get(pk=data.seo)
        ),
        "agent_key": bytes(
            AgentKey.objects.values_list("private_key_encrypted", flat=True).get(pk=data.agent_key)
        ),
        "form": _raw_form_secret(data.form),
        "fingerprint": SiteSettings.objects.get(pk=1).installation_fingerprint,
        "chain": list(
            AgentEvent.objects.order_by("chain_index").values_list("prev_hash", "entry_hash")
        ),
    }


def _read_back(data):
    """Decrypt each value with the key the store runs on now, as the store itself does."""
    from agentic.identity.keys import load_private_key
    from agentic.models import AgentKey
    from form_builder.models import Form
    from payment_providers.models import PaymentProviderAccount
    from payment_providers.utils.encryption import decrypt_credentials as decrypt_payment
    from seo_generator.models import SEOProviderAccount
    from seo_generator.utils.encryption import decrypt_credentials as decrypt_seo

    return {
        "payment": decrypt_payment(
            PaymentProviderAccount.objects.get(pk=data.payment).credentials_encrypted
        ),
        "seo": decrypt_seo(SEOProviderAccount.objects.get(pk=data.seo).credentials),
        "agent_key": _private_bytes(load_private_key(AgentKey.objects.get(pk=data.agent_key))),
        "form": Form.all_objects.get(pk=data.form).recaptcha_secret_key,
    }


def _expected(data):
    return {
        "payment": PAYMENT_CREDENTIALS,
        "seo": SEO_CREDENTIALS,
        "agent_key": data.agent_private_key,
        "form": CAPTCHA_SECRET,
    }


def _assert_unreadable(data):
    """No value can be read with the key the store runs on now."""
    from agentic.identity.keys import load_private_key
    from agentic.models import AgentKey
    from form_builder.models import Form
    from payment_providers.models import PaymentProviderAccount
    from payment_providers.utils.encryption import decrypt_credentials as decrypt_payment
    from seo_generator.models import SEOProviderAccount
    from seo_generator.utils.encryption import decrypt_credentials as decrypt_seo

    with pytest.raises(ValueError):
        decrypt_payment(PaymentProviderAccount.objects.get(pk=data.payment).credentials_encrypted)
    with pytest.raises(ValueError):
        decrypt_seo(SEOProviderAccount.objects.get(pk=data.seo).credentials)
    with pytest.raises(InvalidToken):
        load_private_key(AgentKey.objects.get(pk=data.agent_key))
    assert Form.all_objects.get(pk=data.form).recaptcha_secret_key == ""


def _rotate(*args):
    out = io.StringIO()
    call_command("rotate_secret_key", *args, stdout=out, stderr=out)
    return out.getvalue()


def _field_result(report, app_label, model_name, field_name):
    label = f"{app_label}.{model_name}.{field_name}"
    return next(result for result in report.fields if result.label == label)


# =============================================================================
# Encrypted values
# =============================================================================


def test_every_listed_field_is_in_the_database():
    """A renamed model or field would otherwise be skipped silently, and left on the old key."""
    report = rotate_secret_key([OLD_KEY], NEW_KEY, dry_run=True)
    assert report.database_ready
    assert len(report.fields) == len(ENCRYPTED_FIELDS)
    assert {result.label: result.skipped for result in report.fields if result.skipped} == {}


def test_rotation_moves_every_encrypted_value_off_the_published_key(settings):
    data = _store_data(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    before = _stored(data)
    settings.SECRET_KEY = NEW_KEY
    _assert_unreadable(data)

    output = _rotate("--from-published")

    assert _read_back(data) == _expected(data)
    after = _stored(data)
    for name in ("payment", "seo", "agent_key", "form"):
        assert after[name] != before[name], name
    assert after["form"].startswith("fbenc:")
    # The published key can no longer read what was moved.
    settings.SECRET_KEY = PUBLISHED_COMPOSE_SECRET_KEY
    _assert_unreadable(data)
    # Counts only: no key and no value in what the command prints.
    for secret in (*PLAIN_VALUES, NEW_KEY, *PUBLISHED_SECRET_KEYS):
        assert secret not in output


def test_rotation_counts_each_kind_of_field_it_moved(settings):
    data = _store_data(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    settings.SECRET_KEY = NEW_KEY

    report = rotate_secret_key(PUBLISHED_SECRET_KEYS, NEW_KEY)

    expected = {
        ("payment_providers", "PaymentProviderAccount", "credentials_encrypted"): 2,
        ("seo_generator", "SEOProviderAccount", "credentials"): 1,
        ("agentic", "AgentKey", "private_key_encrypted"): 1,
        ("form_builder", "Form", "recaptcha_secret_key"): 1,
    }
    for field, rotated in expected.items():
        assert _field_result(report, *field).rotated == rotated, field
    assert report.rotated == sum(expected.values())
    assert report.unreadable == 0
    assert _read_back(data) == _expected(data)


def test_dry_run_changes_nothing(settings):
    data = _store_data(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    _sign_records(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    before = _stored(data)
    settings.SECRET_KEY = NEW_KEY

    _rotate("--from-published", "--dry-run")

    assert _stored(data) == before
    _assert_unreadable(data)


def test_a_second_run_finds_nothing_to_move(settings):
    from agentic.models import AgentEvent
    from core.models import SiteSettings

    data = _store_data(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    _sign_records(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    settings.SECRET_KEY = NEW_KEY
    _rotate("--from-published", "--resign")
    after_first = _stored(data)

    report = rotate_secret_key(PUBLISHED_SECRET_KEYS, NEW_KEY)

    assert report.rotated == 0
    assert report.unreadable == 0
    assert [signature.count for signature in report.signatures] == [0, 0]
    assert _stored(data) == after_first
    _rotate("--from-published")
    assert _stored(data) == after_first
    assert _read_back(data) == _expected(data)
    assert SiteSettings.objects.get(pk=1).verify_installation_fingerprint()
    assert AgentEvent.verify_chain()


def test_values_under_an_unknown_key_are_counted_and_left_alone(settings):
    from payment_providers.models import PaymentProviderAccount

    other = _store_data(settings, UNKNOWN_KEY)
    unknown_before = _stored(other)
    settings.SECRET_KEY = NEW_KEY

    report = rotate_secret_key(PUBLISHED_SECRET_KEYS, NEW_KEY)
    output = _rotate("--from-published")

    payment = _field_result(
        report, "payment_providers", "PaymentProviderAccount", "credentials_encrypted"
    )
    assert payment.rotated == 0
    assert payment.unreadable == 2
    assert report.unreadable == 5  # 2 payment secrets, the SEO blob, the agent key, the form
    after = _stored(other)
    for name in ("payment", "seo", "agent_key", "form"):
        assert after[name] == unknown_before[name], name
    assert (
        PaymentProviderAccount.objects.get(pk=other.payment).credentials_encrypted
        == unknown_before["payment"]
    )
    for secret in (*PLAIN_VALUES, NEW_KEY, UNKNOWN_KEY):
        assert secret not in output


# =============================================================================
# Which keys it accepts, and where the old key comes from
# =============================================================================


@pytest.mark.parametrize("index", range(len(PUBLISHED_SECRET_KEYS)))
def test_rotation_refuses_to_move_to_a_published_key(settings, monkeypatch, index):
    data = _store_data(settings, OLD_KEY)
    before = _stored(data)
    settings.SECRET_KEY = PUBLISHED_SECRET_KEYS[index]
    monkeypatch.setenv("SPWIG_OLD_SECRET_KEY", OLD_KEY)

    with pytest.raises(CommandError):
        _rotate()

    assert _stored(data) == before


def test_rotation_refuses_to_move_to_a_short_key(settings, monkeypatch):
    data = _store_data(settings, OLD_KEY)
    before = _stored(data)
    settings.SECRET_KEY = "s" * (MIN_SECRET_KEY_LENGTH - 1)
    monkeypatch.setenv("SPWIG_OLD_SECRET_KEY", OLD_KEY)

    with pytest.raises(CommandError):
        _rotate()

    assert _stored(data) == before


def test_rotation_refuses_without_an_old_key(settings):
    data = _store_data(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    before = _stored(data)
    settings.SECRET_KEY = NEW_KEY

    with pytest.raises(CommandError):
        _rotate()

    assert _stored(data) == before


def test_the_service_refuses_without_an_old_key_different_from_the_new_one():
    with pytest.raises(ValueError):
        rotate_secret_key([], NEW_KEY)
    with pytest.raises(ValueError):
        rotate_secret_key([NEW_KEY], NEW_KEY)


def test_the_old_key_can_come_from_the_environment(settings, monkeypatch):
    data = _store_data(settings, OLD_KEY)
    settings.SECRET_KEY = NEW_KEY
    monkeypatch.setenv("SPWIG_OLD_SECRET_KEY", OLD_KEY)

    output = _rotate()

    assert _read_back(data) == _expected(data)
    assert OLD_KEY not in output


def test_the_old_key_can_come_from_a_file_named_in_the_environment(settings, monkeypatch, tmp_path):
    data = _store_data(settings, OLD_KEY)
    settings.SECRET_KEY = NEW_KEY
    key_file = tmp_path / "old_secret_key"
    key_file.write_text(OLD_KEY + "\n")
    monkeypatch.setenv("SPWIG_OLD_SECRET_KEY_FILE", str(key_file))

    _rotate()

    assert _read_back(data) == _expected(data)


def test_no_option_takes_a_key_on_the_command_line():
    """A key typed as an argument lands in shell history and the process list."""
    from core.management.commands.rotate_secret_key import Command

    standard = {action.dest for action in BaseCommand().create_parser("manage.py", "x")._actions}
    own = [
        action
        for action in Command().create_parser("manage.py", "rotate_secret_key")._actions
        if action.dest not in standard
    ]
    assert {action.dest for action in own} == {"from_published", "dry_run", "resign"}
    assert all(action.nargs == 0 for action in own)


# =============================================================================
# Records signed with SECRET_KEY
# =============================================================================


def test_installation_fingerprint_made_with_the_old_key_is_re_signed(settings):
    from core.models import SiteSettings

    _sign_records(settings, PUBLISHED_COMPOSE_SECRET_KEY, events=0)
    settings.SECRET_KEY = NEW_KEY
    assert not SiteSettings.objects.get(pk=1).verify_installation_fingerprint()

    _rotate("--from-published", "--resign")

    assert SiteSettings.objects.get(pk=1).verify_installation_fingerprint()


def test_installation_fingerprint_that_does_not_match_the_old_key_is_left_alone(settings):
    """A fingerprint someone forged must not become valid by being re-signed."""
    from core.models import SiteSettings

    _sign_records(settings, UNKNOWN_KEY, events=0)
    forged = SiteSettings.objects.get(pk=1).installation_fingerprint
    settings.SECRET_KEY = NEW_KEY

    _rotate("--from-published", "--resign")

    site_settings = SiteSettings.objects.get(pk=1)
    assert site_settings.installation_fingerprint == forged
    assert not site_settings.verify_installation_fingerprint()


def test_agent_event_chain_is_re_signed_and_keeps_growing(settings):
    from agentic.models import AgentEvent

    _sign_records(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    settings.SECRET_KEY = NEW_KEY
    assert not AgentEvent.verify_chain()

    _rotate("--from-published", "--resign")

    assert AgentEvent.verify_chain()
    AgentEvent.append(AgentEvent.EVENT_AGENT_SEEN, detail={"number": "after rotation"})
    assert AgentEvent.objects.count() == 4
    assert AgentEvent.verify_chain()


def test_agent_event_chain_that_does_not_verify_is_left_alone(settings):
    """An event altered in the database must stay detectable after the rotation."""
    from agentic.models import AgentEvent

    _sign_records(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    middle = AgentEvent.objects.get(chain_index=2)
    AgentEvent.objects.filter(pk=middle.pk).update(detail={"number": "altered"})
    assert not AgentEvent.verify_chain()
    hashes = list(AgentEvent.objects.order_by("chain_index").values_list("prev_hash", "entry_hash"))
    settings.SECRET_KEY = NEW_KEY

    _rotate("--from-published", "--resign")

    assert (
        list(AgentEvent.objects.order_by("chain_index").values_list("prev_hash", "entry_hash"))
        == hashes
    )
    assert not AgentEvent.verify_chain()


# =============================================================================
# Re-signing happens only with --resign
# =============================================================================


def _signatures():
    from agentic.models import AgentEvent
    from core.models import SiteSettings

    return (
        SiteSettings.objects.get(pk=1).installation_fingerprint,
        list(AgentEvent.objects.order_by("chain_index").values_list("prev_hash", "entry_hash")),
    )


def test_without_resign_values_are_moved_but_no_record_is_re_signed(settings):
    """Anyone holding a published key can make records that check out with it."""
    from agentic.models import AgentEvent
    from core.models import SiteSettings

    data = _store_data(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    _sign_records(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    signed = _signatures()
    settings.SECRET_KEY = NEW_KEY

    _rotate("--from-published")

    assert _read_back(data) == _expected(data)
    assert _signatures() == signed
    assert not SiteSettings.objects.get(pk=1).verify_installation_fingerprint()
    assert not AgentEvent.verify_chain()


def test_the_service_re_signs_nothing_unless_asked(settings):
    _sign_records(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    signed = _signatures()
    settings.SECRET_KEY = NEW_KEY

    report = rotate_secret_key(PUBLISHED_SECRET_KEYS, NEW_KEY)

    assert [signature.count for signature in report.signatures] == [0, 0]
    assert _signatures() == signed


def test_resign_re_signs_the_fingerprint_but_not_a_chain_that_was_altered(settings):
    from agentic.models import AgentEvent
    from core.models import SiteSettings

    _sign_records(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    AgentEvent.objects.filter(chain_index=2).update(detail={"number": "altered"})
    _, altered_chain = _signatures()
    settings.SECRET_KEY = NEW_KEY

    _rotate("--from-published", "--resign")

    assert SiteSettings.objects.get(pk=1).verify_installation_fingerprint()
    assert _signatures()[1] == altered_chain
    assert not AgentEvent.verify_chain()


def test_resign_re_signs_the_chain_but_not_a_fingerprint_made_with_another_key(settings):
    from agentic.models import AgentEvent
    from core.models import SiteSettings

    _sign_records(settings, PUBLISHED_COMPOSE_SECRET_KEY)
    site_settings = SiteSettings.objects.get(pk=1)
    forged = site_settings.compute_installation_fingerprint(UNKNOWN_KEY)
    SiteSettings.objects.filter(pk=1).update(installation_fingerprint=forged)
    settings.SECRET_KEY = NEW_KEY

    _rotate("--from-published", "--resign")

    assert AgentEvent.verify_chain()
    assert SiteSettings.objects.get(pk=1).installation_fingerprint == forged
    assert not SiteSettings.objects.get(pk=1).verify_installation_fingerprint()
