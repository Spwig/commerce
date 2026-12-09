"""Who may open an email template by id."""

from functools import wraps

from django.core.exceptions import PermissionDenied

from email_system.models import EmailTemplate
from staff_roles.services import has_category_access


def marketing_only_newsletters(view_func):
    """Limit staff without Email access to newsletter templates.

    Newsletters share the template editor, preview and translation views with
    transactional email. Pair this with
    ``@requires_category_access("email", "marketing")``: marketing staff write
    newsletters, but order confirmations and password resets need Email access.
    """

    @wraps(view_func)
    def _wrapped(request, template_id, *args, **kwargs):
        level = "view" if request.method in ("GET", "HEAD", "OPTIONS") else "full"
        if not has_category_access(request.user, "email", level):
            is_newsletter = EmailTemplate.objects.filter(
                pk=template_id, template_type="newsletter"
            ).exists()
            if not is_newsletter:
                raise PermissionDenied
        return view_func(request, template_id, *args, **kwargs)

    return _wrapped


def translations_home(request):
    """Where to go after translating a template: marketing staff only have newsletters."""
    if has_category_access(request.user, "email"):
        return "email_system:translation_manager"
    return "email_system:newsletter_list"
