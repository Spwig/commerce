"""A page's custom script (``layout_config["custom_js"]``): owner-only, served as a file.

The script runs on the page for every visitor, the store owner included, so only
a superuser may add, change or remove it. Every path that writes a page's
layout_config (the Pages admin, creating a page from a template, restoring a
version, the store sync) keeps the stored script for anyone else
(``guard_page_layout``). The page loads it from a same-origin script file
(``serve_page_script``) instead of an inline script.
"""

import hashlib

from django.http import Http404, HttpResponse
from django.urls import reverse
from django.views.decorators.http import require_GET

from core.custom_code import guard_custom_code

PAGE_SCRIPT_KEY = "custom_js"


def stored_layout_config(page) -> dict:
    """The layout_config saved in the database for ``page`` ({} for a new page)."""
    if page is None or not page.pk:
        return {}
    from page_builder.models import Page

    stored = Page.objects.filter(pk=page.pk).values_list("layout_config", flat=True).first()
    return stored if isinstance(stored, dict) else {}


def guard_page_layout(page, layout_config, user) -> dict:
    """A page layout_config to save: only the owner may add, change or remove its script."""
    return guard_custom_code(layout_config, stored_layout_config(page), PAGE_SCRIPT_KEY, user)


def page_script(page) -> str:
    """The page's custom script ("" if it has none)."""
    config = page.layout_config if isinstance(page.layout_config, dict) else {}
    script = config.get(PAGE_SCRIPT_KEY)
    return script if isinstance(script, str) else ""


def page_script_url(page) -> str:
    """URL of the page's script file, or "" if it has no script.

    The URL carries a hash of the script so browsers fetch the new file after a change.
    """
    script = page_script(page)
    if not page.pk or not script.strip():
        return ""
    version = hashlib.sha256(script.encode("utf-8")).hexdigest()[:12]
    return f"{reverse('page_custom_script', args=[page.pk])}?v={version}"


@require_GET
def serve_page_script(request, page_id):
    """Serve a page's custom script as a script file (published pages; staff see drafts)."""
    from page_builder.models import Page

    page = Page.objects.filter(pk=page_id).first()
    if page is None:
        raise Http404
    # A draft's script is for those who may work on pages, as in the builder
    from staff_roles.permissions import staff_has_category

    if page.status != "published" and not staff_has_category(request.user, "content", level="view"):
        raise Http404
    if page.requires_auth and not request.user.is_authenticated:
        raise Http404
    script = page_script(page)
    if not script.strip():
        raise Http404
    response = HttpResponse(script, content_type="text/javascript; charset=utf-8")
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, max-age=300"
    return response
