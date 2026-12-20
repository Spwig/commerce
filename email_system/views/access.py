"""Who may open an email template by id."""

from functools import wraps

from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.utils.translation import gettext as _

from email_system.confidential import CREDENTIAL_TEMPLATE_TYPES, may_change_template
from email_system.models import EmailTemplate
from staff_roles.services import has_category_access

SAFE_METHODS = ("GET", "HEAD", "OPTIONS")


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


def owner_only_template_types(user):
    """The template types the user may look at but not change."""
    return frozenset() if user.is_superuser else CREDENTIAL_TEMPLATE_TYPES


def owner_changes_credential_templates(view_func):
    """Let only the owner change a template whose emails carry credentials.

    Any request but a read is refused to other staff for such a template, also one in the
    recycle bin. Pair it with the view's category gate, which still applies.
    """

    @wraps(view_func)
    def _wrapped(request, template_id, *args, **kwargs):
        if request.method not in SAFE_METHODS:
            template_type = (
                EmailTemplate.all_objects.filter(pk=template_id)
                .values_list("template_type", flat=True)
                .first()
            )
            if template_type is not None and not may_change_template(request.user, template_type):
                message = _(
                    "Only the store owner can change this template: its emails carry a "
                    "sign-in link, an invitation or a key."
                )
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return JsonResponse({"success": False, "error": message}, status=403)
                raise PermissionDenied(message)
        return view_func(request, template_id, *args, **kwargs)

    return _wrapped
