"""Template filters that show rich text written in the admin's editors safely.

    {% load rich_text_tags %}
    {{ product.full_description|rich_text }}
    {{ announcement.title|basic_text }}

Use these instead of ``|safe`` for any HTML a member of staff wrote: the text is
cleaned as it is shown, so content stored before it was cleaned on save is safe
too.
"""

from django import template
from django.utils.safestring import mark_safe

from design.content_sanitizer import cached_basic_text, cached_rich_text

register = template.Library()


@register.filter(is_safe=True)
def rich_text(value):
    """Show editor HTML (descriptions, posts, text blocks) without scripts or handlers."""
    if not value:
        return ""
    return mark_safe(cached_rich_text(str(value)))


@register.filter(is_safe=True)
def basic_text(value):
    """Show announcement HTML keeping only bold, italic, underline, strike and colour."""
    if not value:
        return ""
    return mark_safe(cached_basic_text(str(value)))
