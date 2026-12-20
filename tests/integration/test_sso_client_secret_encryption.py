"""
A live store never saves its SSO client secret in plain text.

Before 1.9.2, a store without EMAIL_ENCRYPTION_KEY stored the client secret unencrypted.
With DEBUG off, saving one now fails instead, in the model and in the admin form. A secret
that was saved in plain text before stays readable until it is encrypted, and one encrypted
with a key the store does not have is never handed out as if it were the secret.
"""

import pytest
from cryptography.fernet import Fernet

pytestmark = pytest.mark.django_db

EMAIL_KEY = Fernet.generate_key().decode()
CLIENT_SECRET = "idp-client-secret-value"
LEGACY_SECRET = "legacy-plain-client-secret"


def _config(stored=b""):
    from enterprise_sso.models import SSOProviderConfig

    return SSOProviderConfig.objects.create(
        pk=1, provider_name="Test IdP", oidc_client_id="client", oidc_client_secret_encrypted=stored
    )


def _stored_secret():
    from enterprise_sso.models import SSOProviderConfig

    return bytes(
        SSOProviderConfig.objects.values_list("oidc_client_secret_encrypted", flat=True).get(pk=1)
    )


def _form(instance, secret=CLIENT_SECRET):
    from enterprise_sso.admin import SSOProviderConfigForm

    return SSOProviderConfigForm(
        data={
            "provider_name": "Test IdP",
            "oidc_client_id": "client",
            "oidc_client_secret": secret,
            "claim_email": "email",
            "claim_first_name": "given_name",
            "claim_last_name": "family_name",
            "oidc_scopes": "openid email profile",
        },
        instance=instance,
    )


@pytest.fixture
def live_store_without_email_key(settings):
    settings.DEBUG = False
    settings.EMAIL_ENCRYPTION_KEY = None


def test_saving_a_client_secret_without_a_key_raises_on_a_live_store(
    live_store_without_email_key,
):
    config = _config()

    with pytest.raises(ValueError):
        config.set_client_secret(CLIENT_SECRET)

    assert bytes(config.oidc_client_secret_encrypted) == b""
    config.save()
    assert _stored_secret() == b""


def test_admin_form_shows_an_error_instead_of_saving_in_plain_text(
    live_store_without_email_key,
):
    form = _form(_config())

    assert not form.is_valid()
    assert "oidc_client_secret" in form.errors
    assert _stored_secret() == b""


def test_admin_form_keeps_the_current_secret_when_left_blank_without_a_key(
    live_store_without_email_key,
):
    """Only a new secret needs the key; the rest of the settings can still be saved."""
    form = _form(_config(), secret="")

    assert form.is_valid(), form.errors
    form.save()
    assert _stored_secret() == b""


def test_admin_form_saves_the_secret_encrypted_when_the_key_is_set(settings):
    from enterprise_sso.models import SSOProviderConfig

    settings.DEBUG = False
    settings.EMAIL_ENCRYPTION_KEY = EMAIL_KEY
    form = _form(_config())

    assert form.is_valid(), form.errors
    form.save()

    stored = _stored_secret()
    assert CLIENT_SECRET.encode() not in stored
    assert Fernet(EMAIL_KEY).decrypt(stored) == CLIENT_SECRET.encode()
    assert SSOProviderConfig.objects.get(pk=1).get_client_secret() == CLIENT_SECRET


def test_development_without_a_key_may_still_save_a_secret(settings):
    settings.DEBUG = True
    settings.EMAIL_ENCRYPTION_KEY = None
    config = _config()

    config.set_client_secret(CLIENT_SECRET)

    assert config.get_client_secret() == CLIENT_SECRET


def test_a_legacy_plain_text_secret_is_still_read_once_the_store_has_a_key(settings):
    from enterprise_sso.models import SSOProviderConfig

    settings.EMAIL_ENCRYPTION_KEY = EMAIL_KEY
    _config(LEGACY_SECRET.encode())

    assert SSOProviderConfig.objects.get(pk=1).get_client_secret() == LEGACY_SECRET


def test_a_legacy_plain_text_secret_is_still_read_without_a_key(live_store_without_email_key):
    from enterprise_sso.models import SSOProviderConfig

    _config(LEGACY_SECRET.encode())

    assert SSOProviderConfig.objects.get(pk=1).get_client_secret() == LEGACY_SECRET


@pytest.mark.parametrize("store_key", ["none", "another key"])
def test_a_secret_the_store_cannot_decrypt_is_never_handed_out(settings, store_key):
    """The ciphertext must never reach the identity provider as if it were the secret."""
    from enterprise_sso.models import SSOProviderConfig

    token = Fernet(EMAIL_KEY).encrypt(CLIENT_SECRET.encode())
    _config(token)
    settings.DEBUG = False
    settings.EMAIL_ENCRYPTION_KEY = None if store_key == "none" else Fernet.generate_key().decode()

    assert SSOProviderConfig.objects.get(pk=1).get_client_secret() == ""
    assert _stored_secret() == token  # left as it is, for the right key to read later


def test_a_secret_saved_with_the_store_key_is_read_back(settings):
    from enterprise_sso.models import SSOProviderConfig

    settings.EMAIL_ENCRYPTION_KEY = EMAIL_KEY
    _config(Fernet(EMAIL_KEY).encrypt(CLIENT_SECRET.encode()))

    assert SSOProviderConfig.objects.get(pk=1).get_client_secret() == CLIENT_SECRET
