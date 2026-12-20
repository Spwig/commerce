"""
Which plans a product is sold with as a subscription.

A subscription renews at its plan's price for its product. So a product can only be
subscribed to with a plan the merchant offers it with, or a cheap product would renew a
dear plan for a few cents.
"""

from django.utils.translation import gettext as _


class PlanNotOffered(ValueError):
    """A product is not sold as a subscription with a plan.

    ``field`` says which is wrong: ``"product"``, ``"plan"``, ``"tier"`` or ``"variant"``.
    """

    def __init__(self, message, field):
        super().__init__(message)
        self.message = message
        self.field = field


def ensure_plan_offered(
    product, plan, *, tier=None, tier_required=False, variant=None, unlisted_ok=False
) -> None:
    """Refuse a product and plan that the store does not sell together as a subscription.

    Customers only get plans the store shows them (``is_public``), as the product page
    and the plan list do. ``unlisted_ok`` lets staff who manage payments use the others.
    When given, the pricing tier must be an active tier of the plan (``tier_required``:
    one was asked for, so a missing one is refused), and the variant an active variant
    of the product.

    Raises:
        PlanNotOffered: If the product cannot be subscribed to, or not with this plan,
            tier or variant
    """
    from catalog.models import SUBSCRIBABLE_PRODUCT_TYPES

    if product is None or not product.is_active:
        raise PlanNotOffered(_("This product is no longer available"), "product")
    if not product.is_subscription_enabled:
        raise PlanNotOffered(_("This product does not support subscriptions"), "product")
    # Defence in depth against the product-type gate on Product.clean(): never let an
    # unsupported type reach the recurring-billing path.
    if product.product_type not in SUBSCRIBABLE_PRODUCT_TYPES:
        raise PlanNotOffered(_("This product type cannot be sold as a subscription"), "product")
    if plan is None or not plan.is_active:
        raise PlanNotOffered(_("Invalid or inactive subscription plan"), "plan")
    if not plan.is_public and not unlisted_ok:
        raise PlanNotOffered(_("This subscription plan is not available"), "plan")
    if not product.subscription_plans.filter(pk=plan.pk).exists():
        raise PlanNotOffered(_("This plan is not available for this product"), "plan")
    if (tier is None and tier_required) or (
        tier is not None and (not tier.is_active or tier.plan_id != plan.pk)
    ):
        raise PlanNotOffered(
            _("Pricing tier not found or does not belong to selected plan"), "tier"
        )
    if variant is not None and (variant.product_id != product.pk or not variant.is_active):
        raise PlanNotOffered(_("This product variant is not available"), "variant")
