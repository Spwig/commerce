"""Stores upgraded from an older release get the web server's rules for /media/.

Their nginx config was written once, by the installer or by Domain & SSL, without
the rules. On every start the app writes the rules (a snippet) beside it and adds
an include to each ``location /media/`` block, keeping a backup and undoing the
change if nginx rejects it.
"""

from pathlib import Path

import pytest

from core import nginx_media
from core.nginx_media import (
    BACKUP_SUFFIX,
    SNIPPET_INCLUDE,
    SNIPPET_NAME,
    ensure_media_rules,
    media_rules_status,
    media_snippet,
    patch_config,
)
from tests.config.test_media_served_safely import check_media_location

# What the 1.9.1 installer wrote (write_nginx_http_config).
OLD_INSTALLER_CONFIG = """upstream spwig_app {
    server shop:8000;
}

server {
    listen 80;
    server_name shop.example.com;

    location /static/ {
        proxy_pass http://spwig_app;
        add_header Cache-Control "public, max-age=31536000, immutable";
    }

    # Media files
    location /media/ {
        alias /var/www/media/;
        expires 7d;
        add_header Cache-Control "public";
    }

    location / {
        proxy_pass http://spwig_app;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
"""

# What 1.9.1's Domain & SSL wrote (two servers; only the HTTPS one serves media).
OLD_DOMAIN_SSL_CONFIG = """server {
    listen 80;
    server_name shop.example.com;
    location / {
        return 301 https://$host$request_uri;
    }
}

server {
    listen 443 ssl;
    server_name shop.example.com;
    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;

    location /media/ {
        alias /var/www/media/;
        expires 30d;
        add_header Cache-Control "public";
        access_log off;
    }

    location / {
        proxy_pass http://shop:8000;
    }
}
"""


@pytest.fixture
def nginx_calls(monkeypatch):
    """What the app asked the nginx container to do (it always accepts)."""
    calls = []
    monkeypatch.setattr(nginx_media, "_nginx_check", lambda: calls.append("test") or (True, "ok"))
    monkeypatch.setattr(
        nginx_media, "_nginx_reload", lambda: calls.append("reload") or (True, "ok")
    )
    return calls


@pytest.fixture
def conf_dir(tmp_path, nginx_calls):
    return tmp_path


@pytest.mark.parametrize("old", [OLD_INSTALLER_CONFIG, OLD_DOMAIN_SSL_CONFIG])
def test_an_old_config_gets_the_rules_and_serves_media_safely(conf_dir, nginx_calls, old):
    config = conf_dir / "default.conf"
    config.write_text(old)

    status, _ = ensure_media_rules(conf_dir)

    assert status == "ok"
    assert (conf_dir / SNIPPET_NAME).read_text() == media_snippet()
    patched = config.read_text()
    assert patched.count(SNIPPET_INCLUDE) == 1
    assert check_media_location(patched) == 1
    assert (conf_dir / ("default.conf" + BACKUP_SUFFIX)).read_text() == old
    assert nginx_calls == ["test", "reload"]
    assert media_rules_status(conf_dir) == "ok"


def test_running_again_changes_nothing(conf_dir, nginx_calls):
    config = conf_dir / "default.conf"
    config.write_text(OLD_INSTALLER_CONFIG)
    ensure_media_rules(conf_dir)
    patched = config.read_text()
    nginx_calls.clear()

    status, messages = ensure_media_rules(conf_dir)

    assert status == "ok"
    assert config.read_text() == patched
    assert messages == []
    assert nginx_calls == ["test"]  # checked, nothing to reload


def test_a_rejected_config_is_put_back(conf_dir, monkeypatch):
    config = conf_dir / "default.conf"
    config.write_text(OLD_INSTALLER_CONFIG)
    monkeypatch.setattr(nginx_media, "_nginx_check", lambda: (False, "emerg: something"))

    status, messages = ensure_media_rules(conf_dir)

    assert status == "failed"
    assert config.read_text() == OLD_INSTALLER_CONFIG
    assert not (conf_dir / SNIPPET_NAME).exists()
    assert "put back" in messages[-1]
    assert media_rules_status(conf_dir) == "missing"


def test_a_config_with_its_own_media_rules_is_left_alone(tmp_path):
    config = tmp_path / "default.conf"
    own = OLD_INSTALLER_CONFIG.replace(
        'add_header Cache-Control "public";\n    }',
        'add_header Cache-Control "public";\n'
        '        add_header Content-Security-Policy "sandbox" always;\n'
        '        add_header Content-Disposition "attachment";\n    }',
    )
    config.write_text(own)

    assert patch_config(config) is False
    assert config.read_text() == own


def test_nothing_to_do_without_the_nginx_config():
    status, messages = ensure_media_rules(Path("/nonexistent/nginx_conf"))

    assert status == "not_mounted"
    assert "release notes" in messages[0]
    assert media_rules_status(Path("/nonexistent/nginx_conf")) == "not_mounted"


def test_without_nginx_in_reach_no_unchecked_change_is_kept(tmp_path, monkeypatch):
    """nginx may not see the snippet where the include says: it could fail to start."""
    monkeypatch.setattr(nginx_media, "_nginx_check", lambda: None)
    config = tmp_path / "default.conf"
    config.write_text(OLD_DOMAIN_SSL_CONFIG)

    status, messages = ensure_media_rules(tmp_path)

    assert status == "missing"
    assert config.read_text() == OLD_DOMAIN_SSL_CONFIG
    assert (tmp_path / SNIPPET_NAME).read_text() == media_snippet()  # to add by hand
    assert "by hand" in messages[-1]
    assert media_rules_status(tmp_path) == "missing"


def test_without_nginx_in_reach_a_config_that_has_the_rules_is_fine(tmp_path, monkeypatch):
    monkeypatch.setattr(nginx_media, "_nginx_check", lambda: None)
    config = tmp_path / "default.conf"
    config.write_text(OLD_DOMAIN_SSL_CONFIG)
    assert patch_config(config)
    nginx_media.write_snippet(tmp_path)
    current = config.read_text()

    status, messages = ensure_media_rules(tmp_path)

    assert status == "ok"
    assert config.read_text() == current
    assert "when it starts" in messages[-1]


def test_a_link_at_the_temporary_name_is_never_written_through(tmp_path, monkeypatch):
    victim = tmp_path / "victim"
    victim.write_text("untouched")
    config = tmp_path / "default.conf"
    config.write_text(OLD_INSTALLER_CONFIG)
    monkeypatch.setattr(nginx_media.secrets, "token_hex", lambda n: "fixed")
    (tmp_path / ".default.conf.fixed.tmp").symlink_to(victim)

    with pytest.raises(FileExistsError):
        nginx_media._write_like(config, "changed", config)

    assert victim.read_text() == "untouched"
    assert config.read_text() == OLD_INSTALLER_CONFIG


def test_a_failed_reload_is_retried_and_reported_until_it_works(conf_dir, monkeypatch):
    config = conf_dir / "default.conf"
    config.write_text(OLD_INSTALLER_CONFIG)
    reloads = []
    monkeypatch.setattr(
        nginx_media, "_nginx_reload", lambda: reloads.append(1) or (False, "reload failed")
    )

    status, messages = ensure_media_rules(conf_dir)

    assert status == "failed"
    assert "didn't reload" in messages[-1]
    assert SNIPPET_INCLUDE in config.read_text()  # nginx accepted it: kept
    assert media_rules_status(conf_dir) == "reload_pending"

    # Nothing changes on the next run, but the reload is tried again.
    status, _ = ensure_media_rules(conf_dir)
    assert status == "failed" and len(reloads) == 2

    monkeypatch.setattr(nginx_media, "_nginx_reload", lambda: (True, "ok"))
    status, _ = ensure_media_rules(conf_dir)
    assert status == "ok"
    assert media_rules_status(conf_dir) == "ok"


# Ways a hand-edited config may write the /media/ block. Each must get the rules.
_MEDIA_BLOCKS = {
    "one line": "    location /media/ { alias /var/www/media/; expires 7d; }\n",
    "caret tilde": "    location ^~ /media/ {\n        alias /var/www/media/;\n    }\n",
    "no trailing slash": "    location /media {\n        alias /var/www/media;\n    }\n",
    "brace on the next line": "    location /media/\n    {\n        alias /var/www/media/;\n    }\n",
    "tabs": "\tlocation /media/ {\n\t\talias /var/www/media/;\n\t}\n",
    "a comment mentions the signing folder": (
        "    location /media/ {\n"
        "        # component_signing used to be here\n"
        "        alias /var/www/media/;\n"
        "    }\n"
    ),
    "a CSP that isn't a sandbox": (
        "    location /media/ {\n"
        "        alias /var/www/media/;\n"
        "        add_header Content-Security-Policy \"default-src 'self'\" always;\n"
        "    }\n"
    ),
    "a sandbox, but pages don't download": (
        "    location /media/ {\n"
        "        alias /var/www/media/;\n"
        '        add_header Content-Security-Policy "sandbox" always;\n'
        "    }\n"
    ),
    "the include only in a comment": (
        "    location /media/ {\n"
        f"        # {SNIPPET_INCLUDE}\n"
        "        alias /var/www/media/;\n"
        "    }\n"
    ),
}


@pytest.mark.parametrize("block", _MEDIA_BLOCKS.values(), ids=_MEDIA_BLOCKS.keys())
def test_every_way_of_writing_the_media_block_gets_the_rules(conf_dir, block):
    config = conf_dir / "default.conf"
    config.write_text(f"server {{\n    listen 80;\n{block}}}\n")
    nginx_media.write_snippet(conf_dir)
    assert media_rules_status(conf_dir) == "missing"

    status, _ = ensure_media_rules(conf_dir)

    assert status == "ok"
    patched = config.read_text()
    assert check_media_location(patched) == 1
    assert media_rules_status(conf_dir) == "ok"
    assert patch_config(config) is False  # once is enough


def test_a_commented_out_media_block_is_not_patched(conf_dir):
    commented = (
        "server {\n    listen 80;\n    # location /media/ {\n    #     alias /x/;\n    # }\n}\n"
    )
    config = conf_dir / "default.conf"
    config.write_text(commented)

    assert patch_config(config) is False
    assert config.read_text() == commented


def test_a_regex_media_location_is_reported_not_patched(conf_dir):
    """The snippet's own locations can't go inside a regular expression location."""
    regex = "server {\n    location ~ ^/media/(.*)$ {\n        alias /var/www/media/$1;\n    }\n}\n"
    config = conf_dir / "default.conf"
    config.write_text(regex)

    status, messages = ensure_media_rules(conf_dir)

    assert status == "missing"
    assert "by hand" in messages[-1]
    assert config.read_text() == regex
    assert media_rules_status(conf_dir) == "missing"


def test_a_media_block_that_passes_requests_on_is_reported_not_patched(conf_dir):
    """The snippet's locations don't inherit proxy_pass: they would answer from nginx's
    own default root, and svg, pages and scripts would stop loading."""
    proxied = (
        "server {\n    location /media/ {\n        proxy_pass http://minio:9000/media/;\n    }\n}\n"
    )
    config = conf_dir / "default.conf"
    config.write_text(proxied)

    status, _ = ensure_media_rules(conf_dir)

    assert status == "missing"
    assert config.read_text() == proxied
    assert media_rules_status(conf_dir) == "missing"


def test_a_media_block_with_a_nested_proxy_still_gets_the_rules(conf_dir):
    nested = (
        "server {\n    location /media/ {\n        alias /var/www/media/;\n"
        "        location /media/feeds/ { proxy_pass http://shop:8000; }\n    }\n}\n"
    )
    config = conf_dir / "default.conf"
    config.write_text(nested)

    status, _ = ensure_media_rules(conf_dir)

    assert status == "ok"
    assert SNIPPET_INCLUDE in config.read_text()


def test_a_config_that_isnt_utf8_is_read_patched_and_kept_byte_for_byte(conf_dir):
    """A Latin-1 comment must neither break the dashboard's check nor be mangled."""
    old = OLD_INSTALLER_CONFIG.encode().replace(b"# Media files", b"# Fichiers m\xe9dia")
    config = conf_dir / "default.conf"
    config.write_bytes(old)
    nginx_media.write_snippet(conf_dir)

    assert media_rules_status(conf_dir) == "missing"
    status, _ = ensure_media_rules(conf_dir)

    assert status == "ok"
    patched = config.read_bytes()
    assert b"# Fichiers m\xe9dia" in patched
    assert patched.replace(f"\n        {SNIPPET_INCLUDE}".encode(), b"") == old
    assert (conf_dir / ("default.conf" + BACKUP_SUFFIX)).read_bytes() == old
    assert media_rules_status(conf_dir) == "ok"
