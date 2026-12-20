"""Branding edits reach the design tokens, and cleared tokens leave everything made from them.

Saving a branding copies its tokens to the design tokens that emails and the token
resolver read. A hover shadow used to be taken for a colour there, so once colours were
checked the whole copy was undone, silently, while the save reported success, and emails
kept the old branding. Now a token's kind goes by what it is, a value is checked by where
it came from, and a copy that fails is reported to whoever saved.

Clearing tokens saved before values were checked used to leave the theme's served CSS and
the design tokens as they were. Now both are rebuilt, with a new hash, and caches dropped.
"""

import json
import logging

import pytest
from django.urls import reverse

from design.models import DesignToken
from design.services.token_css_generator import generate_tokens_css
from design.services.token_validation import clear_unsafe_stored_tokens
from design.theme_models import Theme, ThemeBranding
from design.token_sync_service import TokenSyncService

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work", "site_settings"),
]

UNSAFE = "#000;} a{background:url(https://evil.test.invalid/x)} b{x:y"
HOVER_SHADOW = "0 10px 15px -3px rgba(0, 0, 0, 0.1)"


@pytest.fixture
def design_staff(staff_with_role):
    return staff_with_role("designer", {"design": "full"})


@pytest.fixture
def branding():
    return ThemeBranding.objects.create(color_tokens={"primary": "#123456"})


def _save(client, branding, tokens):
    return client.post(
        reverse("design:branding_save", args=[branding.pk]),
        json.dumps(tokens),
        content_type="application/json",
    )


# --- Branding edits reach the design tokens ---


def test_a_hover_shadow_edit_reaches_the_design_tokens(signed_in, design_staff, branding):
    response = _save(
        signed_in(design_staff),
        branding,
        {
            "colors": {"primary": "#0f172a"},
            "elements": {
                "card": {
                    "shadow-hover": HOVER_SHADOW,
                    "radius-hover": "1rem",
                    "font-size-hover": "1.1rem",
                }
            },
        },
    )

    assert response.status_code == 200
    assert "warning" not in response.json()
    shadow = DesignToken.objects.get(name="theme-element-card-shadow-hover", source="brand_builder")
    assert (shadow.value, shadow.token_type) == (HOVER_SHADOW, "shadow")
    assert DesignToken.objects.get(name="theme-color-primary", source="brand_builder").value == (
        "#0f172a"
    ), "the rest of the edit is not undone"


@pytest.mark.parametrize(
    ("key", "token_type"),
    [
        ("shadow-hover", "shadow"),
        ("size-hover", "spacing"),
        ("font-size-hover", "font"),
        ("radius-hover", "border"),
        ("transition-hover", "animation"),
        ("bg-hover", "color"),
        ("border-color", "color"),
        ("primary-hover", "color"),
        ("text-light", "color"),
    ],
)
def test_a_token_kind_goes_by_what_it_is_not_its_state(key, token_type):
    assert TokenSyncService._infer_token_type(key, "elements") == token_type


def test_a_failed_token_copy_is_reported_to_whoever_saved(
    signed_in, design_staff, branding, monkeypatch, caplog
):
    def broken(cls, branding):
        raise RuntimeError("database went away")

    monkeypatch.setattr(TokenSyncService, "sync_branding_to_design_tokens", classmethod(broken))

    with caplog.at_level(logging.ERROR, logger="design.signals"):
        response = _save(signed_in(design_staff), branding, {"colors": {"primary": "#0f172a"}})

    assert response.status_code == 200
    assert "could not be applied to your emails" in response.json()["warning"]
    assert "Failed to sync branding tokens" in caplog.text


def test_a_token_left_out_of_the_copy_is_named_and_the_rest_still_copied(
    signed_in, design_staff, branding, monkeypatch, caplog
):
    original = DesignToken.value_problem

    def refuse_shadows(self):
        return "is refused here" if "shadow" in (self.name or "") else original(self)

    monkeypatch.setattr(DesignToken, "value_problem", refuse_shadows)

    with caplog.at_level(logging.ERROR, logger="design.token_sync_service"):
        response = _save(
            signed_in(design_staff),
            branding,
            {
                "colors": {"primary": "#0f172a"},
                "elements": {"card": {"shadow-hover": HOVER_SHADOW}},
            },
        )

    assert "theme-element-card-shadow-hover" in response.json()["warning"]
    assert "theme-element-card-shadow-hover" in caplog.text
    assert not DesignToken.objects.filter(name="theme-element-card-shadow-hover").exists()
    assert DesignToken.objects.get(name="theme-color-primary").value == "#0f172a"


# --- Cleared tokens leave the theme CSS and the design tokens ---


@pytest.fixture
def unsafe_theme():
    """A theme installed before values were checked, its CSS and design tokens made from it."""
    tokens = {"colors": {"primary": UNSAFE, "secondary": "#abcdef"}}
    compiled = "\n\n".join(
        [
            "/* reset.css */\nhtml { margin: 0; }",
            f"/* tokens.css (auto-generated) */\n{generate_tokens_css(tokens, 'old-theme')}",
            "/* components.css */\n.card { color: var(--theme-color-primary); }",
        ]
    )
    [theme] = Theme.objects.bulk_create(
        [
            Theme(
                name="Old theme",
                slug="old-theme",
                version="1.0.0",
                author="Someone",
                manifest={"tokens": tokens},
                compiled_css=compiled,
                css_hash="0ld0ld00",
            )
        ]
    )
    TokenSyncService.sync_theme_to_design_tokens(theme)
    return theme


def _served_css(client, theme):
    response = client.get(reverse("design:theme_css", args=[theme.slug]))
    assert response.status_code == 200
    return response.content.decode()


def test_clearing_unsafe_theme_tokens_also_clears_the_served_theme_css(client, unsafe_theme):
    assert "evil.test.invalid" in _served_css(client, unsafe_theme), "cached as it was"

    removed = clear_unsafe_stored_tokens()

    unsafe_theme.refresh_from_db()
    served = _served_css(client, unsafe_theme)
    assert f"theme {unsafe_theme.pk} tokens.colors.primary" in removed
    assert "evil.test.invalid" not in served
    assert "--theme-color-secondary: #abcdef;" in served
    assert ".card { color: var(--theme-color-primary); }" in served, "the rest is kept"
    assert unsafe_theme.css_hash != "0ld0ld00"


def test_clearing_unsafe_theme_tokens_also_clears_the_design_tokens(unsafe_theme):
    assert DesignToken.objects.filter(value__contains="evil.test.invalid").exists()

    clear_unsafe_stored_tokens()

    assert not DesignToken.objects.filter(value__contains="evil.test.invalid").exists()
    assert not DesignToken.objects.filter(name="theme-color-primary", theme=unsafe_theme).exists()
    assert DesignToken.objects.get(name="theme-color-secondary", theme=unsafe_theme).value == (
        "#abcdef"
    )


def test_an_unsafe_design_token_on_its_own_is_cleared(caplog):
    DesignToken.objects.bulk_create(
        [DesignToken(name="shadow-evil", token_type="shadow", value=UNSAFE, source="system")]
    )

    with caplog.at_level(logging.WARNING, logger="design.services.token_validation"):
        removed = clear_unsafe_stored_tokens()

    assert not DesignToken.objects.filter(name="shadow-evil").exists()
    assert any("shadow-evil" in name for name in removed)
    assert "evil.test.invalid" not in caplog.text
