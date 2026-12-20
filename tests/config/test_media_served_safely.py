"""Uploads are served so that nothing opened from /media/ can run script.

/media/ is served from the store's own domain, where the admin lives. Every
shipped web-server config set its own Cache-Control on /media/, and a location
with its own ``add_header`` drops the server's headers in nginx, so uploads went
out with no ``X-Content-Type-Options: nosniff`` and no Content-Security-Policy:
an uploaded .html page or an SVG with script ran with the owner's session.

Now every response from /media/ is sent with ``nosniff`` (``always``), an SVG with
a sandbox policy (it still displays but runs nothing), and HTML and XML documents
with the sandbox policy plus ``Content-Disposition: attachment``.

The nginx configs are parsed and nginx's location selection is followed for real
request paths (longest prefix, then nested regex locations, then the server's
regex locations), with ``add_header`` inheritance (a level with any add_header
replaces all of its parent's). Grepping for the header text would pass even if
the header sat in a location nginx never picks for that path.
"""

import importlib.util
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from django.conf import settings
from django.test import Client, RequestFactory

REPO = Path(settings.BASE_DIR)

STATIC_CONFIGS = [
    "nginx.conf",
    "nginx/default.conf",
    "deploy/bundle/nginx/default.conf",
    "deploy/nginx/sidecar.conf",
    "deploy/nginx/subpath.conf",
]

# Where the media library puts files, and other paths under /media/.
MEDIA_DIR = "/media/media_library/2026/12/3f2b9c1e-7a1d-4e1b-9a55-0c1d2e3f4a5b"

# Every HTML or XML type in nginx's stock mime.types, plus XSL stylesheets.
DOCUMENT_EXTENSIONS = [
    "html",
    "htm",
    "shtml",
    "HTML",
    "xhtml",
    "xml",
    "XML",
    "xsl",
    "xslt",
    "rss",
    "atom",
    "mml",
    "wml",
    "kml",
    "xspf",
]
SVG_EXTENSIONS = ["svg", "svgz", "SVG"]
OTHER_EXTENSIONS = ["png", "jpg", "webp", "ico", "mp4", "webm", "glb", "gltf", "hdr", "pdf", "js"]


# ---------------------------------------------------------------------------
# A small nginx config reader
# ---------------------------------------------------------------------------


@dataclass
class Directive:
    name: str
    args: list
    block: list | None = None
    parent: "Directive | None" = field(default=None, repr=False)


def _tokens(text):
    """nginx tokens: words, quoted strings, ``{``, ``}`` and ``;``; comments skipped."""
    i, n = 0, len(text)
    while i < n:
        char = text[i]
        if char.isspace():
            i += 1
        elif char == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif char in "{};":
            yield char, char
            i += 1
        elif char in "\"'":
            i += 1
            value = []
            while i < n and text[i] != char:
                if text[i] == "\\" and i + 1 < n and text[i + 1] in "\"'\\":
                    i += 1
                value.append(text[i])
                i += 1
            i += 1
            yield "word", "".join(value)
        else:
            start = i
            while i < n and not text[i].isspace() and text[i] not in "{};\"'":
                if text.startswith("${", i):  # ${var} (or a ${VAR:-default} placeholder)
                    i = text.index("}", i)
                i += 1
            yield "word", text[start:i]


def parse_nginx(text):
    """Return the top-level directives of an nginx config as a tree."""
    root = Directive("main", [], [])
    stack, words = [root], []
    for kind, value in _tokens(text):
        if kind == "word":
            words.append(value)
        elif kind == ";":
            stack[-1].block.append(Directive(words[0], words[1:], None, stack[-1]))
            words = []
        elif kind == "{":
            block = Directive(words[0], words[1:], [], stack[-1])
            stack[-1].block.append(block)
            stack.append(block)
            words = []
        else:  # "}"
            assert not words, f"unterminated directive {words}"
            stack.pop()
    assert len(stack) == 1 and not words, "unbalanced braces"
    return root


def _locations(context):
    return [d for d in context.block if d.name == "location"]


def _select_location(context, uri):
    """The chain of locations nginx uses for ``uri`` inside ``context``, outermost first."""
    locations = _locations(context)
    for loc in locations:
        if loc.args[0] == "=" and loc.args[1] == uri:
            return [loc]
    prefixes = [
        loc
        for loc in locations
        if loc.args[0] not in ("=", "~", "~*") and not loc.args[0].startswith("@")
    ]
    matching = [loc for loc in prefixes if uri.startswith(loc.args[-1])]
    best = max(matching, key=lambda loc: len(loc.args[-1]), default=None)
    if best is not None:
        nested = _select_location(best, uri)
        if nested:
            return [best, *nested]
        if best.args[0] == "^~":
            return [best]
    for loc in locations:
        if loc.args[0] in ("~", "~*"):
            flags = re.IGNORECASE if loc.args[0] == "~*" else 0
            if re.search(loc.args[1], uri, flags):
                return [loc, *_select_location(loc, uri)]
    return [best] if best is not None else []


def _effective(chain, name):
    """The innermost value of a directive along ``chain`` (as nginx inherits it)."""
    for context in reversed(chain):
        found = [d for d in context.block if d.name == name]
        if found:
            return found
    return []


def _headers(chain):
    """Headers added for a request handled by ``chain``: {lower name: [(value, always)]}."""
    headers = {}
    for directive in _effective(chain, "add_header"):
        name, value, *rest = directive.args
        headers.setdefault(name.lower(), []).append((value, "always" in rest))
    return headers


def _serves_files(chain):
    """True if the final location answers from disk (not a proxy, redirect or deny)."""
    final = chain[-1]
    own = {d.name for d in final.block}
    if own & {"proxy_pass", "return", "deny", "fastcgi_pass", "uwsgi_pass"}:
        return False
    return bool(_effective(chain, "alias") or _effective(chain, "root"))


def media_responses(text, uri):
    """Headers for ``uri`` from every server in the config that serves it from disk."""
    tree = parse_nginx(text)
    servers = [d for d in tree.block if d.name == "server"]
    servers += [s for http in tree.block if http.name == "http" for s in http.block]
    found = []
    for server in (s for s in servers if s.name == "server"):
        chain = _select_location(server, uri)
        if chain and _serves_files([server, *chain]):
            found.append(_headers([server, *chain]))
    return found


def _policy(value):
    directives = {}
    for part in value.split(";"):
        tokens = part.strip().split()
        if tokens:
            directives[tokens[0].lower()] = [token.lower() for token in tokens[1:]]
    return directives


def runs_nothing(policy):
    """A sandbox without allow-scripts, and no source scripts may come from."""
    directives = _policy(policy)
    sandbox = directives.get("sandbox")
    script_sources = directives.get("script-src", directives.get("default-src"))
    return (
        sandbox is not None
        and "allow-scripts" not in sandbox
        and "allow-same-origin" not in sandbox
        and script_sources == ["'none'"]
    )


def assert_nosniff(headers):
    values = headers.get("x-content-type-options", [])
    assert ("nosniff", True) in values, f"no 'X-Content-Type-Options nosniff always': {headers}"


def assert_sandboxed(headers):
    policies = [value for value, _ in headers.get("content-security-policy", [])]
    assert policies and all(runs_nothing(p) for p in policies), headers


def assert_downloads(headers):
    dispositions = [value for value, _ in headers.get("content-disposition", [])]
    assert dispositions and all(v.lower().startswith("attachment") for v in dispositions), headers


def expand_media_snippet(text, snippet=None):
    """Put Spwig's media snippet where a config includes it, as nginx does."""
    from core.nginx_media import SNIPPET_INCLUDE, media_snippet

    return text.replace(SNIPPET_INCLUDE, snippet if snippet is not None else media_snippet())


def check_media_location(text, snippet=None):
    """Every check below, on one config's text. Returns how many servers serve media."""
    text = expand_media_snippet(text, snippet)
    servers = None
    for extension in DOCUMENT_EXTENSIONS + SVG_EXTENSIONS + OTHER_EXTENSIONS + [None]:
        uri = f"{MEDIA_DIR}.{extension}" if extension else f"{MEDIA_DIR}"
        responses = media_responses(text, uri)
        assert responses, f"nothing serves {uri} from disk"
        servers = len(responses) if servers is None else servers
        for headers in responses:
            assert_nosniff(headers)
            if extension in SVG_EXTENSIONS:
                assert_sandboxed(headers)
            if extension in DOCUMENT_EXTENSIONS:
                assert_sandboxed(headers)
                assert_downloads(headers)
    return servers


# ---------------------------------------------------------------------------
# The reader follows nginx's rules (so the checks below mean something)
# ---------------------------------------------------------------------------

_OVERRIDDEN = """
server {
    add_header X-Content-Type-Options "nosniff" always;
    location /media/ {
        alias /var/www/media/;
        add_header Cache-Control "public";
    }
    location ~* \\.(png|svg)$ { add_header Cache-Control "max-age=1"; }
}
"""


def test_the_reader_drops_server_headers_in_a_location_with_its_own_add_header():
    """The 1.9.1 bug: nosniff on the server, Cache-Control on /media/."""
    [headers] = media_responses(_OVERRIDDEN, "/media/a.html")

    assert "x-content-type-options" not in headers
    with pytest.raises(AssertionError):
        assert_nosniff(headers)


def test_the_reader_lets_a_server_regex_location_win_over_the_media_prefix():
    """A server-level ``location ~* \\.svg$`` takes /media/x.svg away from /media/."""
    assert media_responses(_OVERRIDDEN, "/media/a.svg") == []  # no alias there: not files


# ---------------------------------------------------------------------------
# The shipped nginx configs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("config", STATIC_CONFIGS)
def test_shipped_nginx_configs_serve_media_safely(config):
    path = REPO / config
    if not path.exists():
        pytest.skip(f"{config} is not part of this checkout")

    assert check_media_location(path.read_text()) >= 1


@pytest.mark.parametrize("config", STATIC_CONFIGS)
def test_every_location_under_media_keeps_nosniff(config):
    """Nested locations (deny rules, per-type rules) mustn't lose the header."""
    path = REPO / config
    if not path.exists():
        pytest.skip(f"{config} is not part of this checkout")
    tree = parse_nginx(expand_media_snippet(path.read_text()))

    media = [
        [server, loc]
        for server in tree.block
        if server.name == "server"
        for loc in _locations(server)
        if loc.args[-1].startswith("/media")
    ]
    assert media
    pending = list(media)
    while pending:
        chain = pending.pop()
        assert_nosniff(_headers(chain))
        pending.extend([*chain, inner] for inner in _locations(chain[-1]))


# ---------------------------------------------------------------------------
# The Domain & SSL generator
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "write",
    [
        lambda svc: svc.write_http_config("shop.example.com"),
        lambda svc: svc.write_http_config(None),
        lambda svc: svc.write_ssl_config("shop.example.com", ssl_mode="letsencrypt"),
        lambda svc: svc.write_ssl_config("shop.example.com", ssl_mode="self_signed"),
    ],
    ids=["http", "http by IP", "letsencrypt", "self-signed"],
)
def test_domain_and_ssl_writes_configs_that_serve_media_safely(monkeypatch, tmp_path, write):
    from domain_ssl.services import nginx_service

    monkeypatch.setattr(nginx_service, "NGINX_CONF_DIR", str(tmp_path))

    write(nginx_service)

    from core.nginx_media import SNIPPET_NAME, media_snippet

    snippet = (tmp_path / SNIPPET_NAME).read_text()
    assert snippet == media_snippet()
    assert check_media_location((tmp_path / "default.conf").read_text(), snippet) == 1


# ---------------------------------------------------------------------------
# The installer's config writers (deploy/scripts/lib/config.sh)
# ---------------------------------------------------------------------------

_CONFIG_SH = REPO / "deploy/scripts/lib/config.sh"
_RUN_WRITER = r"""
log_info() { :; }; log_ok() { :; }; log_warn() { :; }; log_error() { :; }
print_simple_box() { :; }
source "$1"
INSTALL_DIR="$2"; SCRIPT_DIR="$3"; DOMAIN=shop.example.com; TRANSLATOR_ENABLED="$5"
mkdir -p "$INSTALL_DIR/nginx/conf.d"
"$4"
cat "$INSTALL_DIR/nginx/conf.d/default.conf"
echo "@@SNIPPET@@"
cat "$INSTALL_DIR/nginx/conf.d/snippets/spwig-media.conf"
"""


def _run_writer(tmp_path, function, translator):
    if not _CONFIG_SH.exists():
        pytest.skip("the installer is not part of this checkout")
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is not installed")
    install_dir = tmp_path / "install"
    # No templates next to the scripts, so the writers use their own heredocs.
    script_dir = tmp_path / "scripts" / "lib"
    script_dir.mkdir(parents=True)
    result = subprocess.run(
        [bash, "-c", _RUN_WRITER, "run", str(_CONFIG_SH), str(install_dir), str(script_dir)]
        + [function, translator],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


@pytest.mark.parametrize("translator", ["true", "false"], ids=["translator", "no translator"])
@pytest.mark.parametrize(
    "function",
    [
        "write_nginx_ssl_config",
        "write_nginx_http_config",
        "generate_sidecar_nginx_config",
        "write_nginx_subpath_config",
    ],
)
def test_installer_writes_nginx_configs_that_serve_media_safely(tmp_path, function, translator):
    from core.nginx_media import media_snippet

    text, snippet = _run_writer(tmp_path, function, translator).split("@@SNIPPET@@\n")

    assert snippet == media_snippet()  # the installer's copy is the app's
    assert check_media_location(text, snippet) == 1


# ---------------------------------------------------------------------------
# The fleet Caddyfile (deploy/fleet/spwig-fleet)
# ---------------------------------------------------------------------------

_FLEET = REPO / "deploy/fleet/spwig-fleet"


def _caddy_media_block():
    if not _FLEET.exists():
        pytest.skip("the fleet tool is not part of this checkout")
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is not installed")
    function = re.search(r"^caddy_media_block\(\) \{\n.*?^\}\n", _FLEET.read_text(), re.S | re.M)
    assert function, "caddy_media_block() not found in spwig-fleet"
    result = subprocess.run(
        [bash, "-c", function.group(0) + 'caddy_media_block "$1"', "run", "demo"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def _caddy_headers(block, path):
    """Headers Caddy adds for ``path`` in the block: named matchers are ``not path_regexp``."""
    matchers = {
        name: re.compile(regex.replace("(?i)", ""), re.IGNORECASE)
        for name, regex in re.findall(r"^\s*(@\S+)\s+not\s+path_regexp\s+(\S+)\s*$", block, re.M)
    }
    headers = {}
    for line in block.splitlines():
        parts = line.split(None, 2)
        if not parts or parts[0] != "header":
            continue
        if parts[1].startswith("@"):
            _, matcher, rest = parts
            if matchers[matcher].search(path):  # "not": a match means no header
                continue
            name, value = rest.split(None, 1)
        else:
            name, value = parts[1], parts[2]
        headers[name.lower()] = value.strip().strip('"')
    return headers


@pytest.mark.parametrize(
    "extension", DOCUMENT_EXTENSIONS + SVG_EXTENSIONS + ["png", "jpg", "mp4", "glb", "pdf", "xyz"]
)
def test_fleet_caddy_serves_media_safely(extension):
    block = _caddy_media_block()
    assert "handle_path /media/*" in block and "file_server" in block

    headers = _caddy_headers(block, f"/media_library/2026/12/asset.{extension}")

    assert headers.get("x-content-type-options") == "nosniff"
    if extension in DOCUMENT_EXTENSIONS + SVG_EXTENSIONS:
        assert runs_nothing(headers.get("content-security-policy", ""))
    if extension in DOCUMENT_EXTENSIONS:
        assert headers.get("content-disposition", "").startswith("attachment")


# ---------------------------------------------------------------------------
# Spwig serving media itself (DEBUG)
# ---------------------------------------------------------------------------


@pytest.fixture
def media_dir(tmp_path):
    for extension in DOCUMENT_EXTENSIONS + SVG_EXTENSIONS + OTHER_EXTENSIONS:
        (tmp_path / f"asset.{extension}").write_bytes(b"<svg/>")
    return tmp_path


def _assert_debug_response(response, extension):
    """Spwig picks the Content-Type from the file name (Python's MIME table, which
    can differ between systems). A name it doesn't know goes out as
    application/octet-stream, which only downloads, so for the rarer document
    types "sandboxed download, or a type no browser renders" both pass."""
    assert response.status_code == 200
    assert response["X-Content-Type-Options"] == "nosniff"
    content_type = response["Content-Type"].split(";")[0].strip().lower()
    policy = response.get("Content-Security-Policy", "")
    disposition = response.get("Content-Disposition", "")
    if extension in SVG_EXTENSIONS:
        assert content_type == "image/svg+xml"
        assert runs_nothing(policy)
    elif extension.lower() in ("html", "htm", "xhtml", "xml"):
        assert runs_nothing(policy), content_type
        assert disposition.startswith("attachment"), content_type
    elif extension in DOCUMENT_EXTENSIONS:
        protected = runs_nothing(policy) and disposition.startswith("attachment")
        assert protected or content_type in ("application/octet-stream", "text/plain"), content_type
    elif extension.lower() == "js":  # a script: only as bytes, never as one of the store's
        assert content_type == "application/octet-stream", content_type
        assert runs_nothing(policy)
        assert disposition.startswith("attachment")
    else:  # images, video, models: still shown in the browser
        assert not disposition.startswith("attachment"), disposition


@pytest.mark.parametrize("extension", DOCUMENT_EXTENSIONS + SVG_EXTENSIONS + OTHER_EXTENSIONS)
def test_debug_media_view_sends_the_same_protective_headers(media_dir, extension):
    from core.media_serving import serve_media

    request = RequestFactory().get(f"/media/asset.{extension}")

    response = serve_media(request, f"asset.{extension}", document_root=str(media_dir))

    _assert_debug_response(response, extension)


@pytest.fixture
def debug_urlconf(settings, monkeypatch, media_dir):
    """The project's URLconf as it is built with DEBUG on, serving ``media_dir``."""
    settings.DEBUG = True
    settings.MEDIA_ROOT = str(media_dir)
    settings.MEDIA_URL = "/media/"
    name = "spwig_debug_urlconf_for_media_tests"
    spec = importlib.util.spec_from_file_location(name, REPO / "core" / "urls.py")
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    settings.ROOT_URLCONF = name
    return module


@pytest.mark.django_db
@pytest.mark.parametrize("extension", ["html", "xml", "svg", "png"])
def test_debug_server_sends_the_protective_headers_through_the_whole_stack(
    debug_urlconf, extension
):
    """CSPMiddleware and the rest run too: the sandbox policy must survive them."""
    response = Client().get(f"/media/asset.{extension}")

    _assert_debug_response(response, extension)
    if extension in ("html", "xml", "svg"):
        assert response["Content-Security-Policy"].startswith("sandbox")


def test_debug_media_policy_is_the_one_nginx_sends():
    from core.media_serving import MEDIA_DOCUMENT_CSP

    [headers] = media_responses((REPO / "nginx.conf").read_text(), f"{MEDIA_DIR}.svg")

    assert headers["content-security-policy"] == [(MEDIA_DOCUMENT_CSP, True)]


# ---------------------------------------------------------------------------
# Scripts, stylesheets and unknown types under /media/ only download
# ---------------------------------------------------------------------------


def _media_chains(text, uri):
    tree = parse_nginx(expand_media_snippet(text))
    servers = [d for d in tree.block if d.name == "server"]
    servers += [s for http in tree.block if http.name == "http" for s in http.block]
    for server in (s for s in servers if s.name == "server"):
        chain = _select_location(server, uri)
        if chain and _serves_files([server, *chain]):
            yield [server, *chain]


def _sent_as_bytes(chain):
    """An empty ``types`` map with default_type application/octet-stream, as nginx reads it."""
    types = [d for context in chain for d in context.block if d.name == "types"]
    default = _effective(chain, "default_type")
    return bool(types) and not types[-1].block and default[0].args == ["application/octet-stream"]


@pytest.mark.parametrize("config", STATIC_CONFIGS + ["the snippet"])
@pytest.mark.parametrize("extension", ["js", "mjs", "JS", "css", "wasm", "webmanifest", None])
def test_scripts_stylesheets_and_unknown_types_download_as_bytes(config, extension):
    """With 'self' in script-src, a script served from /media/ would run as the store's own."""
    if config == "the snippet":
        text = "server {\n location /media/ {\n alias /m/;\n include /etc/nginx/conf.d/snippets/spwig-media.conf;\n }\n}\n"
    else:
        path = REPO / config
        if not path.exists():
            pytest.skip(f"{config} is not part of this checkout")
        text = path.read_text()
    uri = f"{MEDIA_DIR}.{extension}" if extension else MEDIA_DIR

    chains = list(_media_chains(text, uri))

    assert chains, f"nothing serves {uri} from disk"
    for chain in chains:
        assert _sent_as_bytes(chain), uri
        headers = _headers(chain)
        assert_nosniff(headers)
        assert_sandboxed(headers)
        assert_downloads(headers)


@pytest.mark.parametrize("config", STATIC_CONFIGS)
@pytest.mark.parametrize(
    "extension", ["png", "JPG", "webp", "avif", "ico", "mp4", "glb", "hdr", "pdf", "woff2", "csv"]
)
def test_media_types_keep_their_own_type_and_show_in_the_browser(config, extension):
    path = REPO / config
    if not path.exists():
        pytest.skip(f"{config} is not part of this checkout")

    for chain in _media_chains(path.read_text(), f"{MEDIA_DIR}.{extension}"):
        assert not _sent_as_bytes(chain)
        assert "content-disposition" not in _headers(chain)
