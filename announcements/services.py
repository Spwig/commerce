"""
Which announcements a visitor may see.

An announcement can carry visibility rule groups (the ``visibility`` app). The
same engine that gates page elements, header widgets and menu items decides
here, in one of two modes:

* **Shared page (template tag).** The storefront header is part of a page that
  may be cached and served to many visitors, so an announcement is rendered
  only when its rules say SHOW for this request: market, language, currency and
  time rules are decided here. An announcement aimed at a per-visitor audience
  (signed-in customers, a customer group, a country) cannot be decided for a
  shared page and is left out of it rather than shown to everyone.
* **Per visitor (storefront API).** Every rule is evaluated against the
  caller's own session, so a signed-in customer in the target audience sees it
  and nobody else does.

An announcement with no active rule group is shown to everyone. Any error while
evaluating rules hides the announcement (fail closed).
"""

import logging

from .models import Announcement

logger = logging.getLogger(__name__)


def _rule_gated_ids(announcement_ids):
    """Ids, among those given, of announcements with at least one active rule group."""
    through = Announcement.visibility_rules.through
    return set(
        through.objects.filter(
            announcement_id__in=announcement_ids, rulegroup__is_active=True
        ).values_list("announcement_id", flat=True)
    )


def _rules_show(announcement, request, per_visitor):
    """Evaluate one rule-gated announcement for this request; any error hides it."""
    from visibility.service import SHOW, is_fully_visible, resolve_visibility

    try:
        if per_visitor:
            return is_fully_visible(announcement, request)
        return resolve_visibility(announcement, request) == SHOW
    except Exception:
        logger.exception(f"Visibility rules for announcement {announcement.pk} failed; hiding it")
        return False


def filter_announcements_for_visitor(announcements, request, per_visitor=False):
    """
    Keep the announcements whose visibility rules show them for this request, in order.

    ``per_visitor=False`` is the shared-page mode used by the header (only rules
    that are the same for every visitor of this page can show an announcement);
    ``per_visitor=True`` evaluates every rule against the caller's session. The
    set of rule-gated announcements is read fresh on every call, so attaching a
    rule takes effect at once even while the announcement list itself is cached.
    """
    announcements = list(announcements)
    if not announcements:
        return []

    gated = _rule_gated_ids([ann.pk for ann in announcements])
    if not gated:
        return announcements

    visible = []
    for ann in announcements:
        # Ungated: everyone. Gated: only when its rules show it for this request
        # (no request means the rules can't be evaluated, so it stays hidden).
        shown = ann.pk not in gated or (
            request is not None and _rules_show(ann, request, per_visitor)
        )
        if shown:
            visible.append(ann)
    return visible


def is_announcement_visible_to(announcement, request):
    """True if this announcement's visibility rules show it to the requesting visitor."""
    return bool(filter_announcements_for_visitor([announcement], request, per_visitor=True))
