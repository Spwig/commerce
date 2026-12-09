from django import template

from management.models import SystemStatus

register = template.Library()


@register.simple_tag(takes_context=True)
def paused_automation(context):
    """The status record if a restore has paused automatic jobs. Only for store owners."""
    user = getattr(context.get("request"), "user", None)
    if user is None or not user.is_superuser:
        return None
    return SystemStatus.objects.filter(automation_paused_at__isnull=False).first()
