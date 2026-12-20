"""A store sync imports a record's files only if they are what the field takes.

Store-to-store sync sends each record with its files. Every file field the import
writes lands in the media folder, served from the receiving store's own domain. A
page sent as a brand's logo used to be saved as it was, under the sender's name.
Now the record is imported and a file that doesn't fit its field is left out; one
that fits is stored under its real type.
"""

import base64

import pytest

from catalog.models import Brand
from migration.sync.serializers.catalog import CatalogSerializer
from tests.upload_safety import HTML_PAGE, png, png_with_script, stored_files, svg

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _file(name, data):
    return {"data": base64.b64encode(data).decode(), "filename": name}


def _import_brand(logo, banner):
    data = {
        "items": [{"_model": "Brand", "name": "Acme", "slug": "acme"}],
        "files": {"Brand:acme:logo": logo, "Brand:acme:banner_image": banner},
    }
    return CatalogSerializer().import_data(data)


def test_a_page_sent_as_a_brand_logo_is_left_out_and_the_brand_still_imported():
    before = stored_files()

    _import_brand(logo=_file("logo.png", HTML_PAGE), banner=_file("banner.html", png()))

    brand = Brand.objects.get(slug="acme")
    assert not brand.logo
    assert brand.banner_image.name.endswith(".png")
    new_files = stored_files() - before
    assert new_files == {brand.banner_image.name}
    with brand.banner_image.open("rb") as stored:
        assert stored.read() == png()


@pytest.mark.parametrize(
    "name, data",
    [
        ("logo.html", HTML_PAGE),
        ("logo.svg", svg("<script>alert(1)</script>")),
        ("logo.xml", b"<?xml version='1.0'?><x/>"),
        ("logo.js", b"alert(1)"),
    ],
    ids=["a page", "an SVG", "XML", "a script"],
)
def test_a_brand_image_field_takes_no_document_or_script(name, data):
    before = stored_files()

    _import_brand(logo=_file(name, data), banner=_file("banner.png", png()))

    brand = Brand.objects.get(slug="acme")
    assert not brand.logo
    assert not any(f.endswith((".html", ".svg", ".xml", ".js")) for f in stored_files() - before)


def test_an_image_carrying_a_script_is_stored_as_an_image_never_as_a_page():
    _import_brand(logo=_file("logo.html", png_with_script()), banner=_file("b.png", png()))

    brand = Brand.objects.get(slug="acme")
    assert brand.logo.name.endswith(".png")
