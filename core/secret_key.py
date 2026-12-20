"""Where the store's SECRET_KEY comes from, and which keys can't be trusted.

Spwig signs links and sessions and encrypts saved passwords with SECRET_KEY. A key that
has been published in this repository protects nothing, so core/settings.py refuses to
start on one with DEBUG off, and ``manage.py check --deploy`` reports it.

Only the standard library is used here: core/settings.py imports this module.
"""

from pathlib import Path

# The Docker entrypoint makes these keys on first start and keeps them here, on a volume.
DEFAULT_SECRET_KEY_FILE = "/opt/shop-platform/secrets/secret_key"
DEFAULT_EMAIL_ENCRYPTION_KEY_FILE = "/opt/shop-platform/secrets/email_encryption_key"

# Before 1.9.2, docker-compose.yml gave the store this key when .env left SPWIG_SECRET_KEY
# empty, so stores installed from source ran on it. ``rotate_secret_key --from-published``
# moves what they encrypted and signed with it to a key of their own.
PUBLISHED_COMPOSE_SECRET_KEY = "changeme-in-production"

# Only used with DEBUG on, when no key is set at all.
INSECURE_DEV_SECRET_KEY = "spwig-insecure-changeme-in-production"

PUBLISHED_SECRET_KEYS = (
    PUBLISHED_COMPOSE_SECRET_KEY,
    INSECURE_DEV_SECRET_KEY,  # also the settings default before 1.9.2
    "your-secret-key-change-in-production",  # .env.example before 1.9.2
)

# Keys for tests, CI and development written into this repository. No store should run on
# them, but nobody needs to move data off them, so they are refused and not rotated.
OTHER_PUBLISHED_SECRET_KEYS = (
    "test-secret-key-for-ci",  # docker-compose.test.yml
    "ci-schema-check-secret-key",  # .github/workflows before 1.9.2
)
# Any key with one of these in it was written for development or CI.
PUBLISHED_SECRET_KEY_MARKS = ("spwig-insecure", "not-for-production")

# The EMAIL_ENCRYPTION_KEY that .github/workflows used before 1.9.2.
PUBLISHED_EMAIL_ENCRYPTION_KEYS = ("wFUuMXZIwn5s2SAAi1hd4b9Jl0cAzyHl8Z7_fNZKeHk=",)

# Spwig's installers have made keys of 32 (deploy/bundle) and 50 characters, so a shorter
# key was typed in by hand. 50 or more is recommended (check --deploy warns below that).
MIN_SECRET_KEY_LENGTH = 32


def read_secret_key_file(path) -> str:
    """Return the key kept in the file at ``path``, or "" when there is no such file."""
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        return ""


def is_published_secret_key(key: str) -> bool:
    """Whether ``key`` is one that Spwig's source code has published."""
    return (
        key in PUBLISHED_SECRET_KEYS
        or key in OTHER_PUBLISHED_SECRET_KEYS
        or any(mark in key for mark in PUBLISHED_SECRET_KEY_MARKS)
    )


def is_published_email_encryption_key(key) -> bool:
    """Whether ``key`` is an EMAIL_ENCRYPTION_KEY that Spwig's source code has published."""
    if isinstance(key, bytes):
        key = key.decode(errors="replace")
    return bool(key) and key.strip() in PUBLISHED_EMAIL_ENCRYPTION_KEYS


def secret_key_problem(key: str) -> str:
    """Say why ``key`` can't protect a live store, or return "" when it can."""
    if not key:
        return "no secret key is set"
    if is_published_secret_key(key):
        return "the secret key is one that is published in Spwig's source code"
    if len(key) < MIN_SECRET_KEY_LENGTH:
        return f"the secret key has only {len(key)} characters"
    return ""
