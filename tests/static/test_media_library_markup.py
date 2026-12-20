"""Media titles, alt text and file names never reach the page as markup.

The media library put a media item's title and alt text into innerHTML, and the
preview read the title back as text and inserted it as markup again. A member of
staff who could upload media (any area with a media picker) could title an image
``<iframe srcdoc="<script src=...>">`` and run script as whoever opened the
library. These checks read the scripts' source (the test image has no browser).
"""

import re
from pathlib import Path

from django.conf import settings

STATIC = Path(settings.BASE_DIR)
MEDIA_LIBRARY = STATIC / "media_library/static/media_library/js/media-library.js"
UPLOAD_QUEUE = STATIC / "media_library/static/media_library/js/upload-queue.js"
ADMIN_UTILS = STATIC / "core/static/core/admin/js/admin-utils.js"


def _source(path):
    return path.read_text(encoding="utf-8")


def _method(source, name):
    start = re.search(rf"\n  (?:async )?{name}\(", source).start()
    end = source.index("\n  }\n", start)
    return source[start:end]


def test_a_media_tile_is_built_without_markup():
    tile = _method(_source(MEDIA_LIBRARY), "createMediaItem")

    assert "innerHTML" not in tile
    assert "titleEl.textContent = item.title" in tile
    assert "img.setAttribute('alt', altText)" in tile


def test_the_preview_title_goes_back_in_as_text():
    preview = _method(_source(MEDIA_LIBRARY), "showPreview")

    assert "${title}" not in preview
    assert ".textContent = title" in preview


def test_preview_image_attributes_are_escaped():
    image = _method(_source(MEDIA_LIBRARY), "createImagePreview")

    for raw in re.findall(r"\$\{([^}]*)\}", image):
        assert raw.startswith("esc("), raw


def test_upload_file_names_are_set_as_text():
    assert "${filename}" not in _source(MEDIA_LIBRARY)
    assert "${this.truncateFilename(item.file.name" not in _source(UPLOAD_QUEUE)


def test_admin_pages_have_one_shared_escape_helper():
    source = _source(ADMIN_UTILS)
    helper = source[source.index("escapeHtml(value) {") :]
    helper = helper[: helper.index("\n    },")]

    for character, entity in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"), ('"', "&quot;")):
        assert f"/{character}/g, '{entity}'" in helper
    assert "/'/g, '&#39;'" in helper
