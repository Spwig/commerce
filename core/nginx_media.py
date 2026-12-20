"""The web server's rules for uploads (/media/), kept current on every install.

Uploads are served from the store's own domain. nginx must send nosniff for all
of them, a sandbox policy for anything a browser opens as a document, and never
serve the old signing-key folder (see core/media_serving.py for the policy).

The rules live in one snippet, ``conf.d/snippets/spwig-media.conf``, which the
store's nginx config includes inside ``location /media/``. Spwig rewrites the
snippet on every start (docker-entrypoint.sh) and upgrade (upgrade.sh), so the
rules follow the release. An older config that doesn't include it yet is patched
once: the include line goes into its ``location /media/`` block, a backup of the
file is kept, nginx is asked to check the result, and the change is undone if
the check fails.

This works where the nginx config folder is mounted into the app container
(installs made by the installer, and configs written by Domain & SSL). Elsewhere
the rules must be added by hand; ``media_rules_status`` tells the dashboard.
"""

import fcntl
import logging
import os
import re
import secrets
from pathlib import Path

from core.media_serving import MEDIA_DOCUMENT_CSP

logger = logging.getLogger(__name__)

# Inside the app container; the same folder is /etc/nginx/conf.d in nginx's.
DEFAULT_CONF_DIR = os.environ.get("NGINX_CONF_DIR", "/app/nginx_conf")
SNIPPET_NAME = "snippets/spwig-media.conf"
SNIPPET_INCLUDE = "include /etc/nginx/conf.d/snippets/spwig-media.conf;"
BACKUP_SUFFIX = ".before-spwig-media-rules"
# Left in the config folder while nginx has accepted the rules but not reloaded
# them: the next run retries, and the status isn't "ok" until a reload works.
RELOAD_PENDING = ".spwig-media-reload-pending"

# Extensions nginx's mime.types serves as HTML or XML: they download, sandboxed.
DOCUMENT_EXTENSIONS_REGEX = r"\.(s?html?|xht|xhtml|xml|xsl|xslt|rss|atom|kml|xspf|mml|wml)$"

# What /media/ serves as itself: images, video, 3D models, fonts, PDF and plain data
# (product feeds). Anything else (scripts, stylesheets, WebAssembly, unknown types)
# goes out as a sandboxed download, so it can never load as script or style.
INLINE_EXTENSIONS = (
    "jpe?g|jpe|jfif|png|gif|webp|avif|ico|svgz?|mp4|m4v|mov|webm|mkv|avi|glb|gltf|hdr|"
    "pdf|woff2?|ttf|otf|csv|tsv|txt|json|zip"
)
OTHER_TYPES_REGEX = rf"^(?!.*\.({INLINE_EXTENSIONS})$)"

# A location directive, its modifier and URI, up to its opening brace (which may be
# on another line). Matched on the text with comments blanked out.
_LOCATION = re.compile(
    r"(?<![^\s;{}])location\s+(?:(?P<modifier>\^~|~\*|~|=)\s*)?"
    r"(?P<uri>\"[^\"]*\"|'[^']*'|[^\s{;]+)\s*\{"
)
_INCLUDES_SNIPPET = re.compile(r"(?<![^\s;{}])include\s+[^;]*" + re.escape(SNIPPET_NAME) + r"\s*;")


def media_snippet() -> str:
    """The nginx rules included inside ``location /media/``."""
    return f"""# Spwig's rules for uploads served from /media/. Spwig rewrites this file on every
# start and upgrade: don't edit it, your changes would be lost.
#
# Included inside "location /media/". A location with its own add_header drops the
# server-level ones, so the headers media needs are set here.
add_header X-Content-Type-Options "nosniff" always;

# Component signing keys used to be kept here: never serve them.
location ^~ /media/component_signing/ {{
    deny all;
}}

# Uploads are served from the store's own domain: nothing opened from here may
# run script. SVG still displays; HTML and XML download.
location ~* \\.svgz?$ {{
    add_header Cache-Control "public";
    add_header X-Content-Type-Options "nosniff" always;
    add_header Content-Security-Policy "{MEDIA_DOCUMENT_CSP}" always;
}}
location ~* {DOCUMENT_EXTENSIONS_REGEX} {{
    add_header Cache-Control "public";
    add_header X-Content-Type-Options "nosniff" always;
    add_header Content-Security-Policy "{MEDIA_DOCUMENT_CSP}" always;
    add_header Content-Disposition "attachment";
}}

# Anything else that isn't an image, video, 3D model, font, PDF or plain data
# (scripts, stylesheets, WebAssembly, unknown types) downloads as plain bytes.
location ~* {OTHER_TYPES_REGEX} {{
    types {{ }}
    default_type application/octet-stream;
    add_header Cache-Control "public";
    add_header X-Content-Type-Options "nosniff" always;
    add_header Content-Security-Policy "{MEDIA_DOCUMENT_CSP}" always;
    add_header Content-Disposition "attachment";
}}
"""


def _read(path: Path) -> str:
    """A config's text, exactly as its bytes are. Bytes that aren't UTF-8 (a comment
    in Latin-1, say) and line endings (Windows ones too) come through unchanged, so
    that a patched file, and its backup, keep them as they were."""
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
        return f.read()


def _write_like(path: Path, text: str, like: Path) -> None:
    """Write ``text`` to ``path`` atomically, with the owner and mode of ``like``.

    The text goes to a new file under a random name, created exclusively and never
    through a link, and is renamed over ``path``.
    """
    info = like.stat() if like.exists() else path.parent.stat()
    mode = info.st_mode & 0o777 if like.is_file() else 0o644
    temporary = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
            f.write(text)
        os.chmod(temporary, mode)
        if os.geteuid() == 0:
            os.chown(temporary, info.st_uid, info.st_gid)
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def write_snippet(conf_dir) -> bool:
    """Write the current snippet into ``conf_dir``. Returns True if it changed."""
    conf_dir = Path(conf_dir)
    path = conf_dir / SNIPPET_NAME
    text = media_snippet()
    if path.is_file() and _read(path) == text:
        return False
    if not path.parent.is_dir():
        path.parent.mkdir(parents=True)
        if os.geteuid() == 0:
            info = conf_dir.stat()
            os.chown(path.parent, info.st_uid, info.st_gid)
    _write_like(path, text, path if path.exists() else conf_dir)
    return True


def _without_comments(text):
    """``text`` with its comments blanked out, so that positions still match.

    As nginx reads it: ``#`` starts a comment at the start of a word, outside quotes.
    """
    out = list(text)
    quote = None
    index = 0
    while index < len(text):
        char = text[index]
        if quote:
            if char == "\\":
                index += 1
            elif char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        elif char == "#" and (index == 0 or text[index - 1] in " \t\r\n;{}"):
            while index < len(text) and text[index] != "\n":
                out[index] = " "
                index += 1
            continue
        index += 1
    return "".join(out)


def _block_end(code, brace):
    """Index of the brace closing the block opened at ``code[brace]``, or None."""
    depth = 0
    quote = None
    index = brace
    while index < len(code):
        char = code[index]
        if quote:
            if char == "\\":
                index += 1
            elif char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return None


# Directives that pass a request on instead of serving a file. The snippet's own
# locations don't inherit them, so inside such a block they would answer from
# nginx's default root instead.
_PASSES_ON = re.compile(
    r"(?<![^\s;{}])(?:proxy_pass|fastcgi_pass|uwsgi_pass|scgi_pass|grpc_pass|return)\s"
)


def _own_code(code, brace, end):
    """A block's text without the blocks nested in it."""
    out, depth = [], 0
    for char in code[brace + 1 : end]:
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        elif depth == 0:
            out.append(char)
    return "".join(out)


_DENIES_ALL = re.compile(r"(?<![^\s;{}])deny\s+all\s*;")


def _media_blocks(text):
    """Each location block that serves /media/, as (brace, end, patchable).

    ``location /media/``, ``location /media`` and ``location ^~ /media/`` (the
    brace on any line, or the block on one line) can take the include, unless they
    pass requests on (to MinIO, say). These are only reported:

    - a regular expression location that mentions /media: the snippet's own
      locations can't go inside it;
    - a location for part of /media/ (``location /media/media_library/``) that
      serves files itself. nginx picks it for those files as the longest match, and
      the snippet can't go inside it (its locations are outside that path). One
      nested in a /media/ block is covered by that block's rules, unless it is
      ``^~`` (which skips them) or sets headers of its own (which drop them).
    """
    code = _without_comments(text)
    found = []
    for match in _LOCATION.finditer(code):
        modifier = match.group("modifier")
        uri = match.group("uri").strip("\"'")
        if modifier in (None, "^~"):
            if uri in ("/media", "/media/"):
                kind = "media"
            elif uri.startswith("/media/"):
                kind = "part"
            else:
                continue
        elif modifier in ("~", "~*"):
            if "media" not in uri:
                continue
            kind = "regex"
        else:  # "=": one exact address, not the files below it
            continue
        brace = match.end() - 1
        end = _block_end(code, brace)
        if end is not None:
            found.append((brace, end, kind, modifier))

    media_spans = [(brace, end) for brace, end, kind, _m in found if kind == "media"]
    for brace, end, kind, modifier in found:
        own = _own_code(code, brace, end)
        if kind == "media":
            yield brace, end, not _PASSES_ON.search(own)
        elif kind == "regex":
            yield brace, end, False
        else:
            if _PASSES_ON.search(own) or _DENIES_ALL.search(own):
                continue  # serves no files itself
            nested = any(start < brace and end <= stop for start, stop in media_spans)
            if nested and modifier is None and "add_header" not in own:
                continue
            yield brace, end, False


def _has_rules(block_code):
    """Whether a block (comments blanked out) has Spwig's rules, or its own like them.

    Its own count only if they sandbox documents and make pages download, as the
    snippet does: a mention of the signing folder, or any Content-Security-Policy,
    isn't enough.
    """
    if _INCLUDES_SNIPPET.search(block_code):
        return True
    return "sandbox" in block_code and "Content-Disposition" in block_code


def config_needs_include(text) -> bool:
    """Whether a config serves /media/ anywhere without Spwig's rules."""
    code = _without_comments(text)
    return any(
        not _has_rules(code[brace : end + 1]) for brace, end, _patchable in _media_blocks(text)
    )


def _indent_at(text, position):
    line_start = text.rfind("\n", 0, position) + 1
    line = text[line_start:position]
    return line[: len(line) - len(line.lstrip(" \t"))]


def patch_config(path) -> bool:
    """Add the include to each /media/ location block of a config that lacks it.

    Blocks that already include the snippet, or carry rules like it, are left
    alone, and so are regular expression locations (see ``_media_blocks``). A
    backup of the original is kept next to it (once). Returns True if the file
    changed.
    """
    path = Path(path)
    original = _read(path)
    code = _without_comments(original)
    line_ending = "\r\n" if "\r\n" in original else "\n"
    inserts = []
    for brace, end, patchable in _media_blocks(original):
        if not patchable or _has_rules(code[brace : end + 1]):
            continue
        line_end = code.find("\n", brace)
        rest_of_line = code[brace + 1 : line_end if line_end != -1 else len(code)]
        if rest_of_line.strip():  # the block goes on after the brace on the same line
            inserts.append((brace + 1, f" {SNIPPET_INCLUDE}"))
        else:
            indent = _indent_at(original, code.rfind("location", 0, brace))
            inner = indent + ("\t" if indent.startswith("\t") else " " * 4)
            inserts.append((brace + 1, f"{line_ending}{inner}{SNIPPET_INCLUDE}"))
    if not inserts:
        return False
    text = original
    for position, insert in reversed(inserts):
        text = text[:position] + insert + text[position:]
    backup = path.with_name(path.name + BACKUP_SUFFIX)
    if not backup.exists():
        _write_like(backup, original, path)
    _write_like(path, text, path)
    return True


def _configs(conf_dir):
    return sorted(p for p in Path(conf_dir).glob("*.conf") if p.is_file())


def media_rules_status(conf_dir=DEFAULT_CONF_DIR) -> str:
    """ "ok", "not_mounted" (nginx's config isn't in reach), "missing", or
    "reload_pending" (in the files, but nginx hasn't reloaded them yet)."""
    conf_dir = Path(conf_dir)
    if not conf_dir.is_dir():
        return "not_mounted"
    if (conf_dir / RELOAD_PENDING).exists():
        return "reload_pending"
    if not (conf_dir / SNIPPET_NAME).is_file():
        return "missing"
    for config in _configs(conf_dir):
        try:
            if config_needs_include(_read(config)):
                return "missing"
        except (OSError, ValueError):
            return "missing"
    return "ok"


def _nginx_check():
    """Ask the nginx container to test its config: (ok, output), or None if out of reach."""
    try:
        from domain_ssl.services import docker_service

        return docker_service.test_nginx_config()
    except Exception as exc:  # no docker SDK, socket or container: nothing to ask
        logger.info("nginx can't be checked from here (%s)", exc)
        return None


def _nginx_reload():
    try:
        from domain_ssl.services import docker_service

        return docker_service.reload_nginx()
    except Exception as exc:
        return False, str(exc)


def ensure_media_rules(conf_dir=DEFAULT_CONF_DIR, reload=True) -> tuple[str, list[str]]:
    """Write the snippet and include it in each config that serves /media/.

    Returns (status, messages). Status is "ok", "not_mounted", "missing" (a config
    needed the include, but nginx couldn't be asked to check it, so the change was
    put back), or "failed": nginx rejected the patched config (it was put back as
    it was), or accepted it but didn't reload (a marker stays, so the next run
    tries the reload again).
    """
    conf_dir = Path(conf_dir)
    if not conf_dir.is_dir():
        return "not_mounted", [
            f"The nginx config folder ({conf_dir}) isn't mounted in this container, so Spwig "
            "can't keep the web server's rules for /media/ up to date. See the release notes."
        ]

    messages = []
    with open(conf_dir / ".spwig-media-rules.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        snippet = conf_dir / SNIPPET_NAME
        previous_snippet = _read(snippet) if snippet.is_file() else None
        if write_snippet(conf_dir):
            messages.append(f"wrote {snippet}")
        patched = {}
        for config in _configs(conf_dir):
            before = _read(config)
            if patch_config(config):
                patched[config] = before
                messages.append(f"added Spwig's media rules to {config}")

        if not reload:
            return _left_to_do(conf_dir, messages)
        check = _nginx_check()
        if check is None:
            if patched:
                # nginx may not see the snippet where the config says it is: a change
                # it can't check now could stop it from starting later.
                for config, before in patched.items():
                    _write_like(config, before, config)
                messages.append(
                    "nginx can't be asked to check its config from here, so the change "
                    "was not kept. Add the rules by hand (see the release notes)."
                )
                return "missing", messages
            messages.append("nginx isn't running here; it reads the rules when it starts")
            return _left_to_do(conf_dir, messages)
        ok, output = check
        if not ok:
            for config, before in patched.items():
                _write_like(config, before, config)
            if previous_snippet is None:
                snippet.unlink(missing_ok=True)
            elif previous_snippet != _read(snippet):
                _write_like(snippet, previous_snippet, snippet)
            messages.append(
                f"nginx rejected the config, so it was put back as it was: {output.strip()[-500:]}"
            )
            return "failed", messages
        pending = conf_dir / RELOAD_PENDING
        if patched or messages or pending.exists():
            pending.touch()
            reloaded, output = _nginx_reload()
            if not reloaded:
                messages.append(
                    "nginx accepted the rules but didn't reload, so it still serves "
                    f"/media/ without them; the next start tries again: {output}"
                )
                return "failed", messages
            pending.unlink(missing_ok=True)
            messages.append("reloaded nginx")
    return _left_to_do(conf_dir, messages)


def _left_to_do(conf_dir, messages):
    """ "ok", or "missing" if a /media/ block Spwig can't add the include to lacks the rules."""
    try:
        left = any(config_needs_include(_read(config)) for config in _configs(conf_dir))
    except OSError:
        left = True
    if left:
        messages.append(
            "a /media/ location that Spwig can't add the rules to (a regular expression, "
            "one for part of /media/, or one that passes requests on) still needs them by "
            "hand: see the release notes"
        )
        return "missing", messages
    return "ok", messages
