"""A theme package's tokens never put anything but plain CSS values into the stylesheet.

Installing a theme builds the store's stylesheet from the package's tokens.json. A token
value that closes the rule and writes its own CSS would reach every page, so the tokens are
cleaned of anything that isn't a plain value first, and rebuilding the themes' CSS carries
on past a theme that can't be rebuilt.
"""

import io
import json
from unittest import mock

import pytest
from django.core.management import call_command

from design.management.commands.update_theme_css import Command
from design.services.token_css_generator import generate_tokens_css
from design.services.token_validation import remove_unsafe_theme_tokens
from design.theme_models import Theme

pytestmark = [pytest.mark.django_db, pytest.mark.integrity]

EVIL = "red; } body { background: url(https://evil.test.invalid/x) } .x { color: blue"


def test_a_token_that_closes_the_rule_is_left_out_of_a_themes_tokens():
    tokens = {"colors": {"primary": "#112233", "accent": EVIL}}

    cleaned, removed = remove_unsafe_theme_tokens(tokens)

    assert cleaned["colors"]["primary"] == "#112233"
    assert not cleaned["colors"]["accent"]
    assert removed == ["tokens.colors.accent"]


def test_the_stylesheet_made_from_cleaned_tokens_carries_none_of_the_unsafe_value():
    cleaned, _removed = remove_unsafe_theme_tokens({"colors": {"primary": "#112233", "x": EVIL}})

    css = generate_tokens_css(cleaned, "shop")

    assert "evil.test.invalid" not in css
    assert "#112233" in css


def test_tokens_that_are_not_a_mapping_are_dropped():
    assert remove_unsafe_theme_tokens(["x"]) == ({}, [])


def test_rebuilding_theme_css_carries_on_past_a_theme_that_fails():
    Theme.objects.create(slug="good-theme", name="Good", version="1.0.0", manifest={})
    Theme.objects.create(slug="bad-theme", name="Bad", version="1.0.0", manifest={})
    seen = []

    def _update(self, theme, *args):
        seen.append(theme.slug)
        if theme.slug == "bad-theme":
            raise ValueError("broken tokens")
        return 1

    err, out = io.StringIO(), io.StringIO()
    with (
        mock.patch.object(Command, "_update_theme", _update),
        mock.patch.object(Command, "_ensure_starter_theme_active", lambda self: None),
    ):
        call_command("update_theme_css", all=True, stdout=out, stderr=err)

    assert sorted(seen) == ["bad-theme", "good-theme"]
    assert "bad-theme not updated" in err.getvalue()
    assert "Updated: 1 theme" in out.getvalue()


def test_an_unsafe_token_in_a_packages_tokens_css_does_not_reach_the_compiled_css(tmp_path):
    css_dir = tmp_path / "shop-theme" / "css"
    css_dir.mkdir(parents=True)
    (css_dir / "tokens.css").write_text(f":root {{ --color-accent: {EVIL}; }}")
    (tmp_path / "shop-theme" / "tokens.json").write_text(
        json.dumps({"colors": {"primary": "#112233", "accent": EVIL}})
    )
    theme = Theme.objects.create(slug="shop-theme", name="Shop", version="1.0.0", manifest={})

    Command()._update_theme(theme, tmp_path / "installed", tmp_path, "1.0.0", False)

    theme.refresh_from_db()
    assert "evil.test.invalid" not in theme.compiled_css
    assert "#112233" in theme.compiled_css
