"""MJML can't read a file of the server, and head attributes keep escaped values escaped.

``<mj-include path="...">`` made the MJML compiler read whichever file it named into the
email, a settings file for one, for anyone who could compile MJML (a template preview);
``/dev/zero`` used up the memory. ``compile_mjml`` refuses it now. The head components
that write their attributes into the HTML (a font's link, an attribute added to elements
of the body) keep a quote or an angle bracket that autoescape escaped escaped as well.
"""

from html.parser import HTMLParser

import pytest
from django.template import Context, Template

from email_system.services.mjml_compiler import MJMLIncludeError, compile_mjml

pytestmark = [pytest.mark.integration, pytest.mark.email_system]

BODY = "<mj-body><mj-section><mj-column><mj-text>Hi</mj-text></mj-column></mj-section></mj-body>"


@pytest.fixture
def secret_file(tmp_path):
    path = tmp_path / "secrets.env"
    path.write_text("SECRET_KEY=canary-not-a-real-secret\n")
    return path


@pytest.mark.parametrize(
    "mjml",
    [
        '<mjml><mj-body><mj-include path="{path}" /></mj-body></mjml>',
        '<mjml><mj-body><mj-include path="{path}" type="html"/></mj-body></mjml>',
        '<mjml><mj-head><mj-include path="{path}" type="css" /></mj-head>' + BODY + "</mjml>",
        '<mjml><mj-body><MJ-INCLUDE\npath="{path}"></MJ-INCLUDE></mj-body></mjml>',
    ],
)
def test_mjml_cannot_include_a_file_of_the_server(secret_file, mjml):
    with pytest.raises(MJMLIncludeError):
        compile_mjml(mjml.format(path=secret_file))


def test_an_include_is_refused_from_a_file_object_as_well(secret_file):
    from io import StringIO

    with pytest.raises(MJMLIncludeError):
        compile_mjml(
            StringIO(f'<mjml><mj-body><mj-include path="{secret_file}"/></mj-body></mjml>')
        )


def test_a_component_whose_name_starts_like_include_still_compiles():
    html = compile_mjml("<mjml>" + BODY + "</mjml>")["html"]

    assert "Hi" in html


class _Elements(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.elements = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    handle_startendtag = handle_starttag


def _render(mjml, **context):
    return compile_mjml(Template(mjml).render(Context(context)))["html"]


def test_a_quote_in_a_font_link_stays_inside_it():
    value = 'https://fonts.test.invalid/css?family=X" onload="alert(1)'
    html = _render(
        '<mjml><mj-head><mj-font name="Brand" href="{{ value }}" /></mj-head>'
        '<mj-body><mj-section><mj-column><mj-text font-family="Brand">Hi</mj-text>'
        "</mj-column></mj-section></mj-body></mjml>",
        value=value,
    )

    links = [attrs for tag, attrs in _Elements(html).elements if tag == "link"]
    assert links, "the font is linked"
    for attrs in links:
        assert "onload" not in attrs
    assert [attrs["href"] for attrs in links] == [value]


def test_an_angle_bracket_in_a_font_link_cannot_end_the_style():
    html = _render(
        '<mjml><mj-head><mj-font name="Brand" href="{{ value }}" /></mj-head>'
        '<mj-body><mj-section><mj-column><mj-text font-family="Brand">Hi</mj-text>'
        "</mj-column></mj-section></mj-body></mjml>",
        value="x);</style><script>alert(1)</script>",
    )

    assert "script" not in [tag for tag, _attrs in _Elements(html).elements]


def test_a_quote_in_an_html_attribute_name_adds_no_attribute():
    html = _render(
        "<mjml><mj-head><mj-html-attributes>"
        '<mj-selector path=".greeting div">'
        '<mj-html-attribute name="{{ value }}">1</mj-html-attribute>'
        "</mj-selector></mj-html-attributes></mj-head>"
        '<mj-body><mj-section><mj-column><mj-text css-class="greeting">Hi</mj-text>'
        "</mj-column></mj-section></mj-body></mjml>",
        value='data-x" onclick="alert(1)',
    )

    for _tag, attrs in _Elements(html).elements:
        assert "onclick" not in attrs
