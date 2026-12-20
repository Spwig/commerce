"""
docker-compose.yml never hands the store a secret key that everyone knows.

Until 1.9.2 it fell back to a key published in this repository when .env left
SPWIG_SECRET_KEY empty, and passed no EMAIL_ENCRYPTION_KEY at all. Now an empty key is
passed through, the web container makes the store's own keys on first start and keeps them
on the secrets volume, and the Celery containers read them from there.
"""

import re
from pathlib import Path, PurePosixPath

import pytest
import yaml

from core.secret_key import (
    DEFAULT_EMAIL_ENCRYPTION_KEY_FILE,
    DEFAULT_SECRET_KEY_FILE,
    PUBLISHED_SECRET_KEYS,
)

ROOT = Path(__file__).resolve().parents[2]
COMPOSE_TEXT = (ROOT / "docker-compose.yml").read_text()
SERVICES = yaml.safe_load(COMPOSE_TEXT)["services"]
SECRETS_DIR = str(PurePosixPath(DEFAULT_SECRET_KEY_FILE).parent)
SECRET_KEY_VARIABLES = ("SPWIG_SECRET_KEY", "DJANGO_SECRET_KEY", "SECRET_KEY")
# ${NAME:-default}, ${NAME-default}, ${NAME:=default} or ${NAME=default}
DEFAULT_VALUE = re.compile(r"\$\{\w+:?[-=]([^}]*)\}")


def _environment(service):
    environment = service.get("environment") or {}
    if isinstance(environment, list):
        environment = dict(
            item.split("=", 1) if "=" in item else (item, None) for item in environment
        )
    return environment


def _mounts(service):
    """(source, target, read_only) for every volume of a service."""
    mounts = []
    for volume in service.get("volumes", []):
        if isinstance(volume, dict):
            mounts.append(
                (volume.get("source"), volume.get("target"), bool(volume.get("read_only")))
            )
            continue
        source, target, *options = volume.split(":")
        mounts.append((source, target, "ro" in ",".join(options).split(",")))
    return mounts


def _is_passed_through(value, name):
    """Whether ``value`` is the host's ``name`` with no value of its own to fall back to."""
    if value is None:  # "- NAME" in list form: taken from the host as it is
        return True
    value = str(value)
    if f"${{{name}" not in value:
        return False  # a value written into the file
    return all(not default for default in DEFAULT_VALUE.findall(value))


# The containers that run Spwig itself, and so need its keys.
APP_SERVICES = sorted(
    name for name, service in SERVICES.items() if "SPWIG_SECRET_KEY" in _environment(service)
)
CELERY_SERVICES = sorted(
    name for name in APP_SERVICES if "celery" in str(SERVICES[name].get("command", ""))
)


def test_the_web_and_celery_containers_are_the_ones_given_the_keys():
    """Guards the tests below against checking nothing."""
    assert "web" in APP_SERVICES
    assert CELERY_SERVICES
    assert set(APP_SERVICES) == {"web", *CELERY_SERVICES}


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_no_service_falls_back_to_a_secret_key(name):
    environment = _environment(SERVICES[name])
    with_a_fallback = {
        variable: environment[variable]
        for variable in SECRET_KEY_VARIABLES
        if variable in environment and not _is_passed_through(environment[variable], variable)
    }
    assert not with_a_fallback


@pytest.mark.parametrize("index", range(len(PUBLISHED_SECRET_KEYS)))
def test_no_published_key_is_written_into_the_compose_file(index):
    assert PUBLISHED_SECRET_KEYS[index] not in COMPOSE_TEXT


@pytest.mark.parametrize("name", APP_SERVICES)
def test_email_encryption_key_is_passed_without_a_fallback(name):
    environment = _environment(SERVICES[name])
    assert "EMAIL_ENCRYPTION_KEY" in environment
    assert _is_passed_through(environment["EMAIL_ENCRYPTION_KEY"], "EMAIL_ENCRYPTION_KEY")


def test_both_keys_are_kept_in_the_same_folder():
    """One volume mounted at one folder holds both keys."""
    assert str(PurePosixPath(DEFAULT_EMAIL_ENCRYPTION_KEY_FILE).parent) == SECRETS_DIR


def test_the_secrets_volume_is_a_named_volume():
    assert "secrets" in yaml.safe_load(COMPOSE_TEXT)["volumes"]


def test_web_keeps_the_keys_on_a_writable_secrets_volume():
    """The web container makes the keys on first start, so it must be able to write them."""
    assert ("secrets", SECRETS_DIR, False) in _mounts(SERVICES["web"])


@pytest.mark.parametrize("name", CELERY_SERVICES)
def test_celery_reads_the_keys_from_the_secrets_volume_read_only(name):
    secrets = [mount for mount in _mounts(SERVICES[name]) if mount[1] == SECRETS_DIR]
    assert secrets == [("secrets", SECRETS_DIR, True)]


def test_only_web_can_write_the_keys():
    writable = sorted(
        name
        for name, service in SERVICES.items()
        for source, target, read_only in _mounts(service)
        if source == "secrets" and not read_only
    )
    assert writable == ["web"]


@pytest.mark.parametrize(
    "variable, default",
    [
        ("SPWIG_SECRET_KEY_FILE", DEFAULT_SECRET_KEY_FILE),
        ("SPWIG_EMAIL_ENCRYPTION_KEY_FILE", DEFAULT_EMAIL_ENCRYPTION_KEY_FILE),
    ],
)
def test_the_entrypoint_keeps_each_key_where_settings_look_for_it(variable, default):
    """The entrypoint writes the key file that core/settings.py reads, at the same path."""
    entrypoint = (ROOT / "docker-entrypoint.sh").read_text()
    paths = re.findall(rf"\$\{{{variable}:-([^}}]+)\}}", entrypoint)
    assert paths == [default]
