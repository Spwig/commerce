"""
Outside development, the update server address is the UPGRADE_SERVER_URL setting.

Licence checks, telemetry, marketplace calls and component downloads all go to
the update server, so whoever sets its address decides what code the store runs.
On a real install (DEBUG off) the admin shows the address but cannot change it,
and an address changed any other way (an older admin, the database, a restore)
is put back before anything uses it.

Complements test_platform_update_access.py, which covers who may open the page.
"""

import pytest
from django.urls import reverse

from component_updates.models import UpdateServerConfig
from tests.rbac.test_users_role_limits import _filled_in

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

CONFIGURED = "https://updates.example.com"
ELSEWHERE = "https://updates.attacker.example"


@pytest.fixture
def live_store(settings):
    """A real install: DEBUG off, the update server named by the setting."""
    settings.DEBUG = False
    settings.UPGRADE_SERVER_URL = f"{CONFIGURED}/"


@pytest.fixture
def update_server(live_store):
    UpdateServerConfig.objects.all().delete()
    return UpdateServerConfig.objects.create(pk=1, server_url=CONFIGURED)


def _change_url(config):
    return reverse("admin:component_updates_updateserverconfig_change", args=[config.pk])


def test_the_change_page_shows_the_update_server_address_without_a_field_to_edit_it(
    signed_in, owner, update_server
):
    response = signed_in(owner).get(_change_url(update_server))

    assert response.status_code == 200
    form = response.context["adminform"].form
    assert "server_url" not in form.fields
    assert b'name="server_url"' not in response.content
    assert CONFIGURED.encode() in response.content


def test_the_owner_posting_another_address_does_not_change_it(signed_in, owner, update_server):
    client = signed_in(owner)
    url = _change_url(update_server)
    data = _filled_in(client.get(url), check_interval_hours=6)
    data["server_url"] = ELSEWHERE  # as a hand-made request would

    assert client.post(url, data).status_code == 302

    update_server.refresh_from_db()
    assert update_server.check_interval_hours == 6
    assert update_server.server_url == CONFIGURED


def test_setting_the_update_server_up_in_the_admin_takes_the_configured_address(
    signed_in, owner, live_store
):
    UpdateServerConfig.objects.all().delete()
    client = signed_in(owner)
    url = reverse("admin:component_updates_updateserverconfig_add")
    data = _filled_in(client.get(url))
    data["server_url"] = ELSEWHERE

    assert client.post(url, data).status_code == 302

    assert UpdateServerConfig.objects.get().server_url == CONFIGURED


def test_saving_the_config_from_code_keeps_the_configured_address(update_server):
    update_server.server_url = ELSEWHERE
    update_server.save()

    update_server.refresh_from_db()
    assert update_server.server_url == CONFIGURED


def test_an_address_changed_in_the_database_is_not_what_the_marketplace_calls(update_server):
    from marketplace.services import MarketplaceService

    UpdateServerConfig.objects.filter(pk=update_server.pk).update(server_url=ELSEWHERE)

    url = MarketplaceService()._get_internal_api_url("components/")

    assert url == f"{CONFIGURED}/api/v1/internal/components/"
    update_server.refresh_from_db()
    assert update_server.server_url == CONFIGURED


def test_in_development_the_address_field_stays_editable(settings, signed_in, owner):
    settings.DEBUG = True
    UpdateServerConfig.objects.all().delete()
    config = UpdateServerConfig.objects.create(pk=1, server_url=CONFIGURED)

    response = signed_in(owner).get(_change_url(config))

    assert "server_url" in response.context["adminform"].form.fields
