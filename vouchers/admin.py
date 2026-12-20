from datetime import timedelta

from django import forms
from django.contrib import admin, messages
from django.db.models import (
    Count,
    DateTimeField,
    DurationField,
    ExpressionWrapper,
    F,
    Q,
    Sum,
)
from django.urls import path
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from core.utils.currency_helpers import format_money
from staff_roles.decorators import requires_category_access

from .models import AppliedVoucher, GiftCard, VoucherCode, VoucherRestriction, VoucherUsage
from .services.voucher_importer import export_queryset
from .views.import_export import (
    VoucherImportPreviewView,
    VoucherImportResultView,
    VoucherImportUploadView,
    export_vouchers_xlsx,
)

RESTRICTION_VALUE_HELP = _(
    "Comma-separated values, checked when the order is placed. Delivery country: codes "
    "or English names (US, United Kingdom). Payment method: the payment provider's name "
    "(Stripe, PayPal Checkout). Email domain (example.com): met only by a signed-in "
    "customer with a verified email address at that domain; guests are asked to sign in. "
    "Customer group: group names. Day: Monday, Tuesday... Time: 09:00-17:00, in the "
    "store's time zone."
)


class VoucherRestrictionForm(forms.ModelForm):
    """A voucher restriction, saying how each kind of value is checked."""

    class Meta:
        model = VoucherRestriction
        fields = ["voucher", "restriction_type", "restriction_value", "is_inclusive"]
        help_texts = {"restriction_value": RESTRICTION_VALUE_HELP}


class VoucherRestrictionInline(admin.TabularInline):
    model = VoucherRestriction
    form = VoucherRestrictionForm
    extra = 0
    fields = ["restriction_type", "restriction_value", "is_inclusive"]


class VoucherUsageInline(admin.TabularInline):
    model = VoucherUsage
    extra = 0
    readonly_fields = ["user", "order", "discount_amount", "cart_total", "used_at"]
    fields = ["user", "order", "discount_amount", "cart_total", "used_at"]

    def has_add_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "order")


@admin.register(VoucherCode)
class VoucherCodeAdmin(admin.ModelAdmin):
    change_list_template = "admin/vouchers/vouchercode/change_list.html"
    change_form_template = "admin/vouchers/vouchercode/change_form.html"

    list_display = [
        "code",
        "name",
        "discount_display",
        "scope_display",
        "usage_display",
        "status_display",
        "expiry_display",
        "created_at",
    ]
    list_filter = [
        "discount_type",
        "application_scope",
        "is_active",
        "exclude_sale_items",
        "first_time_customers_only",
        "created_at",
    ]
    search_fields = ["code", "name", "description"]
    readonly_fields = ["current_uses", "created_at", "updated_at"]

    autocomplete_fields = ["attribution_campaign"]
    fieldsets = (
        (_("Basic Information"), {"fields": ("code", "name", "description", "is_active")}),
        (
            _("Revenue Attribution"),
            {
                "fields": ("attribution_campaign",),
                "classes": ("collapse",),
                "description": _(
                    "Link this code to a campaign so redeeming it credits that "
                    "campaign in revenue attribution (e.g. an influencer code)."
                ),
            },
        ),
        (
            _("Discount Configuration"),
            {
                "fields": (
                    "discount_type",
                    "discount_value",
                    "max_discount_amount",
                    "application_scope",
                )
            },
        ),
        (
            _("Eligible Items"),
            {
                "fields": ("eligible_products", "eligible_categories"),
                "classes": ("collapse",),
                "description": _(
                    'Only applies when scope is "Specific Products" or "Specific Categories"'
                ),
            },
        ),
        (
            _("Validity Period"),
            {
                "fields": ("start_date", "end_date", "days_valid"),
                "description": _(
                    "Leave end_date blank for no expiry. days_valid overrides end_date."
                ),
            },
        ),
        (
            _("Usage Limits"),
            {
                "fields": (
                    "max_uses_total",
                    "max_uses_per_customer",
                    "current_uses",
                    "min_order_value",
                )
            },
        ),
        (
            _("Restrictions & Rules"),
            {
                "fields": (
                    "exclude_sale_items",
                    "cannot_combine_with_other_vouchers",
                    "cannot_combine_with_sale_items",
                    "first_time_customers_only",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Gift Card Settings"),
            {
                "fields": ("original_gift_card_value", "gift_card_balance"),
                "classes": ("collapse",),
                "description": _("Only applies to gift card type vouchers"),
            },
        ),
        (
            _("Admin Info"),
            {"fields": ("created_by", "created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    inlines = [VoucherRestrictionInline, VoucherUsageInline]

    class Media:
        css = {"all": ("vouchers/css/admin-voucher-badges.css",)}

    def get_form(self, request, obj=None, **kwargs):
        """Override to filter MoneyField currency choices"""
        form = super().get_form(request, obj, **kwargs)
        from core.admin_mixins import _apply_money_field_currency_defaults

        _apply_money_field_currency_defaults(form, obj)
        return form

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("created_by")
            .prefetch_related("eligible_products", "eligible_categories", "uses")
        )

    def discount_display(self, obj):
        if obj.discount_type == "percentage":
            display = f"{obj.discount_value}%"
            if obj.max_discount_amount:
                cap = format_money(
                    obj.max_discount_amount.amount, str(obj.max_discount_amount.currency)
                )
                display += f" (max {cap})"
            css_class = "voucher-discount voucher-discount--percentage"
        elif obj.discount_type == "fixed":
            display = format_money(obj.discount_value, obj.currency)
            css_class = "voucher-discount voucher-discount--fixed"
        elif obj.discount_type == "gift_card":
            gift_value = obj.original_gift_card_value
            amount = gift_value.amount if gift_value else 0
            currency = str(gift_value.currency) if gift_value else obj.currency
            display = f"Gift Card {format_money(amount, currency)}"
            css_class = "voucher-discount voucher-discount--gift-card"
        else:
            display = str(obj.discount_value)
            css_class = "voucher-discount"

        return format_html('<span class="{}">{}</span>', css_class, display)

    discount_display.short_description = _("Discount")

    def scope_display(self, obj):
        scope_css = {
            "cart": "voucher-scope voucher-scope--cart",
            "products": "voucher-scope voucher-scope--products",
            "categories": "voucher-scope voucher-scope--categories",
        }
        css_class = scope_css.get(obj.application_scope, "voucher-scope")
        scope_text = dict(VoucherCode.APPLICATION_SCOPES)[obj.application_scope]

        return format_html('<span class="{}">{}</span>', css_class, scope_text)

    scope_display.short_description = _("Scope")

    def usage_display(self, obj):
        if obj.max_uses_total:
            percentage = (obj.current_uses / obj.max_uses_total) * 100
            if percentage >= 80:
                css_class = "voucher-usage--full"
            elif percentage >= 60:
                css_class = "voucher-usage--warning"
            else:
                css_class = "voucher-usage--ok"

            return format_html(
                '<span class="{}">{}/{}</span>', css_class, obj.current_uses, obj.max_uses_total
            )
        else:
            return f"{obj.current_uses}/\u221e"

    usage_display.short_description = _("Uses")

    def status_display(self, obj):
        if not obj.is_active:
            return format_html(
                '<span class="voucher-status--inactive">'
                '<i class="fas fa-times-circle"></i> {}</span>',
                _("Inactive"),
            )
        elif not obj.is_valid:
            return format_html(
                '<span class="voucher-status--expired"><i class="fas fa-clock"></i> {}</span>',
                _("Expired"),
            )
        else:
            return format_html(
                '<span class="voucher-status--active">'
                '<i class="fas fa-check-circle"></i> {}</span>',
                _("Active"),
            )

    status_display.short_description = _("Status")

    def expiry_display(self, obj):
        if not obj.end_date and not obj.days_valid:
            return format_html('<span class="voucher-expiry--none">{}</span>', _("No expiry"))

        # days_valid overrides end_date in VoucherCode.is_valid, so it takes
        # precedence here: expiry is created_at + days_valid days.
        now = timezone.now()
        expiry = obj.created_at + timedelta(days=obj.days_valid) if obj.days_valid else obj.end_date

        if expiry < now:
            return format_html('<span class="voucher-expiry--expired">{}</span>', _("Expired"))

        days_left = (expiry - now).days
        css_class = "voucher-expiry--warning" if days_left <= 7 else "voucher-expiry--ok"
        return format_html(
            '<span class="{}"><i class="fas fa-calendar-alt"></i> {} {}</span>',
            css_class,
            days_left,
            _("days"),
        )

    expiry_display.short_description = _("Expiry")

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    actions = [
        "activate_vouchers",
        "deactivate_vouchers",
        "export_vouchers",
        "export_vouchers_xlsx",
        "clone_vouchers",
    ]

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "import/",
                self.admin_site.admin_view(
                    requires_category_access("marketing")(VoucherImportUploadView.as_view())
                ),
                name="vouchers_vouchercode_import",
            ),
            path(
                "import/preview/",
                self.admin_site.admin_view(
                    requires_category_access("marketing")(VoucherImportPreviewView.as_view())
                ),
                name="vouchers_vouchercode_import_preview",
            ),
            path(
                "import/result/<uuid:job_id>/",
                self.admin_site.admin_view(
                    requires_category_access("marketing")(VoucherImportResultView.as_view())
                ),
                name="vouchers_vouchercode_import_result",
            ),
        ]
        return custom + urls

    # XLSX export wired as an admin action — symmetric with the CSV export.
    export_vouchers_xlsx = staticmethod(export_vouchers_xlsx)

    def activate_vouchers(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, _("Activated {} vouchers.").format(updated))

    activate_vouchers.short_description = _("Activate selected vouchers")

    def deactivate_vouchers(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, _("Deactivated {} vouchers.").format(updated))

    deactivate_vouchers.short_description = _("Deactivate selected vouchers")

    @admin.action(permissions=["view"])
    def export_vouchers(self, request, queryset):
        """Export selected vouchers to CSV (round-trip-compatible with the import wizard)."""
        return export_queryset(queryset, fmt="csv", filename="vouchers_export")

    export_vouchers.short_description = _("Export selected vouchers to CSV")

    def clone_vouchers(self, request, queryset):
        cloned = 0
        for original in queryset:
            # Capture M2M before clearing pk. Read from the prefetched object
            # cache (see get_queryset) rather than re-querying each relation.
            product_ids = [product.pk for product in original.eligible_products.all()]
            category_ids = [category.pk for category in original.eligible_categories.all()]
            # And its restrictions: a copy without them would be open to everyone
            restrictions = list(
                original.restrictions.values(
                    "restriction_type", "restriction_value", "is_inclusive"
                )
            )

            original.pk = None
            original.code = original.generate_unique_code()
            original.name = f"Copy of {original.name}"
            original.current_uses = 0
            # created_at uses default=timezone.now (not auto_now_add), so it
            # survives the pk reset; stamp the clone as newly created so a
            # days_valid window is measured from now, not the source's creation.
            original.created_at = timezone.now()
            original.save()

            # add(), not set(): the prefetched relations above still belong to the
            # source, so set() would find nothing missing and the copy would be
            # valid for every product.
            original.eligible_products.add(*product_ids)
            original.eligible_categories.add(*category_ids)
            VoucherRestriction.objects.bulk_create(
                VoucherRestriction(voucher=original, **restriction) for restriction in restrictions
            )

            cloned += 1
        self.message_user(request, _("Cloned {} vouchers.").format(cloned))

    clone_vouchers.short_description = _("Clone selected vouchers")

    def _warn_unmatchable_payment_restrictions(self, request, response, vouchers, obj=None):
        """
        Name each voucher whose payment-method restriction can't match at checkout.

        Only on a page that was shown, to someone allowed to see these vouchers:
        the warnings name voucher codes. Called after the admin's own permission
        checks, and before the page renders, which is when messages are read.
        """
        from .services.payment_restrictions import describe, find_unmatchable_payment_restrictions

        if request.method != "GET" or getattr(response, "status_code", None) != 200:
            return
        if not self.has_view_permission(request, obj):
            return
        for found in find_unmatchable_payment_restrictions(vouchers):
            messages.warning(request, describe(found))

    def changelist_view(self, request, extra_context=None):
        """Add context for the custom change list template"""
        extra_context = extra_context or {}

        now = timezone.now()

        # Mirror VoucherCode.is_valid so these counts match the status column.
        # is_valid gates expiry on BOTH end_date and days_valid independently
        # (it is an AND, not an override: a passed end_date invalidates the
        # voucher even while the days_valid window is open, and vice versa).
        # The model treats optional limits by truthiness, so days_valid /
        # max_uses_total of 0 (or NULL) mean "unset" -- a 0 is not a
        # zero-length window or a zero cap.
        days_valid_expiry = ExpressionWrapper(
            F("created_at")
            + ExpressionWrapper(F("days_valid") * timedelta(days=1), output_field=DurationField()),
            output_field=DateTimeField(),
        )
        no_days_valid = Q(days_valid__isnull=True) | Q(days_valid=0)
        end_date_ok = Q(end_date__isnull=True) | Q(end_date__gte=now)
        days_valid_ok = no_days_valid | Q(_days_valid_expiry__gte=now)
        expiry_ok = end_date_ok & days_valid_ok
        usage_ok = (
            Q(max_uses_total__isnull=True)
            | Q(max_uses_total=0)
            | Q(current_uses__lt=F("max_uses_total"))
        )
        valid_filter = Q(is_active=True) & Q(start_date__lte=now) & expiry_ok & usage_ok
        base_qs = VoucherCode.objects.annotate(_days_valid_expiry=days_valid_expiry)
        extra_context["active_count"] = base_qs.filter(valid_filter).count()
        extra_context["inactive_count"] = base_qs.exclude(valid_filter).count()

        # Total redemptions (sum of all voucher uses)
        extra_context["total_redemptions"] = (
            VoucherCode.objects.aggregate(total=Sum("current_uses"))["total"] or 0
        )

        response = super().changelist_view(request, extra_context=extra_context)
        self._warn_unmatchable_payment_restrictions(
            request, response, VoucherCode.objects.filter(is_active=True)
        )
        return response

    def change_view(self, request, object_id, form_url="", extra_context=None):
        """Add dashboard context for the custom change form"""
        extra_context = extra_context or {}

        if object_id:
            try:
                voucher = VoucherCode.objects.get(pk=object_id)
                now = timezone.now()

                # Determine status, mirroring VoucherCode.is_valid: a future
                # start_date reads as inactive, and a passed end_date OR a passed
                # created_at + days_valid reads as expired. is_valid gates on both
                # expiry conditions independently (an AND, not an override), so
                # either one lapsing marks the voucher expired.
                if not voucher.is_active or voucher.start_date and now < voucher.start_date:
                    extra_context["voucher_status"] = "inactive"
                elif (
                    voucher.days_valid
                    and voucher.created_at
                    and now > voucher.created_at + timedelta(days=voucher.days_valid)
                ) or (voucher.end_date and now > voucher.end_date):
                    extra_context["voucher_status"] = "expired"
                elif voucher.max_uses_total and voucher.current_uses >= voucher.max_uses_total:
                    extra_context["voucher_status"] = "exhausted"
                else:
                    extra_context["voucher_status"] = "active"

                # Usage analytics
                usage_stats = voucher.uses.aggregate(
                    total_discount=Sum("discount_amount"),
                    unique_customers=Count("user", distinct=True),
                )
                extra_context["total_discount_given"] = usage_stats["total_discount"] or 0
                extra_context["unique_customers"] = usage_stats["unique_customers"] or 0
            except VoucherCode.DoesNotExist:
                pass

        response = super().change_view(request, object_id, form_url, extra_context=extra_context)
        if object_id and str(object_id).isdigit():
            vouchers = VoucherCode.objects.filter(pk=object_id)
            self._warn_unmatchable_payment_restrictions(
                request, response, vouchers, obj=vouchers.first()
            )
        return response


@admin.register(VoucherUsage)
class VoucherUsageAdmin(admin.ModelAdmin):
    list_display = ["voucher", "user", "order", "discount_amount", "cart_total", "used_at"]
    list_filter = ["used_at", "voucher__discount_type"]
    search_fields = ["voucher__code", "user__username", "user__email", "order__order_number"]
    readonly_fields = ["used_at"]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("voucher", "user", "order")


@admin.register(VoucherRestriction)
class VoucherRestrictionAdmin(admin.ModelAdmin):
    form = VoucherRestrictionForm
    list_display = ["voucher", "restriction_type", "restriction_value", "is_inclusive"]
    list_filter = ["restriction_type", "is_inclusive"]
    search_fields = ["voucher__code", "restriction_value"]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("voucher")


@admin.register(GiftCard)
class GiftCardAdmin(admin.ModelAdmin):
    list_display = [
        "voucher_code",
        "original_value",
        "current_balance",
        "recipient_email",
        "status",
        "delivery_status",
        "created_at",
    ]
    list_filter = ["status", "is_delivered", "send_immediately", "created_at"]
    search_fields = ["voucher__code", "recipient_email", "recipient_name", "sender_name"]
    readonly_fields = ["created_at", "updated_at", "delivered_at"]

    fieldsets = (
        (_("Gift Card Information"), {"fields": ("voucher", "status")}),
        (
            _("Recipient Details"),
            {"fields": ("recipient_email", "recipient_name", "sender_name", "message")},
        ),
        (
            _("Delivery Settings"),
            {"fields": ("send_immediately", "delivery_date", "is_delivered", "delivered_at")},
        ),
        (
            _("Purchase Information"),
            {"fields": ("purchased_by", "purchase_order"), "classes": ("collapse",)},
        ),
        (_("Timestamps"), {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    class Media:
        css = {"all": ("vouchers/css/admin-voucher-badges.css",)}

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("voucher", "purchased_by", "purchase_order")
        )

    def voucher_code(self, obj):
        return obj.voucher.code

    voucher_code.short_description = _("Code")

    def original_value(self, obj):
        value = obj.original_value
        if value:
            return format_money(value.amount, str(value.currency))
        return format_money(0, obj.voucher.currency)

    original_value.short_description = _("Original Value")

    def current_balance(self, obj):
        balance = obj.balance
        if balance:
            css_class = (
                "giftcard-balance--positive" if balance.amount > 0 else "giftcard-balance--zero"
            )
            return format_html(
                '<span class="{}">{}</span>',
                css_class,
                format_money(balance.amount, str(balance.currency)),
            )
        return format_money(0, obj.voucher.currency)

    current_balance.short_description = _("Balance")

    def delivery_status(self, obj):
        if obj.is_delivered:
            return format_html(
                '<span class="giftcard-delivery--delivered">'
                '<i class="fas fa-check-circle"></i> {}</span>',
                _("Delivered"),
            )
        elif obj.send_immediately:
            return format_html(
                '<span class="giftcard-delivery--pending"><i class="fas fa-clock"></i> {}</span>',
                _("Pending"),
            )
        else:
            return format_html(
                '<span class="giftcard-delivery--scheduled">'
                '<i class="fas fa-calendar-alt"></i> {}</span>',
                _("Scheduled"),
            )

    delivery_status.short_description = _("Delivery")


@admin.register(AppliedVoucher)
class AppliedVoucherAdmin(admin.ModelAdmin):
    list_display = ["cart", "order", "voucher", "discount_amount", "applied_at"]
    list_filter = ["applied_at", "voucher__discount_type"]
    search_fields = ["voucher__code", "cart__user__username"]
    readonly_fields = ["applied_at"]

    def get_queryset(self, request):
        return (
            super().get_queryset(request).select_related("cart", "order", "voucher", "cart__user")
        )
