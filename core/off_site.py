"""
Leaving the store from a form.

The security policy lets forms lead only to the store itself ("form-action"), so a form
that someone manages to place on a page can't send data elsewhere. Browsers apply this to
every redirect that follows the form as well. A view that answers a form with a redirect
to another site therefore does nothing at all in the browser, without an error on the page.

Use ``continue_to`` there instead of a redirect. It answers with a small page that opens the
address by itself, which no longer counts as part of the form. Allowing single hosts in the
policy would not be enough, because many sites pass people on to further hosts.
"""

from functools import wraps

from django.http import HttpResponse, HttpResponseRedirect
from django.template.loader import render_to_string
from django.utils.cache import add_never_cache_headers
from django.utils.http import url_has_allowed_host_and_scheme


def continue_to(url):
    """Send the browser on to another site, also when it comes from a form."""
    url = HttpResponseRedirect(url).url  # encodes it, and refuses schemes like javascript:
    response = HttpResponse(render_to_string("core/continue_to.html", {"url": url}))
    add_never_cache_headers(response)
    return response


def form_may_leave_the_store(view):
    """Let a view of another package answer a form with a redirect to another site."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        response = view(request, *args, **kwargs)
        if (
            request.method != "POST"
            or not isinstance(response, HttpResponseRedirect)
            or url_has_allowed_host_and_scheme(response.url, allowed_hosts={request.get_host()})
        ):
            return response
        page = continue_to(response.url)
        page.cookies = response.cookies
        return page

    return wrapper
