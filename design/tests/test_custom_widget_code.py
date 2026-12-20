"""A custom widget's code is the store owner's alone, and runs from a script file.

Custom widgets print their HTML and run their JavaScript on every storefront page.
Any member of staff with Design access could set that JavaScript (on the widget,
or on a placement through the header/footer builder), and it ran inline with the
page's CSP nonce, so it ran for the owner too. Now only a superuser can create or
change a custom widget or a placement's script; everyone else's saves keep the
stored script (so the owner's existing scripts keep working), and the script is
loaded as a same-origin file. The builder preview cleans the HTML it is given and
never includes a script.
"""

import json

import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.template import Context
from django.test import Client, RequestFactory
from django.urls import reverse

from design.header_footer_admin import WidgetAdmin
from design.header_footer_models import HeaderTemplate, Widget, WidgetPlacement
from design.templatetags.theme_tags import render_widget
from design.widget_preview_service import WidgetPreviewRenderer
from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
SCRIPT = "document.title = 'owner script';"
STAFF_SCRIPT = "alert('staff')"


@pytest.fixture
def design_staff(db):
    user = get_user_model().objects.create_user(
        "design-only", "design-only@staff.test.invalid", "x", is_staff=True
    )
    group = Group.objects.create(name="design-only")
    StaffRole.objects.create(
        group=group,
        display_name="Design only",
        can_access_admin=True,
        permission_categories={"design": "full"},
    )
    user.groups.add(group)
    invalidate_user_cache(user)
    return user


@pytest.fixture
def owner(db):
    user = get_user_model().objects.create_superuser("widget-owner", "owner@test.invalid", "x")
    invalidate_user_cache(user)
    return user


def _signed_in(user):
    client = Client()
    client.force_login(user, backend=MODEL_BACKEND)
    return client


def _post_json(client, url, data, method="post"):
    return getattr(client, method)(url, json.dumps(data), content_type="application/json")


def _placement(widget, override_config=None, header=None):
    header = header or HeaderTemplate.objects.create(name="H", slug=f"h-{widget.pk}")
    return WidgetPlacement.objects.create(
        widget=widget,
        header=header,
        zone="main-header_right",
        override_config=override_config or {},
    )


def _render(placement):
    request = RequestFactory().get("/")
    request.LANGUAGE_CODE = "en"
    return str(render_widget(Context({"request": request}), placement))


@pytest.mark.django_db
def test_a_custom_widget_script_is_loaded_as_a_file_not_inline():
    widget = Widget.objects.create(
        name="Owner code", widget_type="custom", config={"javascript": SCRIPT}, content="<p>Hi</p>"
    )
    placement = _placement(widget)

    html = _render(placement)

    assert f'<script src="/api/design/widget-placements/{placement.pk}/script.js?v=' in html
    assert "owner script" not in html
    assert "nonce" not in html


@pytest.mark.django_db
def test_the_script_file_serves_the_placement_script():
    widget = Widget.objects.create(name="W", widget_type="custom", config={"javascript": "a()"})
    placement = _placement(widget, {"javascript": SCRIPT})

    response = Client().get(f"/api/design/widget-placements/{placement.pk}/script.js")

    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/javascript")
    assert response["X-Content-Type-Options"] == "nosniff"
    assert response.content.decode() == SCRIPT


@pytest.mark.django_db
@pytest.mark.parametrize(
    "fields",
    [
        {"widget_type": "text", "config": {"javascript": SCRIPT}},
        {"widget_type": "custom", "config": {"javascript": SCRIPT}, "is_active": False},
        {"widget_type": "custom", "config": {}},
    ],
)
def test_no_script_file_for_other_inactive_or_empty_widgets(fields):
    placement = _placement(Widget.objects.create(name="W", **fields))

    response = Client().get(f"/api/design/widget-placements/{placement.pk}/script.js")

    assert response.status_code == 404


@pytest.mark.django_db
def test_staff_cannot_add_a_script_to_a_new_placement(design_staff, owner):
    widget = Widget.objects.create(name="W", widget_type="custom")
    header = HeaderTemplate.objects.create(name="H", slug="h-new-placement")
    url = reverse("hf_api:widget_placement_create")
    data = {
        "widget_id": widget.pk,
        "header_id": header.pk,
        "zone": "main-header_right",
        "override_config": {"javascript": STAFF_SCRIPT, "id": "x"},
    }

    assert _post_json(_signed_in(design_staff), url, data).status_code == 201
    assert _post_json(_signed_in(owner), url, data).status_code == 201

    staff_placement, owner_placement = WidgetPlacement.objects.filter(header=header).order_by("pk")
    assert staff_placement.override_config == {"id": "x"}
    assert owner_placement.override_config["javascript"] == STAFF_SCRIPT


@pytest.mark.django_db
def test_staff_cannot_change_or_remove_a_placement_script(design_staff, owner):
    widget = Widget.objects.create(name="W", widget_type="custom")
    placement = _placement(widget, {"javascript": SCRIPT})
    url = reverse("hf_api:widget_placement_update", args=[placement.pk])
    staff = _signed_in(design_staff)

    _post_json(staff, url, {"override_config": {"javascript": STAFF_SCRIPT}}, "put")
    placement.refresh_from_db()
    assert placement.override_config == {"javascript": SCRIPT}

    _post_json(staff, url, {"override_config": {}}, "put")
    placement.refresh_from_db()
    assert placement.override_config == {"javascript": SCRIPT}

    _post_json(_signed_in(owner), url, {"override_config": {"javascript": "b()"}}, "put")
    placement.refresh_from_db()
    assert placement.override_config == {"javascript": "b()"}


@pytest.mark.django_db
def test_builder_drafts_and_publishing_keep_the_stored_script_for_staff(design_staff, owner):
    widget = Widget.objects.create(name="W", widget_type="custom", config={})
    header = HeaderTemplate.objects.create(name="H", slug="h-builder")
    placement = _placement(widget, {"javascript": SCRIPT}, header=header)
    zone = [
        {"id": placement.pk, "widget_id": widget.pk, "config": {"javascript": STAFF_SCRIPT}},
        {"widget_id": widget.pk, "config": {"javascript": STAFF_SCRIPT}},
    ]
    draft = {"zones": {"main-header_right": zone}}
    staff = _signed_in(design_staff)

    _post_json(staff, reverse("hf_api:header_builder", args=[header.pk]), draft)
    header.refresh_from_db()
    first, added = header.draft_data["zones"]["main-header_right"]
    assert first["config"] == {"javascript": SCRIPT}
    assert added["config"] == {}

    # A draft saved before this release can't change scripts when staff publish it.
    HeaderTemplate.objects.filter(pk=header.pk).update(draft_data=draft)
    staff.post(reverse("hf_api:header_publish", args=[header.pk]))
    scripts = sorted(
        p.override_config.get("javascript", "")
        for p in WidgetPlacement.objects.filter(header=header, is_active=True)
    )
    assert scripts == ["", SCRIPT]

    _post_json(_signed_in(owner), reverse("hf_api:header_builder", args=[header.pk]), draft)
    header.refresh_from_db()
    owner_first = header.draft_data["zones"]["main-header_right"][0]
    assert owner_first["config"] == {"javascript": STAFF_SCRIPT}


def _admin_form(user, data, instance=None):
    """The Widgets admin's own form, as ``user`` gets it."""
    request = RequestFactory().post("/")
    request.user = user
    form_class = WidgetAdmin(Widget, AdminSite()).get_form(request, instance)
    base = {
        "name": "W",
        "config": '{"title": "x"}',
        "content": "",
        "visibility_rules": "{}",
        "cache_duration": 300,
        "show_on_mobile": True,
        "show_on_tablet": True,
        "show_on_desktop": True,
        "is_active": True,
    }
    return form_class(data={**base, **data}, instance=instance)


@pytest.mark.django_db
def test_only_a_superuser_can_create_a_custom_widget(design_staff, owner):
    data = {"widget_type": "custom", "config": '{"javascript": "alert(1)"}'}

    assert not _admin_form(design_staff, data).is_valid()
    owner_form = _admin_form(owner, data)
    assert owner_form.is_valid(), owner_form.errors


@pytest.mark.django_db
def test_staff_cannot_turn_a_widget_into_a_custom_widget(design_staff):
    widget = Widget.objects.create(name="Text", widget_type="text")

    form = _admin_form(design_staff, {"widget_type": "custom"}, instance=widget)

    assert not form.is_valid()


@pytest.mark.django_db
def test_staff_can_still_edit_other_widgets(design_staff):
    widget = Widget.objects.create(name="Text", widget_type="text")

    form = _admin_form(design_staff, {"widget_type": "text"}, instance=widget)

    assert form.is_valid(), form.errors


@pytest.mark.django_db
def test_only_a_superuser_may_change_or_delete_a_custom_widget(design_staff, owner):
    widget = Widget.objects.create(name="W", widget_type="custom")
    widget_admin = WidgetAdmin(Widget, AdminSite())
    staff_request = RequestFactory().get("/")
    staff_request.user = design_staff
    owner_request = RequestFactory().get("/")
    owner_request.user = owner

    assert not widget_admin.has_change_permission(staff_request, widget)
    assert not widget_admin.has_delete_permission(staff_request, widget)
    assert widget_admin.has_change_permission(owner_request, widget)


@pytest.mark.django_db
def test_design_staff_cannot_set_a_custom_widget_config_by_ajax(design_staff, owner):
    widget = Widget.objects.create(name="W", widget_type="custom")
    url = reverse("design:widget_config", args=[widget.pk])
    body = {"config": {"javascript": "alert(1)"}}

    staff_response = _post_json(_signed_in(design_staff), url, body)
    widget.refresh_from_db()
    assert staff_response.status_code == 403
    assert widget.config == {}

    owner_response = _post_json(_signed_in(owner), url, body)
    widget.refresh_from_db()
    assert owner_response.status_code == 200
    assert widget.config == {"javascript": "alert(1)"}


@pytest.mark.django_db
def test_the_owner_is_warned_when_editing_a_custom_widget(owner):
    widget = Widget.objects.create(name="W", widget_type="custom")

    response = _signed_in(owner).get(reverse("admin:design_widget_change", args=[widget.pk]))

    assert response.status_code == 200
    messages = [str(m) for m in response.context["messages"]]
    assert any("JavaScript run on every storefront page" in m for m in messages)


PREVIEW_PAYLOAD = '<p>Hi</p><img src=x onerror="alert(1)"><iframe srcdoc="x"></iframe>'


@pytest.mark.django_db
@pytest.mark.parametrize(
    "widget_type,config",
    [
        ("custom", {"text": PREVIEW_PAYLOAD, "javascript": "alert('preview')"}),
        ("text", {"text": PREVIEW_PAYLOAD}),
        ("contact", {"map_embed": '<iframe srcdoc="&lt;script&gt;x()&lt;/script&gt;"></iframe>'}),
    ],
)
def test_the_builder_preview_cleans_html_and_never_includes_a_script(widget_type, config):
    html = str(WidgetPreviewRenderer().render(widget_type, config))

    lowered = html.lower()
    assert "<script" not in lowered and "onerror" not in lowered and "srcdoc" not in lowered
    assert "preview')" not in html


@pytest.mark.django_db
@pytest.mark.parametrize("widget_type", ["../../admin/base", "nonexistent", "", None])
def test_the_builder_preview_refuses_unknown_widget_types(widget_type):
    html = str(WidgetPreviewRenderer().render(widget_type, {}))

    assert 'class="widget-preview-error"' in html


@pytest.mark.django_db
def test_a_preview_error_shows_a_fixed_message_not_the_error_text(monkeypatch):
    from design import widget_preview_service

    def broken(*args, **kwargs):
        raise ValueError('<img src=x onerror="alert(1)">')

    monkeypatch.setattr(widget_preview_service, "render_to_string", broken)

    html = str(WidgetPreviewRenderer().render("text", {"text": "x"}))

    assert "onerror" not in html
    assert "Preview unavailable." in html
