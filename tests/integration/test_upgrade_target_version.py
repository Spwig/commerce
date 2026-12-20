"""Only a platform version ever reaches the upgrader.

The system upgrade page sent whatever "target_version" the request carried to the
upgrader service, which puts it into a backup file name, the store's .env file
(SPWIG_VERSION=...) and the image tag it pulls; the hotfix API sent its "version",
which the upgrader turns into a folder path. A value with "..", "/" or a line
break could write outside those places or add lines to the .env file.
"""

import json
from unittest.mock import MagicMock

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from management.models import SystemUpgrade
from management.services.upgrade_version import clean_upgrade_target, is_platform_version

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
BAD_VERSIONS = [
    "../../../../tmp/x",
    "1.9.2\nSPWIG_IMAGE=attacker/shop",
    "1.9.2/../../x",
    "latest\n",
    "1.9",
    "v1.9.2",
    "1.9.2 ",
    "١.٩.٢",
]


@pytest.mark.parametrize("version", ["1.9.2", "1.10.0-rc.1", "2.0.0+build.5"])
def test_semver_platform_versions_are_accepted(version):
    assert is_platform_version(version)
    assert clean_upgrade_target(version) == version


@pytest.mark.parametrize("version", BAD_VERSIONS)
def test_anything_else_is_refused(version):
    assert not is_platform_version(version)
    with pytest.raises(ValueError):
        clean_upgrade_target(version)


def test_no_version_means_the_latest_one():
    assert clean_upgrade_target(None) == "latest"
    assert clean_upgrade_target("") == "latest"
    assert clean_upgrade_target("latest") == "latest"


@pytest.fixture
def owner_client(db, site_settings, monkeypatch):
    monkeypatch.setattr(
        "core.license.LicenseManager.is_spwig_hosted", lambda self: False, raising=False
    )
    owner = get_user_model().objects.create_superuser("owner", "owner@test.invalid", "x")
    client = Client()
    client.force_login(owner, backend=MODEL_BACKEND)
    return client


@pytest.fixture
def queued(monkeypatch):
    delay = MagicMock(name="run_upgrade.delay", return_value=MagicMock(id="task-id"))
    monkeypatch.setattr("management.tasks.run_upgrade.delay", delay)
    return delay


@pytest.mark.parametrize("version", BAD_VERSIONS)
def test_the_upgrade_page_refuses_a_version_that_is_not_a_platform_version(
    owner_client, queued, version
):
    response = owner_client.post(
        reverse("admin:management_upgrade_start"),
        data=json.dumps({"target_version": version}),
        content_type="application/json",
        **XHR,
    )

    assert response.status_code == 400
    assert not queued.called
    assert not SystemUpgrade.objects.exists()


def test_the_upgrade_page_queues_a_real_version(owner_client, queued):
    response = owner_client.post(
        reverse("admin:management_upgrade_start"),
        data=json.dumps({"target_version": "1.9.2"}),
        content_type="application/json",
        **XHR,
    )

    assert response.status_code == 200, response.content
    upgrade = SystemUpgrade.objects.get()
    assert upgrade.to_version == "1.9.2"
    assert queued.call_args.args == (upgrade.id, "1.9.2")


@pytest.mark.django_db
def test_the_upgrade_task_never_sends_a_bad_version_to_the_upgrader(monkeypatch):
    from management import tasks

    upgrade = SystemUpgrade.objects.create(from_version="1.9.1", to_version="x", status="pending")
    sent = MagicMock(name="requests")
    monkeypatch.setattr("requests.get", sent)
    monkeypatch.setattr("requests.post", sent)

    result = tasks._run_upgrade(MagicMock(), upgrade.id, "1.9.2\nSPWIG_IMAGE=attacker/shop")

    assert result["success"] is False
    assert not sent.called
    assert SystemUpgrade.objects.get(pk=upgrade.pk).status == "failed"


@pytest.mark.parametrize(
    "payload",
    [
        {"version": "../../../../etc", "hotfix_numbers": [1]},
        {"version": "1.9.2", "hotfix_numbers": ["../x"]},
        {"version": "1.9.2", "hotfix_numbers": "12"},
    ],
)
def test_the_hotfix_api_refuses_a_bad_version_or_number(owner_client, monkeypatch, payload):
    sent = MagicMock(name="requests.post")
    monkeypatch.setattr("requests.post", sent)

    response = owner_client.post(
        reverse("admin:component_updates_platformupdate_apply_hotfix"),
        data=json.dumps(payload),
        content_type="application/json",
        **XHR,
    )

    assert response.status_code == 400
    assert not sent.called
