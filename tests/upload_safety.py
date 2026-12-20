"""Shared helpers for the tests that uploads can't run script on the store's domain.

Uploaded files are served from the store's own domain, where the admin lives, so a
file a browser opens as a page (HTML, XML, SVG with script) runs with the store
owner's session. These helpers build real sample files of each type (generated
here, nothing is read from disk), look at what an upload left in storage, and
check a stored SVG for anything that can run.
"""

import io
import json
import re
import struct
import zlib
from pathlib import Path
from xml.etree import ElementTree

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache

# force_login() records this backend; the SSO one would skip 2FA.
MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"

SVG_NS = "http://www.w3.org/2000/svg"
SVG_OPEN = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'

# ---------------------------------------------------------------------------
# Sample files
# ---------------------------------------------------------------------------


def raster(fmt, size=(8, 8), color="red"):
    """A real image in Pillow format ``fmt`` (PNG, JPEG, GIF, WEBP, BMP, ICO, AVIF)."""
    buffer = io.BytesIO()
    mode = "RGBA" if fmt in ("PNG", "ICO", "WEBP", "AVIF") else "RGB"
    Image.new(mode, size, color).save(buffer, fmt)
    return buffer.getvalue()


def png():
    return raster("PNG")


def blank_png(width, height):
    """A valid black 1-bit PNG of any size, built row by row.

    Pillow would hold every pixel in memory to make a 13000x13000 image (169 MB);
    this writes the compressed rows straight away, so a huge image costs a few
    kilobytes here and only costs memory if something decodes it.
    """

    def chunk(kind, data):
        crc = zlib.crc32(kind + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)

    row = b"\x00" * (1 + (width + 7) // 8)  # filter byte, then 8 pixels a byte
    compressor = zlib.compressobj(9)
    pixels = b"".join(compressor.compress(row) for _ in range(height)) + compressor.flush()
    header = struct.pack(">IIBBBBB", width, height, 1, 0, 0, 0, 0)  # 1-bit greyscale
    return (
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")
    )


def png_with_script():
    """A valid PNG whose text chunk is a script: a page, if it is ever served as HTML."""
    from PIL.PngImagePlugin import PngInfo

    info = PngInfo()
    info.add_text("Comment", "<script>fetch('/en/admin/')</script>")
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(buffer, "PNG", pnginfo=info)
    return buffer.getvalue()


def jpeg():
    return raster("JPEG")


def gif():
    return raster("GIF")


def webp():
    return raster("WEBP")


def bmp():
    return raster("BMP")


def ico():
    return raster("ICO", size=(16, 16))


def avif():
    """An AVIF image, or None if this Pillow build can't write AVIF."""
    try:
        return raster("AVIF")
    except (KeyError, OSError, ValueError):
        return None


def glb():
    """A minimal binary glTF: the 12-byte header and one JSON chunk."""
    document = b'{"asset":{"version":"2.0"}}'
    document += b" " * (-len(document) % 4)  # chunks are 4-byte aligned
    chunk = struct.pack("<I", len(document)) + b"JSON" + document
    return b"glTF" + struct.pack("<II", 2, 12 + len(chunk)) + chunk


def gltf():
    return json.dumps({"asset": {"version": "2.0"}, "scenes": [{"nodes": []}]}).encode()


def hdr():
    """A 1x1 Radiance HDR environment map."""
    return b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y 1 +X 1\n" + b"\x80\x80\x80\x80"


def mp4():
    """An ISO media file header (ftyp isom), as an MP4 starts."""
    return (
        struct.pack(">I", 24)
        + b"ftypisom"
        + struct.pack(">I", 0x200)
        + b"isomiso2"
        + struct.pack(">I", 8)
        + b"free"
    )


def mov():
    """A QuickTime header (ftyp qt)."""
    return struct.pack(">I", 20) + b"ftypqt  " + struct.pack(">I", 0x200) + b"qt  " + b"\x00" * 8


def _ebml(doctype):
    """An EBML header naming ``doctype`` (webm or matroska)."""
    body = (
        # EBMLVersion 1, EBMLReadVersion 1, EBMLMaxIDLength 4, EBMLMaxSizeLength 8, DocType
        bytes.fromhex("4286810142F7810142F2810442F38108" + "4282")
        + bytes([0x80 | len(doctype)])
        + doctype
        + bytes.fromhex("4287810242858102")
    )
    return bytes.fromhex("1A45DFA3") + bytes([0x80 | len(body)]) + body


def webm():
    return _ebml(b"webm")


def mkv():
    return _ebml(b"matroska")


def avi():
    return (
        b"RIFF" + struct.pack("<I", 100) + b"AVI LIST" + struct.pack("<I", 4) + b"hdrl" + b"\0" * 80
    )


# The page from the report: it reads the admin with the owner's session.
HTML_PAGE = (
    b"<!DOCTYPE html><html><head><title>poster</title></head><body>"
    b"<script>fetch('/en/admin/').then(r => r.text())</script></body></html>"
)
XML_DOCUMENT = b'<?xml version="1.0"?><catalog><item id="1"/></catalog>'
XSL_STYLESHEET = (
    b'<?xml version="1.0"?><xsl:stylesheet version="1.0" '
    b'xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:template match="/">'
    b"<html><script>alert(1)</script></html></xsl:template></xsl:stylesheet>"
)
JAVASCRIPT = b"fetch('/en/admin/').then(function (r) { return r.text(); });\n"
PLAIN_TEXT = b"Just some notes about the shop.\n"
PDF_DOCUMENT = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\ntrailer << /Root 1 0 R >>\n%%EOF\n"

CLEAN_SVG = (
    SVG_OPEN + ' width="10" height="10"><rect id="keep" width="10" height="10" fill="#c00"/></svg>'
).encode()


def svg(body, attributes="", prolog=""):
    """An SVG document with ``body`` inside, and a rect that must survive cleaning."""
    return (
        f'{prolog}{SVG_OPEN}{attributes} width="10" height="10">'
        f'<rect id="keep" width="10" height="10" fill="#c00"/>{body}</svg>'
    ).encode()


def upload(name, data, content_type="application/octet-stream"):
    return SimpleUploadedFile(name, data, content_type=content_type)


# ---------------------------------------------------------------------------
# Staff
# ---------------------------------------------------------------------------


def staff_with_categories(username, categories):
    """A staff member who may enter the admin and holds one role with ``categories``."""
    user = get_user_model().objects.create_user(
        username, f"{username}@staff.test.invalid", "not-a-real-password", is_staff=True
    )
    group = Group.objects.create(name=f"uploads-{username}")
    StaffRole.objects.create(
        group=group,
        display_name=f"Upload test role: {username}",
        can_access_admin=True,
        permission_categories=categories,
    )
    user.groups.add(group)
    invalidate_user_cache(user)  # role lookups are cached by pk across tests
    return user


def owner(username="upload-owner"):
    user = get_user_model().objects.create_superuser(
        username, f"{username}@staff.test.invalid", "not-a-real-password"
    )
    invalidate_user_cache(user)
    return user


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------


def stored_files():
    """Every file under MEDIA_ROOT, relative to it."""
    root = Path(settings.MEDIA_ROOT)
    if not root.exists():
        return set()
    return {str(path.relative_to(root)) for path in root.rglob("*") if path.is_file()}


def read_stored(field_file):
    """The bytes a FileField's file holds in storage."""
    with field_file.storage.open(field_file.name, "rb") as handle:
        return handle.read()


# ---------------------------------------------------------------------------
# What an SVG may contain once stored
# ---------------------------------------------------------------------------

ACTIVE_ELEMENTS = frozenset(
    {
        "script",
        "style",
        "foreignobject",
        "discard",
        "animate",
        "set",
        "animatetransform",
        "animatemotion",
        "animatecolor",
        "iframe",
        "embed",
        "object",
        "handler",
        "listener",
    }
)
_SAFE_DATA_IMAGE = re.compile(r"^data:image/(png|jpeg|jpg|gif|webp)[;,]", re.IGNORECASE)
_HREF_NAMES = ("href", "{http://www.w3.org/1999/xlink}href")


def _local(name):
    return name.rsplit("}", 1)[-1]


def active_content(svg_bytes):
    """List everything in a stored SVG that could run or load something.

    Parses the file (a substring search would miss ``onload`` after a newline and
    flag harmless text), then reports active elements, event-handler attributes
    in any namespace and case, links that leave the document other than inline
    PNG/JPEG/GIF/WebP images, and any DOCTYPE or stylesheet instruction.
    """
    problems = []
    raw = svg_bytes.lower()
    for marker in (b"<!doctype", b"<!entity", b"<!attlist", b"<?xml-stylesheet"):
        if marker in raw:
            problems.append(marker.decode())
    root = ElementTree.fromstring(svg_bytes)
    for element in root.iter():
        if not isinstance(element.tag, str):
            continue
        tag = _local(element.tag).lower()
        if element.tag.startswith("{") and not element.tag.startswith(f"{{{SVG_NS}}}"):
            problems.append(f"<{tag}> outside the SVG namespace")
        if tag in ACTIVE_ELEMENTS:
            problems.append(f"<{tag}>")
        for name, value in element.attrib.items():
            if _local(name).lower().startswith("on"):
                problems.append(f"{name} on <{tag}>")
            if name in _HREF_NAMES:
                compact = re.sub(r"[\x00-\x20]+", "", value)
                if not (compact.startswith("#") or _SAFE_DATA_IMAGE.match(compact)):
                    problems.append(f"{_local(name)}={value!r} on <{tag}>")
    return problems


def has_kept_drawing(svg_bytes):
    """True if the harmless rect every sample carries is still there."""
    root = ElementTree.fromstring(svg_bytes)
    return any(
        _local(el.tag) == "rect" and el.get("id") == "keep"
        for el in root.iter()
        if isinstance(el.tag, str)
    )
