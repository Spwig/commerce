"""
The Docker entrypoint makes a store's keys once, keeps them, and moves data to them safely.

docker-entrypoint.sh makes the secret key and the email encryption key on first start when
.env sets neither, keeps them on the secrets volume, and runs ``rotate_secret_key
--from-published`` and ``encrypt_plaintext_secrets`` with each new key before keeping it.
A store given its own key in .env still has its data moved off the published key, once.

The whole entrypoint needs a database and a real container, so these tests run only its
key block: the lines from ``SECRET_KEY_FILE=...`` up to ``# Run migrations``. It runs in
bash with ``set -e``, as in the entrypoint, with a temporary folder as the secrets volume
and stubs on PATH for:

- ``python``: ``python -c`` runs for real (it makes the keys), or prints nothing when a test
  says the key could not be made; ``python manage.py <command>`` only records the call, and
  which key it was given, takes as long and exits with the status a test asks;
- ``df``: says whether the folder is on a volume (FAKE_VOLUME);
- ``sleep``: records that Celery waited, and can make the web container's keys appear.

If the block's first or last line changes, ``_key_block`` fails and says so.
"""

import hashlib
import json
import os
import stat
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from core.secret_key import secret_key_problem

ROOT = Path(__file__).resolve().parents[2]
BLOCK_START = 'SECRET_KEY_FILE="${SPWIG_SECRET_KEY_FILE:-'
BLOCK_END = "# Run migrations (web server only"
DONE = "KEY BLOCK DONE"

# Made up for these tests: long enough, and not published anywhere else.
ENV_SECRET_KEY = "entrypoint-test-key-" + "q1w2e3r4t5" * 5
ROTATE = "rotate_secret_key"
ENCRYPT = "encrypt_plaintext_secrets"

PYTHON_STUB = textwrap.dedent(
    """\
    #!{python}
    import hashlib, json, os, sys, time

    args = sys.argv[1:]
    if args[:1] == ["-c"]:
        if os.environ.get("FAKE_EMPTY_KEY") == "1":
            sys.exit(0)  # as if the key could not be made: prints nothing
        os.execv({python!r}, [{python!r}, *args])
    if args[:1] != ["manage.py"] or len(args) < 2:
        sys.exit("unexpected python call: %r" % (args,))
    command = args[1]
    variable = {{
        "rotate_secret_key": "SPWIG_SECRET_KEY_FILE",
        "encrypt_plaintext_secrets": "SPWIG_EMAIL_ENCRYPTION_KEY_FILE",
    }}.get(command)
    if variable is None:
        sys.exit("unexpected manage.py command: %r" % (command,))
    path = os.environ.get(variable, "")
    key = open(path).read().strip() if path and os.path.isfile(path) else ""
    with open(os.environ["CALLS_LOG"], "a") as log:
        log.write(json.dumps({{
            "command": command,
            "args": args[2:],
            "key_file": path,
            "key_sha": hashlib.sha256(key.encode()).hexdigest() if key else "",
        }}) + "\\n")
    time.sleep(float(os.environ.get("FAKE_MANAGE_SECONDS", "0")))
    sys.exit(int(os.environ.get("FAKE_EXIT_" + command, "0")))
    """
)

DF_STUB = textwrap.dedent(
    """\
    #!/bin/sh
    echo "Mounted on"
    if [ "$FAKE_VOLUME" = 1 ]; then echo /fake-secrets-volume; else echo /; fi
    """
)

SLEEP_STUB = textwrap.dedent(
    """\
    #!/bin/sh
    echo slept >> "$SLEEP_LOG"
    if [ "$KEYS_APPEAR_WHILE_WAITING" = 1 ]; then
        echo made-by-web-secret-key > "$SPWIG_SECRET_KEY_FILE"
        echo made-by-web-email-key > "$SPWIG_EMAIL_ENCRYPTION_KEY_FILE"
    fi
    """
)


def _key_block():
    text = (ROOT / "docker-entrypoint.sh").read_text()
    assert text.count(BLOCK_START) == 1, "the key block no longer starts with SECRET_KEY_FILE="
    assert text.count(BLOCK_END) == 1, "the key block no longer ends at '# Run migrations'"
    start = text.index(BLOCK_START)
    end = text.index(BLOCK_END)
    assert start < end
    return text[start:end]


def _sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class Store:
    """A temporary secrets volume, and the entrypoint's key block to start against it."""

    def __init__(self, tmp_path):
        self.secrets = tmp_path / "secrets"
        self.secret_key_file = self.secrets / "secret_key"
        self.email_key_file = self.secrets / "email_encryption_key"
        self.published_rotated = self.secrets / ".published_rotated"
        self.calls_log = tmp_path / "calls.log"
        self.sleep_log = tmp_path / "sleep.log"
        self.block = tmp_path / "key_block.sh"
        self.block.write_text(_key_block())
        self.bin = tmp_path / "bin"
        self.bin.mkdir()
        for name, body in {
            "python": PYTHON_STUB.format(python=sys.executable),
            "df": DF_STUB,
            "sleep": SLEEP_STUB,
        }.items():
            (self.bin / name).write_text(body)
            (self.bin / name).chmod(0o755)

    def _environment(self, *, celery, volume, env, fail, keys_appear):
        environment = {
            key: value
            for key, value in os.environ.items()
            if key not in {"SPWIG_SECRET_KEY", "DJANGO_SECRET_KEY", "EMAIL_ENCRYPTION_KEY"}
        }
        environment.update(
            {
                "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
                "IS_CELERY": "true" if celery else "false",
                "SPWIG_SECRET_KEY_FILE": str(self.secret_key_file),
                "SPWIG_EMAIL_ENCRYPTION_KEY_FILE": str(self.email_key_file),
                "CALLS_LOG": str(self.calls_log),
                "SLEEP_LOG": str(self.sleep_log),
                "FAKE_VOLUME": "1" if volume else "0",
                "KEYS_APPEAR_WHILE_WAITING": "1" if keys_appear else "0",
                **{f"FAKE_EXIT_{command}": "1" for command in fail},
                **(env or {}),
            }
        )
        return environment

    def _command(self, after):
        """The key block, as the entrypoint runs it, then ``after`` (shell) if given."""
        return ["bash", "-c", f'set -e\n. "{self.block}"\necho "{DONE}"\n{after}']

    def _read_calls(self):
        return [json.loads(line) for line in self.calls_log.read_text().splitlines()]

    def start(self, *, celery=False, volume=True, env=None, fail=(), keys_appear=False, after=""):
        """Run the key block once, as a fresh container start, and return the result."""
        self.calls_log.write_text("")
        result = subprocess.run(
            self._command(after),
            env=self._environment(
                celery=celery, volume=volume, env=env, fail=fail, keys_appear=keys_appear
            ),
            capture_output=True,
            text=True,
            timeout=120,
        )
        result.calls = self._read_calls()
        return result

    def start_together(self, count, *, env=None):
        """Start ``count`` web containers at once; return their outputs and all calls."""
        self.calls_log.write_text("")
        environment = self._environment(
            celery=False, volume=True, env=env, fail=(), keys_appear=False
        )
        starts = [
            subprocess.Popen(
                self._command(""),
                env=environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            for _ in range(count)
        ]
        outputs = [start.communicate(timeout=120)[0] for start in starts]
        codes = [start.returncode for start in starts]
        return codes, outputs, self._read_calls()

    def calls(self, result, command):
        return [call for call in result.calls if call["command"] == command]


def _finished(result):
    return result.returncode == 0 and DONE in result.stdout


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path)


# =============================================================================
# The web container makes the keys on first start
# =============================================================================


def test_first_start_makes_both_keys_readable_only_by_the_store(store):
    result = store.start()

    assert _finished(result), result.stdout + result.stderr
    secret_key = store.secret_key_file.read_text().strip()
    email_key = store.email_key_file.read_text().strip()
    assert secret_key_problem(secret_key) == ""
    Fernet(email_key)  # a valid key, or this raises
    # Root writes the keys; the store reads them through its group (spwig, in the image).
    for key_file in (store.secret_key_file, store.email_key_file):
        assert stat.S_IMODE(key_file.stat().st_mode) == 0o640, key_file.name
    assert stat.S_IMODE(store.secrets.stat().st_mode) == 0o750
    if os.geteuid() == 0 and _spwig_gid() is not None:
        for path in (store.secrets, store.secret_key_file, store.email_key_file):
            assert (path.stat().st_uid, path.stat().st_gid) == (0, _spwig_gid()), path.name
    assert sorted(path.name for path in store.secrets.iterdir()) == [
        ".lock",
        ".published_rotated",
        "email_encryption_key",
        "secret_key",
    ]


def _spwig_gid():
    import grp

    try:
        return grp.getgrnam("spwig").gr_gid
    except KeyError:
        return None


def test_first_start_moves_data_to_each_new_key_before_keeping_it(store):
    result = store.start()

    assert _finished(result), result.stdout + result.stderr
    [rotate] = store.calls(result, ROTATE)
    [encrypt] = store.calls(result, ENCRYPT)
    assert rotate["args"] == ["--from-published", "--resign"]
    # Run against the pending key, which is kept only after the command succeeded.
    assert rotate["key_file"] == f"{store.secret_key_file}.new"
    assert rotate["key_sha"] == _sha(store.secret_key_file.read_text().strip())
    assert encrypt["key_file"] == f"{store.email_key_file}.new"
    assert encrypt["key_sha"] == _sha(store.email_key_file.read_text().strip())


def test_a_restart_keeps_the_keys_and_runs_nothing_again(store):
    assert _finished(store.start())
    secret_key = store.secret_key_file.read_text()
    email_key = store.email_key_file.read_text()

    result = store.start()

    assert _finished(result), result.stdout + result.stderr
    assert result.calls == []
    assert store.secret_key_file.read_text() == secret_key
    assert store.email_key_file.read_text() == email_key


def test_a_failed_rotation_keeps_the_pending_key_and_the_next_start_uses_it(store):
    pending = Path(f"{store.secret_key_file}.new")

    failed = store.start(fail=[ROTATE])

    assert failed.returncode != 0
    assert DONE not in failed.stdout
    assert not store.secret_key_file.exists()
    assert not store.published_rotated.exists()
    pending_key = pending.read_text().strip()
    [first_try] = store.calls(failed, ROTATE)
    assert first_try["key_sha"] == _sha(pending_key)

    retried = store.start()

    assert _finished(retried), retried.stdout + retried.stderr
    [second_try] = store.calls(retried, ROTATE)
    assert second_try["key_sha"] == _sha(pending_key)  # the same key, never a second one
    assert store.secret_key_file.read_text().strip() == pending_key
    assert not pending.exists()
    assert store.published_rotated.exists()


def test_a_failed_email_encryption_keeps_the_pending_email_key(store):
    failed = store.start(fail=[ENCRYPT])

    assert failed.returncode != 0
    assert not store.email_key_file.exists()
    pending_key = Path(f"{store.email_key_file}.new").read_text().strip()

    retried = store.start()

    assert _finished(retried), retried.stdout + retried.stderr
    [second_try] = store.calls(retried, ENCRYPT)
    assert second_try["key_sha"] == _sha(pending_key)
    assert store.email_key_file.read_text().strip() == pending_key


# =============================================================================
# Celery
# =============================================================================


def test_celery_waits_for_the_web_container_to_make_the_keys(store):
    result = store.start(celery=True, keys_appear=True)

    assert _finished(result), result.stdout + result.stderr
    assert store.sleep_log.read_text().count("slept") >= 1
    assert result.calls == []
    # Celery made no key of its own: these are the ones "the web container" wrote.
    assert store.secret_key_file.read_text().strip() == "made-by-web-secret-key"
    assert store.email_key_file.read_text().strip() == "made-by-web-email-key"
    assert not Path(f"{store.secret_key_file}.new").exists()


def test_celery_does_not_wait_once_the_keys_exist(store):
    assert _finished(store.start())

    result = store.start(celery=True)

    assert _finished(result), result.stdout + result.stderr
    assert not store.sleep_log.exists()
    assert result.calls == []


def test_celery_stops_with_an_error_when_no_key_ever_appears(store):
    result = store.start(celery=True)

    assert result.returncode != 0
    assert DONE not in result.stdout
    assert result.calls == []
    assert not store.secret_key_file.exists()


def test_celery_never_runs_the_rotation_with_a_key_from_the_environment(store):
    result = store.start(
        celery=True,
        env={
            "SPWIG_SECRET_KEY": ENV_SECRET_KEY,
            "EMAIL_ENCRYPTION_KEY": Fernet.generate_key().decode(),
        },
    )

    assert _finished(result), result.stdout + result.stderr
    assert result.calls == []
    assert not store.published_rotated.exists()


# =============================================================================
# A key from .env
# =============================================================================


@pytest.mark.parametrize("variable", ["SPWIG_SECRET_KEY", "DJANGO_SECRET_KEY"])
def test_a_key_from_the_environment_moves_data_off_the_published_key_once(store, variable):
    first = store.start(env={variable: ENV_SECRET_KEY})

    assert _finished(first), first.stdout + first.stderr
    [rotate] = store.calls(first, ROTATE)
    assert rotate["args"] == ["--from-published", "--resign"]
    assert store.published_rotated.exists()
    assert not store.secret_key_file.exists()  # the store uses the key from .env

    again = store.start(env={variable: ENV_SECRET_KEY})

    assert _finished(again), again.stdout + again.stderr
    assert store.calls(again, ROTATE) == []


def test_a_failed_rotation_with_a_key_from_the_environment_warns_and_is_retried(store):
    failed = store.start(env={"SPWIG_SECRET_KEY": ENV_SECRET_KEY}, fail=[ROTATE])

    assert _finished(failed), failed.stdout + failed.stderr  # the store still starts
    assert len(store.calls(failed, ROTATE)) == 1
    assert "WARNING" in failed.stdout
    assert "rotate_secret_key --from-published" in failed.stdout
    assert not store.published_rotated.exists()

    retried = store.start(env={"SPWIG_SECRET_KEY": ENV_SECRET_KEY})

    assert _finished(retried), retried.stdout + retried.stderr
    assert len(store.calls(retried, ROTATE)) == 1
    assert store.published_rotated.exists()


def test_a_key_the_entrypoint_made_is_never_rotated_again_once_env_has_a_key(store):
    """The made key's own first start already moved the data off the published key."""
    assert _finished(store.start())
    assert store.published_rotated.exists()

    result = store.start(env={"SPWIG_SECRET_KEY": ENV_SECRET_KEY})

    assert _finished(result), result.stdout + result.stderr
    assert store.calls(result, ROTATE) == []


def test_a_key_from_the_environment_that_differs_from_the_kept_one_is_warned_about(store):
    assert _finished(store.start())

    result = store.start(env={"SPWIG_SECRET_KEY": ENV_SECRET_KEY})

    assert _finished(result)
    assert "WARNING: SPWIG_SECRET_KEY is not the key this store made" in result.stdout


# =============================================================================
# No secrets volume (installer and hosted images)
# =============================================================================


def test_without_a_volume_a_key_from_the_environment_runs_nothing(store):
    result = store.start(
        volume=False,
        env={
            "SPWIG_SECRET_KEY": ENV_SECRET_KEY,
            "EMAIL_ENCRYPTION_KEY": Fernet.generate_key().decode(),
        },
    )

    assert _finished(result), result.stdout + result.stderr
    assert result.calls == []
    assert not store.published_rotated.exists()
    assert not store.secret_key_file.exists()
    assert not store.email_key_file.exists()


def test_without_a_volume_or_a_key_the_store_does_not_start(store):
    result = store.start(volume=False)

    assert result.returncode != 0
    assert DONE not in result.stdout
    assert result.calls == []
    assert not store.secret_key_file.exists()
    assert not Path(f"{store.secret_key_file}.new").exists()


def test_without_a_volume_a_missing_email_key_is_only_warned_about(store):
    result = store.start(volume=False, env={"SPWIG_SECRET_KEY": ENV_SECRET_KEY})

    assert _finished(result), result.stdout + result.stderr
    assert result.calls == []
    assert "no EMAIL_ENCRYPTION_KEY" in result.stdout
    assert not store.email_key_file.exists()


# =============================================================================
# Ownership, locking and never replacing a key
# =============================================================================


def test_keys_belong_to_root_and_are_readable_by_the_store_group(store):
    """Root writes the keys; the store reads them as group spwig; nobody else reads them."""
    if os.geteuid() != 0 or _spwig_gid() is None:
        pytest.skip("needs root and a spwig group, as in the Spwig image")

    result = store.start()

    assert _finished(result), result.stdout + result.stderr
    assert (store.secrets.stat().st_uid, store.secrets.stat().st_gid) == (0, _spwig_gid())
    assert stat.S_IMODE(store.secrets.stat().st_mode) == 0o750
    for key_file in (store.secret_key_file, store.email_key_file):
        assert (key_file.stat().st_uid, key_file.stat().st_gid) == (0, _spwig_gid())
        assert stat.S_IMODE(key_file.stat().st_mode) == 0o640, key_file.name


def test_a_key_kept_by_an_earlier_version_gets_the_same_owner_and_mode(store):
    store.secrets.mkdir()
    store.secret_key_file.write_text(ENV_SECRET_KEY + "\n")
    store.secret_key_file.chmod(0o644)

    result = store.start()

    assert _finished(result), result.stdout + result.stderr
    assert store.secret_key_file.read_text().strip() == ENV_SECRET_KEY
    assert stat.S_IMODE(store.secret_key_file.stat().st_mode) == 0o640
    assert stat.S_IMODE(store.secrets.stat().st_mode) == 0o750


def test_two_web_starts_at_once_make_each_key_and_move_data_once(store):
    # Each manage.py step takes a second, so the second start arrives while the first works.
    codes, outputs, calls = store.start_together(2, env={"FAKE_MANAGE_SECONDS": "1"})

    assert codes == [0, 0], outputs
    assert all(DONE in output for output in outputs)
    assert [call["command"] for call in calls].count(ROTATE) == 1
    assert [call["command"] for call in calls].count(ENCRYPT) == 1
    assert sum("Making this store's" in output for output in outputs) == 1
    assert store.secret_key_file.read_text().strip()
    assert store.email_key_file.read_text().strip()
    assert not list(store.secrets.glob("*.new"))


def test_two_web_starts_at_once_with_a_key_from_the_environment_rotate_once(store):
    codes, outputs, calls = store.start_together(
        2, env={"SPWIG_SECRET_KEY": ENV_SECRET_KEY, "FAKE_MANAGE_SECONDS": "1"}
    )

    assert codes == [0, 0], outputs
    assert [call["command"] for call in calls].count(ROTATE) == 1
    assert store.published_rotated.exists()


def _keep_key(store, *, pending, kept):
    """Run the entrypoint's keep_key on two files, after a key block that does nothing."""
    store.secrets.mkdir(exist_ok=True)
    pending_file = store.secrets / "some_key.new"
    kept_file = store.secrets / "some_key"
    pending_file.write_text(pending)
    if kept is not None:
        kept_file.write_text(kept)
    result = store.start(
        volume=False,  # with keys in the environment and no volume, the block does nothing
        env={
            "SPWIG_SECRET_KEY": ENV_SECRET_KEY,
            "EMAIL_ENCRYPTION_KEY": Fernet.generate_key().decode(),
        },
        after=f'keep_key "{pending_file}" "{kept_file}"\necho KEPT',
    )
    assert DONE in result.stdout, result.stdout + result.stderr
    return result, pending_file, kept_file


def test_keep_key_names_a_new_key(store):
    result, pending_file, kept_file = _keep_key(store, pending="new-key\n", kept=None)

    assert "KEPT" in result.stdout
    assert kept_file.read_text() == "new-key\n"
    assert not pending_file.exists()


def test_keep_key_accepts_the_same_key_already_kept(store):
    result, pending_file, kept_file = _keep_key(store, pending="same-key\n", kept="same-key\n")

    assert "KEPT" in result.stdout
    assert kept_file.read_text() == "same-key\n"
    assert not pending_file.exists()


def test_keep_key_never_replaces_a_different_key(store):
    result, pending_file, kept_file = _keep_key(store, pending="new-key\n", kept="kept-key\n")

    assert result.returncode != 0
    assert "KEPT" not in result.stdout
    assert "already holds a different key" in result.stdout
    assert kept_file.read_text() == "kept-key\n"
    assert pending_file.read_text() == "new-key\n"  # left for someone to look at


# =============================================================================
# Symbolic links and leftovers in the secrets volume
# =============================================================================


def test_a_symlinked_lock_file_is_never_followed(store, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "created-through-the-link"
    store.secrets.mkdir()
    (store.secrets / ".lock").symlink_to(target)

    result = store.start()

    assert _finished(result), result.stdout + result.stderr
    assert not target.exists()
    assert not (store.secrets / ".lock").is_symlink()


@pytest.mark.parametrize("name", ["secret_key", "email_encryption_key"])
def test_a_symlinked_key_file_is_never_written_through(store, tmp_path, name):
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "created-through-the-link"
    store.secrets.mkdir()
    (store.secrets / name).symlink_to(target)

    result = store.start()

    assert _finished(result), result.stdout + result.stderr
    assert not target.exists()
    key_file = store.secrets / name
    assert not key_file.is_symlink()
    assert key_file.read_text().strip()


@pytest.mark.parametrize("name", ["secret_key", "email_encryption_key"])
def test_the_mode_of_a_file_a_key_symlink_points_at_is_never_changed(store, tmp_path, name):
    target = tmp_path / "outside-file"
    target.write_text("not a key the entrypoint made\n")
    target.chmod(0o604)
    store.secrets.mkdir()
    (store.secrets / name).symlink_to(target)

    store.start()

    assert stat.S_IMODE(target.stat().st_mode) == 0o604
    assert target.read_text() == "not a key the entrypoint made\n"


@pytest.mark.parametrize("name", ["secret_key", "email_encryption_key"])
@pytest.mark.parametrize("leftover", ["key", "pending key"])
def test_empty_files_left_by_a_crash_are_cleaned_up(store, name, leftover):
    store.secrets.mkdir()
    empty = store.secrets / (name if leftover == "key" else f"{name}.new")
    empty.write_text("")

    result = store.start()

    assert _finished(result), result.stdout + result.stderr
    key = (store.secrets / name).read_text().strip()
    assert key
    assert not (store.secrets / f"{name}.new").exists()
    command = ROTATE if name == "secret_key" else ENCRYPT
    [call] = store.calls(result, command)
    assert call["key_sha"] == _sha(key)  # run with the real key, never an empty one


def test_a_key_that_could_not_be_made_never_reaches_manage_py(store):
    result = store.start(env={"FAKE_EMPTY_KEY": "1"})

    assert result.returncode != 0
    assert DONE not in result.stdout
    assert result.calls == []
    assert sorted(path.name for path in store.secrets.iterdir()) == [".lock"]


# =============================================================================
# --resign: only on the first move off the published key
# =============================================================================


def test_only_the_first_move_off_the_published_key_re_signs(store):
    starts = [
        store.start(),  # makes the key, and moves the data
        store.start(),
        store.start(env={"SPWIG_SECRET_KEY": ENV_SECRET_KEY}),
        store.start(),
    ]

    assert all(_finished(start) for start in starts)
    rotations = [store.calls(start, ROTATE) for start in starts]
    assert rotations[0][0]["args"] == ["--from-published", "--resign"]
    assert [len(calls) for calls in rotations] == [1, 0, 0, 0]


def test_a_retried_first_move_still_re_signs_and_later_starts_do_not_rotate(store):
    env = {"SPWIG_SECRET_KEY": ENV_SECRET_KEY}
    starts = [store.start(env=env, fail=[ROTATE]), store.start(env=env), store.start(env=env)]

    assert all(_finished(start) for start in starts)
    rotations = [store.calls(start, ROTATE) for start in starts]
    assert [len(calls) for calls in rotations] == [1, 1, 0]
    assert all(calls[0]["args"] == ["--from-published", "--resign"] for calls in rotations[:2])
