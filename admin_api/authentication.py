"""
Admin API Authentication

Custom authentication backend for mobile app token authentication.
Supports access tokens with expiry and device tracking.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import authentication, exceptions

POS_API_PREFIX = "/api/pos/"


def _is_pos_api_request(request):
    """Whether ``request`` is for the POS API (path relative to any deployment subpath)."""
    path = getattr(request, "path_info", None) if request is not None else None
    return isinstance(path, str) and path.startswith(POS_API_PREFIX)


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
        return self.authenticate_credentials(token, request)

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
        """Return the trusted client IP, or None.

        Uses REMOTE_ADDR only. The X-Forwarded-For header is not trusted
        because this installation has no trusted WAF/CDN in front of it: an
        authenticated client can forge that header with any syntactically
        valid address, which would poison the token's ``inet`` audit field.
        """
        if not request:
            return None
        return request.META.get("REMOTE_ADDR")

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
