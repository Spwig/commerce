"""Replacing an exposed signing key survives being stopped half way, and two runs at once.

A component signing key found in the media folder may have been downloaded, so it
is replaced (design.component_signer.rotate_exposed_key): the old pair is retired
as ``*.exposed-<time>``, a new pair is made, and every approved component whose
package still matches its old signature is signed again. Each start runs this, and
several containers may start together.

Whatever stopped a run (a full disk, a database error, the container being
stopped), the next run must finish the job: every approved component verifies
with the key the store now has, the exposed key never comes back, and a package
that was changed is never signed by the new key.
"""

import re
import threading
from datetime import timedelta
from pathlib import Path

import pytest
from django.core.files.base import ContentFile
from django.db import connections
from django.utils import timezone

import design.component_signer as signing
from design.models import ComponentStore

pytestmark = [pytest.mark.integration]

EXPOSED = re.compile(r"^(private|public)_key\.pem\.exposed-\d{14}$")


@pytest.fixture
def keys(settings, tmp_path):
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    signing._signer_instance = None
    yield tmp_path / "signing"
    signing._signer_instance = None


def _component(name, review_status="approved"):
    component = ComponentStore.objects.create(
        component_type=name,
        display_name=name.replace("_", " ").title(),
        version="1.0.0",
        author="Spwig",
        description="",
        review_status=review_status,
        render_mode="server",
    )
    component.package_file.save(f"{name}.zip", ContentFile(f"package {name}".encode()), save=True)
    return component


def _exposed_store(keys, names=("hero_banner", "footer", "header"), pending=()):
    """Keys that were found in the media folder (moved out and marked, as on any use),
    and approved components signed with them. Returns (components, old private key)."""
    signer = signing.ComponentSigner(create_keys=True)
    components = []
    for name in (*names, *pending):
        component = _component(name, "pending" if name in pending else "approved")
        ok, message = signer.sign_component(component)
        assert ok, message
        component.save()
        components.append(component)
    signing.write_key_file(keys / signing.EXPOSED_MARKER, b"", 0o600)
    signing._signer_instance = None
    return components, (keys / signing.PRIVATE_KEY_NAME).read_bytes()


def _verifies(component):
    """Whether the component checks out against the key the store has now."""
    signing._signer_instance = None  # as a fresh process would
    component.refresh_from_db()
    return component.verify_integrity()[0]


def _retired(keys):
    return sorted(p.name for p in keys.iterdir() if EXPOSED.match(p.name))


def _later(monkeypatch, minutes):
    """The next start, some minutes on."""
    moment = timezone.now() + timedelta(minutes=minutes)
    monkeypatch.setattr(signing.timezone, "now", lambda: moment)


def _assert_finished(keys, components, old_key):
    assert all(_verifies(c) for c in components)
    assert (keys / signing.PRIVATE_KEY_NAME).read_bytes() != old_key
    assert not (keys / signing.EXPOSED_MARKER).exists()
    retired = _retired(keys)
    assert len(retired) == 2  # one pair, retired once
    assert (keys / retired[0]).read_bytes() == old_key


# ---------------------------------------------------------------------------
# Stopped half way, then run again
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_a_run_stopped_right_after_retiring_the_key_is_finished_by_the_next(keys, monkeypatch):
    components, old_key = _exposed_store(keys)
    real_write = signing.write_key_file

    def full_disk_once_the_keys_are_retired(path, data, mode):
        # The run records its time first ("retiring <time>"), then moves the keys:
        # the disk fills up when it goes to say they are retired.
        if Path(path).name == signing.EXPOSED_MARKER and data.startswith(b"retired"):
            raise OSError(28, "No space left on device")
        return real_write(path, data, mode)

    monkeypatch.setattr(signing, "write_key_file", full_disk_once_the_keys_are_retired)
    with pytest.raises(OSError):
        signing.rotate_exposed_key()
    assert not (keys / signing.PRIVATE_KEY_NAME).exists()  # the old key is retired
    monkeypatch.setattr(signing, "write_key_file", real_write)
    _later(monkeypatch, minutes=5)

    signing.rotate_exposed_key()

    _assert_finished(keys, components, old_key)


@pytest.mark.django_db
def test_a_run_stopped_before_moving_the_keys_finishes_under_the_time_it_recorded(
    keys, monkeypatch
):
    components, old_key = _exposed_store(keys)
    signing.write_key_file(keys / signing.EXPOSED_MARKER, b"retiring 20261201000000\n", 0o600)
    _later(monkeypatch, minutes=5)

    signing.rotate_exposed_key()

    _assert_finished(keys, components, old_key)
    assert _retired(keys) == [
        "private_key.pem.exposed-20261201000000",
        "public_key.pem.exposed-20261201000000",
    ]


@pytest.mark.django_db
def test_a_run_that_retired_the_keys_without_recording_when_is_finished_by_the_next(
    keys, monkeypatch
):
    """As a run from before the time was recorded first could leave it."""
    components, old_key = _exposed_store(keys)
    for name in (signing.PRIVATE_KEY_NAME, signing.PUBLIC_KEY_NAME):
        (keys / name).rename(keys / f"{name}.exposed-20261201000000")
    _later(monkeypatch, minutes=5)

    signing.rotate_exposed_key()

    _assert_finished(keys, components, old_key)


@pytest.mark.django_db
def test_while_the_old_key_cant_be_read_no_component_is_given_up(keys, monkeypatch):
    components, old_key = _exposed_store(keys)
    signatures = {c.pk: c.signature for c in components}
    (keys / signing.PRIVATE_KEY_NAME).rename(keys / "private_key.pem.exposed-20261201000000")
    (keys / signing.PUBLIC_KEY_NAME).unlink()
    (keys / "private_key.pem.exposed-20261201000000").write_bytes(b"not a key")
    _later(monkeypatch, minutes=5)

    lines = " ".join(signing.rotate_exposed_key())

    assert "could not be checked against the old key" in lines
    assert "left" not in lines
    assert (keys / signing.EXPOSED_MARKER).exists()  # the next start tries again
    for component in components:
        component.refresh_from_db()
        assert component.signature == signatures[component.pk]


@pytest.mark.django_db
def test_a_run_stopped_while_re_signing_is_finished_by_the_next(keys, monkeypatch):
    components, old_key = _exposed_store(keys)
    real_save = ComponentStore.save
    saves = []

    def database_goes_away(self, *args, **kwargs):
        saves.append(self.pk)
        if len(saves) == 2:
            raise ConnectionError("the database went away")
        return real_save(self, *args, **kwargs)

    monkeypatch.setattr(ComponentStore, "save", database_goes_away)
    with pytest.raises(ConnectionError):
        signing.rotate_exposed_key()
    monkeypatch.setattr(ComponentStore, "save", real_save)
    new_key = (keys / signing.PRIVATE_KEY_NAME).read_bytes()
    first = ComponentStore.objects.get(pk=saves[0])
    first_signature = first.signature
    assert (keys / signing.EXPOSED_MARKER).exists()
    _later(monkeypatch, minutes=5)

    lines = signing.rotate_exposed_key()

    _assert_finished(keys, components, old_key)
    assert (keys / signing.PRIVATE_KEY_NAME).read_bytes() == new_key  # not replaced again
    first.refresh_from_db()
    assert first.signature == first_signature  # already done: left as it was
    assert "re-signed 2 approved components" in " ".join(lines)


@pytest.mark.django_db
def test_a_run_that_cannot_write_the_new_key_is_finished_by_the_next(keys, monkeypatch):
    components, old_key = _exposed_store(keys)
    real_generate = signing.ComponentSigner.generate_keypair

    def full_disk(self):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(signing.ComponentSigner, "generate_keypair", full_disk)
    lines = signing.rotate_exposed_key()
    assert "could not be re-signed" in " ".join(lines)
    assert (keys / signing.EXPOSED_MARKER).exists()
    assert not (keys / signing.PRIVATE_KEY_NAME).exists()
    monkeypatch.setattr(signing.ComponentSigner, "generate_keypair", real_generate)
    _later(monkeypatch, minutes=5)

    signing.rotate_exposed_key()

    _assert_finished(keys, components, old_key)


@pytest.mark.django_db
def test_a_finished_rotation_is_not_repeated(keys, monkeypatch):
    components, old_key = _exposed_store(keys)
    signing.rotate_exposed_key()
    new_key = (keys / signing.PRIVATE_KEY_NAME).read_bytes()
    _later(monkeypatch, minutes=5)

    assert signing.rotate_exposed_key() == []

    assert (keys / signing.PRIVATE_KEY_NAME).read_bytes() == new_key
    _assert_finished(keys, components, old_key)


# ---------------------------------------------------------------------------
# Changed packages and components that aren't approved
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_only_untouched_approved_packages_are_signed_with_the_new_key(keys):
    components, _old = _exposed_store(
        keys, names=("hero_banner", "footer", "header"), pending=("draft_widget",)
    )
    good, changed, forged, draft = components
    Path(changed.package_file.path).write_bytes(b"a different package")
    forged_signature = "00" * 256
    ComponentStore.objects.filter(pk=forged.pk).update(signature=forged_signature)
    draft_signature = draft.signature

    lines = " ".join(signing.rotate_exposed_key())

    assert _verifies(good)
    for component in (changed, forged):
        assert not _verifies(component)
        assert f"left {component.component_type} unsigned" in lines
    forged.refresh_from_db()
    assert forged.signature == forged_signature  # never signed by the new key
    draft.refresh_from_db()
    assert draft.signature == draft_signature  # only approved components are signed again
    assert not (keys / signing.EXPOSED_MARKER).exists()  # nothing left to retry


# ---------------------------------------------------------------------------
# Two runs at once (two containers starting together)
# ---------------------------------------------------------------------------


@pytest.mark.django_db(transaction=True)
def test_two_runs_started_together_replace_the_key_once(keys, monkeypatch):
    components, old_key = _exposed_store(keys, names=("hero_banner", "footer"))
    real_generate = signing.ComponentSigner.generate_keypair

    def slow_generate(self):
        import time

        time.sleep(0.5)  # the first run holds the lock a while
        return real_generate(self)

    monkeypatch.setattr(signing.ComponentSigner, "generate_keypair", slow_generate)
    start = threading.Barrier(2)
    results, errors = [], []

    def run():
        try:
            start.wait()
            results.append(signing.rotate_exposed_key())
        except Exception as exc:  # reported below
            errors.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)

    assert errors == []
    assert sorted(len(lines) for lines in results) == [0, 3]  # one did it, one found it done
    _assert_finished(keys, components, old_key)
