"""The one way to compile MJML to HTML: every email, preview and check goes through here.

``compile_mjml`` applies ``protect_mjml_attributes`` first, so a value that autoescape
escaped stays escaped in the HTML. Nothing else imports the MJML compiler itself (a test
checks this).
"""

import html
import re

from mjml.mjml2html import mjml_to_html

# The parts of an MJML document whose attributes end up in the HTML: the body, the default
# attributes in <mj-attributes>, which MJML copies onto the components of the body, and the
# head components that write theirs out: a font's link (<mj-font href>), an attribute
# added to elements of the body (<mj-html-attribute name>) and the width in a media query
# (<mj-breakpoint>). A selector (<mj-selector path>) only configures the compiler.
_MJML_EMITTED_PART_RE = re.compile(
    r"<mj-(body|attributes)\b.*?(?:</mj-\1\s*>|\Z)"
    r"|<mj-(?:font|html-attribute|breakpoint)\b[^<>]*>",
    re.IGNORECASE | re.DOTALL,
)

# The name of an HTML attribute, as <mj-html-attribute name> gives one
_HTML_ATTRIBUTE_NAME_RE = re.compile(r"[A-Za-z_:][-A-Za-z0-9_:.]*")

# An <mj-include>: MJML reads the file it names, any file of the server, into the email
_MJ_INCLUDE_RE = re.compile(r"<mj-include(?=[\s/>\x00]|$)", re.IGNORECASE)

# The opening tag of an MJML component. Its attribute values hold no raw < or > once the
# variables are in: autoescape writes them as &lt; and &gt;
_MJML_TAG_RE = re.compile(r"<mj-[^<>]*>", re.IGNORECASE)

# The name at the start of such a tag
_TAG_NAME_RE = re.compile(r"<mj-[\w-]*", re.IGNORECASE)

# One attribute of a tag and its quoted value
_ATTRIBUTE_RE = re.compile(r"""(\s([\w:.-]+)\s*=\s*)("[^"]*"|'[^']*')""")

# Attributes MJML reads itself and never writes into the HTML
_COMPILER_ATTRIBUTES = frozenset({"mj-class", "path"})

# An escaped quote or angle bracket, as autoescape or a template author writes one
_QUOTE_OR_BRACKET_RE = re.compile(
    r"&(quot|lt|gt|#0*(?:34|39|60|62)|#x0*(?:22|27|3c|3e));", re.IGNORECASE
)


def protect_mjml_attributes(mjml: str) -> str:
    """Keep the escaped quotes and angle brackets in MJML attributes escaped in the HTML.

    MJML decodes the attributes of its components once and writes them out as they are,
    so a quote that autoescape had escaped in a value, such as a customer's name in
    ``alt="{{ name }}"``, would end the attribute in the HTML. Encoding these once more
    leaves them escaped. Only attributes MJML writes into the HTML are touched: a selector
    in ``<mj-selector path>`` or an ``mj-class`` name is read by MJML as it is. Text and
    HTML inside a component need nothing: MJML escapes them again itself, and ``&amp;``
    is left alone, since a bare ``&`` ends no attribute.
    """

    def protect_attribute(match, tag_name):
        attribute, value = match.group(2).lower(), match.group(3)
        if attribute in _COMPILER_ATTRIBUTES:
            return match.group(0)
        if (
            tag_name == "mj-html-attribute"
            and attribute == "name"
            and not _HTML_ATTRIBUTE_NAME_RE.fullmatch(html.unescape(value[1:-1]))
        ):
            # MJML writes this name into elements of the body as it is: one with a space
            # or a quote would add attributes of its own. An empty name adds nothing.
            return match.group(1) + value[0] * 2
        return match.group(1) + _QUOTE_OR_BRACKET_RE.sub(r"&amp;\1;", value)

    def protect_tag(match):
        tag = match.group(0)
        name = _TAG_NAME_RE.match(tag)
        left_over = _ATTRIBUTE_RE.sub("", tag[name.end() :]).strip()
        if left_over not in (">", "/>"):
            # Attributes that don't read cleanly (a value without quotes, two attributes
            # without a space): protect the whole tag rather than guess where values are
            return _QUOTE_OR_BRACKET_RE.sub(r"&amp;\1;", tag)
        tag_name = name.group(0)[1:].lower()
        return _ATTRIBUTE_RE.sub(lambda m: protect_attribute(m, tag_name), tag)

    def protect_part(match):
        return _MJML_TAG_RE.sub(protect_tag, match.group(0))

    return _MJML_EMITTED_PART_RE.sub(protect_part, mjml)


class MJMLIncludeError(ValueError):
    """An MJML document asked to include a file."""


def refuse_mjml_includes(mjml: str) -> None:
    """Refuse an MJML document with an ``<mj-include>``.

    MJML would read the file it names, whichever file of the server, into the email; one
    that never ends (``/dev/zero``) would use up the memory. No email of the store
    includes one.
    """
    if _MJ_INCLUDE_RE.search(mjml):
        raise MJMLIncludeError("<mj-include> is not supported: put the content in the email")


def compile_mjml(mjml) -> dict:
    """Compile an MJML document to HTML, keeping escaped values escaped.

    ``mjml`` is the document, as a string or a file to read. Returns what the MJML
    compiler returns: ``html``, and ``errors`` for invalid MJML. A document with an
    ``<mj-include>`` is refused (``MJMLIncludeError``).
    """
    if hasattr(mjml, "read"):
        mjml = mjml.read()
    if isinstance(mjml, bytes):
        mjml = mjml.decode("utf-8")
    refuse_mjml_includes(mjml)
    return mjml_to_html(protect_mjml_attributes(mjml))
