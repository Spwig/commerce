"""The SVG sanitiser: what it keeps, what it removes, and what it refuses.

A browser that opens an SVG on its own runs any script in it, with the session of
whoever is signed in to the store's domain. The media library and the store logo
upload both store ``sanitize_svg``'s output instead of the upload. Before this,
the media library looked for substrings ("onload=", "<script"), so ``onload``
after a newline, ``onbegin``, a namespaced script and the like got through, and
the original bytes were stored.

Every sample carries a harmless ``<rect id="keep">``: each test checks the
drawing survived as well as that the attack is gone, so a sanitiser that threw
everything away could not pass.
"""

from xml.etree import ElementTree

import pytest

from media_library.svg_sanitizer import SVGRejected, sanitize_svg
from tests.upload_safety import SVG_OPEN, active_content, has_kept_drawing, svg

pytestmark = [pytest.mark.unit, pytest.mark.media_library]


def _clean(document):
    cleaned = sanitize_svg(document)
    assert has_kept_drawing(cleaned), cleaned
    return cleaned


def _clean_or_refused(document):
    """The sanitised bytes, or None if the sanitiser refused the file outright."""
    try:
        return _clean(document)
    except SVGRejected:
        return None


# ---------------------------------------------------------------------------
# Elements that run script, embed a document or change the drawing after load
# ---------------------------------------------------------------------------

ACTIVE_ELEMENT_SAMPLES = {
    "script": "<script>fetch('/en/admin/')</script>",
    "script with an svg: prefix": (
        '<s:script xmlns:s="http://www.w3.org/2000/svg">alert(1)</s:script>'
    ),
    "XHTML script": '<script xmlns="http://www.w3.org/1999/xhtml">alert(1)</script>',
    "style": "<style>@import url(https://attacker.example/x.css);</style>",
    "foreignObject with an HTML page": (
        "<foreignObject width='10' height='10'>"
        "<body xmlns='http://www.w3.org/1999/xhtml'><script>alert(1)</script>"
        "<iframe src='javascript:alert(1)'></iframe></body></foreignObject>"
    ),
    "discard": '<discard begin="0s" onbegin="alert(1)"/>',
    "animate": '<animate attributeName="href" values="javascript:alert(1)" begin="0s"/>',
    "set": '<set attributeName="onmouseover" to="alert(1)"/>',
    "animateTransform": '<animateTransform attributeName="transform" type="rotate" onend="x"/>',
    "animateMotion": '<animateMotion path="M0,0 L1,1" onrepeat="alert(1)"/>',
}


@pytest.mark.parametrize("name", ACTIVE_ELEMENT_SAMPLES)
def test_active_elements_are_removed(name):
    cleaned = _clean(svg(ACTIVE_ELEMENT_SAMPLES[name]))

    assert active_content(cleaned) == []
    assert b"alert" not in cleaned and b"/en/admin/" not in cleaned


def test_an_svg_with_an_svg_prefix_throughout_keeps_its_drawing_but_not_its_script():
    document = (
        b'<s:svg xmlns:s="http://www.w3.org/2000/svg"><s:script>alert(1)</s:script>'
        b'<s:rect id="keep" width="1" height="1"/></s:svg>'
    )

    cleaned = _clean(document)

    assert active_content(cleaned) == []


def test_class_rules_from_a_removed_style_element_are_copied_onto_the_elements():
    """What Illustrator and Inkscape export: colours live in a <style> block."""
    document = (
        f"{SVG_OPEN}><style>.cls-1{{fill:#ff0000}} .cls-2{{stroke:#00ff00;stroke-width:2}}"
        "</style><rect id='keep' class='cls-1' width='1' height='1'/>"
        "<circle class='cls-2' r='1' style='opacity:0.5'/></svg>"
    ).encode()

    cleaned = _clean(document)

    assert active_content(cleaned) == []
    root = ElementTree.fromstring(cleaned)
    rect = next(el for el in root.iter() if el.get("id") == "keep")
    circle = next(el for el in root.iter() if el.tag.endswith("circle"))
    assert _declarations(rect.get("style")) == [("fill", "#ff0000")]
    # The class rules go first, so the element's own style still wins.
    assert _declarations(circle.get("style")) == [
        ("stroke", "#00ff00"),
        ("stroke-width", "2"),
        ("opacity", "0.5"),
    ]


def _declarations(style):
    pairs = (part.split(":", 1) for part in (style or "").split(";") if part.strip())
    return [(name.strip(), value.strip()) for name, value in pairs]


# ---------------------------------------------------------------------------
# Event handler attributes
# ---------------------------------------------------------------------------

EVENT_HANDLER_SAMPLES = {
    "onload": ('onload="alert(1)"', ""),
    "upper case": ('ONLOAD="alert(1)"', ""),
    "mixed case": ('OnLoad="alert(1)"', ""),
    "after a newline": ('\nonload="alert(1)"', ""),
    "after a tab": ('\tonload="alert(1)"', ""),
    "onbegin": ("", '<rect width="1" height="1" onbegin="alert(1)"/>'),
    "onanimationstart": ("", '<rect width="1" height="1" onanimationstart="alert(1)"/>'),
    "onfocusin": ("", '<a href="#keep" onfocusin="alert(1)"><text>x</text></a>'),
    "onclick on a nested element": ("", '<g><g><rect onclick="alert(1)"/></g></g>'),
    "in another namespace": (
        ' xmlns:ev="http://www.w3.org/2001/xml-events" ev:onload="alert(1)"',
        "",
    ),
    "in the xlink namespace": ("", '<rect xlink:onclick="alert(1)" width="1" height="1"/>'),
    "in the xml namespace": ("", '<rect xml:onclick="alert(1)" width="1" height="1"/>'),
}


@pytest.mark.parametrize("name", EVENT_HANDLER_SAMPLES)
def test_event_handler_attributes_are_removed(name):
    on_root, body = EVENT_HANDLER_SAMPLES[name]

    cleaned = _clean(svg(body, attributes=" " + on_root if on_root else ""))

    assert active_content(cleaned) == []
    assert b"alert" not in cleaned


@pytest.mark.parametrize(
    "document",
    [
        f'{SVG_OPEN}/onload="alert(1)"><rect id="keep" width="1" height="1"/></svg>',
        f'{SVG_OPEN}><rect id="keep" width="1" height="1"/><rect/onclick="alert(1)"/></svg>',
    ],
    ids=["slash before onload on the root", "slash before onclick on a child"],
)
def test_an_event_handler_after_a_slash_never_survives(document):
    """Browsers' HTML parser reads ``<svg/onload=...>`` as an attribute. XML
    calls it malformed. Either way nothing with a handler may come out."""
    cleaned = _clean_or_refused(document.encode())

    assert cleaned is None or active_content(cleaned) == []


# ---------------------------------------------------------------------------
# Links
# ---------------------------------------------------------------------------

SCRIPT_LINKS = {
    "javascript: href": 'href="javascript:alert(1)"',
    "javascript: xlink:href": 'xlink:href="javascript:alert(1)"',
    "mixed-case scheme": 'href="JaVaScRiPt:alert(1)"',
    "scheme split by a tab": 'href="java&#9;script:alert(1)"',
    "scheme split by a newline": 'xlink:href="java&#10;script:alert(1)"',
    "scheme split by a carriage return": 'href="java&#13;script:alert(1)"',
    "leading spaces": 'href=" &#32;javascript:alert(1)"',
    "character references": 'href="&#106;avascript:alert(1)"',
    "vbscript:": 'href="vbscript:msgbox(1)"',
    "vbscript: split by a tab": 'xlink:href="vb&#9;script:msgbox(1)"',
    "data: HTML page": 'href="data:text/html,&lt;script&gt;alert(1)&lt;/script&gt;"',
}


@pytest.mark.parametrize("name", SCRIPT_LINKS)
def test_links_that_run_script_are_removed(name):
    cleaned = _clean(svg(f"<a {SCRIPT_LINKS[name]}><text>Click</text></a>"))

    assert active_content(cleaned) == []
    assert b"script" not in cleaned.lower()
    assert b"<text>Click</text>" in cleaned  # the link's content stays


@pytest.mark.parametrize(
    "reference",
    [
        'href="https://attacker.example/sprite.svg#icon"',
        'xlink:href="//attacker.example/sprite.svg#icon"',
        'xlink:href="other.svg#icon"',
        'href="data:image/svg+xml;base64,PHN2Zy8+#icon"',
    ],
    ids=["https", "protocol-relative", "relative file", "data: SVG"],
)
def test_use_of_another_document_is_removed(reference):
    target = reference.split('"')[1]

    cleaned = _clean(svg(f"<use {reference}/>"))

    assert active_content(cleaned) == []
    assert target.encode() not in cleaned


def test_links_inside_the_document_are_kept():
    body = (
        '<defs><circle id="dot" r="1"/></defs><use href="#dot"/><use xlink:href="#dot"/>'
        '<a href="#keep"><text>top</text></a>'
    )

    cleaned = _clean(svg(body))

    assert active_content(cleaned) == []
    assert cleaned.count(b'href="#dot"') == 2
    assert b'<a href="#keep">' in cleaned


@pytest.mark.parametrize(
    "data_url",
    [
        "data:image/png;base64,iVBORw0KGgo=",
        "data:image/jpeg;base64,/9j/4AAQ",
        "data:image/gif;base64,R0lGODlh",
        "data:image/webp;base64,UklGRg==",
    ],
    ids=["png", "jpeg", "gif", "webp"],
)
def test_inline_raster_images_are_kept(data_url):
    cleaned = _clean(svg(f'<image width="1" height="1" href="{data_url}"/>'))

    assert f'href="{data_url}"'.encode() in cleaned


@pytest.mark.parametrize(
    "href",
    [
        "data:image/svg+xml;base64,PHN2ZyBvbmxvYWQ9YWxlcnQoMSk+",
        "data:text/html,x",
        "https://attacker.example/pixel.png",
    ],
    ids=["data: SVG", "data: HTML", "remote image"],
)
def test_other_image_sources_are_removed(href):
    cleaned = _clean(svg(f'<image width="1" height="1" href="{href}"/>'))

    assert active_content(cleaned) == []
    assert href.encode() not in cleaned


# ---------------------------------------------------------------------------
# Documents that are refused, and what is never carried over
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "document",
    [
        b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY boom "boom">]>'
        + SVG_OPEN.encode()
        + b"><text>&boom;</text></svg>",
        b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;">]>'
        + SVG_OPEN.encode()
        + b"><text>&b;</text></svg>",
        b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY file SYSTEM "file:///etc/passwd">]>'
        + SVG_OPEN.encode()
        + b"><text>&file;</text></svg>",
    ],
    ids=["internal entity", "nested entities", "external entity"],
)
def test_svgs_that_declare_entities_are_refused(document):
    with pytest.raises(SVGRejected):
        sanitize_svg(document)


@pytest.mark.parametrize(
    "document",
    [
        b'<svg xmlns="http://www.w3.org/2000/svg"><rect></svg>',
        b"not an svg at all",
        b"",
        b'<html xmlns="http://www.w3.org/1999/xhtml"><body><script>alert(1)</script></body></html>',
        b"<?xml version='1.0'?><catalog/>",
    ],
    ids=["not well-formed", "plain text", "empty", "XHTML page", "other XML"],
)
def test_files_that_are_not_well_formed_svg_are_refused(document):
    with pytest.raises(SVGRejected):
        sanitize_svg(document)


def test_a_doctype_and_its_attribute_defaults_are_not_carried_over():
    """An ATTLIST default puts onload on every <svg> of the original file."""
    document = svg(
        "",
        prolog='<?xml version="1.0"?><!DOCTYPE svg [<!ATTLIST svg onload CDATA "alert(1)">]>',
    )

    cleaned = _clean_or_refused(document)

    assert cleaned is None or (active_content(cleaned) == [] and b"alert" not in cleaned)


def test_a_public_doctype_is_dropped_from_the_clean_copy():
    document = svg(
        "",
        prolog=(
            '<?xml version="1.0"?><!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" '
            '"http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">'
        ),
    )

    cleaned = _clean(document)

    assert b"DOCTYPE" not in cleaned


def test_stylesheet_processing_instructions_are_dropped():
    document = svg("", prolog='<?xml-stylesheet type="text/xsl" href="attack.xsl"?>')

    cleaned = _clean(document)

    assert active_content(cleaned) == []
    assert b"attack.xsl" not in cleaned


def test_a_clean_svg_keeps_its_drawing():
    document = svg('<circle cx="5" cy="5" r="4" fill="blue"/><path d="M0 0L10 10"/>')

    cleaned = _clean(document)

    assert active_content(cleaned) == []
    assert b"<circle" in cleaned and b'd="M0 0L10 10"' in cleaned
