"""
OIDC requests to the store's identity provider, through the outbound guard.

mozilla-django-oidc fetches the token, userinfo and JWKS endpoints with plain
``requests`` calls and no timeout. Those endpoints are set by staff (or come
from the provider's discovery document), and anonymous visitors start the
login that fetches them, so they go through ``identity_provider_request``
instead: HTTPS only, pinned to the checked address, metadata addresses always
refused, private networks only on self-hosted stores, and the client secret
never follows a redirect off the provider's host.
"""

import jwt
from django.core.exceptions import SuspiciousOperation
from django.utils.encoding import smart_str
from mozilla_django_oidc.utils import import_from_settings
from requests.auth import HTTPBasicAuth

from core.outbound_http import identity_provider_request


class GuardedOIDCRequestsMixin:
    """Make mozilla-django-oidc's token, userinfo and JWKS requests through the outbound guard."""

    def get_token(self, payload):
        """Exchange the authorization code for tokens at the provider's token endpoint."""
        auth = None
        if self.get_settings("OIDC_TOKEN_USE_BASIC_AUTH", False):
            auth = HTTPBasicAuth(payload.get("client_id"), payload.get("client_secret"))
            del payload["client_secret"]
        response = identity_provider_request(
            "POST", self.OIDC_OP_TOKEN_ENDPOINT, credentialed=True, data=payload, auth=auth
        )
        self.raise_token_response_error(response)
        return response.json()

    def get_userinfo(self, access_token, id_token, payload):
        """Fetch the signed-in user's claims from the provider's userinfo endpoint."""
        response = identity_provider_request(
            "GET",
            self.OIDC_OP_USER_ENDPOINT,
            credentialed=True,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()
        if response.headers.get("content-type", "").lower().startswith("application/jwt"):
            return self.verify_token(response.text)
        return response.json()

    def retrieve_matching_jwk(self, token):
        """Find the provider's signing key for ``token`` in its JWKS document."""
        response = identity_provider_request("GET", self.OIDC_OP_JWKS_ENDPOINT)
        response.raise_for_status()
        jws = jwt.get_unverified_header(token)
        key = None
        for jwk in response.json()["keys"]:
            if import_from_settings("OIDC_VERIFY_KID", True) and jwk["kid"] != smart_str(
                jws["kid"]
            ):
                continue
            if "alg" in jwk and jwk["alg"] != smart_str(jws["alg"]):
                continue
            key = jwk
        if key is None:
            raise SuspiciousOperation("Could not find a valid JWKS.")
        return jwt.PyJWK(key)
