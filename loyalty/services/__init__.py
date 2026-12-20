import logging

from loyalty.models import LoyaltyMember
from loyalty.services.points_engine import points_engine

logger = logging.getLogger(__name__)


def award_order_points(order):
    """
    Award the points of a paid order to its customer's loyalty membership, once.

    Called when an order becomes paid (loyalty.signals) and by PaymentOrchestrationService
    after a payment. Guest orders, customers outside the programme and orders that are not
    paid in full earn nothing; an order that has earned already returns its earn transaction.
    """
    if not order.user_id:
        return None

    try:
        member = LoyaltyMember.objects.get(customer_id=order.user_id, is_active=True)
    except LoyaltyMember.DoesNotExist:
        return None

    return points_engine.award_order_points(order, member)
