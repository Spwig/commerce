"""JSON inside a <script> element can't end the element.

Views embedded ``json.dumps`` output with ``|safe`` in ``<script
type="application/json">`` blocks (menu builder, branding builder, element
builder, marketplace, translation editor, product pages and more). ``json.dumps``
leaves ``</script>`` as it is, so a menu item, product option or merchant UI
string could close the element and add markup. ``|script_json`` applies the
escapes of Django's ``json_script``. CSS staff write (header, footer, widget)
sits inside <style> elements the same way and goes through ``|style_css``.
"""

import json
import re
from pathlib import Path

import pytest
from django.conf import settings
from django.template import Context, Template

from core.templatetags.script_json import json_for_script


def test_json_in_a_script_element_cannot_close_the_element():
    value = json.dumps({"name": "</script><script>alert(1)</script>", "n": "a & b <!--"})

    embedded = json_for_script(value)

    assert "</script" not in embedded.lower() and "<!--" not in embedded
    assert json.loads(embedded) == json.loads(value)


def test_script_json_serialises_values_that_are_not_json_text_yet():
    rendered = Template("{% load script_json %}{{ value|script_json }}").render(
        Context({"value": ["</script>", 1, None]})
    )
    assert json.loads(rendered) == ["</script>", 1, None]
    assert "</script" not in rendered


# Templates that may still print raw JS inside a <script> element: the page's
# own custom script (owner-only layout config) and the vendored API docs page.
_SCRIPT_SAFE_ALLOWED = {
    "page_builder/templates/page_builder/page.html",
    "templates/drf_spectacular/redoc.html",
}
_SKIP_DIRS = {"staticfiles", "node_modules", "components_data", "help_content", "media", ".git"}


def test_no_template_prints_unescaped_values_inside_a_script_element():
    root = Path(settings.BASE_DIR)
    script_re = re.compile(r"<script\b[^>]*>(.*?)</script>", re.S | re.I)
    safe_re = re.compile(r"\{\{[^{}]*\|\s*safe\s*\}\}")
    offenders = []
    for path in root.rglob("*.html"):
        relative = path.relative_to(root)
        if relative.parts[0] in _SKIP_DIRS or str(relative) in _SCRIPT_SAFE_ALLOWED:
            continue
        text = path.read_text(errors="replace")
        for match in script_re.finditer(text):
            if safe_re.search(match.group(1)):
                offenders.append(str(relative))
    assert offenders == [], "Use |script_json (or json_script) for JSON inside <script>"


@pytest.mark.django_db
def test_the_translation_editor_config_keeps_a_script_payload_inside_its_json():
    from django.template.loader import render_to_string
    from django.test import RequestFactory

    payload = json.dumps([{"code": "xx", "name": "</script><script>alert(1)</script>"}])
    html = render_to_string(
        "admin/includes/translation_editor_init.html",
        {
            "has_translation_support": True,
            "translation_object_id": 1,
            "translation_model_type": "catalog.product",
            "available_languages_json": payload,
            "translatable_fields": json.dumps(["name"]),
            "request": RequestFactory().get("/"),
        },
    )

    block = re.search(
        r'<script type="application/json" id="translation-editor-init-config"[^>]*>(.*?)</script>',
        html,
        re.S,
    ).group(1)
    assert (
        json.loads(block)["availableLanguages"][0]["name"] == "</script><script>alert(1)</script>"
    )
    assert html.count("<script") == 2  # the config block and the editor's script file


@pytest.mark.django_db
def test_the_form_data_island_cannot_close_its_script_element():
    from form_builder.templatetags.form_builder_tags import form_data_json

    output = str(form_data_json({"fields": [{"label": "</script><script>alert(1)</script>"}]}))

    assert "</script" not in output
    assert json.loads(output)["fields"][0]["label"] == "</script><script>alert(1)</script>"


def test_the_theme_widget_config_cannot_close_its_script_element():
    from design.templatetags.theme_tags import json_encode

    output = str(json_encode({"placeholder": "</script><svg onload=alert(1)>"}))

    assert "</script" not in output and "<svg" not in output
    assert json.loads(output) == {"placeholder": "</script><svg onload=alert(1)>"}
    assert json.loads(str(json_encode("plain string"))) == "plain string"


@pytest.mark.django_db
def test_header_css_cannot_close_its_style_element():
    from django.template.loader import render_to_string
    from django.test import RequestFactory

    from design.header_footer_models import HeaderTemplate

    header = HeaderTemplate.objects.create(
        name="H",
        slug="h-css",
        custom_css='a { content: "x" } </style><iframe srcdoc="x"></iframe><style>',
    )
    request = RequestFactory().get("/")
    request.LANGUAGE_CODE = "en"

    html = render_to_string(
        "design/components/header.html", {"header": header, "zones": {}, "request": request}
    )

    assert "</style><iframe" not in html
    assert "\\3c /style>" in html
