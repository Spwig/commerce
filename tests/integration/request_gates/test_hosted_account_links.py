"""The subscription links a hosted store shows its staff open real pages on Spwig HQ.

The cancelled page and the admin's account-status banners linked to
https://spwig.com/en/account/subscription/, which HQ does not serve: its hosted
subscription pages are accounts.urls' hosting routes under /<language>/account/.
Those routes exist only on HQ (SPWIG_IS_HQ), so the store keeps their paths in
core.hosted_account_status, and these tests resolve each one against HQ's URLs.
"""

import importlib.util
import sys
import types
from pathlib import Path

import pytest
from django.conf.urls.i18n import i18n_patterns
from django.urls import include, path, resolve
from django.utils import translation

import accounts
from core.hosted_account_status import HOSTED_ACCOUNT_PATHS, SPWIG_HQ_URL, hosted_account_url

pytestmark = pytest.mark.django_db


@pytest.fixture
def hq_urlconf(settings, monkeypatch):
    """HQ's URLs under /<language>/account/: accounts/urls.py as spwig.com loads it.

    Its hosting routes are only added where SPWIG_IS_HQ is set, and their views need
    apps only HQ installs, so the file is executed afresh with stand-in views. The
    store's own accounts.urls module is left untouched.
    """
    settings.SPWIG_IS_HQ = True
    stand_ins = types.ModuleType("accounts.views_hosting")
    stand_ins.__getattr__ = lambda name: lambda request, *args, **kwargs: None
    monkeypatch.setitem(sys.modules, "accounts.views_hosting", stand_ins)
    monkeypatch.setattr(accounts, "views_hosting", stand_ins, raising=False)

    source = Path(accounts.__file__).with_name("urls.py")
    spec = importlib.util.spec_from_file_location("accounts._hq_urls_for_tests", source)
    hq_accounts_urls = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hq_accounts_urls)

    urlconf = types.ModuleType("hq_urlconf_for_tests")
    urlconf.urlpatterns = i18n_patterns(
        path("account/", include((hq_accounts_urls.urlpatterns, "accounts")))
    )
    return urlconf


@pytest.mark.parametrize("route", sorted(HOSTED_ACCOUNT_PATHS))
def test_each_hosted_account_link_is_a_page_hq_serves(hq_urlconf, route):
    with translation.override("en"):
        match = resolve(HOSTED_ACCOUNT_PATHS[route], urlconf=hq_urlconf)

    assert match.view_name == f"accounts:{route}"
    assert hosted_account_url(route) == SPWIG_HQ_URL + HOSTED_ACCOUNT_PATHS[route]


def test_the_cancelled_page_links_to_reactivation(hosted_account, signed_in, owner):
    hosted_account("cancelled")

    body = signed_in(owner).get("/en/admin/").content.decode()

    assert f'href="{hosted_account_url("hosting_reactivate")}"' in body
    assert "account/subscription/" not in body


@pytest.mark.parametrize(
    "status,route",
    [
        ("past_due", "hosting_update_payment"),
        ("grace_period", "hosting_update_payment"),
        ("suspended", "hosting_reactivate"),
        ("read_only", "hosting_detail"),
    ],
)
def test_the_admin_banner_links_to_the_right_hq_page(
    hosted_account, signed_in, owner, status, route
):
    hosted_account(status)

    response = signed_in(owner).get("/en/admin/")

    assert response.status_code == 200
    body = response.content.decode()
    assert f'href="{hosted_account_url(route)}"' in body
    assert "account/subscription/" not in body
