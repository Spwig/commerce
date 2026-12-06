from datetime import timedelta

from django.contrib import admin, messages
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from membership.models import (
    MemberProductPrice,
    Membership,
    MembershipInvitation,
    MembershipRequest,
    MembershipTier,
    ProductMembershipPolicy,
)


@admin.register(MembershipTier)
class MembershipTierAdmin(admin.ModelAdmin):
    list_display = ("name", "rank", "pricing_mode", "is_paid", "is_enabled", "created_at")
    list_filter = ("is_enabled", "pricing_mode", "is_paid")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("uuid", "created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("name", "slug", "description", "rank", "icon", "color", "is_enabled")}),
        (_("Pricing"), {"fields": ("pricing_mode", "discount_percentage")}),
        (_("Paid membership"), {"fields": ("is_paid", "subscription_plan")}),
        (
            _("Joining & invites"),
            {
                "fields": (
                    "requires_approval",
                    "member_invite_quota",
                    "member_invites_require_approval",
                )
            },
        ),
        (_("Links"), {"fields": ("loyalty_tier",), "classes": ("collapse",)}),
        (_("Meta"), {"fields": ("uuid", "created_at", "updated_at"), "classes": ("collapse",)}),
    )


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("customer", "tier", "status", "source", "activated_at", "expires_at")
    list_filter = ("status", "source", "tier")
    search_fields = (
        "customer__username",
        "customer__email",
        "customer__first_name",
        "customer__last_name",
    )
    raw_id_fields = ("customer", "tier", "invited_by", "subscription")
    readonly_fields = ("uuid", "created_at", "updated_at")
    date_hierarchy = "created_at"
    fieldsets = (
        (None, {"fields": ("customer", "tier", "status", "source")}),
        (_("Lifecycle"), {"fields": ("enrolled_at", "activated_at", "expires_at", "cancelled_at")}),
        (_("Links"), {"fields": ("subscription", "invited_by")}),
        (_("Meta"), {"fields": ("uuid", "created_at", "updated_at"), "classes": ("collapse",)}),
    )


@admin.register(MemberProductPrice)
class MemberProductPriceAdmin(admin.ModelAdmin):
    list_display = ("product", "variant", "tier", "member_price", "is_active")
    list_filter = ("is_active", "tier")
    search_fields = ("product__name", "product__sku", "variant__sku")
    raw_id_fields = ("product", "variant", "tier")
    readonly_fields = ("created_at", "updated_at")


@admin.register(ProductMembershipPolicy)
class ProductMembershipPolicyAdmin(admin.ModelAdmin):
    list_display = ("product", "members_only_mode", "required_tier")
    list_filter = ("members_only_mode", "required_tier")
    search_fields = ("product__name", "product__sku")
    raw_id_fields = ("product", "required_tier")
    readonly_fields = ("created_at", "updated_at")


@admin.register(MembershipInvitation)
class MembershipInvitationAdmin(admin.ModelAdmin):
    list_display = ("email", "tier", "invite_source", "is_accepted", "expires_at", "created_at")
    list_filter = ("is_accepted", "invite_source", "tier")
    search_fields = ("email", "first_name", "last_name")
    raw_id_fields = ("tier", "invited_by")
    readonly_fields = ("token", "invite_source", "is_accepted", "accepted_at", "created_at")

    def get_fields(self, request, obj=None):
        if obj is None:
            # Creating: only collect who/where; token + expiry + source are auto-set.
            return ("email", "first_name", "last_name", "tier")
        return (
            "email",
            "first_name",
            "last_name",
            "tier",
            "invited_by",
            "invite_source",
            "token",
            "is_accepted",
            "accepted_at",
            "expires_at",
            "created_at",
        )

    def save_model(self, request, obj, form, change):
        """Creating an invitation in the admin issues it and sends the email."""
        from membership.services import InviteService

        if not change:
            obj.token = MembershipInvitation.generate_token()
            obj.expires_at = timezone.now() + timedelta(days=14)
            obj.invite_source = MembershipInvitation.SOURCE_ADMIN
            obj.invited_by = request.user
        super().save_model(request, obj, form, change)
        if not change:
            inviter = request.user.get_full_name() or request.user.get_username()
            InviteService.audit_invite(request.user, "invite.create_admin", obj, request)
            outbox = InviteService.send_invite_email(obj, inviter)
            if outbox is None or getattr(outbox, "status", None) == "skipped":
                self.message_user(
                    request,
                    _("Invitation saved but the email could not be queued — check email settings."),
                    level=messages.WARNING,
                )
            else:
                self.message_user(
                    request, _("Invitation sent to %(email)s.") % {"email": obj.email}
                )


@admin.register(MembershipRequest)
class MembershipRequestAdmin(admin.ModelAdmin):
    list_display = ("customer", "tier", "status", "created_at", "reviewed_by", "reviewed_at")
    list_filter = ("status", "tier")
    search_fields = ("customer__username", "customer__email")
    raw_id_fields = ("customer", "tier", "reviewed_by")
    readonly_fields = ("created_at", "updated_at", "reviewed_by", "reviewed_at")
    actions = ["approve_requests", "reject_requests"]

    @admin.action(
        description=_("Approve selected requests (grants membership)"), permissions=["change"]
    )
    def approve_requests(self, request, queryset):
        from membership.services import RequestService

        n = 0
        for req in queryset.filter(status=MembershipRequest.STATUS_PENDING):
            RequestService.approve(req, request.user, request=request)
            n += 1
        self.message_user(request, _("Approved %(n)d request(s).") % {"n": n}, messages.SUCCESS)

    @admin.action(description=_("Reject selected requests"), permissions=["change"])
    def reject_requests(self, request, queryset):
        from membership.services import RequestService

        n = 0
        for req in queryset.filter(status=MembershipRequest.STATUS_PENDING):
            RequestService.reject(req, request.user, request=request)
            n += 1
        self.message_user(request, _("Rejected %(n)d request(s).") % {"n": n}, messages.WARNING)
