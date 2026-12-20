"""Licence acceptance, activation and the licence lockout under a market or subpath.

Licence re-acceptance skipped the admin at ``/nz/en/admin/``. Under a subpath
install the licence page, the activation page and (in a lockout) the licence
status page were not recognised as themselves, so each redirected to itself.
"""

from types import SimpleNamespace

import pytest
from django.core.cache import cache
from django.test import Client

from core import license_acceptance
from core.middleware import license as licence_enforcement
from core.middleware.activation import ACTIVATION_CACHE_KEY

pytestmark = pytest.mark.django_db

LICENCE_TEXT = "Spwig Software Licence Agreement - gate test edition"


class _Acceptance:
    """Stands in for the licence-acceptance service (the licence file on disk)."""

    def __init__(self, *, accepted, needs_reacceptance):
        self._accepted = accepted
        self._needs_reacceptance = needs_reacceptance

    def is_accepted(self):
        return self._accepted

    def needs_reacceptance(self):
        return (self._needs_reacceptance, None)

    def get_license_text(self):
        return LICENCE_TEXT

    def extract_license_version(self, text):
        return "9.0.0"

    def get_acceptance_info(self):
        return {"accepted": True} if self._accepted else None


@pytest.fixture
def licence_acceptance(monkeypatch):
    """Factory: the state of the licence agreement on this install."""

    def _set(**state):
        service = _Acceptance(**state)
        monkeypatch.setattr(license_acceptance, "get_license_acceptance_service", lambda: service)

    return _set


@pytest.fixture
def locked_out(monkeypatch):
    """No valid licence, and the grace period is over."""
    licence = SimpleNamespace(
        is_valid=lambda: False,
        get_license_data=lambda: None,
        get_license_info=lambda: {},
        get_maintenance_status=lambda: None,
    )
    monkeypatch.setattr(licence_enforcement, "get_license_manager", lambda: licence)
    monkeypatch.setattr(
        licence_enforcement,
        "get_grace_period_status",
        lambda: SimpleNamespace(is_locked_out=True),
    )


@pytest.fixture
def not_activated(settings, tmp_path):
    """No licence file yet: a fresh install before activation."""
    settings.LICENSE_PATH = str(tmp_path / "license.json")
    cache.delete(ACTIVATION_CACHE_KEY)
    yield
    cache.delete(ACTIVATION_CACHE_KEY)


# --- Licence re-acceptance after a major upgrade ------------------------------------


@pytest.mark.parametrize("path", ["/nz/en/admin/", "/nz/en/admin/orders/order/"])
def test_the_admin_asks_for_licence_re_acceptance_under_a_market(
    market, licence_acceptance, signed_in, owner, path
):
    licence_acceptance(accepted=True, needs_reacceptance=True)

    response = signed_in(owner).get(path)

    assert response.status_code == 302
    assert response["Location"] == "/license/accept/"


def test_the_admin_asks_for_licence_re_acceptance_under_a_subpath(
    subpath, licence_acceptance, signed_in, owner
):
    licence_acceptance(accepted=True, needs_reacceptance=True)

    response = signed_in(owner).get("/en/admin/")

    assert response.status_code == 302
    assert response["Location"] == "/shop/license/accept/"


def test_the_storefront_stays_open_during_licence_re_acceptance_under_a_market(
    market, licence_acceptance, client
):
    from page_builder.models import Page

    Page.objects.create(title="About", slug="about-gates", page_type="page", status="published")
    licence_acceptance(accepted=True, needs_reacceptance=True)

    assert client.get("/nz/en/page/about-gates/").status_code == 200


# --- First licence acceptance and activation on a subpath install -------------------


def test_the_licence_page_opens_instead_of_redirecting_to_itself_under_a_subpath(
    subpath, licence_acceptance, client
):
    licence_acceptance(accepted=False, needs_reacceptance=False)

    response = client.get("/license/accept/")

    assert response.status_code == 200
    assert LICENCE_TEXT in response.content.decode()


def test_every_other_page_sends_a_fresh_install_to_the_licence_page_under_a_subpath(
    subpath, licence_acceptance, client
):
    licence_acceptance(accepted=False, needs_reacceptance=False)

    response = client.get("/en/admin/")

    assert response.status_code == 302
    assert response["Location"] == "/shop/license/accept/"


def test_the_activation_page_opens_instead_of_redirecting_to_itself_under_a_subpath(
    subpath, not_activated, client
):
    response = client.get("/activate/")

    assert response.status_code == 200
    assert 'value="community"' in response.content.decode()


def test_every_other_page_sends_an_unactivated_store_to_activation_under_a_subpath(
    subpath, not_activated, client
):
    response = client.get("/en/")

    assert response.status_code == 302
    assert response["Location"] == "/shop/activate/"


# --- Licence lockout ----------------------------------------------------------------


@pytest.mark.parametrize(
    "fixture, page, licence_page",
    [
        ("subpath", "/en/admin/orders/order/", "/shop/en/admin/core/licensestatus/"),
        ("market", "/nz/en/admin/orders/order/", "/nz/en/admin/core/licensestatus/"),
    ],
)
def test_a_locked_out_admin_sends_staff_to_the_licence_page_which_then_opens(
    request, locked_out, signed_in, owner, fixture, page, licence_page
):
    request.getfixturevalue(fixture)
    client = signed_in(owner)

    sent_to = client.get(page)
    assert sent_to.status_code == 302
    assert sent_to["Location"] == licence_page

    # The proxy strips the subpath before the store sees the request; the test
    # client puts it back into request.path from FORCE_SCRIPT_NAME.
    licence_page_path = licence_page.removeprefix("/shop")
    assert client.get(licence_page_path).status_code == 200


def test_a_locked_out_store_closes_the_storefront_under_a_subpath(subpath, locked_out):
    assert Client().get("/en/").status_code == 503
