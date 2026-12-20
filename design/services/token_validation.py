"""Theme and branding tokens hold plain CSS values, nothing that could end one.

A token is written into a stylesheet as the value of a custom property: the store's brand
CSS, and the CSS at the top of every email the store sends. A value with a brace, a
semicolon or an angle bracket could end that declaration and add rules of its own, or end
the stylesheet itself; one with a ``url()`` could load a page of someone's choosing each
time an email is opened. Whoever may change the branding is not necessarily the owner, so
a value has to be a CSS value and nothing more: colours are hex, ``rgb()``/``rgba()``,
``hsl()``/``hsla()`` or a colour name, font families are names, and sizes are a number with
a unit. Values are checked wherever tokens are saved, written into an email's CSS only when
they pass, and tokens stored before the check are cleared (see ``clear_unsafe_stored_tokens``).
"""

import logging
import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

logger = logging.getLogger(__name__)

# Long enough for a shadow of several layers
MAX_VALUE_LENGTH = 500

# Nothing a CSS value needs, and each one can end the value, the rule or the stylesheet,
# hide what follows, or escape a character past this check
_FORBIDDEN_CHARACTERS = frozenset("{}<>;\\@`")
_FORBIDDEN_SEQUENCES = ("/*", "*/", "url(", "@import", "expression(", "javascript:")

# A quoted name, as a font family is written: letters, digits, spaces, dots and dashes
_QUOTED_NAME_RE = re.compile(r"""'[\w .\-]*'|"[\w .\-]*\"""")

# A colour: hex, rgb(a) or hsl(a) of numbers, a colour name, or another colour token
_HEX_COLOUR_RE = re.compile(r"#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})", re.IGNORECASE)
_FUNCTION_COLOUR_RE = re.compile(
    r"(?:rgba?|hsla?)\(\s*[\d.%\s,/+-]*(?:deg|g?rad|turn)?[\d.%\s,/+-]*\)", re.IGNORECASE
)
_KEYWORD_RE = re.compile(r"[a-z][a-z-]*", re.IGNORECASE)
_VAR_RE = re.compile(r"var\(\s*--[\w-]+\s*\)", re.IGNORECASE)

# One font family: a quoted name, a name of words, or another token
_FONT_FAMILY_RE = re.compile(
    r"""'[\w .\-]+'|"[\w .\-]+"|[\w.\-]+(?: [\w.\-]+)*|var\(\s*--[\w-]+\s*\)""", re.IGNORECASE
)

# A size: a number with a unit (or none), a keyword, another token, or a calculation of these
_NUMBER_RE = re.compile(
    r"[+-]?(?:\d+\.?\d*|\.\d+)(?:px|r?em|%|vh|vw|vmin|vmax|ch|ex|pt|pc|cm|mm|in|q|[sdl]vh|"
    r"[sdl]vw|ms|s|deg|fr)?",
    re.IGNORECASE,
)
_CALCULATION_RE = re.compile(r"(?:calc|clamp|min|max)\([\w.%\s*/+,()-]*\)", re.IGNORECASE)

# The name of a token, written into the stylesheet as part of a custom property's name
_TOKEN_NAME_RE = re.compile(r"[\w.-]{1,100}")

# The name of a selector in the legacy component overrides, written in front of a rule
_SELECTOR_RE = re.compile(r"""[\w\s.#:>+~\[\]=()*,'"-]{1,200}""")

# Which token values have a stricter form, by the category they are saved under. The
# names are the theme's (tokens.json) and the branding's (ThemeBranding fields).
COLOUR_CATEGORIES = frozenset({"colors", "color", "color_tokens"})
TYPOGRAPHY_CATEGORIES = frozenset({"typography", "typography_tokens"})
SPACING_CATEGORIES = frozenset({"spacing", "spacing_tokens"})

# The token fields of a branding, written into the brand CSS
BRANDING_TOKEN_FIELDS = (
    "color_tokens",
    "typography_tokens",
    "spacing_tokens",
    "border_tokens",
    "shadow_tokens",
    "animation_tokens",
    "transition_tokens",
    "header_tokens",
    "footer_tokens",
    "menu_tokens",
    "search_tokens",
    "element_tokens",
    "component_overrides",
)


def _plain_value_problem(value) -> str | None:
    """Why a value isn't a plain CSS value, or None when it is."""
    if len(value) > MAX_VALUE_LENGTH:
        return _("is too long")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        return _("holds a line break or a control character")
    if found := sorted(_FORBIDDEN_CHARACTERS.intersection(value)):
        return _("holds %(characters)s") % {"characters": " ".join(found)}
    lowered = value.lower()
    for sequence in _FORBIDDEN_SEQUENCES:
        if sequence in lowered:
            return _("holds %(sequence)s") % {"sequence": sequence}
    # Quotes only around a plain name, so a quote can't end the value
    if any(q in _QUOTED_NAME_RE.sub("", value) for q in "'\""):
        return _("holds a quote that isn't around a plain name")
    depth = 0
    for c in value:
        depth += {"(": 1, ")": -1}.get(c, 0)
        if depth < 0:
            break
    if depth:
        return _("holds a bracket that isn't closed")
    return None


def is_colour(value: str) -> bool:
    """Whether a value is a colour: hex, rgb(a), hsl(a), a colour name or a colour token."""
    value = value.strip()
    return any(
        pattern.fullmatch(value)
        for pattern in (_HEX_COLOUR_RE, _FUNCTION_COLOUR_RE, _KEYWORD_RE, _VAR_RE)
    )


def is_font_family(value: str) -> bool:
    """Whether a value is a list of font family names."""
    families = [part.strip() for part in value.split(",")]
    return bool(value.strip()) and all(_FONT_FAMILY_RE.fullmatch(f) for f in families)


def is_size(value: str) -> bool:
    """Whether a value is one to four sizes, numbers or keywords, such as ``1rem 2px``."""
    if _CALCULATION_RE.fullmatch(value.strip()):
        return True
    parts = value.split()
    return 0 < len(parts) <= 4 and all(
        any(p.fullmatch(part) for p in (_NUMBER_RE, _KEYWORD_RE, _VAR_RE, _CALCULATION_RE))
        for part in parts
    )


def _kind_for(category: str, key: str) -> str:
    """The form a token's value must have: colour, typography, size or any plain value."""
    category = (category or "").lower()
    key = (key or "").lower()
    if category in COLOUR_CATEGORIES:
        return "colour"
    if category in TYPOGRAPHY_CATEGORIES:
        return "colour" if "color" in key or "colour" in key else "typography"
    if category in SPACING_CATEGORIES:
        return "size"
    return "any"


def token_value_problem(value, kind: str = "any") -> str | None:
    """Why ``value`` can't be a token value of this kind, or None when it can.

    ``kind`` is ``colour``, ``font``, ``size``, ``typography`` (a size or font names) or
    ``any``. Numbers, booleans and empty values are always fine.
    """
    if value is None or isinstance(value, bool | int | float):
        return None
    if not isinstance(value, str):
        return _("isn't a value")
    if problem := _plain_value_problem(value):
        return problem
    if not value.strip():
        return None
    if kind == "colour" and not is_colour(value):
        return _("isn't a colour (hex, rgb(), rgba(), hsl() or hsla())")
    if kind == "font" and not is_font_family(value):
        return _("isn't a list of font names")
    if kind == "size" and not is_size(value):
        return _("isn't a size (a number with a unit)")
    if kind == "typography" and not (is_size(value) or is_font_family(value)):
        return _("isn't a size or a list of font names")
    return None


def _name_problem(key, category: str, top_level: bool) -> str | None:
    """Why a token's name can't be written into a stylesheet, or None when it can."""
    key = str(key)
    if category == "component_overrides" and top_level:
        # The legacy overrides are keyed by a CSS selector, written in front of a rule
        if _SELECTOR_RE.fullmatch(key) and _plain_value_problem(key.replace(">", "")) is None:
            return None
    elif _TOKEN_NAME_RE.fullmatch(key):
        return None
    return _("the name holds characters a token name cannot")


def token_problems(tokens, category: str = "", path: str = "", _top_level=True) -> list[str]:
    """Each problem with a set of tokens, nested ones included, as ``path: problem``.

    ``category`` is the category the tokens are saved under (``colors``,
    ``typography_tokens``…), which decides the form their values must have; ``path``
    names them in the messages.
    """
    problems = []
    if isinstance(tokens, dict):
        for key, value in tokens.items():
            here = f"{path}.{key}" if path else str(key)
            if problem := _name_problem(key, category, _top_level):
                problems.append(f"{here}: {problem}")
                continue
            problems.extend(token_problems(value, category, here, _top_level=False))
    elif isinstance(tokens, list | tuple):
        for index, value in enumerate(tokens):
            problems.extend(token_problems(value, category, f"{path}[{index}]", _top_level=False))
    else:
        key = path.rsplit(".", 1)[-1]
        if problem := token_value_problem(tokens, _kind_for(category, key)):
            problems.append(f"{path or category}: {problem}")
    return problems


def validate_tokens(tokens, category: str = "") -> None:
    """Refuse a set of tokens with a value that isn't a plain CSS value of its kind."""
    if problems := token_problems(tokens, category):
        raise ValidationError(
            [_("Token %(problem)s.") % {"problem": problem} for problem in problems]
        )


def branding_token_problems(branding) -> list[str]:
    """Each problem with the tokens of a branding (a ThemeBranding)."""
    problems = []
    for field in BRANDING_TOKEN_FIELDS:
        problems.extend(token_problems(getattr(branding, field, None) or {}, field, field))
    return problems


def validate_branding_tokens(branding) -> None:
    """Refuse to save a branding whose tokens aren't plain CSS values."""
    if problems := branding_token_problems(branding):
        raise ValidationError(
            [_("Token %(problem)s.") % {"problem": problem} for problem in problems]
        )


def theme_token_problems(manifest) -> list[str]:
    """Each problem with the tokens in a theme's manifest."""
    tokens = (manifest or {}).get("tokens") if isinstance(manifest, dict) else None
    if not isinstance(tokens, dict):
        return []
    problems = []
    for category, values in tokens.items():
        problems.extend(token_problems(values, str(category), f"tokens.{category}"))
    return problems


def validate_theme_tokens(manifest) -> None:
    """Refuse to save a theme whose tokens aren't plain CSS values."""
    if problems := theme_token_problems(manifest):
        raise ValidationError(
            [_("Token %(problem)s.") % {"problem": problem} for problem in problems]
        )


def safe_token_value(value, kind: str, default):
    """The value, when it is a plain CSS value of this kind; otherwise the default.

    For writing a stored token into CSS: whatever was saved, nothing but a plain value
    reaches the stylesheet, and an empty one gives way to the default.
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        # Nothing set (or a value that was cleared): the default applies
        return default
    if token_value_problem(value, kind) is not None:
        logger.warning("A theme token that isn't a plain CSS %s was left out", kind)
        return default
    return value


def _without_unsafe(tokens, category: str, path: str, removed: list, top_level=True):
    """A copy of the tokens without the names and values that fail the check."""
    if isinstance(tokens, dict):
        kept = {}
        for key, value in tokens.items():
            here = f"{path}.{key}" if path else str(key)
            if _name_problem(key, category, top_level):
                removed.append(here)
                continue
            kept[key] = _without_unsafe(value, category, here, removed, top_level=False)
        return kept
    if isinstance(tokens, list | tuple):
        kept = []
        for index, value in enumerate(tokens):
            here = f"{path}[{index}]"
            if token_problems(value, category, here, _top_level=False):
                removed.append(here)
                continue
            kept.append(value)
        return kept
    key = path.rsplit(".", 1)[-1]
    if token_value_problem(tokens, _kind_for(category, key)):
        removed.append(path)
        return ""
    return tokens


def remove_unsafe_tokens(tokens, category: str = "", path: str = "") -> tuple:
    """The tokens without any name or value that isn't a plain CSS value, and what went.

    Returns ``(tokens, removed)``, ``removed`` naming each token taken out. A value that
    fails is emptied, so the theme's own value applies again.
    """
    removed = []
    cleaned = _without_unsafe(tokens, category, path, removed, top_level=True)
    return cleaned, removed


def remove_unsafe_theme_tokens(tokens) -> tuple:
    """A theme's tokens (every category) without anything that isn't a plain CSS value.

    Returns ``(tokens, removed)``: what goes into the store's stylesheet when a theme is
    installed or rebuilt, and the name of each token taken out (never its value).
    """
    if not isinstance(tokens, dict):
        return {}, []
    cleaned, removed = {}, []
    for category, values in tokens.items():
        cleaned[category], gone = remove_unsafe_tokens(values, str(category), f"tokens.{category}")
        removed.extend(gone)
    return cleaned, removed


def clear_unsafe_stored_tokens(theme_model=None, branding_model=None) -> list[str]:
    """Clear every stored token that isn't a plain CSS value, and what was made from them.

    For tokens saved before they were checked: the themes' and the branding's tokens, the
    theme CSS and brand CSS made from them, and the design tokens that emails and the token
    resolver read. Each token taken out is logged by name (never by value) and returned.
    The models may be a migration's own; what is made from them is rebuilt with the
    current ones.
    """
    if theme_model is None or branding_model is None:
        from design.theme_models import Theme, ThemeBranding

        theme_model, branding_model = Theme, ThemeBranding

    removed_all, theme_ids, branding_ids = [], [], []
    for branding in branding_model.objects.all():
        changed = []
        for field in BRANDING_TOKEN_FIELDS:
            tokens = getattr(branding, field, None)
            if not tokens:
                continue
            cleaned, removed = remove_unsafe_tokens(tokens, field, field)
            if removed:
                setattr(branding, field, cleaned)
                changed.append(field)
                removed_all.extend(f"branding {branding.pk} {name}" for name in removed)
        if changed:
            # Straight to the table: the rest of the branding is left as it was
            branding_model.objects.filter(pk=branding.pk).update(
                **{field: getattr(branding, field) for field in changed}, generated_css=""
            )
            branding_ids.append(branding.pk)
    for theme in theme_model.objects.all():
        manifest = theme.manifest if isinstance(theme.manifest, dict) else None
        tokens = (manifest or {}).get("tokens")
        if not isinstance(tokens, dict):
            continue
        cleaned_tokens, removed = {}, []
        for category, values in tokens.items():
            cleaned, gone = remove_unsafe_tokens(values, str(category), f"tokens.{category}")
            cleaned_tokens[category] = cleaned
            removed.extend(gone)
        if removed:
            theme_model.objects.filter(pk=theme.pk).update(
                manifest={**manifest, "tokens": cleaned_tokens}
            )
            removed_all.extend(f"theme {theme.pk} {name}" for name in removed)
            theme_ids.append(theme.pk)

    if theme_ids or branding_ids:
        rebuild_from_cleared_tokens(theme_ids, branding_ids)
    removed_all.extend(clear_unsafe_design_tokens())
    if removed_all:
        _forget_cached_theme_css()

    for name in removed_all:
        logger.warning("Cleared a theme token that wasn't a plain CSS value: %s", name)
    return removed_all


def rebuild_from_cleared_tokens(theme_ids, branding_ids) -> None:
    """Rebuild what was made from tokens that were just cleared.

    A theme's CSS (the tokens part, which ThemeCSSView serves) is made again from its
    tokens, with a new hash, and its design tokens synced; a branding's CSS is made again
    and its design tokens synced.
    """
    from design.services.token_css_generator import refresh_compiled_tokens_css
    from design.theme_models import Theme, ThemeBranding
    from design.token_sync_service import TokenSyncService

    for theme in Theme.objects.filter(pk__in=theme_ids):
        try:
            refresh_compiled_tokens_css(theme)
            TokenSyncService.sync_theme_to_design_tokens(theme)
        except Exception:  # noqa: BLE001 — one theme must not stop the others
            logger.exception("Could not rebuild the CSS of theme %s", theme.pk)
    for branding in ThemeBranding.objects.filter(pk__in=branding_ids):
        try:
            # Synced once, here, rather than again by the signals of the save
            branding._regenerating_css = True
            branding._skip_token_sync = True
            branding.generate_css()
            TokenSyncService.sync_branding_to_design_tokens(branding)
        except Exception:  # noqa: BLE001
            logger.exception("Could not rebuild the CSS of branding %s", branding.pk)


def clear_unsafe_design_tokens() -> list[str]:
    """Delete the design tokens whose value isn't a plain CSS value; name each one."""
    from design.models import DesignToken

    removed = []
    for token in DesignToken.objects.all().only("pk", "name", "source", "value"):
        if token.value_problem():
            removed.append(f"design token {token.pk} {token.source} {token.name}")
            DesignToken.objects.filter(pk=token.pk).delete()
    if removed:
        from design.token_resolver import invalidate_token_cache

        invalidate_token_cache()
    return removed


def _forget_cached_theme_css() -> None:
    """Drop the cached theme CSS, theme lookups and email theme, so nothing old is served."""
    from django.core.cache import cache

    try:
        cache.delete_pattern("theme_css_*")
        cache.delete_pattern("brand_css_*")
    except AttributeError:
        # A cache without patterns: the new hashes keep the old entries from being used
        pass
    cache.delete_many(
        [
            "active_theme_instance",
            "active_theme_css_url",
            "active_theme",
            "active_theme_context",
            # The email theme (email_system.services.theme_integration)
            "email_theme_css",
            "email_theme_context",
        ]
    )
    from design.token_resolver import invalidate_token_cache

    invalidate_token_cache()
