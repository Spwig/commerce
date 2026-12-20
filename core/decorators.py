from functools import wraps


def allow_iframe_sameorigin(view_func):
    """
    Allow same-origin iframe embedding with both X-Frame-Options and CSP.

    Sets X-Frame-Options: SAMEORIGIN and overrides CSP frame-ancestors
    from the global 'none' to 'self' for both enforcement and report-only
    policies. Uses django-csp 4.0 response attributes.
    """

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        response = view_func(request, *args, **kwargs)
        response["X-Frame-Options"] = "SAMEORIGIN"
        response._csp_replace = {"frame-ancestors": ["'self'"]}
        response._csp_replace_ro = {"frame-ancestors": ["'self'"]}
        return response

    return _wrapped


# Third-party asset hosts. The store's site-wide Content-Security-Policy does not
# allow them: only the few admin pages that need one add it, with the decorator
# below. Anything loaded from these hosts runs with the admin's rights, so keep
# the list of pages that use them short.
MONACO_EDITOR_CDN = "https://cdnjs.cloudflare.com"  # code editor in the email template pages
API_DOCS_CDN = "https://cdn.jsdelivr.net"  # ReDoc and Swagger UI (API documentation)

MONACO_EDITOR_CSP = {
    "script-src": [MONACO_EDITOR_CDN],
    "style-src": [MONACO_EDITOR_CDN],
    "font-src": [MONACO_EDITOR_CDN],
}
API_DOCS_CSP = {
    "script-src": [API_DOCS_CDN],
    "style-src": [API_DOCS_CDN],
    "font-src": [API_DOCS_CDN],
}


def allow_csp_sources(sources):
    """Add ``sources`` ({directive: [source, ...]}) to the CSP of one view's responses.

    Applies to both the enforced and the report-only policy. Use it for the pages
    that load assets from a third-party host, instead of allowing that host on
    every page of the store.
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            response = view_func(request, *args, **kwargs)
            for attr in ("_csp_update", "_csp_update_ro"):
                merged = {
                    key: list(value) for key, value in (getattr(response, attr, None) or {}).items()
                }
                for directive, values in sources.items():
                    merged.setdefault(directive, [])
                    merged[directive] += [v for v in values if v not in merged[directive]]
                setattr(response, attr, merged)
            return response

        return _wrapped

    return decorator
