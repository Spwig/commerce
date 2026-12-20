"""
Admin API SSO Views

Mobile SSO endpoints for the Spwig iOS app using ASWebAuthenticationSession.
Implements OIDC authorization code flow with one-time code exchange for
mobile token authentication.
"""

import base64
import hashlib
import logging
import re
import secrets
from urllib.parse import quote, urlencode

import requests as http_requests
from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponseRedirect
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from admin_api.models import MobileAuthToken
from admin_api.permissions import HasMobileAppKey
from admin_api.serializers.auth import (
    ErrorResponseSerializer,
    StaffProfileSerializer,
)
from admin_api.services.audit_service import AuditService
from admin_api.throttling import AdminAPIThrottle, AdminAuthThrottle
from admin_api.views.auth import refuse_pos_device_id
from core.outbound_http import identity_provider_request

logger = logging.getLogger(__name__)

MOBILE_SSO_CALLBACK_SCHEME = "spwig-sso"
SSO_STATE_CACHE_PREFIX = "sso_mobile_state:"
SSO_STATE_TTL = 300  # 5 minutes
SSO_CODE_CACHE_PREFIX = "sso_mobile_code:"
SSO_CODE_TTL = 60  # 60 seconds
# One answer for every refusal about accounts (none, several, unconfirmed, disabled,
# not staff), so the app's sign-in never tells which accounts exist.
SSO_ACCOUNT_REFUSED_URL = f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=sign_in_refused"


class AppCallbackRedirect(HttpResponseRedirect):
    """A redirect back into the Merchant app, through its own spwig-sso:// URL scheme.

    HttpResponseRedirect only allows http, https and ftp, and refuses any other
    scheme with DisallowedRedirect (a 400). Only the mobile SSO callback uses this.
    """

    allowed_schemes = [MOBILE_SSO_CALLBACK_SCHEME]


# RFC 7636: a code_verifier, or an S256 code_challenge, uses these characters.
_PKCE_VALUE = re.compile(r"^[A-Za-z0-9\-._~]{43,128}$")


def _pkce_s256(verifier):
    """The S256 code challenge for a PKCE code verifier (RFC 7636)."""
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _generate_error_reference():
    return f"ERR-{secrets.token_hex(3).upper()}"


def _get_sso_status():
    """Check if SSO is enabled and configured. Returns (enabled, config) tuple."""
    try:
        from core.models import SiteSettings
        from enterprise_sso.models import SSOProviderConfig

        site_settings = SiteSettings.get_settings()
        if not site_settings.admin_sso_enabled:
            return False, None
        config = SSOProviderConfig.get_config()
        if not config.is_configured:
            return False, None
        return True, config
    except Exception:
        return False, None


def _resolve_oidc_endpoints():
    """Resolve the OIDC authorization/token/userinfo endpoints.

    Discovery-only configs are considered valid with blank endpoint fields, so
    resolve them from the provider's discovery document exactly as the web SSO
    backend does. Returns a dict with ``authorization``/``token``/``userinfo``
    keys, or None if any required endpoint cannot be resolved.
    """
    from enterprise_sso.backends import _get_db_setting

    authorization = _get_db_setting("OIDC_OP_AUTHORIZATION_ENDPOINT")
    token = _get_db_setting("OIDC_OP_TOKEN_ENDPOINT")
    userinfo = _get_db_setting("OIDC_OP_USER_ENDPOINT")
    if not (authorization and token and userinfo):
        return None
    return {"authorization": authorization, "token": token, "userinfo": userinfo}


@extend_schema(
    tags=["Admin - SSO"],
    summary=_("Get SSO configuration"),
    description=_("""
    Check if SSO is enabled and get provider details.

    **Public** — no authentication required.
    Called by the iOS app on login screen load to decide whether to show the SSO button.
    """),
    responses={200: dict},
)
@api_view(["GET"])
@permission_classes([HasMobileAppKey])
@throttle_classes([AdminAPIThrottle])
def sso_config(request):
    """Return SSO availability and provider display info."""
    enabled, config = _get_sso_status()

    return Response(
        {
            "success": True,
            "data": {
                "enabled": enabled,
                "provider_name": config.provider_name if enabled else None,
                "provider_display_name": config.provider_name if enabled else None,
            },
        },
        status=status.HTTP_200_OK,
    )


@extend_schema(
    tags=["Admin - SSO"],
    summary=_("Initiate SSO login"),
    description=_("""
    Start the OIDC authorization flow for mobile SSO.

    **Public** — no authentication required.
    The iOS app opens this URL in ASWebAuthenticationSession. Returns a 302 redirect
    to the identity provider's authorization endpoint. The store uses PKCE (S256)
    with the identity provider. The app may send its own code_challenge too; the
    token exchange then needs the matching code_verifier.
    """),
    parameters=[
        OpenApiParameter(
            name="device_id",
            type=str,
            location=OpenApiParameter.QUERY,
            description=_("Unique device identifier"),
            required=True,
        ),
        OpenApiParameter(
            name="code_challenge",
            type=str,
            location=OpenApiParameter.QUERY,
            description=_(
                "Optional PKCE code challenge (S256) from the app. When given, the token "
                "exchange must send the matching code_verifier. Will become required."
            ),
            required=False,
        ),
        OpenApiParameter(
            name="code_challenge_method",
            type=str,
            location=OpenApiParameter.QUERY,
            description=_("Must be S256 when code_challenge is given"),
            required=False,
        ),
    ],
    responses={
        302: OpenApiResponse(description="Redirect to identity provider"),
        400: ErrorResponseSerializer,
    },
)
@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([AdminAuthThrottle])
def sso_mobile_authorize(request):
    """Initiate OIDC authorization flow for mobile SSO."""
    device_id = request.query_params.get("device_id", "").strip()
    if not device_id or len(device_id) > 255 or not re.match(r"^[a-zA-Z0-9\-_.:]+$", device_id):
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("device_id parameter is required and must be a valid identifier."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    refusal = refuse_pos_device_id(device_id)
    if refusal is not None:
        return refusal

    # Optional PKCE between the app and the store (required once the app sends it).
    app_code_challenge = request.query_params.get("code_challenge", "").strip()
    app_challenge_method = request.query_params.get("code_challenge_method", "S256").strip()
    if app_code_challenge and (
        app_challenge_method != "S256" or not _PKCE_VALUE.match(app_code_challenge)
    ):
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("code_challenge must be an S256 PKCE code challenge."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    enabled, config = _get_sso_status()
    if not enabled:
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("SSO is not enabled or not configured."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    endpoints = _resolve_oidc_endpoints()
    if endpoints is None:
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("SSO is not enabled or not configured."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Generate state nonce and store it with device_id and the PKCE code verifier
    # for the identity provider, so a code stolen from another sign-in is useless.
    state = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    cache.set(
        f"{SSO_STATE_CACHE_PREFIX}{state}",
        {
            "device_id": device_id,
            "code_verifier": code_verifier,
            "app_code_challenge": app_code_challenge,
        },
        timeout=SSO_STATE_TTL,
    )

    # Build the callback URL
    callback_path = "/api/admin/auth/sso/mobile/callback/"
    callback_url = request.build_absolute_uri(callback_path)

    # Build the OIDC authorize URL
    params = {
        "response_type": "code",
        "client_id": config.oidc_client_id,
        "redirect_uri": callback_url,
        "scope": config.oidc_scopes or "openid email profile",
        "state": state,
        "code_challenge": _pkce_s256(code_verifier),
        "code_challenge_method": "S256",
    }
    authorize_url = f"{endpoints['authorization']}?{urlencode(params)}"

    return HttpResponseRedirect(authorize_url)


@extend_schema(exclude=True)
@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([AdminAuthThrottle])
def sso_mobile_callback(request):
    """
    OIDC callback for mobile SSO.

    Called by the identity provider after user authentication — NOT by the iOS app.
    Exchanges the IdP code for tokens, validates the user, generates a one-time code,
    and redirects to spwig-sso://callback?code=<one_time_code>.
    """
    error = request.query_params.get("error")
    if error:
        error_desc = request.query_params.get("error_description", error)
        logger.warning("SSO mobile callback received IdP error: %s - %s", error, error_desc)
        return AppCallbackRedirect(
            f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=idp_error&detail={quote(error, safe='')}"
        )

    code = request.query_params.get("code", "")
    state = request.query_params.get("state", "")

    if not code or not state:
        return AppCallbackRedirect(f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=missing_params")

    # Validate state
    cache_key = f"{SSO_STATE_CACHE_PREFIX}{state}"
    state_data = cache.get(cache_key)
    if not state_data:
        logger.warning("SSO mobile callback: invalid or expired state")
        return AppCallbackRedirect(f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=invalid_state")

    # Delete state (single-use, atomic check to prevent race conditions)
    if not cache.delete(cache_key):
        logger.warning("SSO mobile callback: state already consumed (concurrent request)")
        return AppCallbackRedirect(f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=invalid_state")
    device_id = state_data["device_id"]

    # Get SSO config
    enabled, config = _get_sso_status()
    if not enabled:
        return AppCallbackRedirect(f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=sso_disabled")

    endpoints = _resolve_oidc_endpoints()
    if endpoints is None:
        return AppCallbackRedirect(f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=sso_disabled")

    # Exchange IdP code for tokens (server-to-server)
    callback_path = "/api/admin/auth/sso/mobile/callback/"
    callback_url = request.build_absolute_uri(callback_path)

    token_request = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": callback_url,
        "client_id": config.oidc_client_id,
        "client_secret": config.get_client_secret(),
    }
    if state_data.get("code_verifier"):
        token_request["code_verifier"] = state_data["code_verifier"]
    try:
        token_response = identity_provider_request(
            "POST", endpoints["token"], credentialed=True, data=token_request, timeout=15
        )
        token_response.raise_for_status()
        token_data = token_response.json()
    except http_requests.RequestException as e:
        logger.error("SSO mobile token exchange failed: %s", e)
        return AppCallbackRedirect(
            f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=token_exchange_failed"
        )

    # Get user claims from userinfo endpoint
    access_token = token_data.get("access_token")
    if not access_token:
        logger.error("SSO mobile token exchange: no access_token in response")
        return AppCallbackRedirect(
            f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=token_exchange_failed"
        )

    try:
        userinfo_response = identity_provider_request(
            "GET",
            endpoints["userinfo"],
            credentialed=True,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        )
        userinfo_response.raise_for_status()
        claims = userinfo_response.json()
    except http_requests.RequestException as e:
        logger.error("SSO mobile userinfo fetch failed: %s", e)
        return AppCallbackRedirect(f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=userinfo_failed")

    # Verify email is confirmed by the IdP (same rule as the web sign-in)
    from enterprise_sso.claims import is_email_verified_by_idp, mask_email

    if not is_email_verified_by_idp(claims, config):
        logger.warning("SSO mobile callback: email not verified by IdP")
        return AppCallbackRedirect(
            f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=email_not_verified"
        )

    # Extract email from claims
    email = claims.get(config.claim_email, "")
    email = email.strip() if isinstance(email, str) else ""
    if not email:
        logger.warning("SSO mobile callback: no email in claims")
        return AppCallbackRedirect(f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?error=no_email")

    # Find the account: by its SSO link, or on a first sign-in by an email match
    # the store trusts (enterprise_sso.identities); else maybe create one. Every
    # refusal about accounts gives the app one code, as the web sign-in gives one
    # message, so the reply never tells which accounts exist.
    from django.contrib.auth import get_user_model

    from enterprise_sso.identities import (
        confirm_email_vouched_for_by_idp,
        find_sso_account,
        link_sso_identity,
    )

    User = get_user_model()
    match = find_sso_account(config, claims)
    user = match.user
    created = False

    if user is None and match.may_create and config.auto_create_users:
        first_name = claims.get(config.claim_first_name, "")
        last_name = claims.get(config.claim_last_name, "")
        from accounts.services.guest_accounts import available_username

        # Never a username the store keeps for guests and walk-ins; numbered if taken
        # (capped, then a random suffix, so it cannot be made slow)
        username = available_username(email.split("@")[0])

        user = User.objects.create_user(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
        )
        created = True
        logger.info("SSO mobile: auto-created user %s", username)

    if user is None:
        logger.warning(
            "SSO mobile callback: refused (%s) for the email %s", match.reason, mask_email(email)
        )
        return AppCallbackRedirect(SSO_ACCOUNT_REFUSED_URL)

    if not user.is_active:
        logger.warning("SSO mobile callback: refused, account %s is disabled", user.pk)
        return AppCallbackRedirect(SSO_ACCOUNT_REFUSED_URL)

    # Apply role mapping from IdP group claims before the staff check (same
    # order as web SSO), so a user in a configured staff/superuser group is
    # granted the required role before restrict_to_staff is enforced.
    from enterprise_sso.backends import _apply_role_mapping

    if _apply_role_mapping(user, claims, config):
        user.save()

    if config.restrict_to_staff and not user.is_staff:
        logger.warning("SSO mobile callback: refused, account %s is not staff", user.pk)
        if created:
            # Made by this sign-in and refused by it: remove it, as the web
            # sign-in does, so refused sign-ins leave no accounts behind.
            user.delete()
        return AppCallbackRedirect(SSO_ACCOUNT_REFUSED_URL)

    link_sso_identity(config, claims, user)
    confirm_email_vouched_for_by_idp(claims, user)

    # Generate one-time code for the iOS app
    one_time_code = secrets.token_urlsafe(32)
    cache.set(
        f"{SSO_CODE_CACHE_PREFIX}{one_time_code}",
        {
            "user_id": user.id,
            "device_id": device_id,
            "app_code_challenge": state_data.get("app_code_challenge", ""),
        },
        timeout=SSO_CODE_TTL,
    )

    logger.info(
        "SSO mobile: generated one-time code for user_id=%s (device %s)", user.id, device_id[:8]
    )
    return AppCallbackRedirect(f"{MOBILE_SSO_CALLBACK_SCHEME}://callback?code={one_time_code}")


@extend_schema(
    tags=["Admin - SSO"],
    summary=_("Exchange SSO code for tokens"),
    description=_("""
    Exchange a one-time SSO code for access/refresh tokens.

    **Public** — no authentication required.
    Called by the iOS app after receiving the one-time code from the SSO callback redirect.
    Returns the same response shape as the password login endpoint.
    """),
    request={
        "application/json": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "One-time SSO code"},
                "device_id": {"type": "string", "description": "Device identifier"},
                "device_name": {"type": "string", "description": "Human-readable device name"},
                "code_verifier": {
                    "type": "string",
                    "description": (
                        "PKCE code verifier. Required when the app sent a code_challenge "
                        "to the authorize endpoint; will become required for every app."
                    ),
                },
            },
            "required": ["code", "device_id"],
        }
    },
    responses={
        200: dict,
        400: ErrorResponseSerializer,
        403: ErrorResponseSerializer,
    },
)
@api_view(["POST"])
@permission_classes([HasMobileAppKey])
@throttle_classes([AdminAuthThrottle])
def sso_mobile_token(request):
    """Exchange a one-time SSO code for access/refresh tokens."""
    code = request.data.get("code", "")
    device_id = request.data.get("device_id", "")
    device_name = request.data.get("device_name", "")

    if not isinstance(code, str) or not isinstance(device_id, str):
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("code and a valid device_id are required."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    code = code.strip()
    device_id = device_id.strip()

    if (
        not code
        or not device_id
        or len(device_id) > 255
        or not re.match(r"^[a-zA-Z0-9\-_.:]+$", device_id)
        or not isinstance(device_name, str)
        or len(device_name) > 255
    ):
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("code and a valid device_id are required."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    refusal = refuse_pos_device_id(device_id)
    if refusal is not None:
        return refusal

    # Look up one-time code
    cache_key = f"{SSO_CODE_CACHE_PREFIX}{code}"
    code_data = cache.get(cache_key)
    if not code_data:
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("Invalid or expired SSO code."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Delete code (single-use, atomic check to prevent race conditions)
    if not cache.delete(cache_key):
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("Invalid or expired SSO code."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # PKCE: an app that sent a code_challenge must prove it holds the verifier.
    app_code_challenge = code_data.get("app_code_challenge") or ""
    if app_code_challenge:
        code_verifier = request.data.get("code_verifier", "")
        if (
            not isinstance(code_verifier, str)
            or not _PKCE_VALUE.match(code_verifier)
            or not secrets.compare_digest(_pkce_s256(code_verifier), app_code_challenge)
        ):
            logger.warning("SSO mobile token: PKCE code_verifier missing or wrong")
            return Response(
                {
                    "success": False,
                    "error": {
                        "code": 400,
                        "message": _("Invalid or expired SSO code."),
                        "reference": _generate_error_reference(),
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    # Validate device_id matches
    if code_data["device_id"] != device_id:
        logger.warning(
            "SSO mobile token: device_id mismatch (expected %s, got %s)",
            code_data["device_id"][:8],
            device_id[:8],
        )
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("Device mismatch."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Get user
    from django.contrib.auth import get_user_model

    User = get_user_model()
    try:
        user = User.objects.get(id=code_data["user_id"])
    except User.DoesNotExist:
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("Invalid or expired SSO code."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not user.is_active:
        return Response(
            {
                "success": False,
                "error": {
                    "code": 403,
                    "message": _("User account is disabled."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    _enabled, config = _get_sso_status()
    if not user.is_staff and (config is None or config.restrict_to_staff):
        return Response(
            {
                "success": False,
                "error": {
                    "code": 403,
                    "message": _("User is not authorized."),
                    "reference": _generate_error_reference(),
                },
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    # Check device limit from SiteSettings (configurable by merchant)
    from core.models import SiteSettings

    site_settings = SiteSettings.get_settings()
    max_devices = site_settings.max_devices_per_user

    # 0 means unlimited
    if max_devices > 0:
        existing_devices = (
            MobileAuthToken.objects.filter(
                user=user,
                is_revoked=False,
                token_type="refresh",
            )
            .values("device_id")
            .distinct()
            .count()
        )

        is_existing_device = MobileAuthToken.objects.filter(
            user=user,
            device_id=device_id,
            is_revoked=False,
        ).exists()

        if not is_existing_device and existing_devices >= max_devices:
            return Response(
                {
                    "success": False,
                    "error": {
                        "code": 403,
                        "message": _(
                            "Maximum device limit reached. Please logout from another device."
                        ),
                        "reference": _generate_error_reference(),
                    },
                },
                status=status.HTTP_403_FORBIDDEN,
            )

    # Revoke existing tokens for this device
    MobileAuthToken.revoke_all_for_device(user, device_id, reason="SSO login")

    # Create new token pair
    access_token, refresh_token = MobileAuthToken.create_token_pair(
        user=user,
        device_id=device_id,
        device_name=device_name,
    )

    # Calculate expiry in seconds
    mobile_settings = getattr(settings, "MOBILE_API_SETTINGS", {})
    access_lifetime = mobile_settings.get("ACCESS_TOKEN_LIFETIME_MINUTES", 30)
    expires_in = access_lifetime * 60

    # Log successful SSO login
    AuditService.log_login(
        user=user,
        device_id=device_id,
        device_name=device_name,
        request=request,
        success=True,
    )

    return Response(
        {
            "success": True,
            "message": _("Login successful."),
            "data": {
                "user": StaffProfileSerializer(user).data,
                "tokens": {
                    "access_token": access_token.token,
                    "refresh_token": refresh_token.token,
                    "token_type": "Bearer",
                    "expires_in": expires_in,
                },
            },
        },
        status=status.HTTP_200_OK,
    )
