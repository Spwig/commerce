"""
Layer A: boot, configuration and contract tests for the authentication stack.

These fail fast and loudly when a django-allauth bump moves or renames
something we depend on, instead of the site failing to boot or a flow silently
changing behaviour.
"""

import importlib

import pytest
from django.conf import settings
from django.template.loader import get_template
from django.urls import URLPattern, URLResolver, get_resolver, resolve, reverse

from tests.auth.conftest import (
    ALLAUTH_65,
    TEST_TOTP_SECRET,
    complete_mfa,
    password_login,
    totp_code,
)

ALLAUTH_URL_NAMES_USED_BY_TEMPLATES = [
    "account_login",
    "account_logout",
    "account_signup",
    "account_email",
    "account_change_password",
    "account_reset_password",
    "account_reauthenticate",
    "mfa_index",
    "mfa_authenticate",
    "mfa_activate_totp",
    "mfa_deactivate_totp",
    "mfa_view_recovery_codes",
    "mfa_generate_recovery_codes",
    "mfa_download_recovery_codes",
]


@pytest.mark.parametrize("name", ALLAUTH_URL_NAMES_USED_BY_TEMPLATES)
def test_allauth_url_names_resolve(name):
    """Every allauth URL name our templates and middleware reverse still exists."""
    assert reverse(name).startswith("/accounts/")


def test_mfa_authenticate_is_our_trusted_device_view():
    """Our 2FA view (trusted devices) must shadow allauth's at the same URL."""
    from accounts import mfa_views

    match = resolve("/accounts/2fa/authenticate/")
    assert match.func is mfa_views.authenticate
    assert reverse("mfa_authenticate") == "/accounts/2fa/authenticate/"


STABLE_ALLAUTH_SYMBOLS = [
    ("allauth.account.adapter", "DefaultAccountAdapter"),
    ("allauth.account", "app_settings"),
    ("allauth.account.models", "EmailAddress"),
    ("allauth.account.stages", "LoginStageController"),
    ("allauth.account.middleware", "AccountMiddleware"),
    ("allauth.account.auth_backends", "AuthenticationBackend"),
    ("allauth.mfa", "app_settings"),
    ("allauth.mfa.models", "Authenticator"),
    ("allauth.mfa.stages", "AuthenticateStage"),
    ("allauth.mfa.utils", "is_mfa_enabled"),
    ("allauth.mfa.adapter", "get_adapter"),
    ("allauth.mfa.signals", "authenticator_removed"),
    ("allauth.socialaccount.models", "SocialApp"),
    ("allauth.socialaccount.models", "SocialAccount"),
    ("allauth.utils", "get_form_class"),
]

VERSIONED_ALLAUTH_SYMBOLS = (
    [
        ("allauth.mfa.base.forms", "AuthenticateForm"),
        ("allauth.mfa.totp.forms", "ActivateTOTPForm"),
    ]
    if ALLAUTH_65
    else [
        ("allauth.mfa.forms", "AuthenticateForm"),
        ("allauth.mfa.forms", "ActivateTOTPForm"),
    ]
)


@pytest.mark.parametrize(
    "module,attr",
    STABLE_ALLAUTH_SYMBOLS + VERSIONED_ALLAUTH_SYMBOLS,
    ids=lambda v: v if isinstance(v, str) else None,
)
def test_allauth_import_contract(module, attr):
    """Every allauth symbol our code imports is importable on the installed version."""
    assert hasattr(importlib.import_module(module), attr)


@pytest.mark.parametrize(
    "module",
    [
        "accounts.forms",
        "accounts.mfa_views",
        "accounts.adapter",
        "accounts.admin",
        "accounts.services.account_creation_service",
        "core.admin",
        "core.signals",
        "core.templatetags.mfa_tags",
        "core.templatetags.core_extras",
        "core.middleware.mfa_enforcement",
        "admin_api.views.auth",
    ],
)
def test_our_auth_modules_import(module):
    importlib.import_module(module)


def test_mfa_session_record_contract(client, staff_totp, auth_settings):
    """
    MFAEnforcementMiddleware reads allauth's session record of completed 2FA.

    Pins the key and record shape it depends on, so a rename shows up here
    rather than as staff being asked for 2FA twice.
    """
    resp = password_login(client, staff_totp.email)
    assert resp.status_code == 302
    assert resp["Location"].endswith("/accounts/2fa/authenticate/")
    resp = complete_mfa(client, totp_code(TEST_TOTP_SECRET))
    assert resp.status_code == 302

    records = client.session.get("account_authentication_methods")
    assert isinstance(records, list)
    assert any(r.get("method") == "mfa" and r.get("type") == "totp" for r in records)
    if ALLAUTH_65:
        assert client.session.get("account_authentication_methods_user") == str(staff_totp.pk)


AUTH_TEMPLATE_OVERRIDES = [
    "account/base_entrance.html",
    "account/base_reauthenticate.html",
    "account/email.html",
    "account/login.html",
    "account/logout.html",
    "account/signup.html",
    "allauth/layouts/base.html",
    "allauth/layouts/entrance.html",
    "mfa/authenticate.html",
    "mfa/base_entrance.html",
    "mfa/base_manage.html",
    "mfa/index.html",
    "mfa/recovery_codes/base.html",
    "mfa/recovery_codes/index.html",
    "mfa/totp/activate_form.html",
    "mfa/totp/base.html",
    "mfa/totp/deactivate_form.html",
]


@pytest.mark.parametrize("name", AUTH_TEMPLATE_OVERRIDES)
def test_auth_template_overrides_compile(name):
    """Overrides must still parse against allauth's {% element %} / layout tags."""
    template = get_template(name)
    assert "templates" in str(template.origin.name)


def test_settings_security_contract():
    """Security-relevant allauth settings that must not drift during the upgrade."""
    assert getattr(settings, "MFA_TOTP_INSECURE_BYPASS_CODE", None) is None
    assert getattr(settings, "ACCOUNT_LOGOUT_ON_GET", False) is False
    assert getattr(settings, "SOCIALACCOUNT_LOGIN_ON_GET", False) is False
    assert getattr(settings, "SOCIALACCOUNT_EMAIL_AUTHENTICATION", False) is False
    assert getattr(settings, "ACCOUNT_LOGIN_ON_PASSWORD_RESET", False) is False
    assert settings.ACCOUNT_UNIQUE_EMAIL is True
    assert settings.ACCOUNT_EMAIL_VERIFICATION == "optional"
    assert settings.MFA_SUPPORTED_TYPES == ["totp", "recovery_codes"]
    assert settings.MFA_PASSKEY_LOGIN_ENABLED is False
    assert "allauth.account.middleware.AccountMiddleware" in settings.MIDDLEWARE
    if ALLAUTH_65:
        assert {"email"} == settings.ACCOUNT_LOGIN_METHODS
    else:
        assert settings.ACCOUNT_AUTHENTICATION_METHOD == "email"


def test_custom_activate_totp_form_is_wired():
    """MFA_FORMS must still route TOTP activation through our primary-email-aware form."""
    from allauth.mfa import app_settings as mfa_settings
    from allauth.utils import get_form_class

    from accounts.forms import ActivateTOTPForm

    assert get_form_class(mfa_settings.FORMS, "activate_totp", None) is ActivateTOTPForm


def test_allauth_system_checks_clean():
    """No allauth errors or warnings (covers the LOGIN_METHODS / SIGNUP_FIELDS alignment check)."""
    from django.core import checks

    allauth_messages = [
        m
        for m in checks.run_checks()
        if (m.id or "").split(".")[0] in {"account", "socialaccount", "mfa", "allauth"}
    ]
    assert allauth_messages == []


def test_dj_rest_auth_exposes_no_routes():
    """
    dj-rest-auth is not routed anywhere; storefront auth lives in accounts.api_views.

    Guards the decision to remove it: if someone wires it up later, this fails
    and the new endpoints get reviewed rather than appearing silently.
    """
    hits = []

    def walk(patterns, prefix=""):
        for p in patterns:
            if isinstance(p, URLResolver):
                mod = getattr(p.urlconf_module, "__name__", str(p.urlconf_module))
                if "rest_auth" in mod:
                    hits.append(prefix + str(p.pattern))
                walk(p.url_patterns, prefix + str(p.pattern))
            elif isinstance(p, URLPattern):
                cb = p.callback
                view_cls = getattr(cb, "view_class", None) or getattr(cb, "cls", None)
                mods = (getattr(cb, "__module__", ""), getattr(view_cls, "__module__", ""))
                if any("rest_auth" in (m or "") for m in mods):
                    hits.append(prefix + str(p.pattern))

    walk(get_resolver().url_patterns)
    assert hits == []
