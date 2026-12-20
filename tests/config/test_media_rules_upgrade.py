"""An upgraded store gets the web server's rules for /media/, and its owner is told if not.

A store installed with 1.9.1 has an nginx config written once by the installer,
with a ``location /media/`` that sends no nosniff and no sandbox policy. On every
start ``manage.py ensure_media_rules`` writes Spwig's rules as a snippet and adds
one include line to each ``location /media/`` that has no rules of its own,
keeping a backup of the file as it was. nginx is asked to test the result; if it
refuses, every file is put back. Where Spwig can't reach the nginx config, the
store owner's dashboard says the rules must be added by hand (``--print-snippet``
prints them), unless Spwig runs that web server or the owner says it's done.

The configs below are what the 1.9.1 installer wrote, unchanged.
"""

import os
from io import StringIO

import pytest
from django.core.management import call_command
from django.urls import reverse

from core import nginx_media
from core.nginx_media import (
    BACKUP_SUFFIX,
    SNIPPET_INCLUDE,
    SNIPPET_NAME,
    ensure_media_rules,
    media_rules_status,
    media_snippet,
)
from tests.config.test_media_served_safely import check_media_location, expand_media_snippet
from tests.upload_safety import MODEL_BACKEND, owner, staff_with_categories

# deploy/scripts/lib/config.sh, write_nginx_ssl_config(), as released in 1.9.1.
INSTALLER_191_SSL = """# Upstream definitions
upstream spwig_app {
    server shop:8000;
}

upstream spwig_translator {
    server translator:8088;
}

# HTTP -> HTTPS redirect
server {
    listen 80;
    listen [::]:80;
    server_name shop.example.com;

    # ACME challenge for Let's Encrypt
    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }

    location / {
        return 301 https://$server_name$request_uri;
    }
}

# HTTPS server
server {
    listen 443 ssl;
    listen [::]:443 ssl;
    http2 on;
    server_name shop.example.com;

    # SSL certificates
    ssl_certificate /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;

    # SSL settings
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers off;
    ssl_session_timeout 1d;
    ssl_session_cache shared:SSL:50m;
    ssl_session_tickets off;

    # Security headers
    add_header Strict-Transport-Security "max-age=63072000" always;
    add_header X-Frame-Options DENY always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Static files (served by WhiteNoise in the shop container)
    location /static/ {
        proxy_pass http://spwig_app;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        expires 1y;
        add_header Cache-Control "public, max-age=31536000, immutable";
    }

    # Media files
    location /media/ {
        alias /var/www/media/;
        expires 7d;
        add_header Cache-Control "public";
    }

    # Translation API
    location /api/translate/ {
        proxy_pass http://spwig_translator/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 120s;
    }

    # Main application
    location / {
        proxy_pass http://spwig_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Maintenance fallback when upstream is unavailable during upgrades
    error_page 502 503 504 /maintenance_fallback.html;
    location = /maintenance_fallback.html {
        root /var/www/html;
        internal;
    }
}
"""

# deploy/nginx/subpath.conf as released in 1.9.1 (the installer copies it): its
# /media/ has a nested location and a nosniff without "always", but no policy.
SUBPATH_191 = """upstream spwig_app {
    server shop:8000;
    keepalive 32;
}

server {
    listen 80;
    server_name _;
    client_max_body_size 100M;

    location /static/ {
        proxy_pass http://spwig_app;
        expires 1y;
        add_header Cache-Control "public, max-age=31536000, immutable";

        location ~* \\.(woff2?|ttf|otf|eot)$ {
            add_header Access-Control-Allow-Origin "*";
            expires 1y;
        }
    }

    location /media/ {
        alias /var/www/media/;
        expires 7d;
        add_header Cache-Control "public";
        add_header X-Content-Type-Options "nosniff";

        # Security: prevent script execution
        location ~* \\.(php|py|pl|sh|cgi)$ {
            deny all;
        }
    }

    location / {
        proxy_pass http://spwig_app;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
"""

OLD_CONFIGS = {"1.9.1 installer (SSL)": INSTALLER_191_SSL, "1.9.1 subpath template": SUBPATH_191}


@pytest.fixture
def nginx(monkeypatch):
    """The nginx container, as Spwig reaches it (domain_ssl's docker service).

    ``nginx.accepts`` decides what ``nginx -t`` answers; ``nginx.calls`` records
    what was asked.
    """
    from domain_ssl.services import docker_service

    class FakeNginx:
        accepts = True
        reloads = True
        calls = []

        def test(self):
            self.calls.append("test")
            if self.accepts:
                return True, "nginx: configuration file /etc/nginx/nginx.conf test is successful"
            return False, 'nginx: [emerg] unknown directive "add_heder" in default.conf:12'

        def reload(self):
            self.calls.append("reload")
            return (True, "") if self.reloads else (False, "nginx is restarting")

    fake = FakeNginx()
    fake.calls = []
    monkeypatch.setattr(docker_service, "test_nginx_config", fake.test)
    monkeypatch.setattr(docker_service, "reload_nginx", fake.reload)
    return fake


def _config(folder, text, name="default.conf", mode=0o640):
    path = folder / name
    path.write_text(text)
    os.chmod(path, mode)
    return path


def _without_include(text):
    return "".join(line for line in text.splitlines(keepends=True) if SNIPPET_INCLUDE not in line)


def _media_block_lines(text):
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "location /media/ {")
    return lines[start], lines[start + 1]


# ---------------------------------------------------------------------------
# A 1.9.1 config is patched once, with a backup
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", OLD_CONFIGS)
def test_a_191_config_gets_one_include_inside_location_media(tmp_path, nginx, name):
    original = OLD_CONFIGS[name]
    config = _config(tmp_path, original)

    status, _ = ensure_media_rules(tmp_path)

    assert status == "ok"
    patched = config.read_text()
    assert patched.count(SNIPPET_INCLUDE) == 1
    opening, first_inside = _media_block_lines(patched)
    assert (
        first_inside == opening[: len(opening) - len(opening.lstrip())] + "    " + SNIPPET_INCLUDE
    )
    assert _without_include(patched) == original  # nothing else in the file changed
    assert (tmp_path / SNIPPET_NAME).read_text() == media_snippet()
    assert check_media_location(patched) == 1
    assert nginx.calls == ["test", "reload"]


@pytest.mark.parametrize("name", OLD_CONFIGS)
def test_the_backup_is_the_191_file_with_its_mode(tmp_path, nginx, name):
    original = OLD_CONFIGS[name]
    config = _config(tmp_path, original, mode=0o640)

    ensure_media_rules(tmp_path)

    backup = tmp_path / ("default.conf" + BACKUP_SUFFIX)
    assert backup.read_text() == original
    assert backup.stat().st_mode & 0o777 == 0o640
    assert config.stat().st_mode & 0o777 == 0o640  # the patched file keeps its mode too


def test_running_again_and_again_changes_nothing(tmp_path, nginx):
    config = _config(tmp_path, INSTALLER_191_SSL)
    ensure_media_rules(tmp_path)
    patched = config.read_text()
    backup = (tmp_path / ("default.conf" + BACKUP_SUFFIX)).read_text()
    nginx.calls.clear()

    for _ in range(3):
        status, messages = ensure_media_rules(tmp_path)
        assert (status, messages) == ("ok", [])

    assert config.read_text() == patched
    assert (tmp_path / ("default.conf" + BACKUP_SUFFIX)).read_text() == backup
    assert "reload" not in nginx.calls


def test_the_backup_is_made_once_and_keeps_the_original(tmp_path, nginx):
    """If the include is later taken out by hand, it is put back, and the backup
    is still the file as it was before Spwig first touched it."""
    config = _config(tmp_path, INSTALLER_191_SSL)
    ensure_media_rules(tmp_path)
    hand_edited = _without_include(config.read_text()).replace("expires 7d;", "expires 1d;")
    config.write_text(hand_edited)

    ensure_media_rules(tmp_path)

    assert config.read_text().count(SNIPPET_INCLUDE) == 1
    assert "expires 1d;" in config.read_text()
    assert (tmp_path / ("default.conf" + BACKUP_SUFFIX)).read_text() == INSTALLER_191_SSL


def test_every_config_in_the_folder_is_patched(tmp_path, nginx):
    first = _config(tmp_path, INSTALLER_191_SSL, name="default.conf")
    second = _config(tmp_path, SUBPATH_191, name="store-two.conf")

    ensure_media_rules(tmp_path)

    for path in (first, second):
        assert path.read_text().count(SNIPPET_INCLUDE) == 1
        assert (tmp_path / (path.name + BACKUP_SUFFIX)).exists()
    assert media_rules_status(tmp_path) == "ok"


# ---------------------------------------------------------------------------
# Blocks that already have rules
# ---------------------------------------------------------------------------

OWN_RULES = """server {
    listen 80;
    location /media/ {
        alias /var/www/media/;
        add_header X-Content-Type-Options "nosniff" always;
        location ~* \\.(svgz?|html?|xml)$ {
            add_header Content-Security-Policy "sandbox" always;
            add_header Content-Disposition "attachment";
        }
    }
}
"""


def test_a_config_already_including_the_rules_is_not_touched(tmp_path, nginx):
    """What this release's installer writes."""
    current = INSTALLER_191_SSL.replace(
        '        add_header Cache-Control "public";\n    }',
        f'        add_header Cache-Control "public";\n        {SNIPPET_INCLUDE}\n    }}',
    )
    config = _config(tmp_path, current)

    ensure_media_rules(tmp_path)

    assert config.read_text() == current
    assert not (tmp_path / ("default.conf" + BACKUP_SUFFIX)).exists()


def test_a_config_with_its_own_rules_is_not_touched(tmp_path, nginx):
    config = _config(tmp_path, OWN_RULES)

    ensure_media_rules(tmp_path)

    assert config.read_text() == OWN_RULES
    assert not (tmp_path / ("default.conf" + BACKUP_SUFFIX)).exists()


def test_only_the_media_block_without_rules_gets_the_include(tmp_path, nginx):
    bare = """server {
    listen 8080;
    location /media/ {
        alias /var/www/media/;
        expires 7d;
    }
}
"""
    config = _config(tmp_path, OWN_RULES + "\n" + bare)

    ensure_media_rules(tmp_path)

    patched = config.read_text()
    assert patched.count(SNIPPET_INCLUDE) == 1
    own, added = patched.split("\n\n", 1)
    assert own + "\n" == OWN_RULES
    assert SNIPPET_INCLUDE in added


# ---------------------------------------------------------------------------
# nginx refuses the result: everything is put back
# ---------------------------------------------------------------------------


def test_everything_is_put_back_when_nginx_refuses_the_new_config(tmp_path, nginx):
    first = _config(tmp_path, INSTALLER_191_SSL, name="default.conf")
    second = _config(tmp_path, SUBPATH_191, name="store-two.conf")
    old_snippet = tmp_path / SNIPPET_NAME
    old_snippet.parent.mkdir()
    old_snippet.write_text("# the rules from an earlier start\nadd_header X-Old 1;\n")
    nginx.accepts = False

    status, messages = ensure_media_rules(tmp_path)

    assert status == "failed"
    assert first.read_text() == INSTALLER_191_SSL
    assert second.read_text() == SUBPATH_191
    assert old_snippet.read_text() == "# the rules from an earlier start\nadd_header X-Old 1;\n"
    assert nginx.calls == ["test"]  # never reloaded
    assert "unknown directive" in messages[-1]
    assert media_rules_status(tmp_path) == "missing"


def test_after_a_refusal_the_next_start_tries_again(tmp_path, nginx):
    config = _config(tmp_path, INSTALLER_191_SSL)
    nginx.accepts = False
    ensure_media_rules(tmp_path)
    nginx.accepts = True

    status, _ = ensure_media_rules(tmp_path)

    assert status == "ok"
    assert config.read_text().count(SNIPPET_INCLUDE) == 1
    assert (tmp_path / ("default.conf" + BACKUP_SUFFIX)).read_text() == INSTALLER_191_SSL


# ---------------------------------------------------------------------------
# The management command
# ---------------------------------------------------------------------------


def test_print_snippet_prints_the_rules_and_changes_nothing(tmp_path, nginx):
    config = _config(tmp_path, INSTALLER_191_SSL)
    out = StringIO()

    call_command("ensure_media_rules", "--print-snippet", "--conf-dir", str(tmp_path), stdout=out)

    assert out.getvalue() == media_snippet()
    assert config.read_text() == INSTALLER_191_SSL
    assert sorted(p.name for p in tmp_path.iterdir()) == ["default.conf"]
    assert nginx.calls == []


def test_the_printed_snippet_is_enough_to_add_by_hand():
    """What an owner whose nginx Spwig can't reach pastes into location /media/."""
    out = StringIO()
    call_command("ensure_media_rules", "--print-snippet", stdout=out)
    by_hand = INSTALLER_191_SSL.replace(
        '        add_header Cache-Control "public";\n    }',
        f'        add_header Cache-Control "public";\n{out.getvalue()}    }}',
    )

    assert check_media_location(expand_media_snippet(by_hand)) == 1


def test_the_command_patches_the_folder_it_is_given(tmp_path, nginx):
    config = _config(tmp_path, INSTALLER_191_SSL)
    out = StringIO()

    call_command("ensure_media_rules", "--conf-dir", str(tmp_path), "--no-reload", stdout=out)

    assert SNIPPET_INCLUDE in config.read_text()
    assert "up to date" in out.getvalue()
    assert nginx.calls == []  # --no-reload: nginx isn't asked


def test_the_command_says_so_when_nginx_refuses(tmp_path, nginx):
    _config(tmp_path, INSTALLER_191_SSL)
    nginx.accepts = False
    out = StringIO()

    call_command("ensure_media_rules", "--conf-dir", str(tmp_path), stdout=out)

    assert "WARNING: web server media rules: failed" in out.getvalue()


# ---------------------------------------------------------------------------
# The store owner's dashboard
# ---------------------------------------------------------------------------

NOTICE = "protective rules"


@pytest.fixture
def no_background_work(monkeypatch):
    from unittest.mock import MagicMock

    monkeypatch.setattr(
        "celery.app.task.Task.apply_async", MagicMock(return_value=MagicMock(id="test-task"))
    )


@pytest.fixture
def nginx_folder(monkeypatch, tmp_path):
    """Where the dashboard looks for the nginx config. Returns a setter for its state."""
    folder = tmp_path / "nginx_conf"
    real_status = nginx_media.media_rules_status
    monkeypatch.setattr(
        nginx_media, "media_rules_status", lambda conf_dir=None: real_status(folder)
    )
    monkeypatch.setattr(nginx_media, "_nginx_check", lambda: (True, "ok"))
    monkeypatch.setattr(nginx_media, "_nginx_reload", lambda: (True, "ok"))

    def set_state(state):
        if state == "not mounted":
            return
        folder.mkdir()
        (folder / "default.conf").write_text(INSTALLER_191_SSL)
        if state in ("rules added", "reload pending"):
            assert ensure_media_rules(folder)[0] == "ok"
        if state == "reload pending":  # nginx accepted the rules but hasn't reloaded them
            (folder / nginx_media.RELOAD_PENDING).touch()
        expected = {"rules added": "ok", "reload pending": "reload_pending"}
        assert media_rules_status(folder) == expected.get(state, "missing")

    return set_state


def _dashboard(client, user):
    client.force_login(user, backend=MODEL_BACKEND)
    response = client.get(reverse("admin:management_shop_dashboard"))
    assert response.status_code == 200
    return NOTICE in response.content.decode()


@pytest.fixture
def owner_dashboard(client, db, no_background_work, settings, monkeypatch):
    settings.DEBUG = False
    settings.SPWIG_IS_HQ = False
    monkeypatch.delenv("SPWIG_MEDIA_RULES_ADDED", raising=False)
    return lambda: _dashboard(client, owner("dashboard-owner"))


@pytest.mark.django_db
@pytest.mark.parametrize(
    "state, shown",
    [
        ("not mounted", True),
        ("rules missing", True),
        ("reload pending", True),
        ("rules added", False),
    ],
)
def test_the_owner_is_told_when_media_may_be_served_without_the_rules(
    owner_dashboard, nginx_folder, state, shown
):
    nginx_folder(state)

    assert owner_dashboard() is shown


@pytest.mark.django_db
@pytest.mark.parametrize("value, shown", [("true", False), ("1", False), ("false", True)])
def test_the_owner_can_say_the_rules_were_added_by_hand(
    owner_dashboard, nginx_folder, monkeypatch, value, shown
):
    nginx_folder("not mounted")
    monkeypatch.setenv("SPWIG_MEDIA_RULES_ADDED", value)

    assert owner_dashboard() is shown


@pytest.mark.django_db
def test_saying_so_does_not_hide_rules_spwig_can_see_are_missing(
    owner_dashboard, nginx_folder, monkeypatch
):
    nginx_folder("rules missing")
    monkeypatch.setenv("SPWIG_MEDIA_RULES_ADDED", "true")

    assert owner_dashboard() is True


@pytest.mark.django_db
@pytest.mark.parametrize("store", ["hosted by Spwig", "development server"])
def test_no_notice_where_spwig_runs_the_web_server_or_in_development(
    owner_dashboard, nginx_folder, settings, monkeypatch, store
):
    nginx_folder("not mounted")
    if store == "hosted by Spwig":
        from core.license import LicenseManager

        monkeypatch.setattr(LicenseManager, "is_spwig_hosted", lambda self: True)
    else:
        settings.DEBUG = True

    assert owner_dashboard() is False


@pytest.mark.django_db
@pytest.mark.parametrize("hq, shown", [(True, False), (False, True)], ids=["HQ", "a store"])
def test_no_notice_on_spwigs_own_server(nginx_folder, settings, monkeypatch, hq, shown):
    """Spwig's HQ runs its own web server. (The HQ dashboard needs HQ-only apps to
    render, so the notice is asked for directly, as the dashboard does.)"""
    from django.contrib.messages.storage.cookie import CookieStorage
    from django.test import RequestFactory

    from management.shop_dashboard import _warn_about_media_rules

    nginx_folder("not mounted")
    settings.DEBUG = False
    settings.SPWIG_IS_HQ = hq
    monkeypatch.delenv("SPWIG_MEDIA_RULES_ADDED", raising=False)
    request = RequestFactory().get("/en/admin/")
    request.user = owner("hq-owner")
    request._messages = CookieStorage(request)

    _warn_about_media_rules(request)

    assert any(NOTICE in str(message) for message in request._messages) is shown


@pytest.mark.django_db
def test_staff_who_are_not_the_owner_see_no_notice(client, no_background_work, nginx_folder):
    nginx_folder("not mounted")
    manager = staff_with_categories("shop-manager", {"orders": "full", "analytics": "full"})

    assert _dashboard(client, manager) is False


@pytest.mark.django_db
def test_the_notice_says_how_to_check_files_stored_before(
    client, no_background_work, nginx_folder, settings, monkeypatch
):
    nginx_folder("rules missing")
    settings.DEBUG = False
    client.force_login(owner("notice-owner"), backend=MODEL_BACKEND)

    page = client.get(reverse("admin:management_shop_dashboard")).content.decode()

    assert NOTICE in page
    assert "sanitize_stored_media --apply" in page


def test_the_quick_setup_bundle_says_its_nginx_has_the_rules():
    """Its nginx reads ./nginx/default.conf, which the app can't see but which has the rules."""
    import yaml

    from tests.config.test_media_served_safely import REPO, check_media_location

    bundle = REPO / "deploy/bundle"
    if not (bundle / "docker-compose.yml").exists():
        pytest.skip("the Quick Setup bundle is not part of this checkout")
    compose = yaml.safe_load((bundle / "docker-compose.yml").read_text())
    shop = compose["services"]["shop"]
    assert "SPWIG_MEDIA_RULES_ADDED=true" in shop["environment"]
    assert (
        "./nginx/default.conf:/etc/nginx/conf.d/default.conf:ro"
        in (compose["services"]["nginx"]["volumes"])
    )
    assert check_media_location((bundle / "nginx/default.conf").read_text()) >= 1


@pytest.mark.django_db
def test_the_dashboard_opens_even_if_the_rules_cant_be_checked(
    owner_dashboard, nginx_folder, monkeypatch
):
    def unreadable(conf_dir=None):
        raise UnicodeDecodeError("utf-8", b"\xe9", 0, 1, "invalid continuation byte")

    monkeypatch.setattr(nginx_media, "media_rules_status", unreadable)

    assert owner_dashboard() is False  # the page renders (200), just without the notice


def test_a_pending_reload_is_retried_on_the_next_start_even_with_nothing_to_patch(tmp_path, nginx):
    """nginx accepted the rules but didn't reload: the next start only has the reload left."""
    config = _config(tmp_path, INSTALLER_191_SSL)
    nginx.reloads = False
    assert ensure_media_rules(tmp_path)[0] == "failed"
    patched = config.read_text()
    assert media_rules_status(tmp_path) == "reload_pending"
    nginx.reloads = True
    nginx.calls.clear()

    status, messages = ensure_media_rules(tmp_path)

    assert status == "ok"
    assert config.read_text() == patched  # nothing else to do
    assert nginx.calls == ["test", "reload"]
    assert messages == ["reloaded nginx"]
    assert media_rules_status(tmp_path) == "ok"
