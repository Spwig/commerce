"""Scripts, stylesheets and unknown types under /media/ only download, however media is served.

The store's Content-Security-Policy allows scripts and styles from 'self'. A .js
or .css file served from /media/ with its own type would load as the store's own
script or style, and Content-Disposition doesn't stop a <script src> from running
one. So everything under /media/ that isn't an image, video, 3D model, font, PDF or
plain data is sent as application/octet-stream (with nosniff, which makes a
browser refuse to run it), as a sandboxed download.

test_media_served_safely checks the shipped config files and the snippet. These
tests check the configs Spwig writes at run time (Domain & SSL, the installer),
the fleet's Caddy, and Spwig's own media serving in development.
"""

import pytest
from django.test import RequestFactory

from tests.config.test_media_served_safely import (
    MEDIA_DIR,
    _caddy_headers,
    _caddy_media_block,
    _headers,
    _media_chains,
    _run_writer,
    _sent_as_bytes,
    assert_downloads,
    assert_nosniff,
    assert_sandboxed,
    expand_media_snippet,
)

ONLY_DOWNLOAD = ["js", "mjs", "css", "wasm", "php", "unknownext", None]
SHOWN = ["png", "jpg", "webp", "mp4", "glb", "pdf", "woff2", "csv"]


def _uri(extension):
    return f"{MEDIA_DIR}.{extension}" if extension else MEDIA_DIR


def _check(text):
    for extension in ONLY_DOWNLOAD:
        chains = list(_media_chains(text, _uri(extension)))
        assert chains, f"nothing serves {_uri(extension)}"
        for chain in chains:
            assert _sent_as_bytes(chain), extension
            headers = _headers(chain)
            assert_nosniff(headers)
            assert_sandboxed(headers)
            assert_downloads(headers)
    for extension in SHOWN:
        for chain in _media_chains(text, _uri(extension)):
            assert not _sent_as_bytes(chain), extension
            assert "content-disposition" not in _headers(chain), extension


@pytest.mark.parametrize(
    "write",
    [
        lambda svc: svc.write_http_config("shop.example.com"),
        lambda svc: svc.write_ssl_config("shop.example.com", ssl_mode="letsencrypt"),
    ],
    ids=["http", "https"],
)
def test_domain_and_ssl_configs_send_scripts_only_as_downloads(monkeypatch, tmp_path, write):
    from core.nginx_media import SNIPPET_NAME
    from domain_ssl.services import nginx_service

    monkeypatch.setattr(nginx_service, "NGINX_CONF_DIR", str(tmp_path))
    write(nginx_service)

    snippet = (tmp_path / SNIPPET_NAME).read_text()
    _check(expand_media_snippet((tmp_path / "default.conf").read_text(), snippet))


@pytest.mark.parametrize(
    "function",
    [
        "write_nginx_ssl_config",
        "write_nginx_http_config",
        "generate_sidecar_nginx_config",
        "write_nginx_subpath_config",
    ],
)
def test_installer_configs_send_scripts_only_as_downloads(tmp_path, function):
    text, snippet = _run_writer(tmp_path, function, "true").split("@@SNIPPET@@\n")

    _check(expand_media_snippet(text, snippet))


@pytest.mark.xfail(
    strict=True,
    reason=(
        "the fleet's Caddy block adds a sandbox policy and Content-Disposition to .js "
        "and .css but keeps their own Content-Type, so a page on the store's domain "
        "can still load them as its own script or style"
    ),
)
@pytest.mark.parametrize("extension", ["js", "css"])
def test_fleet_caddy_sends_scripts_only_as_bytes(extension):
    headers = _caddy_headers(_caddy_media_block(), f"/media_library/2026/12/asset.{extension}")

    assert headers.get("x-content-type-options") == "nosniff"
    assert headers.get("content-type") == "application/octet-stream"


@pytest.mark.parametrize("extension", ["js", "css"])
def test_development_media_serving_sends_scripts_only_as_downloads(tmp_path, extension):
    from core.media_serving import serve_media

    (tmp_path / f"asset.{extension}").write_bytes(b"alert(document.domain)")
    request = RequestFactory().get(f"/media/asset.{extension}")

    response = serve_media(request, f"asset.{extension}", document_root=str(tmp_path))

    assert response["X-Content-Type-Options"] == "nosniff"
    assert response["Content-Type"].split(";")[0] == "application/octet-stream"
    assert response.get("Content-Disposition", "").startswith("attachment")


@pytest.mark.parametrize("extension", ["js", "mjs", "css", "wasm", "php", "unknownext", "JS"])
def test_development_media_serving_sends_other_types_as_sandboxed_bytes(tmp_path, extension):
    from core.media_serving import serve_media

    (tmp_path / f"asset.{extension}").write_bytes(b"alert(document.domain)")
    request = RequestFactory().get(f"/media/asset.{extension}")

    response = serve_media(request, f"asset.{extension}", document_root=str(tmp_path))

    assert response["Content-Type"] == "application/octet-stream"
    assert response["Content-Disposition"] == "attachment"
    assert_sandboxed({"content-security-policy": [(response["Content-Security-Policy"], True)]})


def test_development_serving_and_nginx_agree_on_what_shows_in_the_browser():
    import re

    from core.media_serving import INLINE_EXTENSIONS
    from core.nginx_media import OTHER_TYPES_REGEX

    for extension in INLINE_EXTENSIONS:
        assert not re.search(OTHER_TYPES_REGEX, f"/media/a.{extension}", re.I), extension
    for extension in ("js", "mjs", "css", "wasm", "php", "html5", "svgx", "pdfx", "jsonp"):
        assert re.search(OTHER_TYPES_REGEX, f"/media/a.{extension}", re.I), extension
