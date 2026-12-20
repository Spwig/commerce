"""Content checks for files that become media.

Media is served from the store's own domain, so what a file is must come from
its bytes, never from the name it arrived with. This module is the one place
that decides:

- ``verify_raster_image``: is an upload a JPEG, PNG, GIF or WebP image, and
  which extension is it stored under;
- ``check_media_upload`` / ``check_media_content``: is a file one of the types
  the media library is for (images, SVG, video, 3D models, HDR environment
  maps), with an extension that matches its content.
"""

import io
import json
import os
import warnings
from dataclasses import dataclass

import magic
from django.utils.translation import gettext
from django.utils.translation import gettext_lazy as _
from PIL import Image, UnidentifiedImageError

# Detected MIME type -> extension the file is stored under.
RASTER_IMAGE_EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/gif": "gif",
    "image/webp": "webp",
}

_RASTER_LABELS = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/gif": "GIF",
    "image/webp": "WebP",
}


class InvalidImage(ValueError):
    """The upload is not a raster image we accept.

    ``reason`` is "unsupported" (not one of the accepted types), "too_large"
    (dimensions past Pillow's decompression-bomb limit) or "invalid" (the bytes
    do not decode).
    """

    def __init__(self, reason, message):
        super().__init__(str(message))
        self.reason = reason
        self.message = message


# Decoding takes about 4 bytes per pixel (a 13000x13000 PNG of 680 KB needs about
# 650 MB), so the size is checked from the header before anything is decoded.
MAX_IMAGE_PIXELS = 40_000_000
# For uploads anyone can make without signing in (customer design uploads).
MAX_PUBLIC_IMAGE_PIXELS = 16_000_000


def _too_large():
    return InvalidImage(
        "too_large", _("Uploaded image dimensions are too large to process safely.")
    )


def decode_image(fileobj, expected_format=None, max_pixels=MAX_IMAGE_PIXELS):
    """Have Pillow decode a whole image, so a corrupt or truncated file is refused.

    ``verify()`` checks the structure (PNG checksums, for one), then the image is
    opened again and loaded, which decodes every pixel: a JPEG or PNG cut short
    passes ``verify()`` but not ``load()``. With ``expected_format`` (a Pillow
    format name such as "ICO"), the file must also be that format. An image of
    more than ``max_pixels`` pixels is refused from its header, before decoding,
    and so is one Pillow warns about as a decompression bomb. Leaves the file
    positioned at the start. Raises ``InvalidImage``.
    """
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            fileobj.seek(0)
            with Image.open(fileobj) as image:
                if expected_format and image.format != expected_format:
                    raise ValueError(f"not {expected_format}: {image.format}")
                width, height = image.size
                if width * height > max_pixels:
                    raise _too_large()
                image.verify()
            fileobj.seek(0)
            with Image.open(fileobj) as image:
                image.load()
    except InvalidImage:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        # Encoded dimensions past Pillow's bomb threshold are invalid input, not a 500.
        raise _too_large() from exc
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, EOFError) as exc:
        raise InvalidImage("invalid", _("Uploaded file is not a valid image.")) from exc
    finally:
        fileobj.seek(0)


def verify_raster_image(upload, allowed=RASTER_IMAGE_EXTENSIONS, max_pixels=MAX_IMAGE_PIXELS):
    """Check by content that an upload is an accepted raster image.

    Sniffs the type with libmagic, then has Pillow decode the whole image, so a
    file is accepted only if it really is the image type it claims. Returns the
    detected MIME type; ``allowed[mime]`` is the extension to store it under.
    Leaves the file positioned at the start. Raises ``InvalidImage``.
    """
    try:
        upload.seek(0)
        detected = magic.from_buffer(upload.read(2048), mime=True)
    finally:
        upload.seek(0)

    if detected not in allowed:
        formats = ", ".join(_RASTER_LABELS.get(mime, mime) for mime in allowed)
        raise InvalidImage(
            "unsupported",
            gettext("Unsupported image format. Supported formats: %(formats)s.")
            % {"formats": formats},
        )

    # MIME sniffing only inspects magic bytes, so it accepts corrupt or truncated
    # files whose header happens to match. Pillow has to decode them as well.
    decode_image(upload, max_pixels=max_pixels)
    return detected


def store_as_detected_image(upload, allowed=RASTER_IMAGE_EXTENSIONS):
    """Check an uploaded image by content and name it by its real type.

    Runs ``verify_raster_image`` and renames the upload to ``image.<ext>`` for
    the detected type, so the name it arrived with is never stored. Returns the
    detected MIME type. Raises ``InvalidImage``.
    """
    detected = verify_raster_image(upload, allowed)
    upload.name = f"image.{allowed[detected]}"
    return detected


# ---------------------------------------------------------------------------
# What the media library accepts
# ---------------------------------------------------------------------------

_ISO_VIDEO = frozenset({"video/mp4", "video/x-m4v", "video/quicktime", "video/3gpp"})
_MATROSKA = frozenset({"video/webm", "video/x-matroska"})
# An SVG is XML, which libmagic reports in several ways; the sanitiser decides.
_SVG_CONTENT = frozenset({"image/svg+xml", "text/xml", "application/xml", "text/plain"})
_GLTF_CONTENT = frozenset({"application/json", "text/plain"})

# Extension -> (content types libmagic reports for such a file,
#               MIME type recorded on the asset, extension it is stored under).
# These are the types behind MediaAsset.MIME_TYPE_CHOICES.
MEDIA_LIBRARY_TYPES = {
    "jpg": (frozenset({"image/jpeg"}), "image/jpeg", "jpg"),
    "jpeg": (frozenset({"image/jpeg"}), "image/jpeg", "jpeg"),
    "jpe": (frozenset({"image/jpeg"}), "image/jpeg", "jpg"),
    "jfif": (frozenset({"image/jpeg"}), "image/jpeg", "jpg"),
    "png": (frozenset({"image/png"}), "image/png", "png"),
    "gif": (frozenset({"image/gif"}), "image/gif", "gif"),
    "webp": (frozenset({"image/webp"}), "image/webp", "webp"),
    "avif": (frozenset({"image/avif"}), "image/avif", "avif"),
    # Favicons. Also decoded by Pillow (below).
    "ico": (frozenset({"image/vnd.microsoft.icon", "image/x-icon"}), "image/x-icon", "ico"),
    "svg": (_SVG_CONTENT, "image/svg+xml", "svg"),
    "mp4": (_ISO_VIDEO, "video/mp4", "mp4"),
    "mov": (_ISO_VIDEO, "video/quicktime", "mov"),
    "webm": (_MATROSKA, "video/webm", "webm"),
    "mkv": (_MATROSKA, "video/x-matroska", "mkv"),
    "avi": (frozenset({"video/x-msvideo"}), "video/x-msvideo", "avi"),
    # 3D models and HDR are checked by their signature (below), which older
    # libmagic versions do not know.
    "glb": (frozenset({"model/gltf-binary"}), "model/gltf-binary", "glb"),
    "gltf": (_GLTF_CONTENT, "model/gltf+json", "gltf"),
    "hdr": (frozenset({"image/vnd.radiance"}), "image/hdr", "hdr"),
}

# For files whose name can't be trusted at all (downloads during an import):
# detected type -> extension to store it under.
_EXTENSION_FOR_CONTENT = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/gif": "gif",
    "image/webp": "webp",
    "image/avif": "avif",
    "image/vnd.microsoft.icon": "ico",
    "image/x-icon": "ico",
    "image/svg+xml": "svg",
    "video/mp4": "mp4",
    "video/x-m4v": "mp4",
    "video/3gpp": "mp4",
    "video/quicktime": "mov",
    "video/webm": "webm",
    "video/x-matroska": "mkv",
    "video/x-msvideo": "avi",
    "model/gltf-binary": "glb",
    "image/vnd.radiance": "hdr",
}

_HDR_SIGNATURES = (b"#?RADIANCE", b"#?RGBE")

# Extensions whose content Pillow decodes in full -> the Pillow format it must be
# (None: whatever libmagic matched).
_DECODED_IMAGES = {
    "jpg": None,
    "jpeg": None,
    "jpe": None,
    "jfif": None,
    "png": None,
    "gif": None,
    "webp": None,
    "avif": None,
    "ico": "ICO",
}


class InvalidMedia(ValueError):
    """The file is not one the media library accepts."""

    def __init__(self, message):
        super().__init__(str(message))
        self.message = message


@dataclass(frozen=True)
class MediaType:
    extension: str  # extension the file is stored under
    mime_type: str  # MIME type recorded on the asset
    content: bytes | None = None  # bytes to store instead of the upload (sanitised SVG)


def _not_allowed():
    return InvalidMedia(
        gettext(
            "This type of file can't be added to the media library. Allowed: JPEG, PNG, "
            "GIF, WebP, AVIF, ICO and SVG images; MP4, WebM, MOV, MKV and AVI videos; GLB "
            "and glTF 3D models; HDR environment maps."
        )
    )


def _extension(name):
    return os.path.splitext(os.path.basename(name or ""))[1].lower().lstrip(".")


def _matches(extension, detected, head):
    if extension == "glb":
        return head.startswith(b"glTF")
    if extension == "hdr":
        return head.startswith(_HDR_SIGNATURES)
    return detected in MEDIA_LIBRARY_TYPES[extension][0]


def _detect(head):
    try:
        return magic.from_buffer(head, mime=True) or ""
    except Exception as exc:  # libmagic missing or failing: we can't tell, so refuse
        raise InvalidMedia(gettext("Unable to verify file safety. Upload rejected.")) from exc


def _finish(extension, open_file):
    """Run the whole-file checks and build the ``MediaType``.

    ``open_file()`` returns the file, readable and seekable.
    """
    _, mime_type, stored = MEDIA_LIBRARY_TYPES[extension]

    def read_all():
        fileobj = open_file()
        try:
            fileobj.seek(0)
            return fileobj.read()
        finally:
            fileobj.seek(0)

    if extension == "svg":
        from media_library.svg_sanitizer import sanitize_svg

        try:
            return MediaType(stored, mime_type, sanitize_svg(read_all()))
        except ValueError as exc:
            raise InvalidMedia(gettext("SVG file rejected: %(reason)s.") % {"reason": exc}) from exc
    if extension in _DECODED_IMAGES:
        try:
            decode_image(open_file(), _DECODED_IMAGES[extension])
        except InvalidImage as exc:
            if extension == "ico" and exc.reason == "invalid":
                raise InvalidMedia(gettext("This file is not a valid ICO icon.")) from exc
            raise InvalidMedia(exc.message) from exc
    if extension == "gltf":
        try:
            document = json.loads(read_all())
        except (ValueError, UnicodeDecodeError) as exc:
            raise InvalidMedia(gettext("This glTF file is not valid JSON.")) from exc
        if not isinstance(document, dict) or "asset" not in document:
            raise InvalidMedia(gettext("This file is not a glTF 3D model."))
    return MediaType(stored, mime_type)


def check_media_upload(upload):
    """Check an uploaded file against what the media library accepts.

    The extension must be one the media library is for, and the content (as
    libmagic sees it, or the file signature for GLB and HDR) must be that type.
    An SVG is run through the SVG sanitiser and a glTF must be glTF JSON.
    Returns a ``MediaType``; raises ``InvalidMedia`` with a message for the user.
    Leaves the file positioned at the start.
    """
    extension = _extension(upload.name)
    if extension not in MEDIA_LIBRARY_TYPES:
        raise _not_allowed()

    try:
        upload.seek(0)
        head = upload.read(2048)
    finally:
        upload.seek(0)
    if not _matches(extension, _detect(head), head):
        raise InvalidMedia(
            gettext(
                "This file's content doesn't match its extension (.%(extension)s). Save it "
                "in that format and try again."
            )
            % {"extension": extension}
        )

    return _finish(extension, lambda: upload)


def check_media_content(content, filename):
    """Check downloaded bytes against what the media library accepts.

    For files fetched during an import, whose name comes from a URL: the type is
    taken from the content, and the name only settles SVG and glTF, which are
    text. Returns ``(name to store it under, bytes to store, MIME type)``;
    raises ``InvalidMedia``.
    """
    head = content[:2048]
    detected = _detect(head)
    extension = _extension(filename)
    if extension not in MEDIA_LIBRARY_TYPES or not _matches(extension, detected, head):
        extension = _EXTENSION_FOR_CONTENT.get(detected)
        if extension is None and head.startswith(b"glTF"):
            extension = "glb"
        elif extension is None and head.startswith(_HDR_SIGNATURES):
            extension = "hdr"
        elif extension is None and detected in _SVG_CONTENT and b"<svg" in head.lower():
            extension = "svg"
        if extension is None:
            raise _not_allowed()

    media_type = _finish(extension, lambda: io.BytesIO(content))
    stem = os.path.splitext(os.path.basename(filename or ""))[0] or "media"
    return (
        f"{stem}.{media_type.extension}",
        media_type.content if media_type.content is not None else content,
        media_type.mime_type,
    )


def stored_file_matches(extension, head):
    """Whether a stored file's extension is on the media library's list and its
    first bytes are that type (the cheap part of ``check_media_upload``)."""
    if extension not in MEDIA_LIBRARY_TYPES:
        return False
    return _matches(extension, _detect(head), head)


def media_mime_type(name):
    """The MIME type recorded for a media library file name, or None."""
    entry = MEDIA_LIBRARY_TYPES.get(_extension(name))
    return entry[1] if entry else None
