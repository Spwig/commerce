"""
``manage.py recount_license_activations``: stored device counts set from the records.

Parallel activations before 1.9.2 could leave a key's stored count above or
below the devices it is really active on. The command sets each count from the
activation records, reports keys active on more devices than they allow
without deactivating any, and never prints a whole licence key.
"""

from io import StringIO

import pytest
from django.core.management import call_command

from catalog.models import LicenseActivation, LicenseKey

pytestmark = [pytest.mark.django_db]


def _key_with_devices(*, max_activations, stored, active=0, inactive=0):
    key = LicenseKey.objects.create(max_activations=max_activations, current_activations=stored)
    for n in range(active):
        LicenseActivation.objects.create(
            license_key=key, device_identifier=f"active-{n}", is_active=True
        )
    for n in range(inactive):
        LicenseActivation.objects.create(
            license_key=key, device_identifier=f"inactive-{n}", is_active=False
        )
    return key


@pytest.fixture
def keys():
    return {
        # Counted too high: no device holds it any more
        "too_high": _key_with_devices(max_activations=3, stored=5, inactive=1),
        # Counted too low: two devices hold it, one more used to
        "too_low": _key_with_devices(max_activations=3, stored=0, active=2, inactive=1),
        # Already right
        "right": _key_with_devices(max_activations=2, stored=1, active=1),
        # Active on more devices than it allows
        "over_limit": _key_with_devices(max_activations=1, stored=1, active=3),
    }


def _run(*args):
    out, err = StringIO(), StringIO()
    call_command("recount_license_activations", *args, stdout=out, stderr=err)
    return out.getvalue() + err.getvalue()


def _state():
    return {
        key.pk: (
            key.current_activations,
            sorted(key.activations.filter(is_active=True).values_list("pk", flat=True)),
        )
        for key in LicenseKey.objects.all()
    }


def _lines_about(output, key):
    return [line for line in output.splitlines() if f"#{key.pk} " in line]


def test_dry_run_changes_nothing(keys):
    before = _state()

    output = _run("--dry-run")

    assert _state() == before
    assert _lines_about(output, keys["too_high"])
    assert _lines_about(output, keys["too_low"])
    assert not _lines_about(output, keys["right"])


def test_stored_counts_are_set_to_the_active_device_records(keys):
    _run()

    expected = {"too_high": 0, "too_low": 2, "right": 1, "over_limit": 3}
    for name, count in expected.items():
        key = keys[name]
        key.refresh_from_db()
        assert key.current_activations == count, name
        assert key.activations.filter(is_active=True).count() == count, name


def test_running_it_again_finds_nothing_to_change(keys):
    _run()
    after_first = _state()

    output = _run()

    assert _state() == after_first
    assert not _lines_about(output, keys["too_high"])
    assert not _lines_about(output, keys["too_low"])


@pytest.mark.parametrize("args", [(), ("--dry-run",)])
def test_keys_over_their_limit_are_listed_and_keep_all_their_devices(keys, args):
    over = keys["over_limit"]
    devices_before = set(over.activations.filter(is_active=True).values_list("pk", flat=True))

    output = _run(*args)

    assert any("allowed" in line for line in _lines_about(output, over))
    for name in ("too_high", "too_low", "right"):
        assert not any("allowed" in line for line in _lines_about(output, keys[name])), name
    assert set(over.activations.filter(is_active=True).values_list("pk", flat=True)) == (
        devices_before
    )
    assert len(devices_before) == 3


@pytest.mark.parametrize("args", [(), ("--dry-run",)])
def test_the_output_never_contains_a_whole_licence_key(keys, args):
    output = _run(*args)

    assert output  # it does report something
    for key in LicenseKey.objects.all():
        assert key.key not in output
        # Nor enough of it to matter: only the last four characters identify it
        assert key.key[:-4] not in output
