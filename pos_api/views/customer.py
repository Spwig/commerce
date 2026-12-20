"""
POS Customer API views.

Search, create, and view customer profiles for POS transactions.
Customers are User objects with optional CustomerProfile data.
All endpoints require staff authentication and a valid POS license.
"""

from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db.models import Count, Q, Sum
from django.utils.translation import gettext_lazy as _
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from accounts.services.email_matching import same_email
from accounts.services.email_ownership import owns_email, record_email_set_by_staff
from accounts.services.guest_accounts import (
    available_username,
    can_sign_in,
    is_guest_account,
    without_unconfirmed_accounts,
)
from admin_api.authentication import MobileTokenAuthentication
from core.api.api_descriptions import (
    AUTH_REQUIRED,
    CUSTOMER_NOT_FOUND,
    INVALID_REQUEST,
    POS_LICENSE_REQUIRED,
)
from pos_api.permissions import IsStaffUser
from pos_api.serializers.customer import (
    POSCustomerCreateSerializer,
    POSCustomerSerializer,
)

User = get_user_model()


def _annotated_customers():
    """Users with POS order stats annotated, serialized in a single query.

    Annotating order count and spend here keeps serialization to one query per
    result set instead of a per-user aggregate. Carries no eligibility filter,
    so detail/create keep their original "any account by id/email" semantics.
    """
    return User.objects.select_related("profile").annotate(
        pos_order_count=Count("orders"),
        pos_order_total=Sum("orders__total_amount"),
    )


def _eligible_customers():
    """POS-eligible customers: active, non-staff users (order stats annotated).

    The search domain — the accounts a cashier may look up. Only the search
    endpoint filters to this subset; detail and create operate on any account.
    Accounts that can sign in but never confirmed their email are left out: they
    may belong to a stranger who registered the address (see customer_for_sale).
    """
    return without_unconfirmed_accounts(
        _annotated_customers().filter(is_active=True, is_staff=False)
    )


def _find_customer_by_email(email):
    """Find the record a walk-in sale with this email goes to, or None to make a new walk-in.

    Letter case is ignored, and checkout can leave several accounts with one email (a
    guest and the full account made later), so this never assumes there is only one.
    Newest first within each kind, in this order:

    1. An account someone can sign in to that has confirmed the address.
    2. A record the store made that nobody can sign in to: the customer's checkout
       guest, then an earlier walk-in.

    An account someone can sign in to that never confirmed the address is skipped.
    Anyone can register any email, so the customer's in-store sales must not go to it.
    """
    confirmed, guests, walk_ins = [], [], []
    candidates = (
        User.objects.select_related("profile")
        .filter(email__iexact=email)
        .order_by("-date_joined", "-pk")
    )
    for user in candidates:
        if not same_email(user.email, email):
            continue  # the database also pairs look-alikes such as "ı"/"i" and "ſ"/"s"
        if is_guest_account(user):
            guests.append(user)
        elif not can_sign_in(user):
            walk_ins.append(user)
        elif owns_email(user):
            confirmed.append(user)
    for kind in (confirmed, guests, walk_ins):
        if kind:
            return kind[0]
    return None


def _create_walk_in(email="", first_name="", last_name="", phone=""):
    """Create a walk-in customer record that nobody can sign in to."""
    # The email is the username: never one the store keeps for guests, numbered if
    # another account has it, and cut to the field's length. Without an email, a
    # walk-in name is made up.
    username = available_username(email) if email else f"pos_walkin_{uuid4().hex[:8]}"
    user = User.objects.create_user(
        username=username,
        email=email or "",
        first_name=first_name,
        last_name=last_name,
        is_staff=False,
    )
    # Set unusable password for walk-in customers
    user.set_unusable_password()
    user.save()
    # The till typed the address; nobody has confirmed it is the customer's
    record_email_set_by_staff(user)

    # Create profile with phone if provided
    if phone:
        from accounts.models import CustomerProfile

        CustomerProfile.objects.update_or_create(
            user=user,
            defaults={"phone": phone},
        )
    return user


def customer_for_sale(user):
    """
    Return the record a till sale for this customer goes to.

    The account itself, unless it is a customer account someone can sign in to that
    never confirmed its email. Anyone can register any email, so such an account may
    belong to a stranger: the sale goes to the store's record for that email instead,
    found as customer_create finds one (a confirmed account, the checkout guest, an
    earlier walk-in) or created as a new walk-in with the account's name.
    """
    if user is None or user.is_staff or not user.email:
        return user
    if not can_sign_in(user) or owns_email(user):
        return user
    record = _find_customer_by_email(user.email)
    if record is None:
        record = _create_walk_in(user.email, user.first_name, user.last_name)
    return record


def _serialize_customer(user):
    """Build a POS customer response dict from a User object."""
    phone = ""
    if hasattr(user, "profile") and user.profile:
        phone = getattr(user.profile, "phone", "") or ""

    total_orders = getattr(user, "pos_order_count", None)
    total_spent_value = getattr(user, "pos_order_total", None)
    if total_orders is None:
        # Not annotated (e.g. a freshly created user) — fall back to one aggregate.
        order_stats = user.orders.aggregate(count=Count("id"), total=Sum("total_amount"))
        total_orders = order_stats["count"]
        total_spent_value = order_stats["total"]

    return {
        "id": user.id,
        "email": user.email or "",
        "first_name": user.first_name,
        "last_name": user.last_name,
        "full_name": user.get_full_name(),
        "phone": phone,
        "total_orders": total_orders or 0,
        "total_spent": str(total_spent_value or 0),
    }


@extend_schema(
    summary=_("Search customers"),
    description=_(
        "Search for customers by email, phone, first name, or last name. "
        "Returns up to 20 matching results. Minimum 2 characters required. "
        "Accounts that can sign in but have not confirmed their email are not listed: "
        "anyone can register any address, so a sale must not go to them. "
        "Requires staff authentication and valid POS license."
    ),
    parameters=[
        OpenApiParameter(
            "q",
            OpenApiTypes.STR,
            required=True,
            description=_("Search query (email, phone, or name). Minimum 2 characters."),
        ),
    ],
    responses={
        200: POSCustomerSerializer(many=True),
        400: OpenApiResponse(description=_("Search query too short")),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
    },
    tags=["POS - Customers"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def customer_search(request):
    """Search customers by email, phone, or name."""
    q = request.query_params.get("q", "").strip()
    if len(q) < 2:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "QUERY_TOO_SHORT",
                    "message": "Search query must be at least 2 characters.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    users = _eligible_customers().filter(
        Q(email__icontains=q)
        | Q(first_name__icontains=q)
        | Q(last_name__icontains=q)
        | Q(profile__phone__icontains=q)
    )[:20]

    results = [_serialize_customer(u) for u in users]
    return Response({"success": True, "results": results, "count": len(results)})


@extend_schema(
    summary=_("Create walk-in customer"),
    description=_(
        "Create a new customer for a walk-in sale. If a customer with the given email "
        "already exists (in any letter case), returns the existing customer instead of creating "
        "a duplicate: a registered account that has confirmed the address first, then the "
        "customer's checkout guest or an earlier walk-in. A registered account that has not "
        "confirmed the address is never used; the sale gets a new walk-in customer instead. "
        "Email is optional for truly anonymous walk-in customers. "
        "Requires staff authentication and valid POS license."
    ),
    request=POSCustomerCreateSerializer,
    responses={
        201: POSCustomerSerializer,
        200: OpenApiResponse(description=_("Existing customer found with this email")),
        400: OpenApiResponse(description=INVALID_REQUEST),
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
    },
    tags=["POS - Customers"],
)
@api_view(["POST"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def customer_create(request):
    """Create a walk-in customer."""
    serializer = POSCustomerCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    email = data.get("email", "").strip()
    first_name = data.get("first_name", "").strip()
    last_name = data.get("last_name", "").strip()
    phone = data.get("phone", "").strip()

    # Check if a customer with this email already exists
    if email:
        existing = _find_customer_by_email(email)
        if existing is not None:
            return Response(
                {
                    "success": True,
                    "message": "Existing customer found with this email.",
                    "customer": _serialize_customer(existing),
                    "is_existing": True,
                }
            )

    # Only accounts that never confirmed the address use this email: the walk-in gets
    # its own record, and the sale does not go to whoever registered the address.
    unconfirmed_account_exists = bool(email) and User.objects.filter(email__iexact=email).exists()

    user = _create_walk_in(email, first_name, last_name, phone)

    message = "Customer created."
    if unconfirmed_account_exists:
        message = (
            "Customer created. An account with this email has not confirmed the address, "
            "so the sale is not added to that account."
        )
    return Response(
        {
            "success": True,
            "message": message,
            "customer": _serialize_customer(user),
            "is_existing": False,
        },
        status=status.HTTP_201_CREATED,
    )


@extend_schema(
    summary=_("Get customer details"),
    description=_(
        "Retrieve customer details including contact info and recent order history. "
        "Requires staff authentication and valid POS license."
    ),
    responses={
        200: POSCustomerSerializer,
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=POS_LICENSE_REQUIRED),
        404: OpenApiResponse(description=CUSTOMER_NOT_FOUND),
    },
    tags=["POS - Customers"],
)
@api_view(["GET"])
@authentication_classes([MobileTokenAuthentication])
@permission_classes([IsStaffUser])
def customer_detail(request, customer_id):
    """Get customer details with recent order history."""
    try:
        user = _annotated_customers().get(id=customer_id)
    except User.DoesNotExist:
        return Response(
            {"success": False, "error": {"code": "NOT_FOUND", "message": "Customer not found."}},
            status=status.HTTP_404_NOT_FOUND,
        )

    customer_data = _serialize_customer(user)

    # Add recent orders
    recent_orders = []
    if hasattr(user, "orders"):
        for order in user.orders.order_by("-created_at")[:5]:
            recent_orders.append(
                {
                    "id": order.id,
                    "order_number": order.order_number,
                    "total": str(order.total_amount.amount)
                    if hasattr(order.total_amount, "amount")
                    else str(order.total_amount),
                    "status": order.status,
                    "created_at": order.created_at.isoformat(),
                }
            )

    customer_data["recent_orders"] = recent_orders
    return Response({"success": True, "customer": customer_data})
