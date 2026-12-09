"""Paid digital files are stored privately and never left in the public media folder."""

import hashlib

import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import InMemoryStorage, default_storage
from django.core.files.uploadedfile import SimpleUploadedFile

from catalog.models import DigitalAsset
from catalog.tasks import move_public_digital_assets
from core.storage import MinIODigitalAssetsStorage
from tests.factories import ProductFactory

pytestmark = pytest.mark.django_db

NAME = "digital-assets/2026/12/book.pdf"


@pytest.fixture
def private(monkeypatch):
    """Private storage that needs no MinIO server."""
    storage = InMemoryStorage()
    monkeypatch.setattr(DigitalAsset._meta.get_field("file"), "storage", storage)
    return storage


@pytest.fixture(autouse=True)
def public_media(settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)


def _asset(content, *, public=True, **fields):
    """An asset whose file is in public media, as older versions could leave it."""
    if public:
        default_storage.save(NAME, ContentFile(content))
    return DigitalAsset.objects.create(
        product=ProductFactory(), file=NAME, filename="book.pdf", file_size=len(content), **fields
    )


def _read(storage, name):
    with storage.open(name, "rb") as stream:
        return stream.read()


def test_the_file_field_uses_private_storage_before_anything_is_saved():
    assert isinstance(DigitalAsset._meta.get_field("file").storage, MinIODigitalAssetsStorage)
    assert isinstance(DigitalAsset().file.storage, MinIODigitalAssetsStorage)


def test_site_wide_public_settings_do_not_make_digital_files_public(settings):
    settings.AWS_S3_OBJECT_PARAMETERS = {"CacheControl": "max-age=86400", "ACL": "public-read"}

    assert MinIODigitalAssetsStorage()._get_write_parameters("book.pdf")["ACL"] == "private"


def test_an_uploaded_file_is_saved_privately(private):
    asset = DigitalAsset.objects.create(
        product=ProductFactory(), file=SimpleUploadedFile("book.pdf", b"paid content")
    )

    assert _read(private, asset.file.name) == b"paid content"
    assert not default_storage.exists(asset.file.name)
    assert (asset.filename, asset.file_size) == ("book.pdf", 12)


def test_a_file_in_public_media_is_moved_to_private_storage(private):
    asset = _asset(b"paid content")

    assert move_public_digital_assets() == 1

    asset.refresh_from_db()
    assert _read(private, asset.file.name) == b"paid content"
    assert not default_storage.exists(NAME)
    assert private.listdir("digital-assets")[1] == []  # no marker left behind
    assert move_public_digital_assets() == 0


def test_a_leftover_public_copy_of_a_private_file_is_removed(private):
    private.save(NAME, ContentFile(b"paid content"))
    asset = _asset(b"paid content")

    assert move_public_digital_assets() == 1

    asset.refresh_from_db()
    assert asset.file.name == NAME
    assert not default_storage.exists(NAME)


@pytest.mark.parametrize("with_hash", [True, False])
def test_two_assets_with_the_same_file_name_each_keep_their_own_file(private, with_hash):
    def hashed(content):
        return {"file_hash": hashlib.sha256(content).hexdigest()} if with_hash else {}

    private.save(NAME, ContentFile(b"second book"))
    second = _asset(b"second book", public=False, **hashed(b"second book"))
    first = _asset(b"the first book", **hashed(b"the first book"))

    assert move_public_digital_assets() == 1

    first.refresh_from_db()
    second.refresh_from_db()
    assert _read(private, first.file.name) == b"the first book"
    assert _read(private, second.file.name) == b"second book"
    assert not default_storage.exists(NAME)


def test_assets_that_share_one_public_file_all_follow_it(private):
    private.save(NAME, ContentFile(b"another product"))
    original = _asset(b"shared book")
    duplicate = _asset(b"shared book", public=False)

    assert move_public_digital_assets() == 1

    for asset in (original, duplicate):
        asset.refresh_from_db()
        assert _read(private, asset.file.name) == b"shared book"


def test_the_public_file_is_kept_when_private_storage_is_unavailable(private, monkeypatch):
    def unavailable(*args, **kwargs):
        raise OSError("connection refused")

    asset = _asset(b"paid content")
    monkeypatch.setattr(private, "save", unavailable)

    assert move_public_digital_assets() == 0

    asset.refresh_from_db()
    assert _read(default_storage, asset.file.name) == b"paid content"


def test_nothing_is_deleted_when_public_and_private_storage_are_the_same_place(
    private, monkeypatch
):
    """A store can point both at one bucket, so the "two copies" are one file."""
    monkeypatch.setattr("catalog.services.digital_asset_storage.default_storage", private)
    private.save(NAME, ContentFile(b"the only copy"))
    asset = _asset(b"the only copy", public=False)

    assert move_public_digital_assets() == 0

    asset.refresh_from_db()
    assert _read(private, asset.file.name) == b"the only copy"
    assert private.listdir("digital-assets")[1] == []
