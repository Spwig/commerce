"""The builder pages load AdminModal before the scripts that call it.

The visual builder and the rule builders are standalone pages: they don't extend
the admin base template, which is where ``admin-modal.js`` is loaded. Their
scripts call ``AdminModal.confirm``/``prompt``/``alert`` for Publish, Revert,
Delete and more, so without the script those buttons threw a ReferenceError and
did nothing.
"""

import re

import pytest
from django.urls import reverse

from page_builder.models import Page

pytestmark = pytest.mark.django_db

SCRIPT_SRC = re.compile(r'<script[^>]*\ssrc="([^"]+)"')
STYLESHEET_HREF = re.compile(r'<link[^>]*rel="stylesheet"[^>]*href="([^"]+)"')


def _index(sources, path):
    matches = [i for i, src in enumerate(sources) if path in src]
    assert len(matches) == 1, f"{path} is loaded {len(matches)} times: {sources}"
    return matches[0]


def _assert_admin_modal_loads_before(response, *callers):
    assert response.status_code == 200
    html = response.content.decode()
    scripts = SCRIPT_SRC.findall(html)
    admin_modal = _index(scripts, "core/admin/js/admin-modal")
    for caller in callers:
        assert admin_modal < _index(scripts, caller), f"admin-modal.js loads after {caller}"
    _index(STYLESHEET_HREF.findall(html), "core/admin/css/admin-toast")


def test_the_visual_builder_loads_admin_modal(merchant_browser):
    page = Page.objects.create(title="Spring sale", slug="spring-sale", status="draft")

    response = merchant_browser.get(
        reverse("page_builder_admin:visual_builder", kwargs={"page_id": page.pk})
    )

    _assert_admin_modal_loads_before(
        response,
        "page_builder/js/visual-builder",
        "page_builder/js/property_renderer",
        "page_builder/js/history/history-manager",
        "media_library/js/media-library",
    )


def test_the_rule_builder_loads_admin_modal(merchant_browser):
    response = merchant_browser.get(reverse("page_builder_admin:rule_builder"))

    _assert_admin_modal_loads_before(response, "page_builder/js/rule-builder.js")


def test_the_rule_builder_popup_loads_admin_modal(merchant_browser):
    response = merchant_browser.get(reverse("page_builder_admin:rule_builder_popup"))

    _assert_admin_modal_loads_before(response, "page_builder/js/rule-builder-popup")
