"""
The identity provider's own name (issuer) and what its claims vouch for.

SSO links each person to an account under the provider's issuer, as the provider
names itself: configured, or read from its discovery document and then stored.
Links made before the store knew the issuer were stored under a name made from
its URLs; they are still found, and moved to the issuer. The web sign-in also
refuses an ID token another issuer signed; Microsoft Entra ID's multi-tenant
issuer names the tenant with "{tenantid}", matched against the token's tid.

email_verified only speaks for the "email" claim, so a store matching people on
another claim (upn) is treated as if the provider said nothing. And the "my
provider only issues verified addresses" switch can't be used with Entra ID's
multi-tenant endpoints, where any organisation's users sign in.

Tests run on the web callback and the Merchant app callback unless named for one.
The identity provider is mocked; nothing leaves the test.
"""

from unittest import mock

import pytest

from enterprise_sso.models import SSOIdentity, SSOProviderConfig
from tests.auth.test_enterprise_sso_sign_in import (  # noqa: F401 (fixtures)
    STAFF_EMAIL,
    claims_for,
    pat,
    settings_page,
    sign_in,
    sso_config,
    web_sign_in,
)

SUB = "idp|pat-issuer-1"
DISCOVERY_URL = "https://login.example.test/contoso.example/v2.0/.well-known/openid-configuration"
URL_NAME = "https://login.example.test/contoso.example/v2.0"  # what links used before
ISSUER = "https://login.example.test/9f8e7d6c-tenant/v2.0"  # what the provider calls itself
ENTRA_COMMON = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
ENTRA_TENANT = (
    "https://login.microsoftonline.com/3c5a9b10-0000-4000-8000-00000000abcd/oauth2/v2.0/authorize"
)
ENTRA_MULTI_TENANT_ISSUER = "https://login.microsoftonline.com/{tenantid}/v2.0"


def pats_claims(**extra):
    return claims_for(sub=SUB, email_verified=True, **extra)


@pytest.fixture
def discovery(sso_config):
    """The store configured with a discovery URL, and the document it would read."""
    sso_config.oidc_discovery_url = DISCOVERY_URL
    sso_config.save()
    document = {"issuer": ISSUER}
    with mock.patch("enterprise_sso.backends._get_discovery_document", return_value=document):
        yield document


def _sign_in_as_issuer(sign_in, claims):
    """Sign in; on the web the ID token names ``ISSUER``, as the provider's would."""
    if sign_in is web_sign_in:
        return web_sign_in(claims, iss=ISSUER)
    return sign_in(claims)


# ---------------------------------------------------------------------------
# Links under the provider's issuer
# ---------------------------------------------------------------------------


def test_sso_stores_the_issuer_from_the_discovery_document_and_links_under_it(
    sign_in, pat, discovery, sso_config
):
    result = _sign_in_as_issuer(sign_in, pats_claims())

    assert result.user == pat
    sso_config.refresh_from_db()
    assert sso_config.oidc_issuer == ISSUER
    assert SSOIdentity.objects.get(subject=SUB).issuer == ISSUER


@pytest.mark.parametrize("source", ["discovery", "configured"])
def test_links_stored_under_the_url_name_are_found_and_moved_to_the_issuer(
    sign_in, pat, sso_config, source
):
    sso_config.oidc_discovery_url = DISCOVERY_URL
    if source == "configured":
        sso_config.oidc_issuer = ISSUER
    sso_config.save()
    SSOIdentity.objects.create(issuer=URL_NAME, subject=SUB, user=pat)
    # The provider has since changed pat's address: only the link can find them
    claims = pats_claims(email="pat.renamed@shop.test")

    with mock.patch(
        "enterprise_sso.backends._get_discovery_document", return_value={"issuer": ISSUER}
    ):
        result = _sign_in_as_issuer(sign_in, claims)

    assert result.user == pat
    link = SSOIdentity.objects.get(subject=SUB)
    assert (link.issuer, link.user) == (ISSUER, pat)


def test_sso_is_refused_while_the_discovery_document_cannot_be_read(sign_in, pat, sso_config):
    sso_config.oidc_discovery_url = DISCOVERY_URL
    sso_config.save()

    with mock.patch("enterprise_sso.backends._get_discovery_document", return_value={}):
        result = sign_in(pats_claims())

    assert result.user is None
    assert not SSOIdentity.objects.exists()


# ---------------------------------------------------------------------------
# The ID token's issuer (web)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "iss, signed_in",
    [(ISSUER, True), ("https://other-idp.example.test", False), (None, False)],
    ids=["same", "other", "missing"],
)
def test_web_sso_accepts_only_an_id_token_from_the_providers_issuer(
    pat, sso_config, iss, signed_in
):
    sso_config.oidc_issuer = ISSUER
    sso_config.save()

    result = web_sign_in(pats_claims(), iss=iss)

    assert (result.user == pat) is signed_in


@pytest.mark.parametrize(
    "iss_tenant, tid, signed_in",
    [("tenant-a", "tenant-a", True), ("tenant-a", "tenant-b", False)],
    ids=["same-tenant", "other-tenant"],
)
def test_web_sso_matches_the_entra_tenant_issuer_against_the_tokens_tenant(
    pat, sso_config, iss_tenant, tid, signed_in
):
    sso_config.oidc_authorization_endpoint = ENTRA_COMMON
    sso_config.oidc_issuer = ENTRA_MULTI_TENANT_ISSUER
    sso_config.save()
    iss = f"https://login.microsoftonline.com/{iss_tenant}/v2.0"

    result = web_sign_in(pats_claims(), iss=iss, tid=tid)

    assert (result.user == pat) is signed_in


# ---------------------------------------------------------------------------
# What email_verified vouches for
# ---------------------------------------------------------------------------


@pytest.fixture
def matches_on_upn(sso_config):
    sso_config.claim_email = "upn"
    sso_config.save()
    return sso_config


def upn_claims():
    """The person's upn is the staff address; email_verified speaks for another address."""
    return {
        "sub": SUB,
        "upn": STAFF_EMAIL,
        "email": "personal@elsewhere.example",
        "email_verified": True,
    }


def test_sso_matching_on_another_claim_ignores_email_verified(sign_in, pat, matches_on_upn):
    result = sign_in(upn_claims())
    assert result.user is None


def test_sso_matching_on_another_claim_needs_the_provider_switch(sign_in, pat, matches_on_upn):
    matches_on_upn.idp_verifies_emails = True
    matches_on_upn.save()

    result = sign_in(upn_claims())

    assert result.user == pat


@pytest.mark.parametrize(
    "endpoint, signed_in", [(ENTRA_COMMON, False), (ENTRA_TENANT, True)], ids=["common", "tenant"]
)
def test_provider_switch_has_no_effect_on_multi_tenant_entra(
    sign_in, pat, sso_config, endpoint, signed_in
):
    sso_config.oidc_authorization_endpoint = endpoint
    sso_config.idp_verifies_emails = True  # set before the settings page refused it
    sso_config.save()

    result = sign_in(claims_for(sub=SUB))  # no email_verified claim

    assert (result.user == pat) is signed_in


@pytest.mark.parametrize(
    "tenant",
    ["common", "organizations", "consumers", "Common"],
    ids=["common", "organizations", "consumers", "upper-case"],
)
def test_settings_page_refuses_the_provider_switch_for_multi_tenant_entra(
    settings_page, sso_config, tenant
):
    form = settings_page()
    form.fill(
        "oidc_discovery_url",
        f"https://login.microsoftonline.com/{tenant}/v2.0/.well-known/openid-configuration",
    )
    form.tick("idp_verifies_emails")

    resp = settings_page.post(form)

    assert resp.status_code == 200  # the form again, with the error
    assert "multi-tenant" in resp.content.decode()
    config = SSOProviderConfig.objects.get(pk=sso_config.pk)
    assert config.idp_verifies_emails is False
    assert config.oidc_discovery_url == ""
