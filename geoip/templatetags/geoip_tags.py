"""
Template tags for GeoIP functionality
"""

from django import template
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag(takes_context=True)
def get_visitor_country(context):
    """
    Get the visitor's country code
    Usage: {% get_visitor_country %}
    """
    request = context.get("request")
    if request and hasattr(request, "geo_location"):
        location = request.geo_location
        if location:
            return location.get("country", "")
    return ""


@register.simple_tag(takes_context=True)
def get_visitor_location(context):
    """
    Get the visitor's full location data
    Usage: {% get_visitor_location as location %}
    """
    request = context.get("request")
    if request and hasattr(request, "geo_location"):
        return request.geo_location
    return {}


@register.simple_tag(takes_context=True)
def visitor_currency(context):
    """
    Get the recommended currency for the visitor
    Usage: {% visitor_currency %}
    """
    request = context.get("request")
    if request and hasattr(request, "geo_location"):
        location = request.geo_location
        if location:
            # Check if user has a preferred currency in session
            preferred = request.session.get("preferred_currency")
            if preferred:
                return preferred
            # Otherwise use geo-based currency
            return location.get("currency", "USD")
    return "USD"


@register.simple_tag(takes_context=True)
def visitor_language(context):
    """
    Get the recommended language for the visitor
    Usage: {% visitor_language %}
    """
    request = context.get("request")
    if request and hasattr(request, "geo_location"):
        location = request.geo_location
        if location:
            # Check if user has a preferred language in session
            preferred = request.session.get("preferred_language")
            if preferred:
                return preferred
            # Otherwise use geo-based language
            return location.get("language", "en")
    return "en"


@register.filter
def country_flag(country_code):
    """
    Convert country code to flag emoji
    Usage: {{ "US"|country_flag }}
    """
    if not country_code or len(country_code) != 2:
        return ""
    # Convert country code to flag emoji using regional indicator symbols
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in country_code.upper())


# Fallback names used when a country code has no CountryMapping row.
_FALLBACK_COUNTRY_NAMES = {
    "US": "United States",
    "GB": "United Kingdom",
    "CA": "Canada",
    "AU": "Australia",
    "DE": "Germany",
    "FR": "France",
    "ES": "Spain",
    "IT": "Italy",
    "JP": "Japan",
    "CN": "China",
    "IN": "India",
    "BR": "Brazil",
    "MX": "Mexico",
}

_COUNTRY_NAME_CACHE_KEY = "geoip:country_name_map"
_COUNTRY_NAME_CACHE_TTL = 300


def invalidate_country_name_cache(**kwargs):
    """Drop the cached country-name map so a CountryMapping change is picked up immediately.

    The delete is deferred to ``transaction.on_commit`` so it runs only after the
    save/delete is durably committed. Deleting inside the open transaction would
    let a concurrent request repopulate the cache with the pre-commit data and
    keep serving stale country names for the full TTL. Outside a transaction,
    ``on_commit`` runs the callback immediately.
    """
    transaction.on_commit(lambda: cache.delete(_COUNTRY_NAME_CACHE_KEY))


def _country_name_map():
    """Return a bulk-loaded {country_code: country_name} map to avoid an N+1 per render."""
    mapping = cache.get(_COUNTRY_NAME_CACHE_KEY)
    if mapping is None:
        from ..models import CountryMapping

        mapping = {
            code.upper(): name
            for code, name in CountryMapping.objects.values_list("country_code", "country_name")
        }
        cache.set(_COUNTRY_NAME_CACHE_KEY, mapping, _COUNTRY_NAME_CACHE_TTL)
    return mapping


@register.simple_tag
def country_name(country_code):
    """
    Get country name from country code
    Usage: {% country_name "US" %}
    """
    if not country_code:
        return ""
    code = country_code.upper()
    name = _country_name_map().get(code)
    if name:
        return name
    # Fallback to basic mapping
    return _FALLBACK_COUNTRY_NAMES.get(code, country_code)


@register.inclusion_tag("geoip/location_widget.html", takes_context=True)
def location_widget(context):
    """
    Render a location selection widget
    Usage: {% location_widget %}
    """
    request = context.get("request")
    location = {}
    if request and hasattr(request, "geo_location"):
        location = request.geo_location or {}

    return {
        "location": location,
        "country": location.get("country", ""),
        "city": location.get("city", ""),
        "currency": location.get("currency", "USD"),
        "language": location.get("language", "en"),
    }


@register.simple_tag
def geoip_script():
    """
    Include the GeoIP JavaScript API via external file (CSP-compliant).
    Usage: {% geoip_script %}

    Prefer using {% static 'geoip/js/geoip-api.js' %} directly in templates.
    """
    from django.templatetags.static import static

    url = static("geoip/js/geoip-api.js")
    return mark_safe(f'<script src="{url}"></script>')


@register.inclusion_tag("geoip/partials/location_debug.html", takes_context=True)
def location_debug(context):
    """
    Display debug information about current location (CSP-compliant).
    Only renders content when DEBUG=True.
    Usage: {% location_debug %}
    """
    if not settings.DEBUG:
        return {"show_debug": False, "location": {}}

    request = context.get("request")
    if not request or not hasattr(request, "geo_location"):
        return {"show_debug": True, "location": {}, "country_flag": "", "confidence_pct": "0"}

    location = request.geo_location or {}
    confidence = location.get("confidence", 0) * 100

    return {
        "show_debug": True,
        "location": location,
        "country_flag": country_flag(location.get("country", "")),
        "confidence_pct": f"{confidence:.0f}",
    }
