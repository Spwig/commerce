"""
Admin API Authentication

Custom authentication backend for mobile app token authentication.
Supports access tokens with expiry and device tracking.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import authentication, exceptions

from core.authentication import enforce_hosted_account_status
from core.client_ip import client_ip
from staff_roles.storefront_tokens import mark_storefront_token_sign_in

POS_API_PREFIX = "/api/pos/"
ADMIN_API_PREFIX = "/api/admin/"


def _request_path(request):
    """The request's path relative to any deployment subpath, or None."""
    path = getattr(request, "path_info", None) if request is not None else None
    return path if isinstance(path, str) else None


def _is_pos_api_request(request):
    """Whether ``request`` is for the POS API (path relative to any deployment subpath)."""
    path = _request_path(request)
    return path is not None and path.startswith(POS_API_PREFIX)


def _is_staff_api_request(request):
    """Whether ``request`` is for the Merchant app API or the POS API."""
    path = _request_path(request)
    return path is not None and path.startswith((ADMIN_API_PREFIX, POS_API_PREFIX))


class StorefrontTokenAuthentication(authentication.TokenAuthentication):
    """
    Storefront API tokens (``Authorization: Token <key>``), kept off the staff APIs.

    Customer sign-in hands these out to anyone with a password, staff who shop
    included, and they never expire. The Merchant app API (/api/admin/) and the
    till API (/api/pos/) only take their own sign-ins (MobileAuthToken, with 2FA
    for the app), so there this authenticator ignores a storefront token and the
    request goes on as not signed in. Ignoring rather than refusing keeps the
    staff sign-in endpoints usable for a client that sends its storefront token
    with every request.

    Everywhere else the user it signs in is marked, and the staff gates treat a
    marked user as a customer (``staff_roles.storefront_tokens``): the token
    reaches the caller's own records and nothing a staff role grants. A staff
    user's token is also held to the hosted account status, as every other
    credential is (``core.authentication.enforce_hosted_account_status``).
    """

    def authenticate(self, request):
        if _is_staff_api_request(request):
            return None
        result = super().authenticate(request)
        if result is not None:
            enforce_hosted_account_status(request, result[0])
            mark_storefront_token_sign_in(result[0])
        return result


class MobileTokenAuthentication(authentication.BaseAuthentication):
    """
    Token-based authentication for the Admin API.

    Uses MobileAuthToken model for access tokens with:
    - Expiry checking
    - Revocation support
    - Device tracking
    - Last-used timestamp updates

    Usage:
        class MyView(APIView):
            authentication_classes = [MobileTokenAuthentication]

    Headers:
        Authorization: Bearer <access_token>
    """

    keyword = "Bearer"
    model = None

    def get_model(self):
        """Get the MobileAuthToken model."""
        if self.model is not None:
            return self.model
        from admin_api.models import MobileAuthToken

        return MobileAuthToken

    def authenticate(self, request):
        """
        Authenticate the request and return a tuple of (user, token).
        """
        auth_header = authentication.get_authorization_header(request)

        if not auth_header:
            return None

        try:
            auth_parts = auth_header.decode("utf-8").split()
        except UnicodeDecodeError:
            raise exceptions.AuthenticationFailed(
                _("Invalid token header. Token string should not contain invalid characters.")
            )

        if len(auth_parts) == 0:
            return None

        if auth_parts[0].lower() != self.keyword.lower():
            # Not using our token type
            return None

        if len(auth_parts) == 1:
            raise exceptions.AuthenticationFailed(
                _("Invalid token header. No credentials provided.")
            )
        elif len(auth_parts) > 2:
            raise exceptions.AuthenticationFailed(
                _("Invalid token header. Token string should not contain spaces.")
            )

        token = auth_parts[1]
        user, access_token = self.authenticate_credentials(token, request)
        # The token's user is only known now, after AccountStatusMiddleware ran.
        enforce_hosted_account_status(request, user)
        return (user, access_token)

    def authenticate_credentials(self, key, request=None):
        """
        Validate the token and return the associated user.
        """
        model = self.get_model()

        try:
            token = model.objects.select_related("user").get(token=key, token_type="access")
        except model.DoesNotExist:
            raise exceptions.AuthenticationFailed(_("Invalid token."))

        # Check if token is revoked
        if token.is_revoked:
            raise exceptions.AuthenticationFailed(_("Token has been revoked."))

        # Check if token is expired
        if token.is_expired:
            raise exceptions.AuthenticationFailed(_("Token has expired."))

        # Check if user is active and staff
        if not token.user.is_active:
            raise exceptions.AuthenticationFailed(_("User account is disabled."))

        if not token.user.is_staff:
            raise exceptions.AuthenticationFailed(_("Staff access required."))

        # The POS signs staff in with a password alone (no 2FA), so its tokens
        # only work on the POS API. The rest of the staff API needs a token from
        # the admin app's sign-in, which asks for the 2FA code.
        if token.device_id.startswith(model.POS_DEVICE_PREFIX) and not _is_pos_api_request(request):
            raise exceptions.AuthenticationFailed(_("This token can only be used by the POS."))

        # Update last used timestamp
        ip_address = self._get_client_ip(request)
        token.update_last_used(ip_address)

        return (token.user, token)

    def _get_client_ip(self, request):
        """Return the caller's IP address (core.client_ip), or None.

        Never X-Forwarded-For: an authenticated client could forge it with any
        valid address, which would poison the token's ``inet`` audit field.
        """
        return client_ip(request)

    def authenticate_header(self, request):
        """
        Return a string to be used as the value of the `WWW-Authenticate`
        header in a `401 Unauthenticated` response.
        """
        return self.keyword


class RefreshTokenAuthentication(authentication.BaseAuthentication):
    """
    Authentication using refresh tokens for the token refresh endpoint.

    Headers:
        Authorization: Refresh <refresh_token>
    """

    keyword = "Refresh"

    def get_model(self):
        from admin_api.models import MobileAuthToken

        return MobileAuthToken

    def authenticate(self, request):
        """
        Authenticate using a refresh token.
        """
        auth_header = authentication.get_authorization_header(request)

        if not auth_header:
            return None

        try:
            auth_parts = auth_header.decode("utf-8").split()
        except UnicodeDecodeError:
            raise exceptions.AuthenticationFailed(_("Invalid token header."))

        if len(auth_parts) == 0:
            return None

        if auth_parts[0].lower() != self.keyword.lower():
            return None

        if len(auth_parts) != 2:
            raise exceptions.AuthenticationFailed(_("Invalid refresh token header."))

        token = auth_parts[1]
        return self.authenticate_credentials(token)

    def authenticate_credentials(self, key):
        """
        Validate the refresh token and return the associated user.
        """
        model = self.get_model()

        try:
            token = model.objects.select_related("user").get(token=key, token_type="refresh")
        except model.DoesNotExist:
            raise exceptions.AuthenticationFailed(_("Invalid refresh token."))

        if token.is_revoked:
            raise exceptions.AuthenticationFailed(_("Refresh token has been revoked."))

        if token.is_expired:
            raise exceptions.AuthenticationFailed(_("Refresh token has expired."))

        if not token.user.is_active:
            raise exceptions.AuthenticationFailed(_("User account is disabled."))

        if not token.user.is_staff:
            raise exceptions.AuthenticationFailed(_("Staff access required."))

        return (token.user, token)

    def authenticate_header(self, request):
        return self.keyword
