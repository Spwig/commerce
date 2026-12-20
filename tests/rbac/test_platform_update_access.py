"""
Platform updates are for the owner and for "System & Updates: Full".

Update records are never edited, so no role holds a "change" permission on them and
the buttons that start, cancel, schedule or undo an update ask for full access to the
"system" category instead. View access sees the state of an update.

Where updates come from is the owner's decision alone: whoever sets the address of the
update server decides what code the store runs.

Nothing here reaches an update server or the upgrader: the calls are recorded.
"""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.urls import reverse

from component_updates.admin import PlatformUpdateAdmin
from component_updates.models import PlatformUpdate, UpdateServerConfig
from staff_roles.categories import PERMISSION_CATEGORIES
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


@pytest.fixture
def updates(settings, monkeypatch, no_background_work):
    """An update is available and another one is downloading."""
    # "start" reads what the last check found from the cache. Use a private one, the
    # real one is shared.
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "platform-update-access",
        }
    }
    cache.clear()
    cache.set("platform_update_available", {"update_available": True, "latest_version": "9.9.9"})

    upgrader = MagicMock(name="requests.post")
    upgrader.return_value.json.return_value = {"success": True}
    monkeypatch.setattr("requests.post", upgrader)

    hosting = []

    def record(self, path, method="GET", data=None):
        hosting.append((method, path))
        return {"success": True}, 200

    monkeypatch.setattr(PlatformUpdateAdmin, "_proxy_to_update_server", record)

    running = PlatformUpdate.objects.create(
        from_version="1.0.0", to_version="1.0.1", status="downloading"
    )
    yield SimpleNamespace(
        tasks=no_background_work, upgrader=upgrader, hosting=hosting, running=running
    )
    cache.clear()


def _post(client, url_name, *args, **data):
    return client.post(
        reverse(f"admin:component_updates_{url_name}", args=args),
        data=json.dumps(data),
        content_type="application/json",
        **XHR,
    )


def _start(client, updates):
    PlatformUpdate.objects.filter(pk=updates.running.pk).update(status="completed")
    updates.tasks.reset_mock()
    return _post(client, "platformupdate_start")


def _started(updates):
    update = PlatformUpdate.objects.filter(to_version="9.9.9").first()
    return update is not None and str(update.pk) in str(updates.tasks.call_args_list)


def _upgrader_was_asked_to(updates, operation):
    return [call.args[0].endswith(operation) for call in updates.upgrader.call_args_list] == [True]


# name -> (request, effect)
OPERATIONS = {
    "start an update": (_start, _started),
    "cancel an update": (
        lambda c, u: _post(c, "platformupdate_cancel", u.running.pk),
        lambda u: PlatformUpdate.objects.get(pk=u.running.pk).status == "failed",
    ),
    "apply a hotfix": (
        lambda c, u: _post(c, "platformupdate_apply_hotfix", version="1.0.0", hotfix_numbers=[1]),
        lambda u: _upgrader_was_asked_to(u, "/hotfixes/apply"),
    ),
    "roll back a hotfix": (
        lambda c, u: _post(c, "platformupdate_rollback_hotfix"),
        lambda u: _upgrader_was_asked_to(u, "/hotfixes/rollback"),
    ),
    "schedule a hosted upgrade": (
        lambda c, u: _post(c, "hosted_upgrade_schedule", when="now"),
        lambda u: u.hosting == [("POST", "upgrades/schedule/")],
    ),
    "snooze a hosted upgrade": (
        lambda c, u: _post(c, "hosted_upgrade_snooze"),
        lambda u: u.hosting == [("POST", "upgrades/snooze/")],
    ),
    "cancel a hosted upgrade": (
        lambda c, u: _post(c, "hosted_upgrade_cancel"),
        lambda u: u.hosting == [("POST", "upgrades/cancel/")],
    ),
}


@pytest.mark.parametrize("name", OPERATIONS)
@pytest.mark.parametrize("who", ["system-full", "owner"])
def test_system_full_role_and_owner_can_run_platform_updates(
    signed_in, staff_with_role, owner, updates, name, who
):
    send, took_effect = OPERATIONS[name]
    user = owner if who == "owner" else staff_with_role("updater", {"system": "full"})
    assert not took_effect(updates)

    response = send(signed_in(user), updates)

    assert (response.status_code, response.json()["success"]) == (200, True)
    assert took_effect(updates)


@pytest.mark.parametrize("name", OPERATIONS)
@pytest.mark.parametrize(
    "categories",
    # An unrelated category at full, or AdminReadOnlyMiddleware would refuse the POST.
    [{"content": "full", "system": "view"}, {"content": "full"}, {"settings": "full"}],
    ids=["system-view", "content-full", "settings-full"],
)
def test_other_roles_cannot_run_platform_updates(
    signed_in, staff_with_role, updates, categories, name
):
    send, took_effect = OPERATIONS[name]

    response = send(signed_in(staff_with_role("outsider", categories)), updates)

    assert not took_effect(updates)
    assert (response.status_code, response.json()) == (403, {"error": "forbidden"})


def test_system_view_role_can_follow_an_update_and_content_staff_cannot(
    signed_in, staff_with_role, content_staff, updates
):
    url = reverse("admin:component_updates_platformupdate_status", args=[updates.running.pk])

    followed = signed_in(staff_with_role("watcher", {"system": "view"})).get(url, **XHR)
    refused = signed_in(content_staff).get(url, **XHR)

    assert (followed.status_code, followed.json()["status"]) == (200, "downloading")
    assert refused.status_code == 403
    assert "status" not in refused.json()


# ---------------------------------------------------------------------------
# The address of the update server
# ---------------------------------------------------------------------------

UPDATE_SERVER_PAGES = ["changelist", "add", "change"]


@pytest.fixture
def update_server(db, settings):
    # Outside development the address comes from this setting, never the admin.
    settings.UPGRADE_SERVER_URL = "https://updates.example.com"
    UpdateServerConfig.objects.all().delete()
    # pk 1: the singleton row UpdateServerConfig.get_instance() reads.
    return UpdateServerConfig.objects.create(pk=1, server_url="https://updates.example.com")


def _update_server_url(page, config):
    args = [config.pk] if page == "change" else []
    return reverse(f"admin:component_updates_updateserverconfig_{page}", args=args)


def test_only_the_owner_can_see_or_change_the_update_server(
    signed_in, staff_with_role, owner, update_server
):
    everything = staff_with_role("manager", dict.fromkeys(PERMISSION_CATEGORIES, "full"))
    client, owner_client = signed_in(everything), signed_in(owner)
    url = _update_server_url("change", update_server)
    data = _filled_in(
        owner_client.get(url), server_url="https://other.example.com", check_interval_hours=12
    )

    for page in UPDATE_SERVER_PAGES:
        response = client.get(_update_server_url(page, update_server))
        assert response.status_code == 403, page
        assert "updates.example.com" not in response.content.decode()
    assert client.post(url, data).status_code == 403
    update_server.refresh_from_db()
    assert update_server.server_url == "https://updates.example.com"

    assert owner_client.post(url, data).status_code == 302
    update_server.refresh_from_db()
    assert update_server.check_interval_hours == 12
    # Even the owner cannot move the address: it is read-only outside development.
    assert update_server.server_url == "https://updates.example.com"


def test_the_update_server_address_is_put_back_to_the_configured_one(update_server):
    """An address changed before it became read-only, or in the database, is not used."""
    UpdateServerConfig.objects.filter(pk=update_server.pk).update(
        server_url="https://merchant-licence-server.example"
    )

    assert UpdateServerConfig.get_instance().server_url == "https://updates.example.com"
    update_server.refresh_from_db()
    assert update_server.server_url == "https://updates.example.com"


def test_in_development_the_owner_can_still_change_the_update_server(
    settings, signed_in, owner, update_server
):
    settings.DEBUG = True
    client = signed_in(owner)
    url = _update_server_url("change", update_server)

    data = _filled_in(client.get(url), server_url="https://updates.dev.example")
    assert client.post(url, data).status_code == 302

    update_server.refresh_from_db()
    assert update_server.server_url == "https://updates.dev.example"
    assert UpdateServerConfig.get_instance().server_url == "https://updates.dev.example"


def test_only_the_owner_can_set_the_update_server_up(signed_in, staff_with_role, owner):
    UpdateServerConfig.objects.all().delete()
    url = reverse("admin:component_updates_updateserverconfig_add")
    updater = staff_with_role("updater", {"system": "full"})

    assert signed_in(updater).get(url).status_code == 403
    assert signed_in(owner).get(url).status_code == 200


def test_a_permission_granted_by_hand_does_not_open_the_update_server(
    signed_in, staff_with_role, update_server
):
    """Roles granted it once, and permissions can be given to an account directly."""
    updater = staff_with_role("updater", {"system": "full"})
    updater.user_permissions.set(
        Permission.objects.filter(
            content_type__app_label="component_updates",
            content_type__model="updateserverconfig",
        )
    )

    response = signed_in(updater).get(_update_server_url("change", update_server))

    assert response.status_code == 403
