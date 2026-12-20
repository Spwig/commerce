"""Every way an nginx config can serve /media/ is either patched with Spwig's rules or reported.

``ensure_media_rules`` adds one include line to each ``location`` that serves
uploads from disk. Where it can't (a regular expression location, a block that
passes requests on), it changes nothing and reports that the rules must be added
by hand, so the dashboard keeps saying so. A location that doesn't serve /media/
is left alone and isn't reported.

A patched config must differ from the original by the include line only, and must
then serve every type safely (checked with the nginx reader in
test_media_served_safely, which follows nginx's own location choice).
"""

import re

import pytest

from core import nginx_media
from core.nginx_media import (
    BACKUP_SUFFIX,
    SNIPPET_INCLUDE,
    ensure_media_rules,
    media_rules_status,
    patch_config,
)
from tests.config.test_media_served_safely import check_media_location


@pytest.fixture
def conf_dir(tmp_path, monkeypatch):
    """A config folder whose nginx accepts what it is given and reloads."""
    monkeypatch.setattr(nginx_media, "_nginx_check", lambda: (True, "test is successful"))
    monkeypatch.setattr(nginx_media, "_nginx_reload", lambda: (True, ""))
    return tmp_path


def _server(body, listen=80):
    return f"server {{\n    listen {listen};\n    server_name shop.example.com;\n{body}}}\n"


def _without_include(text):
    return re.sub(r"(\r?\n[ \t]*| )" + re.escape(SNIPPET_INCLUDE), "", text)


ALIAS = "        alias /var/www/media/;\n"

PATCHED = {
    "double-quoted address": f'    location "/media/" {{\n{ALIAS}    }}\n',
    "single-quoted address": f"    location '/media/' {{\n{ALIAS}    }}\n",
    "no space before the brace": f"    location /media/{{\n{ALIAS}    }}\n",
    "extra spaces": f"    location    /media/     {{\n{ALIAS}    }}\n",
    "caret tilde without a slash": f"    location ^~ /media {{\n{ALIAS}    }}\n",
    "root instead of alias": "    location /media/ {\n        root /var/www;\n    }\n",
    "a comment after the brace": f"    location /media/ {{ # uploads\n{ALIAS}    }}\n",
    "a brace in a quoted header": (
        f'    location /media/ {{\n{ALIAS}        add_header X-Note "a }} b";\n    }}\n'
    ),
    "nested in the proxied location": (
        "    location / {\n"
        "        proxy_pass http://shop:8000;\n"
        f"        location /media/ {{\n    {ALIAS}        }}\n"
        "    }\n"
    ),
}


@pytest.mark.parametrize("name", PATCHED)
def test_a_media_block_written_this_way_gets_the_include(conf_dir, name):
    original = _server(PATCHED[name])
    config = conf_dir / "default.conf"
    config.write_text(original)

    status, _ = ensure_media_rules(conf_dir)

    assert status == "ok"
    patched = config.read_text()
    assert patched.count(SNIPPET_INCLUDE) == 1
    assert _without_include(patched) == original
    assert check_media_location(patched) == 1
    assert media_rules_status(conf_dir) == "ok"
    assert patch_config(config) is False


CRLF_CONFIG = _server(f"    location /media/ {{\n{ALIAS}    }}\n").replace("\n", "\r\n")


def test_a_config_with_windows_line_endings_gets_the_include(conf_dir):
    config = conf_dir / "default.conf"
    config.write_bytes(CRLF_CONFIG.encode())

    assert ensure_media_rules(conf_dir)[0] == "ok"

    patched = config.read_bytes().decode()
    assert patched.count(SNIPPET_INCLUDE) == 1
    assert check_media_location(patched) == 1


def test_a_config_with_windows_line_endings_keeps_them_and_its_backup_is_the_original(
    conf_dir,
):
    config = conf_dir / "default.conf"
    config.write_bytes(CRLF_CONFIG.encode())

    ensure_media_rules(conf_dir)

    backup = conf_dir / ("default.conf" + BACKUP_SUFFIX)
    assert backup.read_bytes() == CRLF_CONFIG.encode()
    assert _without_include(config.read_bytes().decode()) == CRLF_CONFIG


def test_every_server_that_serves_media_gets_the_include(conf_dir):
    block = f"    location /media/ {{\n{ALIAS}    }}\n"
    original = _server(block, listen=80) + _server(block, listen=8080)
    config = conf_dir / "default.conf"
    config.write_text(original)

    assert ensure_media_rules(conf_dir)[0] == "ok"

    patched = config.read_text()
    assert patched.count(SNIPPET_INCLUDE) == 2
    assert check_media_location(patched) == 2


# ---------------------------------------------------------------------------
# Blocks Spwig can't add the include to: reported, never changed
# ---------------------------------------------------------------------------

REPORTED = {
    "regular expression": (
        "    location ~* ^/media/.+\\.(png|jpe?g|html)$ {\n        root /var/www;\n    }\n"
    ),
    "case-sensitive regular expression": (
        "    location ~ /media/ {\n        root /var/www;\n    }\n"
    ),
    "passes requests to object storage, on one line": (
        "    location /media/ { proxy_pass http://minio:9000/media/; }\n"
    ),
    "passes requests on with uwsgi": (
        "    location /media/ {\n        uwsgi_pass shop:8001;\n    }\n"
    ),
}


@pytest.mark.parametrize("name", REPORTED)
def test_a_media_block_spwig_cannot_patch_is_reported_and_left_alone(conf_dir, name):
    original = _server(REPORTED[name])
    config = conf_dir / "default.conf"
    config.write_text(original)

    status, messages = ensure_media_rules(conf_dir)

    assert status == "missing"
    assert "by hand" in messages[-1]
    assert config.read_text() == original
    assert not (conf_dir / ("default.conf" + BACKUP_SUFFIX)).exists()
    assert media_rules_status(conf_dir) == "missing"


def test_a_patchable_block_is_patched_even_beside_one_that_is_only_reported(conf_dir):
    original = _server(f"    location /media/ {{\n{ALIAS}    }}\n") + _server(
        REPORTED["regular expression"], listen=8080
    )
    config = conf_dir / "default.conf"
    config.write_text(original)

    status, messages = ensure_media_rules(conf_dir)

    assert status == "missing"  # still one to add by hand
    assert config.read_text().count(SNIPPET_INCLUDE) == 1
    assert "by hand" in messages[-1]


# ---------------------------------------------------------------------------
# Locations that don't serve /media/: neither patched nor reported
# ---------------------------------------------------------------------------

NOT_MEDIA = {
    "one exact address": "    location = /media/robots.txt {\n        return 404;\n    }\n",
    "a folder whose name starts like media": (
        "    location /media-kit/ {\n        alias /var/www/press/;\n    }\n"
    ),
    "the media word in a comment": "    # location /media/ { alias /x/; }\n",
    "the media word in a quoted value": (
        '    location /static/ {\n        add_header X-Note "location /media/ {";\n    }\n'
    ),
}


@pytest.mark.parametrize("name", NOT_MEDIA)
def test_a_location_that_does_not_serve_media_is_left_alone(conf_dir, name):
    original = _server(NOT_MEDIA[name])
    config = conf_dir / "default.conf"
    config.write_text(original)

    status, _ = ensure_media_rules(conf_dir)

    assert status == "ok"
    assert config.read_text() == original
    assert media_rules_status(conf_dir) == "ok"


def test_a_location_for_part_of_media_is_patched_or_reported(conf_dir):
    original = _server(
        f"    location /media/ {{\n{ALIAS}    }}\n"
        "    location /media/media_library/ {\n"
        "        alias /var/www/media/media_library/;\n"
        "    }\n"
    )
    config = conf_dir / "default.conf"
    config.write_text(original)

    status, _ = ensure_media_rules(conf_dir)

    patched = config.read_text()
    assert status == "missing" or patched.count(SNIPPET_INCLUDE) == 2


@pytest.mark.parametrize(
    "inner, reported",
    [
        ("location /media/media_library/ {\n            expires 30d;\n        }", False),
        ("location /media/component_signing/ {\n            deny all;\n        }", False),
        ("location /media/feeds/ {\n            proxy_pass http://shop:8000;\n        }", False),
        ("location ^~ /media/media_library/ {\n            expires 30d;\n        }", True),
        (
            "location /media/media_library/ {\n"
            '            add_header Cache-Control "public";\n        }',
            True,
        ),
    ],
    ids=["inherits the rules", "denies", "passes on", "skips the rules (^~)", "own headers"],
)
def test_a_location_for_part_of_media_inside_the_media_block(conf_dir, inner, reported):
    """Inside a /media/ block it is covered by that block's rules, unless it skips
    them (^~) or drops their headers (add_header of its own)."""
    original = _server(f"    location /media/ {{\n{ALIAS}        {inner}\n    }}\n")
    config = conf_dir / "default.conf"
    config.write_text(original)

    status, _ = ensure_media_rules(conf_dir)

    assert config.read_text().count(SNIPPET_INCLUDE) == 1  # the /media/ block itself
    assert status == ("missing" if reported else "ok")


def test_a_config_put_back_after_nginx_refuses_is_byte_for_byte_the_original(conf_dir, monkeypatch):
    monkeypatch.setattr(nginx_media, "_nginx_check", lambda: (False, "emerg: refused"))
    config = conf_dir / "default.conf"
    config.write_bytes(CRLF_CONFIG.encode())

    assert ensure_media_rules(conf_dir)[0] == "failed"

    assert config.read_bytes() == CRLF_CONFIG.encode()
