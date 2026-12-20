"""
A live store never runs on a secret key that everyone knows.

SECRET_KEY signs download links and email confirmations and encrypts saved provider
passwords. Until 1.9.2, docker-compose.yml fell back to a key published in this repository,
so stores installed from source used it. Settings now refuse to start with DEBUG off on an
empty, published or short key, and ``manage.py check --deploy`` reports a published one.

Settings are read once per process, so each start is tried in a fresh Python process. The
test run's own settings are never touched.
"""

import hashlib
import os
import secrets
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from django.core.checks import Tags, run_checks

from core.checks import check_secret_key
from core.secret_key import (
    INSECURE_DEV_SECRET_KEY,
    MIN_SECRET_KEY_LENGTH,
    OTHER_PUBLISHED_SECRET_KEYS,
    PUBLISHED_COMPOSE_SECRET_KEY,
    PUBLISHED_EMAIL_ENCRYPTION_KEYS,
    PUBLISHED_SECRET_KEY_MARKS,
    PUBLISHED_SECRET_KEYS,
)

ROOT = Path(__file__).resolve().parents[2]

# Made up for these tests: long enough, and not published anywhere else.
GOOD_KEY = "settings-test-key-" + "a1b2c3d4e5" * 5
OTHER_GOOD_KEY = "settings-test-key-" + "f6g7h8i9j0" * 5
# The key .github/workflows used for the schema check before 1.9.2: long enough, so only
# the deny-list refuses it.
OLD_CI_SCHEMA_KEY = "ci-schema-check-secret-key-not-for-production"

# Prints whether settings started, and a hash of the key they chose: never the key.
PROBE = textwrap.dedent(
    """
    import hashlib

    from django.core.exceptions import ImproperlyConfigured

    try:
        import core.settings as settings
    except ImproperlyConfigured as error:
        if "EMAIL_ENCRYPTION_KEY" in str(error):
            print("refused email key")
        elif "secret key" in str(error):
            print("refused")
        else:
            print("refused: " + type(error).__name__)
    else:
        print("started " + hashlib.sha256(settings.SECRET_KEY.encode()).hexdigest())
    """
)


def _started_with(key):
    return "started " + hashlib.sha256(key.encode()).hexdigest()


def _start_settings(
    tmp_path, *, debug, spwig="", django="", key_file=None, email="", email_file=None
):
    """Import core.settings in a new process with only these keys available."""
    secret_key_file = tmp_path / "secrets" / "secret_key"
    email_key_file = tmp_path / "secrets" / "email_encryption_key"
    for path, content in ((secret_key_file, key_file), (email_key_file, email_file)):
        if content is not None:
            path.parent.mkdir(exist_ok=True)
            path.write_text(content + "\n")
    environment = {
        **os.environ,
        "DEBUG": "True" if debug else "False",
        # Set even when empty, so a developer's .env can't fill them in.
        "SPWIG_SECRET_KEY": spwig,
        "DJANGO_SECRET_KEY": django,
        "SPWIG_SECRET_KEY_FILE": str(secret_key_file),
        "SPWIG_EMAIL_ENCRYPTION_KEY_FILE": str(email_key_file),
        # Not the runner's: a published one would be refused with DEBUG off.
        "EMAIL_ENCRYPTION_KEY": email,
    }
    environment.pop("DJANGO_SETTINGS_MODULE", None)
    result = subprocess.run(
        [sys.executable, "-c", PROBE],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    return result.stdout.strip().splitlines()[-1]


class TestSettingsRefuseAKeyEveryoneKnows:
    def test_settings_refuse_to_start_without_a_key_when_debug_is_off(self, tmp_path):
        assert _start_settings(tmp_path, debug=False) == "refused"

    @pytest.mark.parametrize("index", range(len(PUBLISHED_SECRET_KEYS)))
    def test_settings_refuse_a_published_key_when_debug_is_off(self, tmp_path, index):
        key = PUBLISHED_SECRET_KEYS[index]
        assert _start_settings(tmp_path, debug=False, spwig=key) == "refused"

    def test_settings_refuse_the_published_compose_key_from_django_secret_key(self, tmp_path):
        result = _start_settings(tmp_path, debug=False, django=PUBLISHED_COMPOSE_SECRET_KEY)
        assert result == "refused"

    def test_settings_refuse_a_published_key_kept_in_the_key_file(self, tmp_path):
        result = _start_settings(tmp_path, debug=False, key_file=PUBLISHED_COMPOSE_SECRET_KEY)
        assert result == "refused"

    def test_settings_refuse_a_key_shorter_than_the_minimum(self, tmp_path):
        short = "k" * (MIN_SECRET_KEY_LENGTH - 1)
        assert _start_settings(tmp_path, debug=False, spwig=short) == "refused"

    def test_settings_accept_a_key_of_exactly_the_minimum_length(self, tmp_path):
        key = "k" * MIN_SECRET_KEY_LENGTH
        assert _start_settings(tmp_path, debug=False, spwig=key) == _started_with(key)

    def test_settings_refuse_a_key_file_they_cannot_read(self, tmp_path):
        """A key file that is there but unreadable stops the store, rather than run keyless."""
        (tmp_path / "secrets" / "secret_key").mkdir(parents=True)
        assert _start_settings(tmp_path, debug=False) == "refused"


class TestSettingsAcceptAKeyOfTheStoresOwn:
    @pytest.mark.parametrize("source", ["SPWIG_SECRET_KEY", "DJANGO_SECRET_KEY", "key file"])
    def test_settings_start_with_a_good_key_from_each_source(self, tmp_path, source):
        given = {
            "SPWIG_SECRET_KEY": {"spwig": GOOD_KEY},
            "DJANGO_SECRET_KEY": {"django": GOOD_KEY},
            "key file": {"key_file": GOOD_KEY},
        }[source]
        assert _start_settings(tmp_path, debug=False, **given) == _started_with(GOOD_KEY)

    def test_a_key_in_the_environment_wins_over_the_key_file(self, tmp_path):
        result = _start_settings(tmp_path, debug=False, spwig=GOOD_KEY, key_file=OTHER_GOOD_KEY)
        assert result == _started_with(GOOD_KEY)

    def test_spwig_secret_key_wins_over_django_secret_key(self, tmp_path):
        result = _start_settings(tmp_path, debug=False, spwig=GOOD_KEY, django=OTHER_GOOD_KEY)
        assert result == _started_with(GOOD_KEY)

    def test_development_without_any_key_still_starts_with_debug_on(self, tmp_path):
        assert _start_settings(tmp_path, debug=True) == _started_with(INSECURE_DEV_SECRET_KEY)


class TestDeployCheckReportsPublishedKeys:
    @pytest.mark.parametrize("index", range(len(PUBLISHED_SECRET_KEYS)))
    def test_deploy_check_reports_every_published_key(self, settings, index):
        settings.SECRET_KEY = PUBLISHED_SECRET_KEYS[index]
        assert "spwig.security.E001" in {message.id for message in check_secret_key(None)}

    def test_deploy_check_reports_a_published_key_with_debug_on(self, settings):
        """Settings only refuse it with DEBUG off; the check covers a DEBUG run as well."""
        settings.DEBUG = True
        settings.SECRET_KEY = PUBLISHED_COMPOSE_SECRET_KEY
        assert "spwig.security.E001" in {message.id for message in check_secret_key(None)}

    def test_deploy_check_accepts_a_long_key_of_the_stores_own(self, settings):
        settings.SECRET_KEY = GOOD_KEY
        # Not the runner's email key: a published one is reported too (E002).
        settings.EMAIL_ENCRYPTION_KEY = None
        assert check_secret_key(None) == []

    def test_published_key_error_comes_from_check_deploy(self, settings):
        """The check is registered as a deploy check, so ``check --deploy`` runs it."""
        settings.SECRET_KEY = PUBLISHED_COMPOSE_SECRET_KEY
        deploy = {m.id for m in run_checks(tags=[Tags.security], include_deployment_checks=True)}
        normal = {m.id for m in run_checks(tags=[Tags.security], include_deployment_checks=False)}
        assert "spwig.security.E001" in deploy
        assert "spwig.security.E001" not in normal


class TestSettingsRefuseEveryKeyWrittenIntoTheRepository:
    """Keys for tests, CI and development are refused too, not only the compose fallback."""

    @pytest.mark.parametrize("index", range(len(OTHER_PUBLISHED_SECRET_KEYS)))
    def test_settings_refuse_ci_and_test_keys(self, tmp_path, index):
        key = OTHER_PUBLISHED_SECRET_KEYS[index]
        assert _start_settings(tmp_path, debug=False, spwig=key) == "refused"

    def test_settings_refuse_the_old_ci_schema_check_key(self, tmp_path):
        assert len(OLD_CI_SCHEMA_KEY) >= MIN_SECRET_KEY_LENGTH
        assert _start_settings(tmp_path, debug=False, spwig=OLD_CI_SCHEMA_KEY) == "refused"

    @pytest.mark.parametrize("index", range(len(PUBLISHED_SECRET_KEY_MARKS)))
    def test_settings_refuse_any_long_key_marked_for_development(self, tmp_path, index):
        key = "x7" * 12 + PUBLISHED_SECRET_KEY_MARKS[index] + "y8" * 12
        assert _start_settings(tmp_path, debug=False, spwig=key) == "refused"

    @pytest.mark.parametrize("source", ["EMAIL_ENCRYPTION_KEY", "key file"])
    def test_settings_refuse_the_published_ci_email_key(self, tmp_path, source):
        published = PUBLISHED_EMAIL_ENCRYPTION_KEYS[0]
        given = (
            {"email": published} if source == "EMAIL_ENCRYPTION_KEY" else {"email_file": published}
        )
        result = _start_settings(tmp_path, debug=False, spwig=GOOD_KEY, **given)
        assert result == "refused email key"

    def test_development_may_still_use_the_published_ci_email_key(self, tmp_path):
        """Tests run with DEBUG on and that key; only a live store must not."""
        email = PUBLISHED_EMAIL_ENCRYPTION_KEYS[0]
        result = _start_settings(tmp_path, debug=True, spwig=GOOD_KEY, email=email)
        assert result == _started_with(GOOD_KEY)

    def test_settings_accept_fresh_random_keys_with_debug_off(self, tmp_path):
        secret_key = secrets.token_urlsafe(50)
        email_key = Fernet.generate_key().decode()
        result = _start_settings(tmp_path, debug=False, spwig=secret_key, email=email_key)
        assert result == _started_with(secret_key)


class TestDeployCheckReportsKeysWrittenIntoTheRepository:
    @pytest.mark.parametrize(
        "key",
        [*OTHER_PUBLISHED_SECRET_KEYS, OLD_CI_SCHEMA_KEY]
        + ["x7" * 12 + mark + "y8" * 12 for mark in PUBLISHED_SECRET_KEY_MARKS],
        ids=lambda key: f"{len(key)}-characters",
    )
    def test_deploy_check_reports_ci_test_and_marked_keys(self, settings, key):
        settings.SECRET_KEY = key
        assert "spwig.security.E001" in {message.id for message in check_secret_key(None)}

    @pytest.mark.parametrize("as_bytes", [False, True], ids=["text", "bytes"])
    def test_deploy_check_reports_the_published_ci_email_key(self, settings, as_bytes):
        published = PUBLISHED_EMAIL_ENCRYPTION_KEYS[0]
        settings.SECRET_KEY = GOOD_KEY
        settings.EMAIL_ENCRYPTION_KEY = published.encode() if as_bytes else published
        assert {message.id for message in check_secret_key(None)} == {"spwig.security.E002"}

    def test_deploy_check_accepts_fresh_random_keys(self, settings):
        settings.SECRET_KEY = secrets.token_urlsafe(50)
        settings.EMAIL_ENCRYPTION_KEY = Fernet.generate_key().decode()
        assert check_secret_key(None) == []
