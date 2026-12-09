"""
Forms that lead to another site get there.

The security policy has "form-action 'self'", and browsers apply it to the redirects that
follow a form. A redirect to another site is blocked without any message, which no HTTP test
shows. So these views must not answer with one (see core.off_site). The browser test is
tests/e2e/test_leaving_the_store.py.
"""

from types import SimpleNamespace
from unittest import mock

import pytest
from django.core.exceptions import DisallowedRedirect
from django.http import HttpResponse, HttpResponseRedirect
from django.urls import reverse

from core.off_site import continue_to, form_may_leave_the_store
from search.models import SearchRedirect
from tests.factories import ComponentRegistryFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

THERE = "https://provider.test/authorize?client_id=1&state=a%20b"


@pytest.fixture
def staff(client, admin_user, site_settings):
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def _leads_to(response, url=None):
    """The page opens the address by itself, and has a link to it."""
    assert response.status_code == 200, response
    page = response.content.decode()
    target = (url or THERE).replace("&", "&amp;")
    assert f'<meta http-equiv="refresh" content="0;url={target}">' in page
    assert f'<a href="{target}">' in page
    assert "no-store" in response["Cache-Control"]
    assert "form-action 'self';" in response["Content-Security-Policy"] + ";"  # still strict
    return True


def _handler(**kwargs):
    return SimpleNamespace(get_authorization_url=lambda state: {"authorization_url": THERE})


def test_connecting_an_email_account(staff):
    url = reverse("email_system:oauth_initiate", args=["gmail_api"])
    provider = SimpleNamespace(create_oauth_handler=_handler)
    with mock.patch("email_system.views.oauth.ProviderRegistry.get_provider", lambda key: provider):
        assert _leads_to(staff.post(url, {"client_id": "1", "client_secret": "2"}))
        # The wizard gets here through a redirect, which is still part of its form.
        assert _leads_to(staff.get(url))


def test_connecting_storage_for_backups(staff):
    session = staff.session
    session["remote_storage_wizard_data"] = {"provider_type": "cloud"}
    session.save()
    provider = SimpleNamespace(
        requires_oauth=True,
        credential_fields=[{"key": "id", "label": "ID"}, {"key": "secret", "label": "Secret"}],
        create_oauth_handler=_handler,
    )
    with mock.patch(
        "management.views.oauth.StorageProviderRegistry.get_provider_class", lambda key: provider
    ):
        url = reverse("admin:management_storage_oauth_initiate")
        assert _leads_to(staff.post(url, {"cred_id": "1", "cred_secret": "2"}))


def test_connecting_a_social_network(staff):
    component = ComponentRegistryFactory(component_type="social_connector")
    session = staff.session
    session["social_connector_wizard"] = {"component_id": component.pk}
    session.save()
    manifest = {"oauth_config": {"authorize_url": "https://provider.test/authorize"}}
    with mock.patch.object(type(component), "get_manifest", lambda self: manifest):
        response = staff.post(reverse("blog_admin:wizard_step2"))
    assert response.context["url"].startswith("https://provider.test/authorize?client_id=")
    assert _leads_to(response, response.context["url"])


def test_a_search_term_that_leads_to_another_site(client, site_settings):
    SearchRedirect.objects.create(term="wholesale", redirect_url=THERE)
    SearchRedirect.objects.create(term="sale", redirect_url="/en/sale/")
    search = reverse("search:search")
    assert _leads_to(client.get(search, {"q": "wholesale"}))
    assert client.get(search, {"q": "sale"})["Location"] == "/en/sale/"


def test_only_web_addresses_are_opened():
    for url in ("javascript:alert(1)", "data:text/html,x"):
        with pytest.raises(DisallowedRedirect):
            continue_to(url)


def test_addresses_cannot_break_out_of_the_page():
    page = continue_to('https://provider.test/"><script>alert(1)</script>')
    assert b"<script>" not in page.content


def test_only_answers_that_leave_the_store_are_changed(rf):
    def answer(response, method="post"):
        return form_may_leave_the_store(lambda request: response)(getattr(rf, method)("/"))

    for response in (HttpResponse("form"), HttpResponseRedirect("/en/account/")):
        assert answer(response) is response
    leaving = HttpResponseRedirect(THERE)
    leaving.set_cookie("kept", "yes")
    assert answer(leaving, "get") is leaving  # a link may redirect
    page = answer(leaving)
    assert page.status_code == 200 and page.cookies["kept"].value == "yes"
