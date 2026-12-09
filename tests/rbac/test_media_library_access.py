"""
Regression tests: the media library API is a staff API.

A customer account has no business in ``/api/media/``. ``MediaLibraryPermission``
(media_library/permissions.py) requires:

* to look: any staff member (every admin form has a media picker),
* to upload, as the picker does: "full" on any area that uses the picker,
* to edit, move, delete or restore: "full" on the Media area.

A refusal is proven by the row and the file on disk still being as they were, and
every refused request is also sent by somebody who may make it, to show that it
would have worked.
"""

import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from media_library.models import MediaAsset, MediaFolder, Tag
from tests.factories import MediaAssetFactory, MediaFolderFactory, UserFactory
from tests.rbac.conftest import MODEL_BACKEND

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.media_library,
    pytest.mark.usefixtures("no_background_work"),
]

ASSETS = "/api/media/assets/"
FILE_BYTES = b"the merchant's original photo"


@pytest.fixture
def api():
    """Factory: an API client signed in through the browser session as ``user``."""

    def _make(user):
        client = APIClient()
        client.force_login(user, backend=MODEL_BACKEND)
        return client

    return _make


@pytest.fixture
def customer(db):
    return UserFactory(username="gates-shopper")


def _make_asset(title, **kwargs):
    asset = MediaAssetFactory(title=title, original_file__data=FILE_BYTES, **kwargs)
    assert _file_exists(asset)
    return asset


@pytest.fixture
def asset(owner):
    """An asset in use, with a file on disk."""
    return _make_asset("Hero banner", uploaded_by=owner)


@pytest.fixture
def trashed_asset(owner):
    """An asset in the recycle bin. Its file is still on disk."""
    asset = _make_asset("Old hero banner", uploaded_by=owner)
    asset.delete(user=owner)
    asset.refresh_from_db()
    assert asset.is_deleted is True
    return asset


def _file_exists(asset):
    return asset.original_file.storage.exists(asset.original_file.name)


def _state(asset):
    """Everything the API can change, or None once the row is gone."""
    row = MediaAsset.all_objects.filter(pk=asset.pk).values("title", "is_public", "is_deleted")
    return (row.first(), _file_exists(asset))


def _png_upload():
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buffer, "PNG")
    return SimpleUploadedFile("upload.png", buffer.getvalue(), content_type="image/png")


# name -> request against a live asset (``a``).
WRITES_TO_A_LIVE_ASSET = {
    "edit": lambda c, a: c.patch(f"{ASSETS}{a.pk}/", {"title": "Defaced"}, format="json"),
    "delete": lambda c, a: c.delete(f"{ASSETS}{a.pk}/"),
    "bulk delete": lambda c, a: c.post(
        f"{ASSETS}bulk_operations/", {"action": "delete", "asset_ids": [str(a.pk)]}, format="json"
    ),
    "bulk publish": lambda c, a: c.post(
        f"{ASSETS}bulk_operations/",
        {"action": "toggle_public", "asset_ids": [str(a.pk)]},
        format="json",
    ),
}
# name -> request against an asset in the recycle bin.
WRITES_TO_THE_RECYCLE_BIN = {
    "restore": lambda c, a: c.post(f"{ASSETS}restore/", {"asset_ids": [str(a.pk)]}, format="json"),
    "permanently delete": lambda c, a: c.post(
        f"{ASSETS}permanent_delete/", {"asset_ids": [str(a.pk)]}, format="json"
    ),
    "empty the recycle bin": lambda c, a: c.post(f"{ASSETS}empty_recycle_bin/"),
}


# ---------------------------------------------------------------------------
# Customers and visitors
# ---------------------------------------------------------------------------


def test_customer_cannot_permanently_delete_store_media(api, customer, asset):
    """Every step up to the permanent deletion, sent by a customer."""
    client = api(customer)
    before = _state(asset)

    trash = client.delete(f"{ASSETS}{asset.pk}/")
    destroy = client.post(
        f"{ASSETS}permanent_delete/", {"asset_ids": [str(asset.pk)]}, format="json"
    )

    assert _state(asset) == before, f"HTTP {trash.status_code}, then {destroy.status_code}"
    assert [trash.status_code, destroy.status_code] == [403, 403]


@pytest.mark.parametrize("name", WRITES_TO_A_LIVE_ASSET)
def test_customer_cannot_change_a_media_asset(api, customer, asset, name):
    before = _state(asset)

    response = WRITES_TO_A_LIVE_ASSET[name](api(customer), asset)

    assert _state(asset) == before
    assert response.status_code == 403


@pytest.mark.parametrize("name", WRITES_TO_THE_RECYCLE_BIN)
def test_customer_cannot_touch_the_recycle_bin(api, customer, trashed_asset, name):
    before = _state(trashed_asset)

    response = WRITES_TO_THE_RECYCLE_BIN[name](api(customer), trashed_asset)

    assert _state(trashed_asset) == before
    assert response.status_code == 403


@pytest.mark.parametrize(
    "path",
    ["assets/", "assets/deleted/", "assets/stats/", "folders/", "tags/", "jobs/"],
)
def test_customer_cannot_browse_the_media_library(api, customer, asset, path):
    response = api(customer).get(f"/api/media/{path}")

    assert response.status_code == 403
    assert asset.title not in response.content.decode()


def test_customer_cannot_upload_or_manage_folders_and_tags(api, customer):
    folder = MediaFolderFactory(name="Products")
    client = api(customer)

    responses = [
        client.post(ASSETS, {"title": "Spam", "original_file": _png_upload()}),
        client.post("/api/media/folders/", {"name": "Spam"}),
        client.delete(f"/api/media/folders/{folder.pk}/"),
        client.post("/api/media/tags/", {"name": "spam"}),
    ]

    assert [r.status_code for r in responses] == [403] * 4
    assert not MediaAsset.all_objects.exists()
    assert list(MediaFolder.objects.all()) == [folder]
    assert not Tag.objects.filter(name="spam").exists()


def test_anonymous_visitor_cannot_read_or_delete_media(asset):
    before = _state(asset)
    client = APIClient()

    listing = client.get(ASSETS)
    delete = client.delete(f"{ASSETS}{asset.pk}/")

    assert listing.status_code in (401, 403)
    assert delete.status_code in (401, 403)
    assert _state(asset) == before


# ---------------------------------------------------------------------------
# Staff
# ---------------------------------------------------------------------------


def test_any_staff_member_can_browse_but_a_foreign_role_cannot_write(api, staff_with_role, asset):
    client = api(staff_with_role("support-desk", {"customers": "full"}))
    before = _state(asset)

    listing = client.get(ASSETS)
    assert listing.status_code == 200
    assert [row["title"] for row in listing.json()["results"]] == [asset.title]

    for name, send in WRITES_TO_A_LIVE_ASSET.items():
        assert send(client, asset).status_code == 403, name
    upload = client.post(ASSETS, {"title": "Nope", "original_file": _png_upload()})
    assert upload.status_code == 403
    assert _state(asset) == before
    assert MediaAsset.all_objects.count() == 1


def test_content_full_role_can_upload_but_not_edit_or_delete(api, content_staff, asset):
    client = api(content_staff)

    upload = client.post(ASSETS, {"title": "Blog header", "original_file": _png_upload()})
    assert upload.status_code == 201, upload.content
    assert MediaAsset.objects.get(title="Blog header").uploaded_by == content_staff

    before = _state(asset)
    for name, send in WRITES_TO_A_LIVE_ASSET.items():
        assert send(client, asset).status_code == 403, name
    assert _state(asset) == before


def test_orders_full_role_can_upload_a_shipping_method_image_but_not_delete(
    api, staff_with_role, asset
):
    client = api(staff_with_role("fulfilment", {"orders": "full"}))

    upload = client.post(ASSETS, {"title": "Courier logo", "original_file": _png_upload()})

    assert upload.status_code == 201, upload.content
    assert client.delete(f"{ASSETS}{asset.pk}/").status_code == 403


def test_content_full_role_cannot_touch_the_recycle_bin(api, content_staff, trashed_asset):
    client = api(content_staff)
    before = _state(trashed_asset)

    for name, send in WRITES_TO_THE_RECYCLE_BIN.items():
        assert send(client, trashed_asset).status_code == 403, name

    assert _state(trashed_asset) == before


@pytest.mark.parametrize("categories", [{"media": "view"}, {"content": "view"}], ids=str)
def test_view_only_roles_can_browse_but_not_upload_or_delete(
    api, staff_with_role, asset, categories
):
    client = api(staff_with_role("looker", categories))
    before = _state(asset)

    assert client.get(ASSETS).status_code == 200
    assert client.delete(f"{ASSETS}{asset.pk}/").status_code == 403
    upload = client.post(ASSETS, {"title": "Nope", "original_file": _png_upload()})
    assert upload.status_code == 403
    assert _state(asset) == before


def test_media_full_role_can_edit_delete_restore_and_permanently_delete(
    api, staff_with_role, asset
):
    """Also the control for the refusals above: the same requests do work."""
    client = api(staff_with_role("media-manager", {"media": "full"}))

    edit = WRITES_TO_A_LIVE_ASSET["edit"](client, asset)
    assert edit.status_code == 200
    assert _state(asset) == ({"title": "Defaced", "is_public": False, "is_deleted": False}, True)

    assert WRITES_TO_A_LIVE_ASSET["bulk publish"](client, asset).status_code == 200
    assert _state(asset)[0]["is_public"] is True

    assert WRITES_TO_A_LIVE_ASSET["delete"](client, asset).status_code == 204
    assert _state(asset)[0]["is_deleted"] is True

    assert WRITES_TO_THE_RECYCLE_BIN["restore"](client, asset).status_code == 200
    assert _state(asset)[0]["is_deleted"] is False

    assert WRITES_TO_A_LIVE_ASSET["bulk delete"](client, asset).status_code == 200
    assert _state(asset)[0]["is_deleted"] is True

    assert WRITES_TO_THE_RECYCLE_BIN["permanently delete"](client, asset).status_code == 200
    assert _state(asset)[0] is None
