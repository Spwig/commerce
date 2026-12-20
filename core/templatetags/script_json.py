"""Embed JSON inside a <script> element without letting its text end the element.

``json.dumps`` leaves ``<``, ``>`` and ``&`` as they are, so a value such as a
menu item named ``</script><script src=...>`` closes the surrounding
``<script type="application/json">`` and the rest is read as HTML. Django's
``json_script`` filter escapes those characters; it builds the whole element,
though, so it can't be used for one value inside a larger JSON block.

    {% load script_json %}
    <script type="application/json" id="builder-config">
    {"items": {{ items_json|script_json }}, "csrfToken": "{{ csrf_token }}"}
    </script>

``script_json`` applies the same escapes as ``json_script``. A string is taken to
be JSON already (as views pass ``json.dumps(...)`` output); anything else is
serialised first. The escapes only appear inside JSON strings, so the parsed
value is unchanged.
"""

import json

from django import template
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.safestring import mark_safe

register = template.Library()

# The same escapes as django.utils.html.json_script.
_JSON_SCRIPT_ESCAPES = {
    ord(">"): "\\u003E",
    ord("<"): "\\u003C",
    ord("&"): "\\u0026",
}


def dumps_for_script(value) -> str:
    """Serialise ``value`` (strings included) to JSON that cannot end an HTML <script> element."""
    return json.dumps(value, cls=DjangoJSONEncoder).translate(_JSON_SCRIPT_ESCAPES)


def json_for_script(value) -> str:
    """Like dumps_for_script, but a string is taken to be JSON text already."""
    if isinstance(value, str):
        return value.translate(_JSON_SCRIPT_ESCAPES)
    return dumps_for_script(value)


@register.filter(is_safe=True)
def script_json(value):
    """Output JSON (or a value to serialise) for use inside a <script> element."""
    return mark_safe(json_for_script(value))
