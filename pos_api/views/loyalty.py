"""
POS Loyalty API views.

Thin wrapper around existing loyalty services for POS frontend integration.
"""

from django.core.exceptions import ObjectDoesNotExist
from django.utils.translation import gettext_lazy as _
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from admin_api.authentication import MobileTokenAuthentication
from core.api.api_descriptions import AUTH_REQUIRED, CUSTOMER_NOT_FOUND, POS_LICENSE_REQUIRED
from pos_api.permissions import IsStaffUser


@extend_schema(
    summary=_("Get customer loyalty info"),
    description=_(
        "Retrieve loyalty membership status, tier, and points balance for a customer. "
        "Returns `is_member: false` if the customer has no active loyalty membership. "
        "Requires staff authentication and valid POS license."
    ),
    responses={
        200: OpenApiResponse(
            description=_(
                "Loyalty membership info. `is_member` indicates whether the "
                "customer has an active membership. When true, includes `tier_name`, "
                "`tier_color`, and `available_points`."
            )
        ),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        404: OpenApiResponse(description=CUSTOMER_NOT_FOUND),
    },
    tags=["POS - Customers"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def loyalty_member(request, customer_id):
    """Get loyalty membership info for a customer."""
    from django.contrib.auth import get_user_model

    User = get_user_model()

    try:
        user = User.objects.get(pk=customer_id)
    except User.DoesNotExist:
        return Response(
            {"success": False, "error": {"code": "NOT_FOUND"}},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        member = user.loyalty_member
    except ObjectDoesNotExist:
        return Response(
            {
                "success": True,
                "is_member": False,
            }
        )

    if not member or not member.is_active:
        return Response(
            {
                "success": True,
                "is_member": False,
            }
        )

    # Get balance. A missing balance row is a normal "no points yet" state
    # (``.first()`` returns None); any other failure querying LoyaltyBalance is
    # a real error and must surface as a 5xx rather than a false zero balance.
    available_points = 0
    from loyalty.models import LoyaltyBalance

    balance = LoyaltyBalance.objects.filter(member=member).first()
    if balance:
        available_points = balance.available_points

    # Get tier info
    tier_name = None
    tier_color = None
    if member.current_tier:
        tier_name = str(member.current_tier.name)
        tier_color = getattr(member.current_tier, "color", None)

    return Response(
        {
            "success": True,
            "is_member": True,
            "tier_name": tier_name,
            "tier_color": tier_color,
            "available_points": available_points,
        }
    )


@extend_schema(
    summary=_("Preview loyalty points for cart"),
    description=_(
        "Calculate the loyalty points a customer would earn for a given cart total. "
        "Returns 0 if the customer has no active loyalty membership. "
        "Requires staff authentication and valid POS license."
    ),
    parameters=[
        OpenApiParameter(
            "cart_total",
            OpenApiTypes.STR,
            description=_("Cart total as a decimal string (e.g. '49.99'). Defaults to '0'."),
        ),
    ],
    responses={
        200: OpenApiResponse(
            description=_(
                "Points preview. `points_preview` is the number of points "
                "the customer would earn for the given cart total."
            )
        ),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
    },
    tags=["POS - Customers"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def loyalty_preview(request, customer_id):
    """Preview loyalty points that would be earned for a given cart total."""
    from django.contrib.auth import get_user_model

    User = get_user_model()

    try:
        user = User.objects.get(pk=customer_id)
        member = user.loyalty_member
    except ObjectDoesNotExist:
        # No such user, or the user has no loyalty membership (reverse
        # one-to-one RelatedObjectDoesNotExist). Previewing points is
        # meaningless in either case, so report zero. Any other failure (e.g. a
        # database OperationalError) is not swallowed and surfaces as a 5xx.
        return Response(
            {
                "success": True,
                "points_preview": 0,
            }
        )

    if not member or not member.is_active:
        return Response(
            {
                "success": True,
                "points_preview": 0,
            }
        )

    from decimal import Decimal, InvalidOperation

    raw_cart_total = request.query_params.get("cart_total", "0")
    try:
        cart_total = Decimal(str(raw_cart_total))
    except InvalidOperation:
        cart_total = None

    if cart_total is None or not cart_total.is_finite() or cart_total < 0:
        return Response(
            {
                "success": False,
                "error": {"code": "INVALID_CART_TOTAL"},
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    from djmoney.money import Money

    from core.utils import get_default_currency
    from loyalty.services.points_engine import PointsEngine

    # Order-like stand-in for the points calculation. PointsEngine reads a Money
    # ``subtotal`` and iterates ``items`` (a related manager), so both must be
    # present and shaped like the real Order. A preview carries no cart lines,
    # so item-based rules contribute nothing while spend-based rules earn on the
    # supplied total. Unexpected failures below propagate as a logged 5xx.
    class _PreviewItems:
        def select_related(self, *args, **kwargs):
            return self

        def all(self):
            return []

    class MockOrder:
        def __init__(self, subtotal):
            self.subtotal = subtotal
            self.total_amount = subtotal
            self.items = _PreviewItems()
            self.id = 0

    mock = MockOrder(Money(cart_total, get_default_currency()))
    engine = PointsEngine()
    result = engine.calculate_order_points(mock, member)
    return Response(
        {
            "success": True,
            "points_preview": result.get("total_points", 0),
        }
    )
