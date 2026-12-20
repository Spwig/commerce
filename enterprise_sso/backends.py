import logging

from django.contrib.auth.backends import ModelBackend
from django.core.cache import cache
from django.core.exceptions import SuspiciousOperation
from mozilla_django_oidc.utils import import_from_settings

from core.outbound_http import identity_provider_request

from .claims import is_email_verified_by_idp, mask_email

logger = logging.getLogger(__name__)

# Why a web SSO sign-in was refused, kept on the request for the callback view's
# message. Only refusals that say nothing about which accounts exist get one.
SSO_REFUSAL_ATTR = "_spwig_sso_refusal"
SSO_REFUSED_EMAIL_NOT_VERIFIED = "email_not_verified"

# Maps our OIDC setting names to the standard discovery-document field names.
_DISCOVERY_ENDPOINT_MAP = {
    "OIDC_OP_AUTHORIZATION_ENDPOINT": "authorization_endpoint",
    "OIDC_OP_TOKEN_ENDPOINT": "token_endpoint",
    "OIDC_OP_USER_ENDPOINT": "userinfo_endpoint",
    "OIDC_OP_JWKS_ENDPOINT": "jwks_uri",
}
_DISCOVERY_CACHE_TTL = 3600


def _get_discovery_document(discovery_url):
    """Fetch and cache the OIDC discovery document for a discovery URL."""
    if not discovery_url:
        return {}

    cache_key = f"enterprise_sso:discovery:{discovery_url}"
    doc = cache.get(cache_key)
    if doc is not None:
        return doc

    try:
        response = identity_provider_request("GET", discovery_url, timeout=5)
        response.raise_for_status()
        doc = response.json()
    except Exception:
        logger.exception("Failed to fetch OIDC discovery document from %s", discovery_url)
        return {}

    cache.set(cache_key, doc, _DISCOVERY_CACHE_TTL)
    return doc


def _get_db_setting(attr, *args):
    """Read OIDC settings from the database SSOProviderConfig singleton."""
    from .models import SSOProviderConfig

    config = SSOProviderConfig.get_config()
    db_map = {
        "OIDC_RP_CLIENT_ID": config.oidc_client_id,
        "OIDC_RP_CLIENT_SECRET": config.get_client_secret(),
        "OIDC_OP_AUTHORIZATION_ENDPOINT": config.oidc_authorization_endpoint,
        "OIDC_OP_TOKEN_ENDPOINT": config.oidc_token_endpoint,
        "OIDC_OP_USER_ENDPOINT": config.oidc_userinfo_endpoint,
        "OIDC_OP_JWKS_ENDPOINT": config.oidc_jwks_endpoint or None,
        "OIDC_RP_SIGN_ALGO": "RS256",
        "OIDC_RP_SCOPES": config.oidc_scopes or "openid email profile",
        "OIDC_CREATE_USER": config.auto_create_users,
        # PKCE (S256): a code taken from another sign-in can't be exchanged here.
        "OIDC_USE_PKCE": True,
    }
    if attr in db_map:
        value = db_map[attr]
        # Discovery-only configs leave the endpoint fields blank; resolve them
        # from the discovery document so the backend gets real URLs.
        if not value and attr in _DISCOVERY_ENDPOINT_MAP and config.oidc_discovery_url:
            doc = _get_discovery_document(config.oidc_discovery_url)
            value = doc.get(_DISCOVERY_ENDPOINT_MAP[attr]) or value
        return value
    # Fall back to Django settings for anything not in our DB map
    return import_from_settings(attr, *args)


def _is_sso_configured():
    """Check if SSO is configured and enabled."""
    try:
        from core.models import SiteSettings

        from .models import SSOProviderConfig

        settings = SiteSettings.get_settings()
        if not settings.admin_sso_enabled:
            return False
        config = SSOProviderConfig.get_config()
        return config.is_configured
    except Exception:
        return False


class SpwigOIDCBackend(ModelBackend):
    """
    OIDC authentication backend that reads configuration from the database.

    Extends ModelBackend (not OIDCAuthenticationBackend) to avoid the parent's
    __init__ raising ImproperlyConfigured when SSO is not yet configured.
    Delegates actual OIDC authentication to mozilla-django-oidc internals.
    """

    def authenticate(self, request, **kwargs):
        """Authenticate via OIDC code flow, only if SSO is configured."""
        if not request:
            return None

        # Only handle OIDC callback requests (have code + state params)
        code = request.GET.get("code")
        state = request.GET.get("state")
        if not code or not state:
            return None

        if not _is_sso_configured():
            return None

        # Dynamically import and use the OIDC backend for actual auth
        from mozilla_django_oidc.auth import OIDCAuthenticationBackend

        from .guarded_oidc import GuardedOIDCRequestsMixin

        class _DynamicOIDCBackend(GuardedOIDCRequestsMixin, OIDCAuthenticationBackend):
            @staticmethod
            def get_settings(attr, *args):
                return _get_db_setting(attr, *args)

            def get_or_create_user(self, access_token, id_token, payload):
                """Find the account by its SSO link or a trusted email match, else maybe create one."""
                from .identities import (
                    confirm_email_vouched_for_by_idp,
                    find_sso_account,
                    link_sso_identity,
                )
                from .models import SSOProviderConfig

                user_info = self.get_userinfo(access_token, id_token, payload)
                if not self.verify_claims(user_info):
                    raise SuspiciousOperation("Claims verification failed")
                # The ID token and the userinfo response must name the same person.
                token_subject = payload.get("sub") if isinstance(payload, dict) else None
                if token_subject and token_subject != user_info.get("sub"):
                    raise SuspiciousOperation("The ID token and userinfo name different people")

                config = SSOProviderConfig.get_config()
                _check_token_issuer(config, payload)
                match = find_sso_account(config, user_info)
                if match.user is not None:
                    user = self.update_user(match.user, user_info)
                elif match.may_create and config.auto_create_users:
                    user = self.create_user(user_info)
                else:
                    logger.warning(
                        "SSO login refused (%s) for the email %s",
                        match.reason,
                        mask_email(user_info.get(config.claim_email)),
                    )
                    return None

                if user is not None and user.is_active:
                    link_sso_identity(config, user_info, user)
                    confirm_email_vouched_for_by_idp(user_info, user)
                return user

            def verify_claims(self, claims):
                from .models import SSOProviderConfig

                config = SSOProviderConfig.get_config()
                if not claims.get(config.claim_email):
                    return False
                if not is_email_verified_by_idp(claims, config):
                    logger.warning(
                        "SSO login refused: the identity provider did not mark the email "
                        "%s as verified",
                        mask_email(claims.get(config.claim_email)),
                    )
                    request = getattr(self, "request", None)
                    if request is not None:
                        setattr(request, SSO_REFUSAL_ATTR, SSO_REFUSED_EMAIL_NOT_VERIFIED)
                    return False
                return True

            def create_user(self, claims):
                from .models import SSOProviderConfig

                config = SSOProviderConfig.get_config()
                if not config.auto_create_users:
                    logger.info(
                        "SSO login denied: auto_create_users is disabled and no matching user found"
                    )
                    return None

                email = claims.get(config.claim_email, "")
                first_name = claims.get(config.claim_first_name, "")
                last_name = claims.get(config.claim_last_name, "")
                username = self.get_username(claims)

                user = self.UserModel.objects.create_user(
                    username=username,
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                )
                logger.info("SSO auto-created user: %s (%s)", username, email)
                if _apply_role_mapping(user, claims, config):
                    user.save()

                if config.restrict_to_staff and not user.is_staff:
                    logger.warning(
                        "SSO login denied: auto-created user %s is not staff "
                        "(restrict_to_staff=True)",
                        user.email,
                    )
                    user.delete()
                    return None

                return user

            def update_user(self, user, claims):
                from .models import SSOProviderConfig

                config = SSOProviderConfig.get_config()
                changed = False

                first_name = claims.get(config.claim_first_name, "")
                last_name = claims.get(config.claim_last_name, "")
                if first_name and user.first_name != first_name:
                    user.first_name = first_name
                    changed = True
                if last_name and user.last_name != last_name:
                    user.last_name = last_name
                    changed = True

                if _apply_role_mapping(user, claims, config):
                    changed = True

                if changed:
                    user.save()

                if config.restrict_to_staff and not user.is_staff:
                    logger.warning(
                        "SSO login denied: user %s is not staff (restrict_to_staff=True)",
                        user.email,
                    )
                    return None

                return user

        try:
            backend = _DynamicOIDCBackend()
            nonce = kwargs.pop("nonce", None)
            code_verifier = kwargs.pop("code_verifier", None)
            user = backend.authenticate(request, nonce=nonce, code_verifier=code_verifier)
            if user:
                # Set the backend path so Django knows which backend authenticated
                user.backend = "enterprise_sso.backends.SpwigOIDCBackend"
            return user
        except Exception:
            logger.exception("OIDC authentication failed")
            return None


def _check_token_issuer(config, payload):
    """
    Refuse an ID token that another issuer than the store's provider issued.

    Checked whenever the issuer is known (configured, or from the discovery
    document). Microsoft Entra ID's multi-tenant issuer names the tenant with
    "{tenantid}", which is the token's tid claim.
    """
    from .identities import known_issuer

    expected = known_issuer(config)
    if not expected:
        return
    payload = payload if isinstance(payload, dict) else {}
    if "{tenantid}" in expected:
        expected = expected.replace("{tenantid}", str(payload.get("tid", "")))
    if payload.get("iss") != expected:
        logger.warning("SSO login refused: the ID token's issuer is not the configured provider")
        raise SuspiciousOperation("The ID token's issuer is not the configured provider")


def _apply_role_mapping(user, claims, config):
    """Map IdP group claims to Django staff/superuser status."""
    if not config.claim_groups:
        return False

    user_groups = claims.get(config.claim_groups, [])
    if isinstance(user_groups, str):
        user_groups = [user_groups]

    changed = False

    staff_groups = {g.strip() for g in config.staff_groups.split(",") if g.strip()}
    superuser_groups = {g.strip() for g in config.superuser_groups.split(",") if g.strip()}

    if staff_groups:
        should_be_staff = bool(set(user_groups) & staff_groups)
        if user.is_staff != should_be_staff:
            user.is_staff = should_be_staff
            changed = True
            logger.info("SSO role mapping: user %s is_staff=%s", user.email, should_be_staff)

    if superuser_groups:
        should_be_superuser = bool(set(user_groups) & superuser_groups)
        if user.is_superuser != should_be_superuser:
            user.is_superuser = should_be_superuser
            changed = True
            logger.info(
                "SSO role mapping: user %s is_superuser=%s", user.email, should_be_superuser
            )

    return changed
