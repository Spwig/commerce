"""
Admin views for subscription management AJAX endpoints
"""

from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import ValidationError
from django.db.models import Count, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.template.loader import render_to_string

from staff_roles.decorators import requires_category_access

from .models import (
    BillingCycleLog,
    CustomerSubscription,
    PlanAddon,
    PlanPricingTier,
    SubscriptionPlan,
)

# Statuses that count as a live subscription for plan statistics.
ACTIVE_SUBSCRIPTION_STATUSES = ["active", "trial"]


def with_plan_card_stats(queryset):
    """Add the numbers that plan_cards.html shows, without a query per plan.

    Every view that renders the cards must use this, otherwise they stay empty.
    Each number is counted on its own. Joined, the tables would multiply each other.
    """

    def count(related):
        rows = related.filter(plan=OuterRef("pk")).order_by().values("plan")
        return Coalesce(Subquery(rows.annotate(n=Count("pk")).values("n")), 0)

    return queryset.annotate(
        active_subscriptions_count=count(
            CustomerSubscription.objects.filter(status__in=ACTIVE_SUBSCRIPTION_STATUSES)
        ),
        pricing_tiers_count=count(PlanPricingTier.objects.all()),
        addons_count=count(PlanAddon.objects.all()),
    )


def with_subscription_card_stats(queryset):
    """Add what subscription_cards.html shows, without queries per subscription.

    Every view that renders the cards must use this, otherwise "Total Paid" reads 0.
    The total is a subquery, so a filter that joins other tables can't multiply it.
    """
    paid = (
        BillingCycleLog.objects.filter(subscription=OuterRef("pk"), status="successful")
        .order_by()
        .values("subscription")
        .annotate(total=Sum("total_amount"))
        .values("total")
    )
    return queryset.select_related(
        "user", "plan", "payment_provider_account", "product", "variant"
    ).annotate(total_paid=Subquery(paid))


def _coerce_filter_id(model, field_name, raw):
    """Coerce a raw query-string value to a relation's target primary-key type.

    Returns the coerced value, or None when the input is blank. Raises
    ``ValidationError`` for malformed input (e.g. a non-numeric integer id or a
    badly formed UUID) so the caller can return a controlled HTTP 400 instead
    of letting an unhandled error surface during queryset evaluation.
    """
    if not raw:
        return None
    target_field = model._meta.get_field(field_name).target_field
    return target_field.to_python(raw)


@staff_member_required
@requires_category_access("payments")
def filter_subscription_plans(request):
    """AJAX endpoint for filtering subscription plans."""
    if request.headers.get("X-Requested-With") != "XMLHttpRequest":
        return JsonResponse({"error": "Invalid request"}, status=400)

    # Extract filters
    search = request.GET.get("search", "").strip()
    pricing_model = request.GET.get("pricing-model", "").strip()
    status = request.GET.get("status", "").strip()
    visibility = request.GET.get("visibility", "").strip()
    cancellation = request.GET.get("cancellation", "").strip()
    trial = request.GET.get("trial", "").strip()

    queryset = with_plan_card_stats(SubscriptionPlan.objects.all())

    # Apply filters
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) | Q(slug__icontains=search) | Q(description__icontains=search)
        )

    if pricing_model:
        queryset = queryset.filter(pricing_model=pricing_model)

    if status:
        if status == "active":
            queryset = queryset.filter(is_active=True)
        elif status == "inactive":
            queryset = queryset.filter(is_active=False)

    if visibility:
        if visibility == "public":
            queryset = queryset.filter(is_public=True)
        elif visibility == "private":
            queryset = queryset.filter(is_public=False)

    if cancellation:
        queryset = queryset.filter(cancellation_policy=cancellation)

    if trial:
        if trial == "with_trial":
            queryset = queryset.filter(trial_period_days__gt=0)
        elif trial == "no_trial":
            queryset = queryset.filter(trial_period_days=0)

    # Order by created date (newest first)
    queryset = queryset.order_by("-created_at")

    # Render results
    html = render_to_string("admin/subscriptions/partials/plan_cards.html", {"plans": queryset})

    return JsonResponse({"html": html, "count": queryset.count()})


@staff_member_required
@requires_category_access("payments")
def filter_customer_subscriptions(request):
    """AJAX endpoint for filtering customer subscriptions."""
    if request.headers.get("X-Requested-With") != "XMLHttpRequest":
        return JsonResponse({"error": "Invalid request"}, status=400)

    # Extract filters
    search = request.GET.get("search", "").strip()
    status = request.GET.get("status", "").strip()
    plan = request.GET.get("plan", "").strip()
    product = request.GET.get("product", "").strip()
    provider_mode = request.GET.get("provider-mode", "").strip()
    payment_provider = request.GET.get("payment-provider", "").strip()
    first_order = request.GET.get("first-order", "").strip()

    # Validate the id filters against their target primary-key types before
    # they reach the queryset, so malformed input returns a controlled 400
    # instead of raising during queryset evaluation. plan/product target
    # integer PKs; payment_provider_account targets a UUID PK.
    try:
        plan_id = _coerce_filter_id(CustomerSubscription, "plan", plan)
        product_id = _coerce_filter_id(CustomerSubscription, "product", product)
        payment_provider_id = _coerce_filter_id(
            CustomerSubscription, "payment_provider_account", payment_provider
        )
    except ValidationError:
        return JsonResponse({"error": "Invalid filter value"}, status=400)

    queryset = with_subscription_card_stats(CustomerSubscription.objects.all())

    # Apply filters
    if search:
        queryset = queryset.filter(
            Q(user__email__icontains=search)
            | Q(user__first_name__icontains=search)
            | Q(user__last_name__icontains=search)
            | Q(plan__name__icontains=search)
        )

    if status:
        queryset = queryset.filter(status=status)

    if plan_id is not None:
        queryset = queryset.filter(plan_id=plan_id)

    if product_id is not None:
        queryset = queryset.filter(product_id=product_id)

    if provider_mode:
        queryset = queryset.filter(provider_mode=provider_mode)

    if payment_provider_id is not None:
        queryset = queryset.filter(payment_provider_account_id=payment_provider_id)

    if first_order == "unpaid":
        # Up to 1.9.0, a subscription could start without its order being paid
        queryset = queryset.filter(
            originating_order__payment_status__in=["unpaid", "pending", "failed", "cancelled"]
        )

    # Order by created date (newest first)
    queryset = queryset.order_by("-created_at")

    # Render results
    html = render_to_string(
        "admin/subscriptions/partials/subscription_cards.html", {"subscriptions": queryset}
    )

    return JsonResponse({"html": html, "count": queryset.count()})
