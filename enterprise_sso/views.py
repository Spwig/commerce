import logging
from urllib.parse import urlparse, urlunparse

import requests
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from mozilla_django_oidc.views import (
    OIDCAuthenticationCallbackView,
    OIDCAuthenticationRequestView,
    OIDCLogoutView,
)

from core.outbound_http import (
    OutboundHostUnresolvable,
    OutboundURLRefused,
    identity_provider_request,
)
from staff_roles.decorators import requires_permission

from .backends import _get_db_setting

logger = logging.getLogger(__name__)

# The largest OpenID discovery document read.
DISCOVERY_MAX_BYTES = 1024 * 1024


class SpwigOIDCCallbackView(OIDCAuthenticationCallbackView):
    """OIDC callback view that reads settings from the database."""

    @staticmethod
    def get_settings(attr, *args):
        return _get_db_setting(attr, *args)

    @property
    def failure_url(self):
        """Redirect to admin login on failure."""
        from django.urls import reverse

        try:
            return reverse("admin:login")
        except Exception:
            return "/en/admin/login/"

    def login_failure(self):
        from django.contrib import messages
        from django.utils.translation import gettext as _

        from .backends import SSO_REFUSAL_ATTR, SSO_REFUSED_EMAIL_NOT_VERIFIED

        # Every refusal about accounts (none, several, not staff) shares the
        # generic message, so the page never tells which accounts exist.
        if getattr(self.request, SSO_REFUSAL_ATTR, None) == SSO_REFUSED_EMAIL_NOT_VERIFIED:
            messages.error(
                self.request,
                _(
                    "Your identity provider did not confirm that your email address is "
                    "verified, so single sign-on can't be used. Please ask your store "
                    "administrator to check the single sign-on settings."
                ),
            )
        else:
            messages.error(
                self.request, _("SSO authentication failed. Please try again or use local login.")
            )
        return super().login_failure()


class SpwigOIDCAuthenticateView(OIDCAuthenticationRequestView):
    """OIDC authentication initiation view that reads settings from the database."""

    @staticmethod
    def get_settings(attr, *args):
        return _get_db_setting(attr, *args)


class SpwigOIDCLogoutView(OIDCLogoutView):
    """OIDC logout view that reads settings from the database."""

    @staticmethod
    def get_settings(attr, *args):
        return _get_db_setting(attr, *args)


@staff_member_required
@requires_permission("enterprise_sso.change_ssoproviderconfig", ajax=True)
@require_POST
def oidc_discover(request):
    """
    AJAX endpoint for OIDC discovery. Fetches the well-known
    OpenID configuration and returns the endpoint URLs.
    """
    import json

    try:
        body = json.loads(request.body)
        discovery_url = body.get("discovery_url", "").strip()
    except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
        return JsonResponse({"error": "Invalid request body"}, status=400)

    if not discovery_url:
        return JsonResponse({"error": "discovery_url is required"}, status=400)

    # Ensure the URL path ends with the well-known discovery path, operating on
    # the parsed path only so an existing query/fragment is preserved rather
    # than having the discovery segment concatenated into it.
    parsed_discovery = urlparse(discovery_url)
    if not parsed_discovery.path.endswith("/.well-known/openid-configuration"):
        new_path = parsed_discovery.path
        if not new_path.endswith("/"):
            new_path += "/"
        new_path += ".well-known/openid-configuration"
        discovery_url = urlunparse(parsed_discovery._replace(path=new_path))

    try:
        # HTTPS under the identity-provider rules: public addresses (or this
        # store's own network on a self-hosted install), never link-local or
        # metadata. The connection is pinned to the address that was checked
        # (TLS still verified against the hostname), and every redirect hop is
        # checked and pinned again.
        response = identity_provider_request(
            "GET", discovery_url, timeout=10, max_bytes=DISCOVERY_MAX_BYTES
        )
        response.raise_for_status()
        config = response.json()
    except requests.TooManyRedirects:
        return JsonResponse({"error": "Too many redirects"}, status=400)
    except OutboundHostUnresolvable:
        return JsonResponse({"error": "Could not resolve discovery host"}, status=400)
    except OutboundURLRefused as e:
        return JsonResponse({"error": f"discovery_url refused: {e}"}, status=400)
    except requests.RequestException as e:
        logger.warning("OIDC discovery failed for %s: %s", discovery_url, e)
        return JsonResponse({"error": f"Failed to fetch discovery document: {e}"}, status=400)
    except ValueError:
        return JsonResponse({"error": "Invalid JSON in discovery response"}, status=400)

    if not isinstance(config, dict):
        return JsonResponse({"error": "Discovery document must be a JSON object"}, status=400)

    return JsonResponse(
        {
            "authorization_endpoint": config.get("authorization_endpoint", ""),
            "token_endpoint": config.get("token_endpoint", ""),
            "userinfo_endpoint": config.get("userinfo_endpoint", ""),
            "jwks_uri": config.get("jwks_uri", ""),
            "end_session_endpoint": config.get("end_session_endpoint", ""),
            "issuer": config.get("issuer", ""),
            "scopes_supported": config.get("scopes_supported", []),
        }
    )
