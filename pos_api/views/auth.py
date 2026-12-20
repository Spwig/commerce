import uuid

from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from core.api.throttling import POSAuthThrottle
from core.services.sign_in_limits import record_failed_sign_in, sign_in_blocked, sign_in_name
from pos_api.permissions import IsStaffUser


def _user_has_pos_access(user):
    """Return whether a user may currently access POS (active staff with a POS role)."""
    from staff_roles.services import can_access_pos

    return bool(user and user.is_active and user.is_staff and can_access_pos(user))


@extend_schema(
    summary=_("POS staff login"),
    description=_(
        "Authenticate a staff member for POS access. Returns access and refresh tokens. "
        "Uses the same token system as the Admin API (MobileTokenAuthentication)."
    ),
    request={
        "application/json": {
            "type": "object",
            "properties": {
                "email": {"type": "string", "description": "Staff email address"},
                "password": {"type": "string", "description": "Staff password"},
                "terminal_uuid": {
                    "type": "string",
                    "format": "uuid",
                    "description": "UUID of the POS terminal (optional)",
                },
                "code": {
                    "type": "string",
                    "description": (
                        "Code from the authenticator app, or a recovery code. Required for "
                        "accounts with two-factor sign-in."
                    ),
                },
            },
            "required": ["email", "password"],
        }
    },
    responses={
        200: OpenApiResponse(description=_("Login successful, returns tokens and terminal config")),
        401: OpenApiResponse(description=_("Invalid credentials, or an incorrect code")),
        403: OpenApiResponse(
            description=_(
                "User is not a staff member, has no POS access, or uses two-factor sign-in "
                "and sent no code (error code MFA_REQUIRED)"
            )
        ),
        429: OpenApiResponse(description=_("Too many code attempts for this account")),
    },
    tags=["POS - Authentication"],
)
@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([POSAuthThrottle])
def pos_login(request):
    """Authenticate staff for POS access."""
    from django.contrib.auth import authenticate

    email = request.data.get("email", "")  # accepts username or email
    password = request.data.get("password", "")
    terminal_uuid = request.data.get("terminal_uuid")

    if not email or not password:
        return Response(
            {
                "success": False,
                "error": {
                    "code": "MISSING_CREDENTIALS",
                    "message": "Username/email and password are required.",
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    name = sign_in_name(request.data, "email")
    if sign_in_blocked(request, name):
        return _pos_error(
            "TOO_MANY_ATTEMPTS",
            _("Too many attempts. Please wait a few minutes and try again."),
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

    # Try to authenticate — first as username, then look up by email
    user = authenticate(request, username=email, password=password)
    if user is None:
        # Try with email field directly
        from django.contrib.auth import get_user_model

        User = get_user_model()
        # The default auth.User does not enforce email uniqueness. Treat both no
        # match and a duplicate email as ambiguous credentials: authenticating one
        # arbitrarily chosen duplicate would be a security risk, and an uncaught
        # MultipleObjectsReturned would surface a 500 instead of INVALID_CREDENTIALS.
        try:
            user_obj = User.objects.get(email=email)
        except (User.DoesNotExist, User.MultipleObjectsReturned):
            user_obj = None
        if user_obj is not None:
            user = authenticate(request, username=user_obj.username, password=password)

    if user is None:
        record_failed_sign_in(request, name)
        return Response(
            {
                "success": False,
                "error": {"code": "INVALID_CREDENTIALS", "message": "Invalid email or password."},
            },
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not user.is_staff:
        return Response(
            {
                "success": False,
                "error": {"code": "NOT_STAFF", "message": "POS access requires a staff account."},
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    # Check POS access via staff roles
    from staff_roles.services import can_access_pos as check_pos_access

    if not check_pos_access(user):
        return Response(
            {
                "success": False,
                "error": {
                    "code": "NO_POS_ACCESS",
                    "message": "Your role does not have POS access.",
                },
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    # A password alone never signs in an account with two-factor sign-in, here as everywhere else
    refusal = refuse_without_second_factor(request, user)
    if refusal is not None:
        return refusal

    # Resolve and authorize the terminal (if provided) BEFORE issuing any tokens, so a
    # malformed UUID or an unauthorized user never leaves valid tokens persisted.
    terminal = None
    if terminal_uuid:
        from pos_app.models import POSTerminal

        try:
            parsed_uuid = uuid.UUID(str(terminal_uuid))
        except (ValueError, TypeError, AttributeError):
            return Response(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_TERMINAL",
                        "message": "Invalid terminal identifier.",
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            terminal = POSTerminal.objects.select_related("warehouse").get(
                uuid=parsed_uuid, is_active=True
            )
        except POSTerminal.DoesNotExist:
            terminal = None

        if terminal is not None:
            assigned_ids = set(terminal.assigned_users.values_list("id", flat=True))
            if assigned_ids and user.id not in assigned_ids:
                return Response(
                    {
                        "success": False,
                        "error": {
                            "code": "TERMINAL_NOT_AUTHORIZED",
                            "message": "You are not authorized to use this terminal.",
                        },
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

    # Create tokens using Admin API token system
    from admin_api.models import MobileAuthToken

    access_obj, refresh_obj = MobileAuthToken.create_token_pair(
        user=user,
        device_id=f"{MobileAuthToken.POS_DEVICE_PREFIX}{terminal_uuid or 'unknown'}",
        device_name=f"POS Terminal {terminal_uuid or 'unknown'}",
    )

    # Build terminal config and update the heartbeat only for an authorized terminal.
    terminal_data = None
    if terminal is not None:
        terminal.last_heartbeat = timezone.now()
        terminal.save(update_fields=["last_heartbeat"])
        terminal_data = {
            "uuid": str(terminal.uuid),
            "name": terminal.name,
            "warehouse_id": terminal.warehouse_id,
            "warehouse_name": terminal.warehouse.pos_display_name or terminal.warehouse.name,
            "hardware_config": terminal.hardware_config,
            "currency": terminal.effective_currency,
        }

    # Get merged POS permissions for the frontend
    from staff_roles.services import get_user_pos_permissions_summary

    pos_permissions = get_user_pos_permissions_summary(user)

    # Check if user has a cashier PIN configured
    from pos_app.models import POSStaffDiscount

    has_cashier_pin = False
    try:
        staff_discount = POSStaffDiscount.objects.get(user=user)
        has_cashier_pin = bool(staff_discount.cashier_pin_hash or staff_discount.cashier_pin)
    except POSStaffDiscount.DoesNotExist:
        pass

    return Response(
        {
            "success": True,
            "access_token": access_obj.token,
            "refresh_token": refresh_obj.token,
            "expires_at": access_obj.expires_at.isoformat(),
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "full_name": user.get_full_name(),
                "has_cashier_pin": has_cashier_pin,
            },
            "terminal": terminal_data,
            "permissions": pos_permissions,
        }
    )


def _pos_error(code, message, http_status):
    return Response(
        {"success": False, "error": {"code": code, "message": message}}, status=http_status
    )


def refuse_without_second_factor(request, user):
    """Ask staff with two-factor sign-in for their code at the till too.

    Returns the refusal, or None when the user has no second factor or sent a valid code.
    """
    from accounts.services.headless_login import get_authenticate_form_class
    from core.services.mfa_session import mfa_code_attempts_exhausted, user_has_mfa

    if not user_has_mfa(user):
        return None
    code = str(request.data.get("code") or "").strip()
    if not code:
        return _pos_error(
            "MFA_REQUIRED",
            _("This account uses two-factor sign-in. Enter the code from your authenticator app."),
            status.HTTP_403_FORBIDDEN,
        )
    too_many = _pos_error(
        "TOO_MANY_ATTEMPTS",
        _("Too many attempts. Please wait a few minutes and try again."),
        status.HTTP_429_TOO_MANY_REQUESTS,
    )
    if mfa_code_attempts_exhausted(request._request, user):
        return too_many
    form = get_authenticate_form_class()(user=user, data={"code": code})
    if not form.is_valid():
        if form.has_error("code", code="too_many_login_attempts"):
            return too_many
        return _pos_error("INVALID_CODE", _("Incorrect code."), status.HTTP_401_UNAUTHORIZED)
    # Not form.save(): that would mark this browser's session as having finished 2FA, and
    # whoever signs in to the admin in the same browser next would skip their own code
    form.authenticator.record_usage()
    return None


@extend_schema(
    summary=_("Refresh POS access token"),
    description=_("Exchange a refresh token for a new access token."),
    request={
        "application/json": {
            "type": "object",
            "properties": {
                "refresh_token": {"type": "string"},
            },
            "required": ["refresh_token"],
        }
    },
    responses={
        200: OpenApiResponse(description=_("New access token")),
        401: OpenApiResponse(description=_("Invalid or expired refresh token")),
    },
    tags=["POS - Authentication"],
)
@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def pos_refresh_token(request):
    """Refresh the access token using a refresh token."""
    refresh_token = request.data.get("refresh_token")
    if not refresh_token:
        return Response(
            {
                "success": False,
                "error": {"code": "MISSING_TOKEN", "message": "Refresh token is required."},
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    from admin_api.models import MobileAuthToken

    try:
        # Only a till's own refresh token: one from the mobile app would mint access tokens
        # that the admin API accepts, past the app's own refresh rules
        token_obj = MobileAuthToken.objects.get(
            token=refresh_token,
            token_type="refresh",
            is_revoked=False,
            device_id__startswith=MobileAuthToken.POS_DEVICE_PREFIX,
        )
        if token_obj.is_expired:
            raise ValueError("Expired")
    except (MobileAuthToken.DoesNotExist, ValueError):
        return Response(
            {
                "success": False,
                "error": {"code": "INVALID_TOKEN", "message": "Invalid or expired refresh token."},
            },
            status=status.HTTP_401_UNAUTHORIZED,
        )

    # Re-verify POS authorization: a still-valid refresh token must not mint new access
    # tokens once the user has lost active/staff status or their POS role.
    if not _user_has_pos_access(token_obj.user):
        token_obj.revoke(reason="POS access revoked")
        return Response(
            {
                "success": False,
                "error": {
                    "code": "NO_POS_ACCESS",
                    "message": "Your role no longer has POS access.",
                },
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    # Create a new access token for the same device
    from django.conf import settings as django_settings

    mobile_settings = getattr(django_settings, "MOBILE_API_SETTINGS", {})
    access_lifetime = mobile_settings.get("ACCESS_TOKEN_LIFETIME_MINUTES", 30)

    new_access = MobileAuthToken.objects.create(
        user=token_obj.user,
        token=MobileAuthToken.generate_token(),
        token_type="access",
        device_id=token_obj.device_id,
        device_name=token_obj.device_name,
        expires_at=timezone.now() + timezone.timedelta(minutes=access_lifetime),
    )

    return Response(
        {
            "success": True,
            "access_token": new_access.token,
            "expires_at": new_access.expires_at.isoformat(),
        }
    )


@extend_schema(
    summary=_("POS logout"),
    description=_("Invalidate the current access and refresh tokens."),
    responses={
        200: OpenApiResponse(description=_("Logged out successfully")),
    },
    tags=["POS - Authentication"],
)
@api_view(["POST"])
@permission_classes([IsStaffUser])
def pos_logout(request):
    """Logout and invalidate tokens."""
    from admin_api.models import MobileAuthToken

    # The MobileTokenAuthentication sets request.auth to the token
    if hasattr(request, "auth") and request.auth:
        token = request.auth
        # Revoke the paired refresh token(s) for this user/device so logout can't be
        # defeated by exchanging a still-valid refresh token for a new access token.
        MobileAuthToken.revoke_all_for_device(token.user, token.device_id, reason="POS logout")
        token.delete()

    return Response({"success": True, "message": "Logged out successfully."})
