"""
The SSO sign-in links admin page is the store owner's alone.

Links are made by successful SSO sign-ins, so the page lists them and shows each
one read-only; nobody adds or edits one there. The owner can remove a link, which
makes that person's next SSO sign-in find an account afresh. Like the SSO
settings, it is superuser-only: a staff role holding every category at "full"
still cannot open it.
"""

import pytest
from django.urls import reverse

from enterprise_sso.models import SSOIdentity
from staff_roles.categories import PERMISSION_CATEGORIES
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db]

SUBJECT = "idp|linked-person-77"


@pytest.fixture
def link(db):
    person = UserFactory(username="linked-staff", email="linked@shop.test", is_staff=True)
    return SSOIdentity.objects.create(
        issuer="https://idp.example.test/authorize", subject=SUBJECT, user=person
    )


def _urls(link):
    return {
        "list": reverse("admin:enterprise_sso_ssoidentity_changelist"),
        "detail": reverse("admin:enterprise_sso_ssoidentity_change", args=[link.pk]),
        "add": reverse("admin:enterprise_sso_ssoidentity_add"),
        "delete": reverse("admin:enterprise_sso_ssoidentity_delete", args=[link.pk]),
    }


def test_owner_sees_the_links(signed_in, owner, link):
    resp = signed_in(owner).get(_urls(link)["list"])

    assert resp.status_code == 200
    assert SUBJECT in resp.content.decode()


def test_owner_sees_a_link_read_only(signed_in, owner, link):
    client = signed_in(owner)
    url = _urls(link)["detail"]

    page = client.get(url)
    edit = client.post(url, {"subject": "idp|someone-else", "issuer": "https://evil.test"})

    assert page.status_code == 200
    assert SUBJECT in page.content.decode()
    assert 'name="subject"' not in page.content.decode()
    assert edit.status_code == 403
    link.refresh_from_db()
    assert link.subject == SUBJECT


def test_owner_cannot_add_a_link(signed_in, owner, link):
    assert signed_in(owner).get(_urls(link)["add"]).status_code == 403


def test_owner_can_remove_a_link(signed_in, owner, link):
    person = link.user

    resp = signed_in(owner).post(_urls(link)["delete"], {"post": "yes"})

    assert resp.status_code == 302
    assert not SSOIdentity.objects.filter(pk=link.pk).exists()
    assert type(person).objects.filter(pk=person.pk).exists()  # the account stays


@pytest.fixture
def every_category_staff(staff_with_role):
    return staff_with_role("every-category", dict.fromkeys(PERMISSION_CATEGORIES, "full"))


@pytest.mark.parametrize("page", ["list", "detail", "add"])
def test_staff_with_every_category_cannot_open_the_links(
    signed_in, every_category_staff, link, page
):
    client = signed_in(every_category_staff)
    assert client.get(reverse("admin:index")).status_code == 200  # they are in the admin
    assert client.get(_urls(link)[page]).status_code == 403


def test_staff_with_every_category_cannot_remove_a_link(signed_in, every_category_staff, link):
    resp = signed_in(every_category_staff).post(_urls(link)["delete"], {"post": "yes"})

    assert resp.status_code == 403
    assert SSOIdentity.objects.filter(pk=link.pk).exists()
