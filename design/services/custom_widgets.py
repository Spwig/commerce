"""Custom widgets: HTML and JavaScript the store owner adds to the header or footer.

A custom widget's code runs on every storefront page with the visitor's session,
and the store owner browses the same site, so only a superuser (the owner) may
create or change one, or change its script:

- the Widgets admin and the widget config endpoint refuse anyone else;
- the header/footer builder (draft save and publish) and the placement API keep
  the stored script for anyone else (core.custom_code), so a placement's script
  is always one the owner set (or one that was there before this release);
- the script is served as a same-origin script file (serve_placement_script),
  so the page carries no inline script and the Content-Security-Policy needs no
  exception for it.
"""

import hashlib

from django.http import Http404, HttpResponse
from django.urls import reverse
from django.views.decorators.http import require_GET

from core.custom_code import can_edit_custom_code, guard_custom_code

CUSTOM_WIDGET_TYPE = "custom"
SCRIPT_KEY = "javascript"

# The owner-only check, under the name the widget code reads best with.
can_edit_custom_widgets = can_edit_custom_code


def placement_config(placement) -> dict:
    """A placement's effective config: the widget's config with the placement's overrides."""
    widget_config = placement.widget.config if isinstance(placement.widget.config, dict) else {}
    override = placement.override_config if isinstance(placement.override_config, dict) else {}
    return {**widget_config, **override}


def placement_script(placement) -> str:
    """The JavaScript a custom widget placement runs ("" for other widgets)."""
    if placement is None or placement.widget.widget_type != CUSTOM_WIDGET_TYPE:
        return ""
    script = placement_config(placement).get(SCRIPT_KEY)
    return script if isinstance(script, str) else ""


def placement_script_url(placement) -> str:
    """URL of the script file for a custom widget placement, or "" if it has no script.

    The URL carries a hash of the script so browsers fetch the new file after a change.
    """
    script = placement_script(placement)
    if not script.strip():
        return ""
    version = hashlib.sha256(script.encode("utf-8")).hexdigest()[:12]
    return f"{reverse('custom_widget_script', args=[placement.pk])}?v={version}"


def without_script(config) -> dict:
    """A widget config without its script (templates never print it)."""
    if not isinstance(config, dict):
        return {}
    return {key: value for key, value in config.items() if key != SCRIPT_KEY}


def guard_placement_config(new_config, stored_config, user) -> dict:
    """A placement config to save: only the owner may add, change or remove its script."""
    return guard_custom_code(new_config, stored_config, SCRIPT_KEY, user)


def guard_builder_draft(draft_data, template, user) -> dict:
    """Keep the stored script in every widget of a header/footer builder draft unless the owner saves it.

    The builder sends each widget's whole config (the widget's own config merged
    with the placement's). For anyone but the owner, each widget keeps the script
    it had in the stored draft, else on its placement, else on the widget itself.
    """
    if can_edit_custom_code(user) or not isinstance(draft_data, dict):
        return draft_data
    from design.header_footer_models import Widget

    stored_by_id = {}
    stored_zones = (template.draft_data or {}).get("zones", {}) if template.draft_data else {}
    for widgets in stored_zones.values() if isinstance(stored_zones, dict) else ():
        for item in widgets if isinstance(widgets, list) else ():
            if isinstance(item, dict) and item.get("id"):
                stored_by_id[item["id"]] = item.get("config") or {}
    placements = {p.pk: p for p in template.widget_placements.select_related("widget")}

    zones = draft_data.get("zones")
    if not isinstance(zones, dict):
        return draft_data
    guarded_zones = {}
    for zone, widgets in zones.items():
        guarded = []
        for item in widgets if isinstance(widgets, list) else ():
            if not isinstance(item, dict):
                continue
            item = dict(item)
            placement_id = item.get("id")
            if placement_id in stored_by_id:
                stored = stored_by_id[placement_id]
            elif placement_id in placements:
                stored = placement_config(placements[placement_id])
            else:
                widget = Widget.objects.filter(pk=item.get("widget_id")).first()
                stored = widget.config if widget and isinstance(widget.config, dict) else {}
            item["config"] = guard_placement_config(item.get("config"), stored, user)
            guarded.append(item)
        guarded_zones[zone] = guarded
    return {**draft_data, "zones": guarded_zones}


def without_draft_scripts(draft_data):
    """A header/footer builder draft with every widget's script removed."""
    if not isinstance(draft_data, dict) or not isinstance(draft_data.get("zones"), dict):
        return draft_data
    zones = {}
    for zone, widgets in draft_data["zones"].items():
        zones[zone] = [
            {**item, "config": without_script(item.get("config"))}
            if isinstance(item, dict)
            else item
            for item in (widgets if isinstance(widgets, list) else [])
        ]
    return {**draft_data, "zones": zones}


@require_GET
def serve_placement_script(request, placement_id):
    """Serve the JavaScript of an active custom widget placement as a script file."""
    from design.header_footer_models import WidgetPlacement

    placement = (
        WidgetPlacement.objects.select_related("widget")
        .filter(
            pk=placement_id,
            is_active=True,
            widget__is_active=True,
            widget__widget_type=CUSTOM_WIDGET_TYPE,
        )
        .first()
    )
    script = placement_script(placement)
    if not script.strip():
        raise Http404
    response = HttpResponse(script, content_type="text/javascript; charset=utf-8")
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "public, max-age=300"
    return response
