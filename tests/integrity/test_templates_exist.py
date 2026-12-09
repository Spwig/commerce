"""Every template that the code names has to exist, or the page fails when someone opens it."""

import ast
from pathlib import Path

import pytest
from django.apps import apps
from django.template import TemplateDoesNotExist, TemplateSyntaxError
from django.template.loader import get_template

pytestmark = [pytest.mark.django_db, pytest.mark.integrity]

ROOT = Path(__file__).parents[2]

# Pages without a template from before this test. Nothing links to them. Don't add new ones.
KNOWN_MISSING = {
    "admin/email_system/template_restore_confirm.html",
    "admin/geoip/provider_dashboard.html",
    "admin/loyalty/analytics_dashboard.html",
    "admin/loyalty/campaign_analytics.html",
    "admin/loyalty/member_analytics.html",
    "admin/management/diagnostics.html",
    "admin/style_guide.html",
    "affiliate/merchant/program_affiliates.html",
    "affiliate/merchant/program_detail.html",
    "design/branding_preview_with_renderer.html",
    "design/page_preview_with_renderer.html",
    "design/preview/branding.html",
    "form_builder/render_form.html",
    "media_library/widgets/media_library_widget.html",
    "page_builder/element_wrapper.html",
    "page_builder/elements/element_debug.html",
}
# These come with installed components
FROM_COMPONENTS = "page_builder/utilities/"


def _named_templates():
    """Yield file and name for every template that the code of an installed app names."""
    for app in apps.get_app_configs():
        folder = Path(app.path)
        if not folder.is_relative_to(ROOT) or "site-packages" in folder.parts:
            continue
        for file in folder.rglob("*.py"):
            if {"tests", "migrations"} & set(file.relative_to(folder).parts) or "test" in file.stem:
                continue
            for node in ast.walk(ast.parse(file.read_text())):
                name = node.value if isinstance(node, ast.Constant) else None
                if (
                    isinstance(name, str)
                    and name.endswith(".html")
                    and "/" in name
                    and not set(name) & set(" {}*%:<>")
                    and not name.startswith(("/", ".", "http"))
                ):
                    yield file.relative_to(ROOT).as_posix(), name


def test_templates_that_the_code_names_exist():
    missing, checked = set(), 0
    for file, name in _named_templates():
        checked += 1
        try:
            get_template(name)
        except (TemplateDoesNotExist, TemplateSyntaxError) as error:
            if name not in KNOWN_MISSING and not name.startswith(FROM_COMPONENTS):
                missing.add(f"{file} names {name}: {error}")

    assert not missing, "\n".join(sorted(missing))
    assert checked >= 500  # guards against the loop quietly finding nothing
