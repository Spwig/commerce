"""The admin gates recognise the admin in every language the store serves.

Each gate had its own ``^(/[a-z]{2}(-[a-z]+)?)?/admin/`` check. A language pack
with a three-letter code (Filipino, ``fil``) serves the admin at ``/fil/admin/``,
which none of them recognised: staff without admin access, a cancelled or
suspended hosted store, read-only roles and licence re-acceptance all left the
admin open there.
"""

import struct

import pytest
from django.contrib.messages import get_messages

from catalog.models import Brand
from core import license_acceptance

pytestmark = pytest.mark.django_db

# An empty but valid gettext catalog: magic, revision, no messages, table offsets.
EMPTY_CATALOG = struct.pack("<7I", 0x950412DE, 0, 0, 28, 28, 0, 28)


@pytest.fixture
def filipino_pack(settings, tmp_path):
    """Filipino installed as a language pack: its catalog on disk, its code in LANGUAGES."""
    messages_dir = tmp_path / "fil" / "LC_MESSAGES"
    messages_dir.mkdir(parents=True)
    (messages_dir / "django.mo").write_bytes(EMPTY_CATALOG)
    settings.LOCALE_PATHS = [str(tmp_path), *settings.LOCALE_PATHS]
    settings.LANGUAGES = [*settings.LANGUAGES, ("fil", "Filipino")]


def _brand_form(name):
    slug = name.lower().replace(" ", "-")
    return {"name": name, "name_en": name, "slug": slug, "show_brand_page": "on"}


def _messages(response):
    return [str(message) for message in get_messages(response.wsgi_request)]


def test_the_store_serves_the_admin_in_a_three_letter_language(filipino_pack, signed_in, owner):
    assert signed_in(owner).get("/fil/admin/").status_code == 200


@pytest.mark.parametrize("path", ["/fil/admin/", "/fil/admin/orders/order/"])
def test_staff_without_admin_access_are_refused_the_admin_in_a_three_letter_language(
    filipino_pack, signed_in, till_staff, path
):
    response = signed_in(till_staff).get(path)

    assert response.status_code == 302
    assert response["Location"] == "/"


def test_staff_without_admin_access_are_refused_the_admin_in_a_three_letter_language_in_a_market(
    filipino_pack, market, signed_in, till_staff
):
    response = signed_in(till_staff).get("/nz/fil/admin/")

    assert response.status_code == 302
    assert response["Location"] == "/"


def test_a_cancelled_hosted_store_closes_the_admin_in_a_three_letter_language(
    filipino_pack, hosted_account, signed_in, owner
):
    hosted_account("cancelled")

    response = signed_in(owner).get("/fil/admin/")

    assert response.status_code == 403
    assert "Your subscription has been cancelled" in response.content.decode()


def test_a_suspended_hosted_store_refuses_writes_in_a_three_letter_language(
    filipino_pack, hosted_account, signed_in, owner
):
    hosted_account("suspended")
    url = "/fil/admin/catalog/brand/add/"

    response = signed_in(owner).post(url, _brand_form("Refused Brand"))

    assert response.status_code == 302
    assert response["Location"] == url
    assert any("Your account is currently suspended." in m for m in _messages(response))
    assert not Brand.objects.filter(name="Refused Brand").exists()


def test_read_only_staff_are_refused_writes_in_a_three_letter_language(
    filipino_pack, signed_in, staff_member
):
    viewer = staff_member("catalogue-viewer", {"catalog": "view"})
    url = "/fil/admin/catalog/brand/add/"

    response = signed_in(viewer).post(url, _brand_form("Refused Brand"))

    assert response.status_code == 302
    assert response["Location"] == url
    assert any("Your account has read-only access." in m for m in _messages(response))
    assert not Brand.objects.filter(name="Refused Brand").exists()


def test_licence_re_acceptance_covers_the_admin_in_a_three_letter_language(
    filipino_pack, monkeypatch, signed_in, owner
):
    class _NeedsReacceptance:
        def is_accepted(self):
            return True

        def needs_reacceptance(self):
            return (True, None)

    monkeypatch.setattr(
        license_acceptance, "get_license_acceptance_service", lambda: _NeedsReacceptance()
    )

    response = signed_in(owner).get("/fil/admin/")

    assert response.status_code == 302
    assert response["Location"] == "/license/accept/"
