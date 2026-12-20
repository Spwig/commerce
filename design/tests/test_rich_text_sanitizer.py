"""Rich text from the admin's editors comes out with its formatting and nothing that runs.

Product descriptions, blog posts, page text blocks, form paragraphs and
announcements are written by staff with limited rights and shown to everyone,
the store owner included. ``sanitize_rich_text`` / ``sanitize_basic_text`` clean
them on save and the ``rich_text`` / ``basic_text`` filters clean them again when
shown.
"""

import copy

import pytest
from django.template import Context, Template

from core.utils.url_safety import WEB_SCHEMES, is_safe_link_url, safe_link_url
from design.content_sanitizer import (
    sanitize_basic_text,
    sanitize_rich_text,
    sanitize_translated_fields,
)

# What the product editor typically produces (CKEditor 5 output).
TYPICAL_DESCRIPTION = (
    "<h2>Why you'll love it</h2>"
    "<p>Hand-made from <strong>organic cotton</strong> &amp; <i>recycled</i> fibres.</p>"
    "<ul><li>Machine washable</li><li>Fair-trade certified</li></ul>"
    "<ol><li>Measure</li><li>Order</li></ol>"
    '<p><a href="https://example.com/care" target="_blank" rel="noopener noreferrer">'
    'Care guide</a> or <a href="/pages/sizing/">sizing</a>.</p>'
    '<figure class="image image-style-side"><img src="/media/products/shirt.webp" '
    'alt="Shirt" width="600" height="400"><figcaption>Front view</figcaption></figure>'
    '<figure class="table"><table><thead><tr><th>Size</th><th>Chest</th></tr></thead>'
    "<tbody><tr><td>S</td><td>90 cm</td></tr></tbody></table></figure>"
    "<blockquote><p>Best shirt ever.</p></blockquote>"
    '<p style="text-align:center;"><span style="color:hsl(0, 75%, 60%);">Limited</span> '
    "<u>edition</u> <s>was</s> H<sub>2</sub>O x<sup>2</sup> <code>code</code></p>"
    '<p style="margin-left:40px;">Indented</p>'
)

PAYLOADS = [
    "<script>alert(1)</script>",
    '<img src=x onerror="alert(1)">',
    '<a href="javascript:alert(1)">x</a>',
    '<a href="java\tscript:alert(1)">x</a>',
    '<iframe srcdoc="&lt;script src=/static/x.js&gt;&lt;/script&gt;"></iframe>',
    '<iframe src="https://attacker.example/x"></iframe>',
    '<svg onload="alert(1)"></svg>',
    '<form action="https://attacker.example"><input name="password"></form>',
    '<object data="x.swf"></object><embed src="x.swf">',
    "<style>body{display:none}</style>",
    '<div style="position:fixed;top:0;left:0;width:100%;height:100%">Sign in again</div>',
    '<meta http-equiv="refresh" content="0;url=https://attacker.example">',
    '<base href="https://attacker.example/">',
    '<p onclick="alert(1)" data-x="1">text</p>',
]


def _assert_inert(html):
    lowered = html.lower()
    assert "<script" not in lowered
    assert "javascript:" not in lowered
    assert "onerror" not in lowered and "onload" not in lowered and "onclick" not in lowered
    assert "srcdoc" not in lowered
    assert "attacker.example" not in lowered
    assert "<svg" not in lowered and "<form" not in lowered and "<object" not in lowered
    assert "<embed" not in lowered and "<style" not in lowered and "<meta" not in lowered
    assert "<base" not in lowered
    assert "position:fixed" not in lowered.replace(" ", "")


def test_a_typical_product_description_survives_unchanged():
    assert sanitize_rich_text(TYPICAL_DESCRIPTION) == TYPICAL_DESCRIPTION


def test_cleaning_twice_changes_nothing():
    once = sanitize_rich_text(TYPICAL_DESCRIPTION + "".join(PAYLOADS))
    assert sanitize_rich_text(once) == once


@pytest.mark.parametrize("payload", PAYLOADS)
def test_rich_text_payloads_come_out_inert(payload):
    _assert_inert(sanitize_rich_text(f"<p>Before</p>{payload}<p>After</p>"))


def test_an_embedded_video_from_an_allowed_site_is_kept():
    embed = (
        '<figure class="media"><div style="position:relative;padding-bottom:56.2493%;height:0;">'
        '<iframe src="https://www.youtube.com/embed/abc123" frameborder="0" '
        'allow="autoplay; encrypted-media" allowfullscreen=""></iframe></div></figure>'
    )
    cleaned = sanitize_rich_text(embed)
    assert '<iframe src="https://www.youtube.com/embed/abc123"' in cleaned
    assert "position:relative" in cleaned


def test_embeds_follow_the_storefront_frame_policy(settings):
    policy = copy.deepcopy(settings.CONTENT_SECURITY_POLICY)
    policy["DIRECTIVES"]["frame-src"] = ["'self'"]
    settings.CONTENT_SECURITY_POLICY = policy

    # Hosts outside both the known video hosts and the frame policy are removed.
    cleaned = sanitize_rich_text('<iframe src="https://www.dailymotion.com/embed/abc123"></iframe>')

    assert "<iframe" not in cleaned


@pytest.mark.parametrize(
    "src",
    ["http://www.youtube.com/embed/x", "https://www.youtube.com.attacker.example/x", "/en/admin/"],
)
def test_frames_from_other_places_are_removed(src):
    assert "<iframe" not in sanitize_rich_text(f'<iframe src="{src}"></iframe>')


def test_announcement_text_keeps_bold_italic_and_colour():
    title = (
        '<p><strong>Free</strong> <i>shipping</i> <span style="color:hsl(0, 75%, 60%);">'
        "today</span> <u>only</u> <s>never</s></p>"
    )
    assert sanitize_basic_text(title) == title


def test_announcement_text_drops_links_images_and_other_styles():
    cleaned = sanitize_basic_text(
        '<p class="x" id="y"><a href="https://example.com">Sale</a>'
        '<img src="/media/x.png"><span style="color:red;background:url(x)">!</span></p>'
    )
    assert cleaned == '<p>Sale<span style="color:red;">!</span></p>'


@pytest.mark.parametrize("payload", PAYLOADS)
def test_announcement_payloads_come_out_inert(payload):
    _assert_inert(sanitize_basic_text(payload))


def test_translations_of_rich_fields_are_cleaned_and_others_kept():
    translations = {
        "es": {"title": "<script>alert(1)</script>Hola", "slug": "<b>keep</b>"},
        "_meta": "not a language",
    }

    sanitize_translated_fields(translations, ("title",), sanitize_rich_text)

    assert translations["es"]["title"] == "Hola"
    assert translations["es"]["slug"] == "<b>keep</b>"


def test_rich_text_filter_cleans_content_stored_before_it_was_cleaned_on_save():
    rendered = Template("{% load rich_text_tags %}{{ value|rich_text }}").render(
        Context({"value": '<p>Hi</p><img src=x onerror="alert(1)"><script>x()</script>'})
    )
    assert rendered == '<p>Hi</p><img src="x">'


def test_basic_text_filter_cleans_announcement_titles():
    rendered = Template("{% load rich_text_tags %}{{ value|basic_text }}").render(
        Context({"value": '<b>Sale</b><iframe srcdoc="x"></iframe>'})
    )
    assert rendered == "<b>Sale</b>"


@pytest.mark.parametrize(
    "url,expected",
    [
        ("https://example.com/x", "https://example.com/x"),
        ("/sale/", "/sale/"),
        ("mailto:shop@example.com", "mailto:shop@example.com"),
        ("tel:+441234", "tel:+441234"),
        ("javascript:alert(1)", ""),
        ("JavaScript:alert(1)", ""),
        (" javascript:alert(1)", ""),
        ("java\tscript:alert(1)", ""),
        ("\x01javascript:alert(1)", ""),
        ("data:text/html,<script>alert(1)</script>", ""),
        ("vbscript:x", ""),
        (None, ""),
        (42, ""),
    ],
)
def test_link_urls_keep_only_web_mail_phone_and_relative_links(url, expected):
    assert safe_link_url(url) == expected


def test_web_only_links_refuse_relative_and_mail_links():
    assert safe_link_url("/x", schemes=WEB_SCHEMES, allow_relative=False) == ""
    assert safe_link_url("mailto:a@b.c", schemes=WEB_SCHEMES, allow_relative=False) == ""
    assert safe_link_url("https://a.example", schemes=WEB_SCHEMES, allow_relative=False)
    assert is_safe_link_url("") and not is_safe_link_url("javascript:x")


@pytest.mark.parametrize(
    "embed",
    [
        # A src look-alike inside another attribute must not vouch for the real src.
        '<iframe title=\' src="https://www.youtube.com/x"\' src="https://attacker.example/">'
        "</iframe>",
        '<iframe src="https://attacker.example\\@www.youtube.com/"></iframe>',
        '<iframe src="https://user@www.youtube.com/embed/x"></iframe>',
        '<iframe src=" https://www.youtube.com/embed/x"></iframe>',
        '<iframe src="https://www.youtube.com/embed/x" sandbox="allow-scripts allow-top-navigation">'
        "</iframe>",
    ],
)
def test_frames_that_only_look_allowed_are_removed(embed):
    assert "<iframe" not in sanitize_rich_text(f"<p>x</p>{embed}")


@pytest.mark.parametrize(
    "style",
    [
        "position:fixed;top:0",
        "position:/**/fixed",
        "color:red;/**/position:fixed",
        "position: sticky",
        "position:absolute;top:0;left:0;width:100vw;height:100vh",
        "position:relative;top:-500px",
        "transform:translate(0,-500px)",
    ],
)
def test_text_cannot_be_lifted_over_the_page(style):
    cleaned = sanitize_rich_text(f'<div style="{style}">Sign in again</div>').replace(" ", "")

    for removed in ("fixed", "sticky", "absolute", "top:", "left:", "transform"):
        assert removed not in cleaned


def test_an_embedded_frame_may_fill_its_wrapper():
    embed = (
        '<div style="position:relative;padding-bottom:56%;height:0;">'
        '<iframe src="https://www.youtube.com/embed/x" '
        'style="position:absolute;width:100%;height:100%;top:0;left:0;"></iframe></div>'
    )
    cleaned = sanitize_rich_text(embed)
    assert "top:0;left:0;" in cleaned and "position:absolute" in cleaned
    assert 'sandbox="allow-scripts allow-same-origin allow-presentation allow-popups"' in cleaned


def test_rich_text_cannot_take_an_id_the_page_relies_on():
    cleaned = sanitize_rich_text('<p id="variants-data">[{"price": 0}]</p>')
    assert "id=" not in cleaned


@pytest.mark.parametrize("text", ["Salt & Pepper", "1 > 0", "Fish &amp; chips", "&lt;b&gt;"])
def test_plain_text_is_kept_exactly_as_typed(text):
    assert sanitize_rich_text(text) == text
    assert sanitize_basic_text(text) == text
