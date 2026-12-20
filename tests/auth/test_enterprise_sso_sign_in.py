"""
Enterprise single sign-on (OIDC): who may sign in, on the web admin and the Merchant app.

Both sign-ins match the identity provider's email claim to an account, and an SSO
sign-in skips Spwig's own 2FA. So both accept the address only when the provider
says it is verified, never pick one of several accounts that share it, say nothing
about which accounts exist when they refuse, and leave no new account behind after
a refusal. Every test runs on both paths: the web callback (``/oidc/callback/``) and
the Merchant app's mobile callback, which hands the sign-in back to the app through
its ``spwig-sso://`` URL.

The identity provider is mocked; nothing leaves the test.
"""

import itertools
import time
from dataclasses import dataclass
from html.parser import HTMLParser
from unittest import mock
from urllib.parse import parse_qs, urlparse

import pytest
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.test import Client
from django.urls import reverse
from mozilla_django_oidc.auth import OIDCAuthenticationBackend

from admin_api.models import MobileAuthToken
from admin_api.views import sso as app_sso_views
from enterprise_sso.guarded_oidc import GuardedOIDCRequestsMixin
from enterprise_sso.models import SSOProviderConfig
from tests.auth.conftest import MODEL_BACKEND
from tests.factories import UserFactory

User = get_user_model()

WEB_CALLBACK = "/oidc/callback/"
APP_AUTHORIZE = "/api/admin/auth/sso/mobile/authorize/"
APP_CALLBACK = "/api/admin/auth/sso/mobile/callback/"
APP_TOKEN = "/api/admin/auth/sso/mobile/token/"
APP_CALLBACK_URL = "spwig-sso://callback"
DEVICE = "sso-test-device-6b0d8a52"
STAFF_EMAIL = "pat.staff@shop.test"
NEW_EMAIL = "new.person@shop.test"
STAFF_GROUP = "spwig-staff"

_STATE = "state-from-the-sign-in-page"
_NONCE = "nonce-from-the-sign-in-page"
# The app's sign-in endpoints allow 5 calls a minute per client; one app sign-in
# makes three, so each gets its own client address.
_client_numbers = itertools.count(1)


# ---------------------------------------------------------------------------
# Set-up
# ---------------------------------------------------------------------------


@pytest.fixture
def sso_config(auth_settings):
    """SSO switched on and configured; auto-create off, staff only, the switch off."""
    auth_settings.admin_sso_enabled = True
    auth_settings.save()
    config = SSOProviderConfig.get_config()
    config.provider_name = "Test IdP"
    config.oidc_client_id = "spwig-test-client"
    config.set_client_secret("not-a-real-secret")
    config.oidc_authorization_endpoint = "https://idp.example.test/authorize"
    config.oidc_token_endpoint = "https://idp.example.test/token"
    config.oidc_userinfo_endpoint = "https://idp.example.test/userinfo"
    config.oidc_jwks_endpoint = "https://idp.example.test/jwks"
    config.auto_create_users = False
    config.restrict_to_staff = True
    config.idp_verifies_emails = False
    config.save()
    return config


@pytest.fixture
def pat(db):
    """A staff member whose identity-provider address is STAFF_EMAIL."""
    return UserFactory(username="pat", email=STAFF_EMAIL, is_staff=True)


def claims_for(email=STAFF_EMAIL, **extra):
    return {"sub": f"idp|{email}", "email": email, **extra}


@dataclass
class SignIn:
    """The result of coming back from the identity provider."""

    user: object  # the account now signed in, or None
    refusal: object  # what the person is told when refused (web: messages, app: error code)
    response: object


_SAME_SUBJECT = object()


def web_sign_in(claims, id_token_sub=_SAME_SUBJECT, **id_token_claims):
    """
    Return to the web admin's SSO callback from the identity provider with ``claims``.

    The ID token names the same subject as the userinfo ``claims`` unless
    ``id_token_sub`` says otherwise, and the store's configured issuer, if it has
    one, unless ``iss`` is given. Other ID token claims (``tid``) go in as given.
    """
    token_sub = claims.get("sub") if id_token_sub is _SAME_SUBJECT else id_token_sub
    id_token = {"nonce": _NONCE, "sub": token_sub}
    issuer = SSOProviderConfig.get_config().oidc_issuer
    if issuer and "{" not in issuer:
        id_token["iss"] = issuer
    id_token.update(id_token_claims)
    client = Client()
    session = client.session
    session["oidc_states"] = {
        _STATE: {"nonce": _NONCE, "code_verifier": None, "added_on": time.time()}
    }
    session.save()
    tokens = {"id_token": "idp.id.token", "access_token": "idp-access"}
    with (
        # Token and userinfo requests go through the outbound guard's mixin, which
        # overrides the library's own methods, so the stand-ins replace the mixin's.
        mock.patch.object(GuardedOIDCRequestsMixin, "get_token", return_value=tokens),
        mock.patch.object(OIDCAuthenticationBackend, "verify_token", return_value=id_token),
        mock.patch.object(GuardedOIDCRequestsMixin, "get_userinfo", return_value=dict(claims)),
    ):
        resp = client.get(WEB_CALLBACK, {"code": "idp-code", "state": _STATE})
    assert resp.status_code == 302, resp
    user_id = client.session.get("_auth_user_id")
    user = User.objects.get(pk=user_id) if user_id else None
    messages = tuple(str(m) for m in get_messages(resp.wsgi_request))
    return SignIn(user=user, refusal=None if user else messages, response=resp)


def _app_client():
    # Each from its own address: the app's sign-in endpoints allow 5 calls a minute per address
    return Client(REMOTE_ADDR=f"198.51.100.{next(_client_numbers) % 250 + 1}")


def app_callback(claims, query=None):
    """Start the Merchant app's SSO and return the identity provider's callback response."""
    client = _app_client()
    start = client.get(APP_AUTHORIZE, {"device_id": DEVICE})
    assert start.status_code == 302, start.content
    state = parse_qs(urlparse(start["Location"]).query)["state"][0]
    token_reply = mock.Mock(**{"json.return_value": {"access_token": "idp-access"}})
    userinfo_reply = mock.Mock(**{"json.return_value": dict(claims)})
    with (
        mock.patch.object(
            app_sso_views,
            "identity_provider_request",
            side_effect=lambda method, url, **kw: (
                token_reply if method == "POST" else userinfo_reply
            ),
        ),
    ):
        return client.get(APP_CALLBACK, query or {"code": "idp-code", "state": state})


def _app_params(resp):
    return parse_qs(urlparse(resp["Location"]).query)


def app_sign_in(claims):
    """Run the Merchant app's SSO with ``claims`` and, if handed a code, exchange it for tokens."""
    back = app_callback(claims)
    assert back.status_code == 302, back
    params = _app_params(back)
    if "code" not in params:
        return SignIn(user=None, refusal=params.get("error", [None])[0], response=back)
    exchange = _app_client().post(
        APP_TOKEN,
        {"code": params["code"][0], "device_id": DEVICE, "device_name": "Test phone"},
        content_type="application/json",
    )
    if exchange.status_code != 200:
        return SignIn(user=None, refusal=exchange.json()["error"]["message"], response=exchange)
    token = exchange.json()["data"]["tokens"]["access_token"]
    user = MobileAuthToken.objects.get(token=token).user
    return SignIn(user=user, refusal=None, response=back)


@pytest.fixture(params=["web", "app"])
def sign_in(request, sso_config):
    """Sign in through one of the two SSO paths (the test runs once for each)."""
    return web_sign_in if request.param == "web" else app_sign_in


# ---------------------------------------------------------------------------
# The provider must say the email address is verified
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "verified", [True, "true", "TRUE", "True"], ids=["bool", "lower", "upper", "title"]
)
def test_sso_signs_in_when_the_provider_verified_the_email(sign_in, pat, verified):
    result = sign_in(claims_for(email_verified=verified))
    assert result.user == pat


@pytest.mark.parametrize(
    "verified",
    [False, "false", "FALSE", "no", "yes", "1", 1, "", None, "verified"],
    ids=["bool", "lower", "upper", "no", "yes", "one-str", "one-int", "empty", "null", "word"],
)
def test_sso_refuses_an_email_the_provider_did_not_verify(sign_in, pat, verified):
    result = sign_in(claims_for(email_verified=verified))
    assert result.user is None
    pat.refresh_from_db()
    assert pat.last_login is None


def test_sso_refuses_a_missing_verified_claim_by_default(sign_in, pat):
    result = sign_in(claims_for())
    assert result.user is None


def test_sso_accepts_a_missing_verified_claim_when_the_provider_verifies_every_address(
    sign_in, pat, sso_config
):
    sso_config.idp_verifies_emails = True
    sso_config.save()
    result = sign_in(claims_for())
    assert result.user == pat


@pytest.mark.parametrize("verified", [False, "false"], ids=["bool", "str"])
def test_sso_refuses_an_explicitly_unverified_email_even_when_the_provider_verifies_every_address(
    sign_in, pat, sso_config, verified
):
    sso_config.idp_verifies_emails = True
    sso_config.save()
    result = sign_in(claims_for(email_verified=verified))
    assert result.user is None


# ---------------------------------------------------------------------------
# Several accounts with one address: never guess
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "claimed", ["pat.staff@shop.test", "PAT.STAFF@shop.test"], ids=["lower", "upper"]
)
def test_sso_refuses_when_two_accounts_share_the_email_in_different_letter_case(sign_in, claimed):
    first = UserFactory(username="pat-a", email="Pat.Staff@shop.test", is_staff=True)
    second = UserFactory(username="pat-b", email="pat.staff@shop.test", is_staff=True)

    result = sign_in(claims_for(email=claimed, email_verified=True))

    assert result.user is None
    for account in (first, second):
        account.refresh_from_db()
        assert account.last_login is None
    assert not MobileAuthToken.objects.filter(user__in=[first, second]).exists()


def test_sso_refusal_for_shared_email_says_the_same_as_for_no_account(sign_in, sso_config):
    UserFactory(username="pat-a", email="Pat.Staff@shop.test", is_staff=True)
    UserFactory(username="pat-b", email="pat.staff@shop.test", is_staff=True)

    shared = sign_in(claims_for(email=STAFF_EMAIL, email_verified=True))
    unknown = sign_in(claims_for(email="nobody@shop.test", email_verified=True))

    assert shared.user is None and unknown.user is None
    assert shared.refusal == unknown.refusal
    assert shared.refusal  # the person is told something
    assert STAFF_EMAIL not in str(shared.refusal).lower()
    assert shared.response["Location"].split("?")[0] == unknown.response["Location"].split("?")[0]


def test_web_sso_refusals_about_accounts_all_say_the_same(sso_config):
    """Shared address, no account and a customer account give one message on the web."""
    UserFactory(username="pat-a", email="Pat.Staff@shop.test", is_staff=True)
    UserFactory(username="pat-b", email="pat.staff@shop.test", is_staff=True)
    UserFactory(username="shopper", email="shopper@shop.test")

    refusals = {
        web_sign_in(claims_for(email=email, email_verified=True)).refusal
        for email in (STAFF_EMAIL, "nobody@shop.test", "shopper@shop.test")
    }
    assert len(refusals) == 1
    (messages,) = refusals
    assert messages and not any("@" in m for m in messages)


# ---------------------------------------------------------------------------
# A refused sign-in leaves no new account behind, and never removes one
# ---------------------------------------------------------------------------


def test_refused_sso_sign_in_removes_the_account_it_just_created(sign_in, sso_config):
    sso_config.auto_create_users = True
    sso_config.save()
    accounts_before = User.objects.count()

    result = sign_in(claims_for(email=NEW_EMAIL, email_verified=True))  # not in a staff group

    assert result.user is None
    assert not User.objects.filter(email__iexact=NEW_EMAIL).exists()
    assert User.objects.count() == accounts_before


def test_sso_keeps_an_auto_created_account_it_signs_in(sign_in, sso_config):
    """Control for the test above: auto-create does make accounts it lets in."""
    sso_config.auto_create_users = True
    sso_config.staff_groups = STAFF_GROUP  # the provider's group that makes staff
    sso_config.save()

    result = sign_in(claims_for(email=NEW_EMAIL, email_verified=True, groups=[STAFF_GROUP]))

    created = User.objects.get(email__iexact=NEW_EMAIL)
    assert result.user == created
    assert created.is_staff


@pytest.mark.parametrize("auto_create", [True, False], ids=["auto-create", "no-auto-create"])
def test_refused_sso_sign_in_never_deletes_an_existing_account(sign_in, sso_config, auto_create):
    sso_config.auto_create_users = auto_create
    sso_config.save()
    shopper = UserFactory(username="shopper", email="shopper@shop.test")

    result = sign_in(claims_for(email="shopper@shop.test", email_verified=True))

    assert result.user is None
    assert User.objects.filter(pk=shopper.pk).exists()


# ---------------------------------------------------------------------------
# The Merchant app's callback hands every outcome back to the app
# ---------------------------------------------------------------------------


def test_app_sso_callback_hands_a_sign_in_back_to_the_app(sso_config, pat):
    resp = app_callback(claims_for(email_verified=True))
    assert resp.status_code == 302
    assert resp["Location"].startswith(f"{APP_CALLBACK_URL}?code=")


@pytest.mark.parametrize(
    "case, expected_error",
    [
        ("provider-error", "idp_error"),
        ("missing-params", "missing_params"),
        ("unknown-state", "invalid_state"),
        ("unverified-email", "email_not_verified"),
        ("no-email", "no_email"),
        ("no-account", "sign_in_refused"),
    ],
)
def test_app_sso_callback_reports_errors_to_the_app(sso_config, pat, case, expected_error):
    claims = claims_for(email_verified=case != "unverified-email")
    if case == "no-account":
        claims = claims_for(email="nobody@shop.test", email_verified=True)
    if case == "no-email":
        claims = {"sub": "idp|no-email", "email_verified": True}
    query = {
        "provider-error": {"error": "access_denied", "state": "anything"},
        "missing-params": {"state": "anything"},
        "unknown-state": {"code": "idp-code", "state": "never-issued"},
    }.get(case)

    resp = app_callback(claims, query=query)

    assert resp.status_code == 302
    assert resp["Location"].startswith(f"{APP_CALLBACK_URL}?error=")
    assert _app_params(resp)["error"] == [expected_error]
    assert "code" not in _app_params(resp)


# ---------------------------------------------------------------------------
# The SSO settings page saves what the merchant changes
# ---------------------------------------------------------------------------


class _BrowserForm(HTMLParser):
    """The controls of one ``<form>`` in page order, as a browser would submit them."""

    _NOT_SENT = {"submit", "button", "reset", "image", "file"}

    def __init__(self, form_id):
        super().__init__(convert_charrefs=True)
        self.form_id = form_id
        self.inside = False
        self.controls = []
        self._select = None
        self._textarea = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self.inside = a.get("id") == self.form_id
            return
        if not self.inside or "disabled" in a:
            return
        if tag == "input" and a.get("name"):
            kind = (a.get("type") or "text").lower()
            if kind in self._NOT_SENT:
                return
            default = "on" if kind in ("checkbox", "radio") else ""
            self.controls.append(
                {
                    "name": a["name"],
                    "kind": kind,
                    "value": a.get("value") or default,
                    "checked": "checked" in a,
                }
            )
        elif tag == "select" and a.get("name"):
            self._select = {"name": a["name"], "kind": "select", "value": None, "first": None}
            self.controls.append(self._select)
        elif tag == "option" and self._select is not None:
            value = a.get("value", "")
            if self._select["first"] is None:
                self._select["first"] = value
            if "selected" in a:
                self._select["value"] = value
        elif tag == "textarea" and a.get("name"):
            self._textarea = {"name": a["name"], "kind": "textarea", "value": ""}
            self.controls.append(self._textarea)

    def handle_endtag(self, tag):
        if tag == "form":
            self.inside = False
        elif tag == "select" and self._select is not None:
            if self._select["value"] is None:
                self._select["value"] = self._select["first"] or ""
            self._select = None
        elif tag == "textarea" and self._textarea is not None:
            # Browsers drop the newline that directly follows <textarea>.
            if self._textarea["value"].startswith("\n"):
                self._textarea["value"] = self._textarea["value"][1:]
            self._textarea = None

    def handle_data(self, data):
        if self._textarea is not None:
            self._textarea["value"] += data

    @classmethod
    def from_page(cls, html, form_id):
        form = cls(form_id)
        form.feed(html)
        return form

    def names(self):
        return [c["name"] for c in self.controls]

    def _first(self, name):
        """The control a person sees and edits: the first one with that name."""
        return next(c for c in self.controls if c["name"] == name)

    def fill(self, name, value):
        self._first(name)["value"] = value

    def tick(self, name, on=True):
        self._first(name)["checked"] = on

    def is_ticked(self, name):
        return self._first(name)["checked"]

    def submission(self, button):
        """Every successful control, in page order, plus the clicked button."""
        data = {}
        for control in self.controls:
            if control["kind"] in ("checkbox", "radio") and not control["checked"]:
                continue
            data.setdefault(control["name"], []).append(control["value"])
        data.update(button)
        return data


@pytest.fixture
def settings_page(client, staff_user, sso_config):
    """Open the SSO settings page as the store owner and return its form."""
    client.force_login(staff_user, backend=MODEL_BACKEND)
    url = reverse("admin:enterprise_sso_ssoproviderconfig_change", args=[sso_config.pk])

    def _open():
        page = client.get(url)
        assert page.status_code == 200
        form = _BrowserForm.from_page(page.content.decode(), "ssoproviderconfig-form")
        expected = {"provider_name", "claim_email", "idp_verifies_emails", "auto_create_users"}
        assert expected <= set(form.names()), form.names()
        return form

    def _post(form):
        # The endpoints sit on a reserved test domain that never resolves, so the
        # save-time address check (tested on its own) is told they are public.
        with mock.patch("enterprise_sso.admin.check_identity_provider_url"):
            return client.post(url, form.submission({"_save": "Save"}))

    def _save(form):
        resp = _post(form)
        assert resp.status_code == 302, resp.content.decode()[:2000]

    _open.post = _post
    _open.save = _save
    return _open


def test_sso_settings_page_saves_edited_text_and_unticked_boxes(settings_page, sso_config):
    sso_config.idp_verifies_emails = True
    sso_config.auto_create_users = True
    sso_config.save()
    secret = sso_config.get_client_secret()
    form = settings_page()
    assert form.is_ticked("idp_verifies_emails") and form.is_ticked("auto_create_users")

    form.fill("provider_name", "Contoso Entra ID")
    form.fill("claim_email", "upn")
    form.tick("idp_verifies_emails", on=False)
    form.tick("auto_create_users", on=False)
    settings_page.save(form)

    sso_config.refresh_from_db()
    assert sso_config.provider_name == "Contoso Entra ID"
    assert sso_config.claim_email == "upn"
    assert sso_config.idp_verifies_emails is False
    assert sso_config.auto_create_users is False
    assert sso_config.get_client_secret() == secret  # a blank secret field keeps the secret


def test_sso_settings_page_saves_a_ticked_box(settings_page, sso_config):
    form = settings_page()
    assert not form.is_ticked("idp_verifies_emails")

    form.tick("idp_verifies_emails")
    settings_page.save(form)

    sso_config.refresh_from_db()
    assert sso_config.idp_verifies_emails is True
