"""A search redirect only leads to an http(s) address or a page on the store.

``SearchRedirect.redirect_url`` accepted ``javascript:`` (the storefront script
refused it, but the API handed it out). The model and admin form now refuse it,
and a redirect stored before this release is skipped.
"""

import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import RequestFactory

from search.admin import SearchRedirectAdmin
from search.models import SearchRedirect
from search.services.search_service import SearchService


@pytest.mark.django_db
@pytest.mark.parametrize(
    "url", ["javascript:alert(1)", "JAVASCRIPT:alert(1)", "java\nscript:x", "data:text/html,x"]
)
def test_a_redirect_to_a_script_link_is_refused(url):
    redirect = SearchRedirect(term="sale", redirect_url=url)

    with pytest.raises(ValidationError) as error:
        redirect.full_clean()

    assert "redirect_url" in error.value.message_dict


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/sale/", "https://example.com/sale", "sale/"])
def test_web_and_store_redirects_are_accepted(url):
    SearchRedirect(term="sale", redirect_url=url).full_clean()


@pytest.mark.django_db
def test_the_admin_form_refuses_a_script_link():
    request = RequestFactory().get("/")
    request.user = get_user_model().objects.create_superuser("sr-owner", "sr@test.invalid", "x")
    form_class = SearchRedirectAdmin(SearchRedirect, AdminSite()).get_form(request)
    form = form_class(
        data={
            "term": "sale",
            "match_type": "exact",
            "redirect_url": "javascript:alert(1)",
            "redirect_type": "temporary",
            "is_active": True,
        }
    )

    assert not form.is_valid()
    assert "redirect_url" in form.errors


@pytest.mark.django_db
def test_a_stored_script_redirect_is_never_returned():
    SearchRedirect.objects.create(term="sale", redirect_url="javascript:alert(1)")
    SearchRedirect.objects.create(term="sale", match_type="contains", redirect_url="/sale/")

    assert SearchService().check_redirect("sale")["url"] == "/sale/"
