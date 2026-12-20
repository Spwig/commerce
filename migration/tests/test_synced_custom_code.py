"""A store sync never brings in custom scripts or custom widget HTML.

A page's script, a custom widget's script and HTML, and a placement's script
run on storefront pages for every visitor, so only the owner may set them, in
the admin. A sync (whoever started it) keeps this store's own and drops the
other store's.
"""

import pytest

from design.header_footer_models import HeaderTemplate, Widget, WidgetPlacement
from migration.sync.serializers.design_layout import DesignLayoutSerializer
from migration.sync.serializers.page_content import PageContentSerializer
from page_builder.models import Page

REMOTE_SCRIPT = "alert('remote')"


@pytest.mark.django_db
def test_a_synced_page_keeps_this_stores_script():
    local = Page.objects.create(
        title="About", slug="about-sync", layout_config={"custom_js": "local()"}
    )
    serializer = PageContentSerializer()

    serializer._import_page(
        {"title": "About", "slug": "about-sync", "layout_config": {"custom_js": REMOTE_SCRIPT}}
    )
    serializer._import_page(
        {"title": "New", "slug": "new-sync", "layout_config": {"custom_js": REMOTE_SCRIPT, "a": 1}}
    )

    local.refresh_from_db()
    assert local.layout_config == {"custom_js": "local()"}
    assert Page.objects.get(slug="new-sync").layout_config == {"a": 1}


@pytest.mark.django_db
def test_a_synced_custom_widget_keeps_this_stores_code():
    Widget.objects.create(
        name="Code", widget_type="custom", config={"javascript": "local()"}, content="<p>Local</p>"
    )
    serializer = DesignLayoutSerializer()
    remote = {"config": {"javascript": REMOTE_SCRIPT}, "content": "<script>x()</script>"}

    serializer._import_widget({"name": "Code", "widget_type": "custom", **remote})
    serializer._import_widget({"name": "New code", "widget_type": "custom", **remote})

    kept = Widget.objects.get(name="Code")
    added = Widget.objects.get(name="New code")
    assert (kept.config, kept.content) == ({"javascript": "local()"}, "<p>Local</p>")
    assert (added.config, added.content) == ({}, "")


@pytest.mark.django_db
def test_synced_header_placements_and_drafts_bring_no_scripts():
    widget = Widget.objects.create(name="Code", widget_type="custom")
    zone = [{"widget_id": widget.pk, "config": {"javascript": REMOTE_SCRIPT}}]

    DesignLayoutSerializer()._import_header(
        {
            "name": "Synced",
            "slug": "synced-header",
            "draft_data": {"zones": {"main-header_right": zone}},
            "published_data": {"zones": {"main-header_right": zone}},
            "_placements": [
                {
                    "_widget_name": "Code",
                    "zone": "main-header_right",
                    "override_config": {"javascript": REMOTE_SCRIPT, "id": "x"},
                }
            ],
        },
        files={},
    )

    header = HeaderTemplate.objects.get(slug="synced-header")
    assert header.draft_data["zones"]["main-header_right"][0]["config"] == {}
    assert header.published_data["zones"]["main-header_right"][0]["config"] == {}
    assert WidgetPlacement.objects.get(header=header).override_config == {"id": "x"}
