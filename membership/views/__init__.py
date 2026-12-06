"""Membership admin views."""

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count
from django.shortcuts import render

from membership.models import Membership, MembershipTier
from staff_roles.decorators import requires_category


@staff_member_required
@requires_category("membership", "full")
def membership_dashboard(request):
    """Membership overview dashboard — member counts by status and per-tier.

    Design-compliant: built entirely from admin-base.css utilities
    (dashboard-stats-grid / list-row-cards), so it carries no bespoke CSS.
    """
    status_counts = dict(
        Membership.objects.values_list("status").annotate(n=Count("id")).values_list("status", "n")
    )
    active = status_counts.get(Membership.STATUS_ACTIVE, 0)
    pending = status_counts.get(Membership.STATUS_PENDING, 0)
    expired = status_counts.get(Membership.STATUS_EXPIRED, 0)
    cancelled = status_counts.get(Membership.STATUS_CANCELLED, 0)
    free = status_counts.get(Membership.STATUS_FREE, 0)
    total = active + pending + expired + cancelled + free

    tiers = (
        MembershipTier.objects.filter(is_enabled=True)
        .annotate(member_count=Count("memberships"))
        .order_by("-rank", "name")
    )

    recent = Membership.objects.select_related("customer", "tier").order_by("-created_at")[:10]

    context = {
        **(admin_each_context(request)),
        "title": "Membership",
        "total_members": total,
        "active_members": active,
        "pending_members": pending,
        "expired_members": expired,
        "tier_count": tiers.count(),
        "tiers": tiers,
        "recent_members": recent,
    }
    return render(request, "admin/membership/dashboard.html", context)


def admin_each_context(request):
    """The admin chrome context (sidebar, site title, etc.) for a custom admin page."""
    from django.contrib import admin

    return admin.site.each_context(request)
