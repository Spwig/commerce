"""
manage.py encrypt_plaintext_secrets encrypts secrets saved while a store had no
EMAIL_ENCRYPTION_KEY.

Stores installed from source had no such key before 1.9.2, and the SSO client secret was
then stored in plain text. With a key in place, the command encrypts what is still in plain
text, leaves alone what is already encrypted (with this key or another), and the store
reads every secret back unchanged.
"""

import io
import json

import pytest
from cryptography.fernet import Fernet
from django.core.management import call_command
from django.core.management.base import CommandError

from core.services.plaintext_secrets import encrypt_plaintext_secrets

pytestmark = pytest.mark.django_db

EMAIL_KEY = Fernet.generate_key().decode()
OTHER_EMAIL_KEY = Fernet.generate_key()
LEGACY_SSO_SECRET = "legacy-idp-client-secret"
EMAIL_CREDENTIALS = {"host": "smtp.example.com", "port": 587, "password": "smtp-plain-password"}


@pytest.fixture(autouse=True)
def _email_key(settings):
    settings.EMAIL_ENCRYPTION_KEY = EMAIL_KEY


def _sso_config(stored):
    """An SSO configuration whose secret column holds ``stored`` as it is."""
    from enterprise_sso.models import SSOProviderConfig

    return SSOProviderConfig.objects.create(
        pk=1,
        provider_name="Rotation IdP",
        oidc_client_id="client",
        oidc_client_secret_encrypted=stored,
    )


def _stored_sso_secret():
    from enterprise_sso.models import SSOProviderConfig

    return bytes(
        SSOProviderConfig.objects.values_list("oidc_client_secret_encrypted", flat=True).get(pk=1)
    )


def _encrypt(*args):
    out = io.StringIO()
    call_command("encrypt_plaintext_secrets", *args, stdout=out, stderr=out)
    return out.getvalue()


def _sso_result(report):
    label = "enterprise_sso.SSOProviderConfig.oidc_client_secret_encrypted"
    return next(result for result in report.fields if result.label == label)


def test_every_listed_field_is_in_the_database():
    report = encrypt_plaintext_secrets(EMAIL_KEY, dry_run=True)
    assert report.database_ready
    assert {result.label: result.skipped for result in report.fields if result.skipped} == {}


def test_plaintext_sso_secret_is_encrypted_and_reads_back_unchanged():
    from enterprise_sso.models import SSOProviderConfig

    _sso_config(LEGACY_SSO_SECRET.encode())

    output = _encrypt()

    stored = _stored_sso_secret()
    assert LEGACY_SSO_SECRET.encode() not in stored
    assert Fernet(EMAIL_KEY).decrypt(stored) == LEGACY_SSO_SECRET.encode()
    assert SSOProviderConfig.objects.get(pk=1).get_client_secret() == LEGACY_SSO_SECRET
    assert LEGACY_SSO_SECRET not in output


def test_plaintext_email_account_credentials_are_encrypted():
    from email_system.models import EmailAccount
    from email_system.utils.encryption import decrypt_credentials
    from tests.factories import EmailAccountFactory

    account = EmailAccountFactory(credentials=json.dumps(EMAIL_CREDENTIALS).encode())

    _encrypt()

    stored = bytes(EmailAccount.objects.values_list("credentials", flat=True).get(pk=account.pk))
    assert EMAIL_CREDENTIALS["password"].encode() not in stored
    assert decrypt_credentials(stored) == EMAIL_CREDENTIALS


def test_running_it_again_changes_nothing():
    _sso_config(LEGACY_SSO_SECRET.encode())
    _encrypt()
    encrypted = _stored_sso_secret()

    report = encrypt_plaintext_secrets(EMAIL_KEY)
    _encrypt()

    assert report.encrypted == 0
    assert _sso_result(report).current == 1
    assert _stored_sso_secret() == encrypted


def test_dry_run_changes_nothing():
    _sso_config(LEGACY_SSO_SECRET.encode())

    report = encrypt_plaintext_secrets(EMAIL_KEY, dry_run=True)
    _encrypt("--dry-run")

    assert _sso_result(report).rotated == 1  # counted, but not written
    assert _stored_sso_secret() == LEGACY_SSO_SECRET.encode()


def test_a_secret_encrypted_with_another_key_is_left_alone():
    from enterprise_sso.models import SSOProviderConfig

    token = Fernet(OTHER_EMAIL_KEY).encrypt(LEGACY_SSO_SECRET.encode())
    _sso_config(token)

    report = encrypt_plaintext_secrets(EMAIL_KEY)

    assert _sso_result(report).unreadable == 1
    assert _sso_result(report).rotated == 0
    assert _stored_sso_secret() == token
    # Not mistaken for a plain-text secret either: the ciphertext is never handed out.
    assert SSOProviderConfig.objects.get(pk=1).get_client_secret() == ""


def test_the_command_refuses_without_an_email_encryption_key(settings):
    settings.EMAIL_ENCRYPTION_KEY = None
    _sso_config(LEGACY_SSO_SECRET.encode())

    with pytest.raises(CommandError):
        _encrypt()

    assert _stored_sso_secret() == LEGACY_SSO_SECRET.encode()
