"""
Regression tests: Domain & SSL configuration is owner-only.

The bug (external report)
-------------------------
Every view behind ``/api/domain-ssl/`` was guarded by ``@staff_member_required``
alone. That proves "is a staff user", not "may re-point this store's domain". A
staff member whose only role granted ``{"content": "full"}`` could:

* POST ``/api/domain-ssl/configure/`` with
  ``{"domain": "attacker.example.com", "ssl_mode": "none"}`` and re-point the
  store, and
* POST ``/api/domain-ssl/upload-cert/`` to install a TLS certificate and
  private key of their choosing.

The fix
-------
The read endpoints now require ``domain_ssl.view_domainconfiguration`` and the
write endpoints ``domain_ssl.change_domainconfiguration`` (JSON 403 otherwise).
Staff roles grant Django permissions only through permission categories, and no
category includes the domain_ssl permissions (``domain_ssl.domainconfiguration``
is listed as superuser-only in ``staff_roles/category_coverage_allowlist.txt``),
so in practice the gate means "superuser, or someone a superuser granted the
permission to directly". The Site Settings "Domain & SSL" tab, its JSON data
island, the "SSL Not Configured" banner and the hosted custom-domain admin page
follow the same rule.

How these tests avoid passing vacuously
---------------------------------------
A refusal is proven by the *absence of any effect*, not only by the status
code. The I/O seams (Celery dispatch, DNS, nginx, docker, the update-server
proxy, the on-disk certificate directory) are replaced with recorders, but the
view code between them runs for real:

* the Celery mock raises as if the broker were down, so ``configure`` takes its
  real synchronous fallback and writes the DomainConfiguration row;
* ``upload-cert`` really writes the PEM pair (into a tmp dir) and really parses
  it with openssl, then stores the certificate metadata on the row;
* the hosted custom-domain views run against ``IS_HOSTED=True`` so they reach
  the (mocked) outbound update-server call.

Against the pre-fix views the content-only staff member therefore changes the
database, writes certificate files and calls the update server, and the
"nothing happened" assertions fail.
"""

import json
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory
from django.urls import resolve, reverse

from domain_ssl import api_urls
from domain_ssl import views as domain_ssl_views
from domain_ssl.models import DomainConfiguration
from staff_roles.categories import PERMISSION_CATEGORIES
from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache

User = get_user_model()

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

VIEW_PERM = "domain_ssl.view_domainconfiguration"
CHANGE_PERM = "domain_ssl.change_domainconfiguration"

LEGIT_DOMAIN = "legit-shop.example.com"
ATTACKER_DOMAIN = "attacker.example.com"
HOSTED_STORE_SLUG = "teststore"

# The reporter's proof of concept for /configure/.
CONFIGURE_POC = {"domain": ATTACKER_DOMAIN, "ssl_mode": "none"}

# Every route in domain_ssl/api_urls.py: (url name, HTTP method, required perm).
# test_endpoint_matrix_covers_every_domain_ssl_route keeps this list honest.
ENDPOINTS = [
    ("domain_ssl:status", "get", VIEW_PERM),
    ("domain_ssl:progress", "get", VIEW_PERM),
    ("domain_ssl:custom_domain_status", "get", VIEW_PERM),
    ("domain_ssl:validate_dns", "post", CHANGE_PERM),
    ("domain_ssl:configure", "post", CHANGE_PERM),
    ("domain_ssl:upload_cert", "post", CHANGE_PERM),
    ("domain_ssl:custom_domain_verify", "post", CHANGE_PERM),
    ("domain_ssl:custom_domain_add", "post", CHANGE_PERM),
    ("domain_ssl:custom_domain_remove", "post", CHANGE_PERM),
]
ENDPOINT_IDS = [name.split(":", 1)[1] for name, _method, _perm in ENDPOINTS]

# Fields an attacker would want to move. Compared before/after every refusal.
SNAPSHOT_FIELDS = (
    "domain",
    "previous_domain",
    "ssl_mode",
    "status",
    "last_error",
    "task_id",
    "admin_email",
    "cert_domain",
    "cert_issuer",
    "cert_expires_at",
    "cert_obtained_at",
    "is_wildcard",
    "cloudflare_api_token",
    "cloudflare_zone_id",
)

# Site Settings markup that must only render for users holding the view perm.
DOMAIN_SSL_TAB_BUTTON = 'data-tab="domain-ssl"'
DOMAIN_SSL_TAB_PANEL = 'data-panel="domain-ssl"'
DOMAIN_SSL_DATA_ISLAND = 'id="domain-ssl-config-data"'
SSL_BANNER_TEXT = "SSL Not Configured"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _self_signed_pem_pair(common_name, organisation):
    """A real self-signed certificate + private key, as PEM text."""
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, common_name),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, organisation),
        ]
    )
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=90))
        .sign(key, hashes.SHA256())
    )
    return SimpleNamespace(
        common_name=common_name,
        organisation=organisation,
        cert_pem=cert.public_bytes(serialization.Encoding.PEM).decode(),
        key_pem=key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ).decode(),
    )


def _payload_for(url_name, cert_pair):
    if url_name == "domain_ssl:configure":
        return CONFIGURE_POC
    if url_name == "domain_ssl:upload_cert":
        return {"cert_pem": cert_pair.cert_pem, "key_pem": cert_pair.key_pem}
    if url_name == "domain_ssl:custom_domain_remove":
        return {}
    return {"domain": ATTACKER_DOMAIN}


def _call(client, url_name, method, cert_pair):
    url = reverse(url_name)
    if method == "get":
        return client.get(url)
    return client.post(
        url,
        data=json.dumps(_payload_for(url_name, cert_pair)),
        content_type="application/json",
    )


def _snapshot():
    return DomainConfiguration.objects.filter(pk=1).values(*SNAPSHOT_FIELDS).get()


def _staff_with_role(username, categories):
    """Staff user who can reach the admin, holding one StaffRole."""
    user = User.objects.create_user(
        username,
        f"{username}@test.spwig.invalid",
        "not-a-real-password",
        is_staff=True,
    )
    group = Group.objects.create(name=f"domssl-test-{username}")
    StaffRole.objects.create(
        group=group,
        display_name=f"Test role {username}",
        can_access_admin=True,
        permission_categories=categories,
    )
    user.groups.add(group)
    # Role decisions are cached per user pk in the shared cache, which is not
    # rolled back between tests or runs.
    invalidate_user_cache(user)
    return user


def _grant_directly(user, *perm_strings):
    """Grant Django permissions on the user itself, bypassing role categories."""
    for perm_string in perm_strings:
        app_label, codename = perm_string.split(".")
        user.user_permissions.add(
            Permission.objects.get(content_type__app_label=app_label, codename=codename)
        )
    invalidate_user_cache(user)
    # Re-fetch so ModelBackend's per-instance permission cache is not stale.
    return User.objects.get(pk=user.pk)


def _let_celery_dispatch(seams):
    """Make configure_domain_task.delay() succeed instead of raising."""
    seams.task.delay.side_effect = None
    seams.task.delay.return_value = MagicMock(id="test-task-id")


def _assert_refused_without_side_effects(response, seams, before):
    assert response.status_code == 403, (response.status_code, response.content[:300])
    assert response.json() == {"error": "forbidden"}
    assert _snapshot() == before, "DomainConfiguration changed despite the refusal"
    seams.task.delay.assert_not_called()
    seams.configure_domain.assert_not_called()
    seams.validate_dns.assert_not_called()
    seams.httpx.request.assert_not_called()
    seams.reload_nginx.assert_not_called()
    seams.write_ssl_config.assert_not_called()
    assert not (seams.certs_dir / "fullchain.pem").exists(), "certificate was written"
    assert not (seams.certs_dir / "privkey.pem").exists(), "private key was written"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _django_site(db):
    from django.contrib.sites.models import Site

    Site.objects.get_or_create(id=1, defaults={"domain": "testserver", "name": "Test Site"})


@pytest.fixture(autouse=True)
def seams(monkeypatch, tmp_path):
    """Replace every outward-facing side effect with a recorder.

    Autouse so that no test in this module - including one run against the
    pre-fix views - can touch DNS, nginx, docker, the update server, Celery or
    the real certificate directory (which defaults to ``/app/certs``, i.e.
    inside the bind-mounted repo).
    """
    from domain_ssl.services import docker_service, domain_service, nginx_service, ssl_service

    s = SimpleNamespace()

    s.certs_dir = tmp_path / "certs"
    monkeypatch.setattr(ssl_service, "CERTS_DIR", str(s.certs_dir))

    # Broker "down" by default: configure_domain_view then runs its real
    # synchronous fallback, which writes the domain to the database.
    s.task = MagicMock(name="configure_domain_task")
    s.task.delay.side_effect = ConnectionError("Celery broker unreachable (test)")
    monkeypatch.setattr(domain_ssl_views, "configure_domain_task", s.task)

    s.configure_domain = MagicMock(name="configure_domain", wraps=domain_service.configure_domain)
    monkeypatch.setattr(domain_service, "configure_domain", s.configure_domain)

    # DNS never resolves, so the real pipeline stops right after persisting
    # the new domain - and before any host-level step.
    s.validate_dns = MagicMock(
        name="validate_dns",
        return_value={
            "valid": False,
            "resolved_ips": [],
            "error": "DNS lookups are disabled in tests",
        },
    )
    monkeypatch.setattr(domain_service, "validate_dns", s.validate_dns)
    monkeypatch.setattr(domain_service, "get_server_ip", MagicMock(return_value=None))
    monkeypatch.setattr(domain_service, "verify_reachability", MagicMock(return_value=(True, "")))
    monkeypatch.setattr(domain_service, "_update_env_for_domain", MagicMock())

    s.write_http_config = MagicMock(name="write_http_config")
    monkeypatch.setattr(nginx_service, "write_http_config", s.write_http_config)
    s.write_ssl_config = MagicMock(name="write_ssl_config")
    monkeypatch.setattr(nginx_service, "write_ssl_config", s.write_ssl_config)
    s.reload_nginx = MagicMock(name="reload_nginx", return_value=(True, ""))
    monkeypatch.setattr(docker_service, "reload_nginx", s.reload_nginx)

    # The hosted custom-domain views proxy to the update server via httpx.
    s.httpx = MagicMock(name="httpx")
    s.httpx.request.return_value = MagicMock(
        status_code=200, json=MagicMock(return_value={"domain": None})
    )
    monkeypatch.setattr(domain_ssl_views, "httpx", s.httpx)

    return s


@pytest.fixture
def hosted(settings, monkeypatch):
    """A hosted install, so the custom-domain views reach their proxy call."""
    settings.IS_HOSTED = True
    settings.UPGRADE_SERVER_URL = "https://updates.invalid"
    settings.UPGRADE_SERVER_INTERNAL_API_KEY = "test-internal-key"
    monkeypatch.setenv("SPWIG_DOMAIN", f"{HOSTED_STORE_SLUG}.myspwig.com")


@pytest.fixture
def domain_config(db):
    """A configured store: known domain, HTTP only, no certificate, idle."""
    DomainConfiguration.objects.update_or_create(
        pk=1,
        defaults={
            "domain": LEGIT_DOMAIN,
            "previous_domain": "",
            "ssl_mode": DomainConfiguration.SSLMode.NONE,
            "status": DomainConfiguration.Status.IDLE,
            "last_error": "",
            "task_id": "",
            "admin_email": "",
            "cert_domain": "",
            "cert_issuer": "",
            "cert_expires_at": None,
            "cert_obtained_at": None,
            "is_wildcard": False,
            "cloudflare_api_token": "",
            "cloudflare_zone_id": "",
        },
    )
    return DomainConfiguration.objects.get(pk=1)


@pytest.fixture(scope="module")
def attacker_cert():
    return _self_signed_pem_pair(ATTACKER_DOMAIN, "Attacker Test CA")


@pytest.fixture
def content_staff(db):
    """The reporter's attacker: staff whose only role is Content & Pages, full."""
    return _staff_with_role("content-only", {"content": "full"})


@pytest.fixture
def settings_system_staff(db):
    """Store Settings + System & Updates at full, but not a superuser."""
    return _staff_with_role("settings-system", {"settings": "full", "system": "full"})


@pytest.fixture
def settings_staff(db):
    return _staff_with_role("settings-only", {"settings": "full"})


@pytest.fixture
def superuser(db):
    return User.objects.create_superuser(
        "domssl-owner", "owner@test.spwig.invalid", "not-a-real-password"
    )


# ---------------------------------------------------------------------------
# Structure: the matrix is complete and every view carries the right gate
# ---------------------------------------------------------------------------


def test_endpoint_matrix_covers_every_domain_ssl_route():
    """A route added to api_urls.py without joining this matrix fails here."""
    routed = {f"{api_urls.app_name}:{p.name}" for p in api_urls.urlpatterns}
    assert routed == {name for name, _method, _perm in ENDPOINTS}


@pytest.mark.parametrize(("url_name", "method", "perm"), ENDPOINTS, ids=ENDPOINT_IDS)
def test_every_domain_ssl_view_is_gated_on_its_model_permission(url_name, method, perm):
    view = resolve(reverse(url_name)).func
    assert getattr(view, "spwig_permission_gate", None) == ("permission", (perm,))


def test_no_permission_category_grants_domain_ssl_permissions():
    """The gate is only "owner-only" while no role category hands these out."""
    granted = set()
    for category in PERMISSION_CATEGORIES.values():
        granted.update(category["permissions"]["view"])
        granted.update(category["permissions"]["full"])
    assert {p for p in granted if p.startswith("domain_ssl.")} == set()


# ---------------------------------------------------------------------------
# Refusals: staff without the domain_ssl permissions
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("url_name", "method", "perm"), ENDPOINTS, ids=ENDPOINT_IDS)
def test_content_only_staff_is_refused_on_every_domain_ssl_endpoint(
    client, hosted, domain_config, seams, content_staff, attacker_cert, url_name, method, perm
):
    before = _snapshot()
    client.force_login(content_staff)

    response = _call(client, url_name, method, attacker_cert)

    _assert_refused_without_side_effects(response, seams, before)


@pytest.mark.parametrize(("url_name", "method", "perm"), ENDPOINTS, ids=ENDPOINT_IDS)
def test_settings_and_system_staff_is_refused_on_every_domain_ssl_endpoint(
    client,
    hosted,
    domain_config,
    seams,
    settings_system_staff,
    attacker_cert,
    url_name,
    method,
    perm,
):
    before = _snapshot()
    client.force_login(settings_system_staff)

    response = _call(client, url_name, method, attacker_cert)

    _assert_refused_without_side_effects(response, seams, before)


def test_staff_with_every_permission_category_at_full_cannot_configure_domain_or_upload_cert(
    client, domain_config, seams, attacker_cert
):
    everything = _staff_with_role("all-categories", dict.fromkeys(PERMISSION_CATEGORIES, "full"))
    assert not everything.has_perm(VIEW_PERM)
    assert not everything.has_perm(CHANGE_PERM)
    before = _snapshot()
    client.force_login(everything)

    for url_name in ("domain_ssl:configure", "domain_ssl:upload_cert"):
        response = _call(client, url_name, "post", attacker_cert)
        _assert_refused_without_side_effects(response, seams, before)


def test_content_only_staff_cannot_repoint_store_domain_with_reporter_poc(
    client, domain_config, seams, content_staff
):
    """The exact /configure/ request from the report."""
    client.force_login(content_staff)

    response = client.post(
        reverse("domain_ssl:configure"),
        data=json.dumps(CONFIGURE_POC),
        content_type="application/json",
    )

    assert response.status_code == 403
    config = DomainConfiguration.objects.get(pk=1)
    assert config.domain == LEGIT_DOMAIN
    assert config.previous_domain == ""
    assert config.status == DomainConfiguration.Status.IDLE
    seams.task.delay.assert_not_called()
    seams.configure_domain.assert_not_called()


def test_content_only_staff_cannot_install_tls_certificate_with_reporter_poc(
    client, domain_config, seams, content_staff, attacker_cert
):
    """The /upload-cert/ request from the report, with a real self-signed pair."""
    client.force_login(content_staff)

    response = client.post(
        reverse("domain_ssl:upload_cert"),
        data=json.dumps({"cert_pem": attacker_cert.cert_pem, "key_pem": attacker_cert.key_pem}),
        content_type="application/json",
    )

    assert response.status_code == 403
    config = DomainConfiguration.objects.get(pk=1)
    assert config.cert_domain == ""
    assert config.cert_issuer == ""
    assert config.cert_expires_at is None
    assert not seams.certs_dir.exists() or not any(seams.certs_dir.iterdir())
    seams.reload_nginx.assert_not_called()


def test_view_permission_alone_reads_status_but_cannot_change_configuration(
    client, domain_config, seams, content_staff, attacker_cert
):
    viewer = _grant_directly(content_staff, VIEW_PERM)
    client.force_login(viewer)

    status = client.get(reverse("domain_ssl:status"))
    assert status.status_code == 200
    assert status.json()["domain"] == LEGIT_DOMAIN

    before = _snapshot()
    for url_name in ("domain_ssl:configure", "domain_ssl:upload_cert", "domain_ssl:validate_dns"):
        response = _call(client, url_name, "post", attacker_cert)
        _assert_refused_without_side_effects(response, seams, before)


# ---------------------------------------------------------------------------
# Unauthenticated / non-staff
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("who", ["anonymous", "customer"])
@pytest.mark.parametrize(("url_name", "method", "perm"), ENDPOINTS, ids=ENDPOINT_IDS)
def test_anonymous_and_non_staff_are_redirected_to_admin_login(
    client, hosted, domain_config, seams, attacker_cert, who, url_name, method, perm
):
    if who == "customer":
        client.force_login(
            User.objects.create_user("domssl-customer", "customer@test.spwig.invalid", "pw")
        )
    before = _snapshot()

    response = _call(client, url_name, method, attacker_cert)

    assert response.status_code == 302
    assert "/admin/login/" in response["Location"]
    assert _snapshot() == before
    seams.task.delay.assert_not_called()
    seams.configure_domain.assert_not_called()
    seams.httpx.request.assert_not_called()
    assert not seams.certs_dir.exists()


# ---------------------------------------------------------------------------
# Allowed: superuser, and staff granted the model permissions directly
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("url_name", "method", "perm"), ENDPOINTS, ids=ENDPOINT_IDS)
def test_superuser_passes_the_gate_on_every_domain_ssl_endpoint(
    client, hosted, domain_config, seams, superuser, attacker_cert, url_name, method, perm
):
    _let_celery_dispatch(seams)
    client.force_login(superuser)

    response = _call(client, url_name, method, attacker_cert)

    assert response.status_code == 200, (response.status_code, response.content[:300])
    assert response.json() != {"error": "forbidden"}


@pytest.mark.parametrize(("url_name", "method", "perm"), ENDPOINTS, ids=ENDPOINT_IDS)
def test_staff_granted_domain_ssl_permissions_directly_passes_the_gate(
    client, hosted, domain_config, seams, content_staff, attacker_cert, url_name, method, perm
):
    """The gate is the model permission, not superuser status as such."""
    _let_celery_dispatch(seams)
    granted = _grant_directly(content_staff, VIEW_PERM, CHANGE_PERM)
    client.force_login(granted)

    response = _call(client, url_name, method, attacker_cert)

    assert response.status_code == 200, (response.status_code, response.content[:300])
    assert response.json() != {"error": "forbidden"}


def test_superuser_configure_dispatches_the_domain_pipeline(
    client, domain_config, seams, superuser
):
    _let_celery_dispatch(seams)
    client.force_login(superuser)

    response = client.post(
        reverse("domain_ssl:configure"),
        data=json.dumps({"domain": "new-shop.example.com", "ssl_mode": "none"}),
        content_type="application/json",
    )

    assert response.status_code == 200
    assert response.json()["task_id"] == "test-task-id"
    seams.task.delay.assert_called_once()
    assert seams.task.delay.call_args.kwargs["domain"] == "new-shop.example.com"
    assert seams.task.delay.call_args.kwargs["ssl_mode"] == "none"


def test_superuser_configure_falls_back_to_synchronous_pipeline_when_broker_is_down(
    client, domain_config, seams, superuser
):
    """Proves the default seam really writes the row (so refusals are meaningful)."""
    client.force_login(superuser)

    response = client.post(
        reverse("domain_ssl:configure"),
        data=json.dumps({"domain": "new-shop.example.com", "ssl_mode": "none"}),
        content_type="application/json",
    )

    # validate_dns is stubbed to fail, so the pipeline records an error...
    assert response.status_code == 500
    seams.configure_domain.assert_called_once()
    # ...but only after it has persisted the new domain.
    config = DomainConfiguration.objects.get(pk=1)
    assert config.domain == "new-shop.example.com"
    assert config.previous_domain == LEGIT_DOMAIN
    assert config.status == DomainConfiguration.Status.ERROR


def test_superuser_upload_cert_stores_certificate_and_metadata(
    client, domain_config, seams, superuser
):
    owner_cert = _self_signed_pem_pair(LEGIT_DOMAIN, "Owner Test CA")
    client.force_login(superuser)

    response = client.post(
        reverse("domain_ssl:upload_cert"),
        data=json.dumps({"cert_pem": owner_cert.cert_pem, "key_pem": owner_cert.key_pem}),
        content_type="application/json",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert "warning" not in body  # cert CN matches the configured domain
    assert (seams.certs_dir / "fullchain.pem").read_text() == owner_cert.cert_pem.strip()
    assert (seams.certs_dir / "privkey.pem").read_text() == owner_cert.key_pem.strip()
    config = DomainConfiguration.objects.get(pk=1)
    assert config.cert_domain == LEGIT_DOMAIN
    assert config.cert_issuer == "Owner Test CA"
    assert config.cert_expires_at is not None
    seams.reload_nginx.assert_called_once()


def test_superuser_custom_domain_add_reaches_the_update_server(
    client, hosted, domain_config, seams, superuser
):
    client.force_login(superuser)

    response = client.post(
        reverse("domain_ssl:custom_domain_add"),
        data=json.dumps({"domain": "www.owner-shop.example.com"}),
        content_type="application/json",
    )

    assert response.status_code == 200
    seams.httpx.request.assert_called_once()
    method, url = seams.httpx.request.call_args.args
    assert method == "POST"
    assert url == f"https://updates.invalid/api/v1/hosting/instances/{HOSTED_STORE_SLUG}/domain/"
    assert seams.httpx.request.call_args.kwargs["json"] == {"domain": "www.owner-shop.example.com"}


# ---------------------------------------------------------------------------
# Hosted custom-domain admin page (DomainConfigurationAdmin.custom_domain_view)
# ---------------------------------------------------------------------------


def _custom_domain_admin_routes():
    model_admin = admin.site._registry[DomainConfiguration]
    return [p for p in model_admin.get_urls() if p.name == "domain_ssl_custom_domain"]


def _custom_domain_admin_request(user):
    request = RequestFactory().get("/en/admin/domain_ssl/domainconfiguration/custom-domain/")
    request.user = user
    return request


def test_custom_domain_admin_page_is_only_registered_on_hosted_installs(settings):
    settings.IS_HOSTED = False
    assert _custom_domain_admin_routes() == []

    settings.IS_HOSTED = True
    assert len(_custom_domain_admin_routes()) == 1


@pytest.mark.parametrize("staff_fixture", ["content_staff", "settings_system_staff"])
def test_staff_without_domain_ssl_permission_cannot_open_custom_domain_admin_page(
    request, settings, staff_fixture
):
    """Uses the route exactly as get_urls() registers it, admin_view wrapper included."""
    settings.IS_HOSTED = True
    (route,) = _custom_domain_admin_routes()
    staff = request.getfixturevalue(staff_fixture)

    with pytest.raises(PermissionDenied):
        route.callback(_custom_domain_admin_request(staff))


def test_superuser_can_open_custom_domain_admin_page(settings, superuser):
    settings.IS_HOSTED = True
    (route,) = _custom_domain_admin_routes()

    response = route.callback(_custom_domain_admin_request(superuser))

    assert response.status_code == 200
    assert response.template_name == "admin/domain_ssl/custom_domain.html"


# ---------------------------------------------------------------------------
# Standard DomainConfiguration admin
# ---------------------------------------------------------------------------


def test_content_only_staff_cannot_open_domain_configuration_admin_change_form(
    client, domain_config, content_staff
):
    client.force_login(content_staff)

    response = client.get(
        reverse("admin:domain_ssl_domainconfiguration_change", args=[domain_config.pk])
    )

    assert response.status_code == 403


def test_content_only_staff_cannot_create_domain_configuration_via_admin_on_fresh_install(
    client, content_staff
):
    DomainConfiguration.objects.all().delete()
    client.force_login(content_staff)

    response = client.post(
        reverse("admin:domain_ssl_domainconfiguration_add"),
        data={
            "domain": ATTACKER_DOMAIN,
            "ssl_mode": "none",
            "cloudflare_api_token": "",
            "cloudflare_zone_id": "",
            "admin_email": "",
            "auto_renew": "on",
            "_save": "Save",
        },
    )

    assert not DomainConfiguration.objects.exists(), (
        f"row created (HTTP {response.status_code}): "
        f"{list(DomainConfiguration.objects.values_list('domain', flat=True))}"
    )
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# Site Settings change form + admin banner
# ---------------------------------------------------------------------------


def _site_settings_page(client, user):
    client.force_login(user)
    response = client.get(reverse("admin:core_sitesettings_change", args=[1]))
    assert response.status_code == 200, (response.status_code, response.get("Location"))
    return response.content.decode()


def test_site_settings_hides_domain_ssl_tab_data_and_banner_from_settings_staff(
    client, domain_config, settings_staff
):
    html = _site_settings_page(client, settings_staff)

    # Positive control: the real change form rendered, not an error page.
    assert 'data-tab="general"' in html
    assert DOMAIN_SSL_TAB_BUTTON not in html
    assert DOMAIN_SSL_TAB_PANEL not in html
    assert DOMAIN_SSL_DATA_ISLAND not in html
    # domain_config is HTTP-only with a domain set, so the banner condition
    # (ssl_not_configured) is true; only the permission keeps it hidden.
    assert SSL_BANNER_TEXT not in html


def test_site_settings_shows_domain_ssl_tab_data_and_banner_to_superuser(
    client, domain_config, superuser
):
    html = _site_settings_page(client, superuser)

    assert DOMAIN_SSL_TAB_BUTTON in html
    assert DOMAIN_SSL_TAB_PANEL in html
    assert DOMAIN_SSL_DATA_ISLAND in html
    assert SSL_BANNER_TEXT in html
