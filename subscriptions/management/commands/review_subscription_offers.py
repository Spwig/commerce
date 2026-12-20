"""
List the subscriptions whose plan isn't on offer with their product. Changes nothing.

Up to 1.9.1 the subscriptions API let a customer pair any plan with any product, and
renewals are priced from the product: a dear plan could renew at a cheap product's
price. This lists every such subscription for the merchant to review, with the reason:
no product any more, a product not sold as a subscription, a plan the product isn't
sold with, or a plan that isn't public. Subscriptions without any payment on record are
marked too.
"""

from django.core.management.base import BaseCommand

from subscriptions.models import CustomerSubscription

LIVE_STATUSES = ("trial", "active", "past_due", "paused")


class Command(BaseCommand):
    help = (
        "List subscriptions whose plan isn't offered with their product or isn't public "
        "(read-only)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--all",
            action="store_true",
            help="Include canceled and expired subscriptions (default: live ones only).",
        )

    def handle(self, *args, **options):
        """Print one line per subscription to review, and a count."""
        queryset = (
            CustomerSubscription.objects.filter(CustomerSubscription.unoffered_plan_filter())
            .select_related("user", "plan", "product")
            .order_by("created_at")
        )
        if not options["all"]:
            queryset = queryset.filter(status__in=LIVE_STATUSES)
        unpaid = set(
            queryset.exclude(CustomerSubscription.recorded_payment_filter()).values_list(
                "pk", flat=True
            )
        )

        count = 0
        for subscription in queryset:
            count += 1
            self.stdout.write(
                "\t".join(
                    [
                        str(subscription.subscription_id),
                        subscription.user.email,
                        subscription.status,
                        f"plan={subscription.plan.name}",
                        f"product={subscription.product.name if subscription.product else '-'}",
                        self._reason(subscription),
                        "no payment recorded" if subscription.pk in unpaid else "",
                    ]
                ).rstrip()
            )
        self.stdout.write(f"{count} subscription(s) to review")

    @staticmethod
    def _reason(subscription):
        """Why the plan isn't on offer with the product."""
        product = subscription.product
        if product is None:
            return "product gone"
        if not product.is_subscription_enabled:
            return "product not sold as a subscription"
        if not product.subscription_plans.filter(pk=subscription.plan_id).exists():
            return "plan not offered with the product"
        if not subscription.plan.is_public:
            return "plan not public"
        return ""
