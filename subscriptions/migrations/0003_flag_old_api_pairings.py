"""
Mark the subscriptions to hold for review at their next renewal.

Up to 1.9.1 the subscriptions API let a customer start a subscription on any plan for
any product, without an order. Renewals are priced from the product, so a dear plan
could renew at a cheap product's price, with the plan's paid membership. Those rows are
marked here, once; the billing engine holds a marked one whose plan is still not offered
with its product (SubscriptionManager.hold_for_offer_review). Subscriptions created
after this release (by staff, or by a store migration) are not marked.
"""

from django.db import migrations
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone


def flag_old_api_pairings(apps, schema_editor):
    CustomerSubscription = apps.get_model("subscriptions", "CustomerSubscription")
    Product = apps.get_model("catalog", "Product")

    offered = Product.subscription_plans.through.objects.filter(
        product_id=OuterRef("product_id"), subscriptionplan_id=OuterRef("plan_id")
    )
    pairings = (
        CustomerSubscription.objects.filter(originating_order__isnull=True)
        .filter(
            Q(product__isnull=True)
            | Q(product__is_subscription_enabled=False)
            | ~Q(Exists(offered))
        )
        .exclude(status="expired")
    )
    flagged_at = timezone.now().isoformat()
    for subscription in pairings.iterator():
        subscription.metadata = {
            **(subscription.metadata or {}),
            "offer_review": {"flagged_at": flagged_at, "reason": "pairing_up_to_1_9_1"},
        }
        subscription.save(update_fields=["metadata"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0003_initial"),
        ("subscriptions", "0002_subscriptionplan_migration_job"),
    ]

    operations = [
        migrations.RunPython(flag_old_api_pairings, migrations.RunPython.noop),
    ]
