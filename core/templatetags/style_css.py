"""Embed CSS that staff wrote inside a <style> element without letting it end the element.

``{{ header.custom_css|safe }}`` inside ``<style>`` lets ``</style><iframe ...>``
close the element and add markup to every page. ``style_css`` writes ``<`` as
the CSS escape ``\\3c `` (which CSS reads as "<" in strings and identifiers), so
the text can never contain ``</style``. Nothing else changes.

    {% load style_css %}
    <style>{{ header.custom_css|style_css }}</style>
"""

from django import template
from django.utils.safestring import mark_safe

register = template.Library()


def css_for_style(value) -> str:
    """Return CSS text that cannot end an HTML <style> element."""
    if not value:
        return ""
    return str(value).replace("<", "\\3c ")


@register.filter(is_safe=True)
def style_css(value):
    """Output staff-written CSS for use inside a <style> element."""
    return mark_safe(css_for_style(value))
