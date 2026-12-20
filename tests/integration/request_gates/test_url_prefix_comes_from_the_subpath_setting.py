"""The URL prefix comes from the SUBPATH setting only, never from a request header.

Any client could send ``X-Script-Name: /evil.example`` and have that prefix put
in front of redirects (``/evil.example/en/admin/``) and of the links on market
pages, which a page cache or CDN would then serve to every visitor. The SUBPATH
setting (``FORCE_SCRIPT_NAME``) still prefixes redirects, forms and links, and
``SUBPATH=/`` means no subpath rather than ``//en/...`` redirects.
"""

import pytest

pytestmark = pytest.mark.django_db

FORGED = {"HTTP_X_SCRIPT_NAME": "/evil.example"}


@pytest.fixture
def storefront_page(db):
    from page_builder.models import Element, Page

    page = Page.objects.create(
        title="About us", slug="about-us-gates", page_type="page", status="published"
    )
    Element.objects.create(
        page=page, name="intro", element_type="text", content={"text": "About the store"}
    )
    return page


def test_a_script_name_header_does_not_prefix_redirects(client):
    response = client.get("/en/admin", **FORGED)

    assert response.status_code == 301
    assert response["Location"] == "/en/admin/"


def test_a_script_name_header_does_not_prefix_the_admin_access_redirect(signed_in, till_staff):
    response = signed_in(till_staff).get("/en/admin/", **FORGED)

    assert response.status_code == 302
    assert response["Location"] == "/"


def test_a_script_name_header_does_not_reach_links_on_a_market_admin_page(market, signed_in, owner):
    response = signed_in(owner).get("/nz/en/admin/", **FORGED)

    assert response.status_code == 200
    body = response.content.decode()
    assert "/evil.example" not in body
    assert 'href="/nz/en/admin/' in body  # links are generated, inside the market


def test_a_script_name_header_does_not_reach_links_on_a_market_storefront_page(
    market, storefront_page, client
):
    response = client.get(f"/nz/en/page/{storefront_page.slug}/", **FORGED)

    assert response.status_code == 200
    body = response.content.decode()
    assert "/evil.example" not in body
    assert 'href="/nz/en/' in body  # links are generated, inside the market


def test_a_script_name_header_does_not_reach_the_market_admin_sign_in_page(market, client):
    response = client.get("/nz/en/admin/login/", **FORGED)

    assert response.status_code == 200
    assert "/evil.example" not in response.content.decode()


def test_the_subpath_setting_prefixes_redirects_even_with_a_forged_header(subpath, client):
    assert client.get("/en/admin").get("Location") == "/shop/en/admin/"
    assert client.get("/en/admin", **FORGED).get("Location") == "/shop/en/admin/"


def test_the_subpath_setting_prefixes_the_sign_in_form(subpath, client):
    body = client.get("/en/admin/login/", **FORGED).content.decode()

    assert 'action="/shop/en/admin/login/' in body
    assert "/evil.example" not in body


def test_the_subpath_setting_prefixes_links_on_a_market_page(subpath, market, signed_in, owner):
    body = signed_in(owner).get("/nz/en/admin/", **FORGED).content.decode()

    assert 'href="/shop/nz/en/admin/' in body
    assert "/evil.example" not in body


def test_the_subpath_setting_prefixes_the_admin_access_redirect(subpath, signed_in, till_staff):
    response = signed_in(till_staff).get("/en/admin/", **FORGED)

    assert response["Location"] == "/shop/"


def test_a_subpath_of_slash_means_no_subpath(settings, client, signed_in, till_staff):
    settings.FORCE_SCRIPT_NAME = "/"

    assert client.get("/en/admin").get("Location") == "/en/admin/"
    assert signed_in(till_staff).get("/en/admin/").get("Location") == "/"
