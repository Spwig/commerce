"""Staff-written HTML is previewed where it cannot run, and staff-set links are checked.

The campaign builder put the compiled email (HTML that marketing staff write) and
each block's HTML into the admin page itself, and two storefront scripts sent
visitors to a staff-set URL whatever its scheme. These checks read the scripts'
source (the test image has no browser).
"""

from pathlib import Path

from django.conf import settings

ROOT = Path(settings.BASE_DIR)
BUILDER = ROOT / "email_marketing/static/email_marketing/js/builder.js"
REDIRECTS = [
    ROOT / "form_builder/static/form_builder/js/dynamic_form.js",
    ROOT / "page_builder/static/page_builder/js/elements/countdown-timer.js",
]


def test_the_campaign_preview_renders_in_a_sandboxed_frame():
    source = BUILDER.read_text(encoding="utf-8")

    assert "previewFrame.setAttribute('sandbox', '')" in source
    assert "previewFrame.srcdoc = res.html" in source
    assert "previewShadow" not in source


def test_campaign_blocks_are_cleaned_before_they_reach_the_canvas():
    source = BUILDER.read_text(encoding="utf-8")

    assert "innerHTML = block.html" not in source
    assert source.count("setBlockHtml(") >= 3  # definition + both render paths
    for blocked in ("script", "iframe", "object", "embed", "svg", "base", "form"):
        assert blocked in source.split("var BLOCKED_TAGS")[1].split(";")[0]


def test_storefront_redirects_only_follow_http_or_relative_urls():
    for path in REDIRECTS:
        source = path.read_text(encoding="utf-8")
        assert "isSafeUrl(url)" in source, path
        assert "parsed.protocol === 'http:' || parsed.protocol === 'https:'" in source, path
        assert "if (this.isSafeUrl(" in source, path
