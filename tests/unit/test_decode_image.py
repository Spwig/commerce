"""An image too large to decode safely is refused from its header.

Every upload check now decodes the whole image, so a truncated file is refused.
Decoding costs memory per pixel, not per byte: a 13000x13000 PNG is a few
kilobytes on the wire and about 170 MB once decoded. So the pixel count is read
from the header first: more than 40 million pixels is refused, and more than 16
million for the uploads anyone can make without signing in (customer designs).
An image Pillow itself warns about as a decompression bomb is refused as well.

"Refused from the header" is checked by making Pillow's ``verify()`` and
``load()`` fail if they are called at all.
"""

import io
import warnings

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image, ImageFile
from PIL.PngImagePlugin import PngImageFile

from media_library.upload_validation import (
    MAX_IMAGE_PIXELS,
    MAX_PUBLIC_IMAGE_PIXELS,
    InvalidImage,
    InvalidMedia,
    check_media_upload,
    decode_image,
    verify_raster_image,
)
from tests.upload_safety import blank_png, png

pytestmark = [pytest.mark.unit, pytest.mark.media_library]


class Decoded(AssertionError):
    """Pillow was asked to read the pixels."""


@pytest.fixture
def no_decoding(monkeypatch):
    """Fail the test if anything reads the image past its header."""

    def refusing(name):
        def refuse(self, *args, **kwargs):
            raise Decoded(f"{name}() was called: the image was read past its header")

        return refuse

    for owner in (Image.Image, ImageFile.ImageFile, PngImageFile):
        for name in ("load", "verify"):
            if name in vars(owner):
                monkeypatch.setattr(owner, name, refusing(name))


def _file(data):
    return io.BytesIO(data)


def test_the_guard_against_decoding_works(no_decoding):
    """So that the header tests below can't pass by accident."""
    with pytest.raises(Decoded):
        decode_image(_file(png()))


def test_the_limits_are_forty_and_sixteen_million_pixels():
    assert MAX_IMAGE_PIXELS == 40_000_000
    assert MAX_PUBLIC_IMAGE_PIXELS == 16_000_000


@pytest.mark.parametrize(
    "width, height",
    [(13000, 13000), (14000, 14000), (8000, 8000), (6401, 6250)],
    ids=["13000x13000", "past Pillow's bomb limit", "64 million", "just over 40 million"],
)
def test_a_huge_image_is_refused_from_its_header(no_decoding, width, height):
    data = blank_png(width, height)
    assert len(data) < 1_000_000  # small on the wire

    with pytest.raises(InvalidImage) as refused:
        decode_image(_file(data))

    assert refused.value.reason == "too_large"


def test_an_image_of_exactly_forty_million_pixels_is_decoded():
    decode_image(_file(blank_png(6400, 6250)))  # 40,000,000: no error


@pytest.mark.parametrize(
    "width, height, accepted",
    [(4000, 4000, True), (4001, 4000, False)],
    ids=["16 million", "just over 16 million"],
)
def test_public_uploads_are_limited_to_sixteen_million_pixels(width, height, accepted):
    upload = _file(blank_png(width, height))

    if accepted:
        assert verify_raster_image(upload, max_pixels=MAX_PUBLIC_IMAGE_PIXELS) == "image/png"
    else:
        with pytest.raises(InvalidImage) as refused:
            verify_raster_image(upload, max_pixels=MAX_PUBLIC_IMAGE_PIXELS)
        assert refused.value.reason == "too_large"


def test_signed_in_uploads_take_more_than_sixteen_million_pixels():
    """The general limit applies when no smaller one is asked for."""
    assert verify_raster_image(_file(blank_png(4001, 4000))) == "image/png"


def test_the_media_library_refuses_a_huge_png_from_its_header(no_decoding):
    upload = SimpleUploadedFile("huge.png", blank_png(6401, 6250), content_type="image/png")

    with pytest.raises(InvalidMedia) as refused:
        check_media_upload(upload)

    assert "too large" in str(refused.value.message)


def test_a_decompression_bomb_warning_is_a_refusal(monkeypatch):
    """Pillow only warns between its limit and twice its limit; that must not pass."""
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)
    data = blank_png(40, 40)  # 1600 pixels: Pillow warns, doesn't refuse

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # Pillow itself would carry on
        Image.open(_file(data)).load()

    with pytest.raises(InvalidImage) as refused:
        decode_image(_file(data))
    assert refused.value.reason == "too_large"


def test_the_warning_filter_does_not_leak_out_of_the_check(monkeypatch):
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)
    before = list(warnings.filters)

    with pytest.raises(InvalidImage):
        decode_image(_file(blank_png(40, 40)))

    assert warnings.filters == before


def test_a_refused_file_is_left_at_its_start():
    upload = _file(blank_png(8000, 8000))

    with pytest.raises(InvalidImage):
        decode_image(upload)

    assert upload.tell() == 0


@pytest.mark.parametrize(
    "data",
    [png()[:40], png()[:-20], b"\x89PNG\r\n\x1a\n" + b"\x00" * 64],
    ids=["header only", "cut short", "signature only"],
)
def test_a_broken_image_is_refused_as_invalid(data):
    with pytest.raises(InvalidImage) as refused:
        decode_image(_file(data))

    assert refused.value.reason == "invalid"
