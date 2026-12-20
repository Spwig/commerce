"""
Mark the subscriptions moved to a plan the store doesn't sell, to hold at their renewal.

Up to 1.9.1 the plan change checked neither the plans a product is sold with nor whether
the plan was public, so a customer could move a cheap product's subscription onto a dear
or unlisted plan, renewing at the cheap product's price with the plan's paid membership.
Migration 0003 only covered subscriptions started without a checkout order.

Marked here, once: a subscription (with or without an order) that is now on a plan its
product isn't sold with, or on a non-public plan, and that the billing engine moved to
another plan: a plan change event from the engine (source "fallback"), or the record of
a prorated upgrade charge. The engine holds a marked one at renewal and at recovery
(SubscriptionManager.hold_for_offer_review) until staff approve it as grandfathered or
fix the pairing. Subscriptions changed since 1.9.2 had their plan checked and are not
marked.
"""

from django.db import migrations
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

REASON = "plan_changed_up_to_1_9_1"
PLAN_CHANGE_EVENTS = ["subscription.plan_upgraded", "subscription.plan_downgraded"]


def flag_changed_plan_pairings(apps, schema_editor):
    CustomerSubscription = apps.get_model("subscriptions", "CustomerSubscription")
    SubscriptionWebhookEvent = apps.get_model("subscriptions", "SubscriptionWebhookEvent")
    Product = apps.get_model("catalog", "Product")

    offered = Product.subscription_plans.through.objects.filter(
        product_id=OuterRef("product_id"), subscriptionplan_id=OuterRef("plan_id")
    )
    plan_changed = SubscriptionWebhookEvent.objects.filter(
        subscription_id=OuterRef("pk"),
        source="fallback",
        event_type__in=PLAN_CHANGE_EVENTS,
    )
    pairings = (
        CustomerSubscription.objects.filter(
            Q(product__isnull=True)
            | Q(product__is_subscription_enabled=False)
            | Q(plan__is_public=False)
            | ~Q(Exists(offered))
        )
        .filter(Q(Exists(plan_changed)) | Q(metadata__has_key="last_proration_charge"))
        .exclude(status="expired")
    )
    flagged_at = timezone.now().isoformat()
    for subscription in pairings.iterator():
        subscription.metadata = {
            **(subscription.metadata or {}),
            "offer_review": {"flagged_at": flagged_at, "reason": REASON},
        }
        subscription.save(update_fields=["metadata"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0003_initial"),
        ("subscriptions", "0003_flag_old_api_pairings"),
    ]

    operations = [
        migrations.RunPython(flag_changed_plan_pairings, migrations.RunPython.noop),
    ]
