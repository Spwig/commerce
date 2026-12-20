"""Staff without admin access are kept out of the admin under every URL prefix.

A staff member whose roles give no admin access (``can_access_admin`` off, e.g. a
till-only role) was sent away from ``/en/admin/`` but got the panel at
``/nz/en/admin/`` (a market) and at ``/shop/en/admin/`` (a store installed under
a subpath), because the gate read the full request path.
"""

import pytest

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "path",
    [
        "/en/admin/",
        "/nz/en/admin/",
        "/nz/en/admin/orders/order/",
        "/NZ/de/admin/catalog/product/",
    ],
)
def test_staff_without_admin_access_are_sent_to_the_storefront_under_a_market(
    market, signed_in, till_staff, path
):
    response = signed_in(till_staff).get(path)

    assert response.status_code == 302
    assert response["Location"] == "/"


@pytest.mark.parametrize("path", ["/en/admin/", "/en/admin/orders/order/"])
def test_staff_without_admin_access_are_sent_to_the_storefront_under_a_subpath(
    subpath, signed_in, till_staff, path
):
    response = signed_in(till_staff).get(path)

    assert response.status_code == 302
    assert response["Location"] == "/shop/"


def test_staff_without_admin_access_are_sent_to_the_storefront_under_a_subpath_and_market(
    subpath, market, signed_in, till_staff
):
    response = signed_in(till_staff).get("/nz/en/admin/")

    assert response.status_code == 302
    assert response["Location"] == "/shop/"


@pytest.mark.parametrize("path", ["/nz/en/admin/", "/nz/en/admin/orders/order/"])
def test_the_owner_still_gets_the_admin_under_a_market(market, signed_in, owner, path):
    assert signed_in(owner).get(path).status_code == 200


def test_staff_with_admin_access_still_get_the_admin_under_a_market(
    market, signed_in, staff_member
):
    catalogue_staff = staff_member("catalogue", {"catalog": "full"})

    assert signed_in(catalogue_staff).get("/nz/en/admin/").status_code == 200


def test_the_owner_still_gets_the_admin_under_a_subpath(subpath, signed_in, owner):
    assert signed_in(owner).get("/en/admin/").status_code == 200


@pytest.mark.parametrize(
    "path",
    [
        "/en/admin/orders/order/admin/login/",
        "/en/admin/orders/order/admin/logout/",
        "/nz/en/admin/catalog/product/admin/login/",
    ],
)
def test_an_admin_page_whose_url_merely_contains_login_is_not_exempt(
    market, signed_in, till_staff, path
):
    response = signed_in(till_staff).get(path)

    assert response.status_code == 302
    assert response["Location"] == "/"


def test_staff_without_admin_access_can_still_sign_out_under_a_market(
    market, signed_in, till_staff
):
    client = signed_in(till_staff)

    client.post("/nz/en/admin/logout/")

    assert "_auth_user_id" not in client.session
