"""
SVG sanitiser for uploaded images (media library and store logo).

A browser runs script from an SVG that is opened on its own, so an uploaded SVG
is never stored as sent. It is parsed as XML (no DTD entities, no external
references), rebuilt from what can only draw, and that rebuilt copy is what gets
stored:

- every attribute whose name starts with "on" is dropped, in any namespace;
- script, style, foreignObject, discard and the animation elements are removed,
  as is anything outside the SVG namespace (XHTML included). Plain ``.class``
  rules from a ``<style>`` element (what Illustrator and Inkscape export) are
  first copied onto the matching elements' style attributes, so colours survive;
- href / xlink:href may only point inside the document (``#id``) or hold a
  ``data:image/png|jpeg|gif|webp`` URL; ``<use>`` of another document is removed;
- style attributes that could load or run anything are dropped;
- comments, processing instructions (e.g. xml-stylesheet) and the DOCTYPE are
  not carried over.
"""

import logging
import re
import xml.etree.ElementTree as ET  # builds and writes the clean copy; parsing uses defusedxml

import tinycss2
from defusedxml import DefusedXmlException
from defusedxml.ElementTree import ParseError
from defusedxml.ElementTree import fromstring as _safe_fromstring

logger = logging.getLogger(__name__)

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
XML_NS = "http://www.w3.org/XML/1998/namespace"

# Elements that run script, embed another document, or change the drawing after
# it loads. Compared by local name, lower-cased, in any namespace.
REMOVED_ELEMENTS = frozenset(
    {
        "script",
        "style",
        "foreignobject",
        "discard",
        "animate",
        "animatecolor",
        "animatemotion",
        "animatetransform",
        "set",
        "handler",
        "listener",
        "iframe",
        "embed",
        "object",
    }
)

# Namespaced attributes that are kept (written back with these prefixes). Every
# other namespaced attribute is dropped.
_KEPT_NAMESPACED_ATTRIBUTES = {
    f"{{{XLINK_NS}}}href": "xlink:href",
    f"{{{XML_NS}}}space": "xml:space",
    f"{{{XML_NS}}}lang": "xml:lang",
}

_HREF_ATTRIBUTES = frozenset({"href", f"{{{XLINK_NS}}}href"})

# Whitespace and control characters, which browsers ignore inside a URL scheme
# ("java\tscript:" is still javascript:).
_URL_NOISE = re.compile(r"[\x00-\x20\x7f-\x9f]+")
_SAFE_DATA_IMAGE = re.compile(r"^data:image/(png|jpe?g|gif|webp)[;,]", re.IGNORECASE)
_STYLE_NOISE = re.compile(r"[\s\x00-\x1f\x7f\\]+")
_UNSAFE_STYLE = ("expression(", "javascript:", "behavior:", "-moz-binding", "@import")
_CLASS_SELECTOR = re.compile(r"^\.(-?[_a-zA-Z][_a-zA-Z0-9-]*)$")


class SVGRejected(ValueError):
    """The upload is not an SVG that can be stored."""


def _split(name):
    """Split an ElementTree name into (namespace or None, local name)."""
    if name.startswith("{"):
        namespace, _, local = name[1:].partition("}")
        return namespace, local
    return None, name


def _is_unsafe_style(value):
    normalised = _STYLE_NOISE.sub("", value).lower()
    return any(marker in normalised for marker in _UNSAFE_STYLE)


def _class_rules(root, svg_namespace):
    """Read the plain ``.class { ... }`` rules from the SVG's <style> elements.

    Returns ``[(class name, "prop:value;...")]`` in stylesheet order. Anything
    else in the stylesheet (other selectors, @rules) is not carried over.
    """
    rules = []
    for element in root.iter():
        if not isinstance(element.tag, str):
            continue
        namespace, local = _split(element.tag)
        if namespace != svg_namespace or local.lower() != "style":
            continue
        stylesheet = "".join(element.itertext())
        for rule in tinycss2.parse_stylesheet(stylesheet, skip_comments=True, skip_whitespace=True):
            if rule.type != "qualified-rule":
                continue
            selectors = [part.strip() for part in tinycss2.serialize(rule.prelude).split(",")]
            names = [m.group(1) for m in map(_CLASS_SELECTOR.match, selectors) if m]
            if not names or len(names) != len(selectors):
                continue
            declarations = []
            for declaration in tinycss2.parse_declaration_list(
                rule.content, skip_comments=True, skip_whitespace=True
            ):
                if declaration.type != "declaration":
                    continue
                text = f"{declaration.name}:{tinycss2.serialize(declaration.value).strip()}"
                if declaration.important:
                    text += " !important"
                if not _is_unsafe_style(text):
                    declarations.append(text)
            if declarations:
                rules.extend((name, ";".join(declarations)) for name in names)
    return rules


def _clean_href(value):
    """Return the href if it stays inside the document or is an inline image."""
    cleaned = _URL_NOISE.sub("", value)
    if cleaned.startswith("#") or _SAFE_DATA_IMAGE.match(cleaned):
        return cleaned
    return None


def _clean_attributes(element, removed, class_rules=()):
    """Return the attributes of ``element`` that are safe to keep, with output names."""
    kept = {}
    for name, value in element.attrib.items():
        namespace, local = _split(name)
        if local.lower().startswith("on"):
            removed.append(f"{local} attribute")
            continue
        if namespace is not None:
            out_name = _KEPT_NAMESPACED_ATTRIBUTES.get(name)
            if out_name is None:
                continue  # editor metadata (inkscape:, sodipodi:) and anything unknown
        else:
            out_name = local
        if name in _HREF_ATTRIBUTES:
            cleaned = _clean_href(value)
            if cleaned is None:
                removed.append(f"{local} link")
                continue
            value = cleaned
        elif local.lower() == "style":
            if _is_unsafe_style(value):
                removed.append("style attribute")
                continue
        kept[out_name] = value

    # The <style> element is removed: its class rules go first in the style
    # attribute, so the element's own style still wins, as it did before.
    classes = set(element.get("class", "").split())
    inherited = [declarations for name, declarations in class_rules if name in classes]
    if inherited:
        own = kept.get("style", "").strip()
        kept["style"] = ";".join(inherited + ([own] if own else []))
    return kept


def _is_kept_element(element, svg_namespace, removed):
    namespace, local = _split(element.tag)
    if namespace != svg_namespace:
        removed.append(f"<{local}> outside SVG")
        return False
    if local.lower() in REMOVED_ELEMENTS:
        removed.append(f"<{local}>")
        return False
    if local.lower() == "use":
        hrefs = [element.get(name) for name in _HREF_ATTRIBUTES if element.get(name) is not None]
        if not hrefs or not all(_URL_NOISE.sub("", h).startswith("#") for h in hrefs):
            removed.append("<use> of another document")
            return False
    return True


def _copy_clean(source, target, svg_namespace, removed, class_rules):
    """Copy the kept children of ``source`` into ``target``."""
    previous = None
    for child in source:
        if not isinstance(child.tag, str):
            continue
        if not _is_kept_element(child, svg_namespace, removed):
            # Keep the text that followed the removed element (it belongs to the parent).
            if child.tail:
                if previous is not None:
                    previous.tail = (previous.tail or "") + child.tail
                else:
                    target.text = (target.text or "") + child.tail
            continue
        _, local = _split(child.tag)
        copy = ET.SubElement(target, local, _clean_attributes(child, removed, class_rules))
        copy.text = child.text
        copy.tail = child.tail
        _copy_clean(child, copy, svg_namespace, removed, class_rules)
        previous = copy


def _sanitize(svg_content):
    """Return (clean SVG bytes, list of what was removed)."""
    if isinstance(svg_content, str):
        svg_content = svg_content.encode("utf-8")
    try:
        root = _safe_fromstring(svg_content)
    except DefusedXmlException as exc:
        raise SVGRejected(
            "SVG files with DTD entities or external references are not allowed"
        ) from exc
    except (ParseError, ValueError, LookupError) as exc:
        # LookupError: the XML declaration names an encoding Python doesn't have
        # (or one that isn't a text encoding, such as "rot13" or "base64").
        raise SVGRejected(f"Invalid SVG file: {exc}") from exc
    except Exception as exc:
        # Whatever else the parser raises, the file is not one we can read.
        raise SVGRejected(f"Invalid SVG file: {type(exc).__name__}") from exc

    namespace, local = _split(root.tag)
    if local.lower() != "svg" or namespace not in (SVG_NS, None):
        raise SVGRejected("File is not an SVG (root element is not <svg>)")

    removed = []
    class_rules = _class_rules(root, namespace)
    attributes = _clean_attributes(root, removed, class_rules)
    clean_root = ET.Element("svg", {"xmlns": SVG_NS, "xmlns:xlink": XLINK_NS, **attributes})
    clean_root.text = root.text
    try:
        _copy_clean(root, clean_root, namespace, removed, class_rules)
        data = ET.tostring(clean_root, encoding="utf-8", xml_declaration=True)
    except RecursionError as exc:
        raise SVGRejected("SVG file is nested too deeply") from exc
    return data, removed


def sanitize_svg(svg_content: bytes) -> bytes:
    """Rebuild an uploaded SVG from the parts that can only draw.

    Returns the clean SVG as UTF-8 bytes; store this, never the upload.
    Raises ``SVGRejected`` (a ``ValueError``) if the file is not a well-formed SVG
    or uses DTD entities or external references.
    """
    data, removed = _sanitize(svg_content)
    if removed:
        logger.info("SVG sanitised; removed: %s", ", ".join(sorted(set(removed))))
    return data


def is_svg_safe(svg_content: bytes) -> tuple[bool, str]:
    """Report whether sanitising the SVG would remove anything.

    Kept for callers that only want a yes/no; uploads must store the output of
    ``sanitize_svg`` rather than the original bytes.
    """
    try:
        _, removed = _sanitize(svg_content)
    except SVGRejected as exc:
        return False, str(exc)
    if removed:
        return False, "Contains " + ", ".join(sorted(set(removed)))
    return True, "No active content found"
