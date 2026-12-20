"""Activating a theme version changes everything together, or nothing.

Activation points the theme's ``current`` link at the version, records it in the
theme registry, and (from the admin) sets the Theme row's version and compiled CSS
and the store's active theme. A failure late in that sequence used to put the link
back but leave the database and registry on the new version, so the store served
one version's CSS with the other's files. A failure to clear the caches afterwards
is not a reason to undo anything.
"""

import json
import os

import pytest

from design import theme_version_manager as tvm
from design.models import GlobalDesignSettings
from design.theme_models import Theme
from design.theme_version_manager import ThemeVersionManager

pytestmark = pytest.mark.django_db

REGISTRY = {
    "version": "1.0",
    "themes": {"shop-theme": {"current_version": "1.0.0", "available_versions": ["1.0.0"]}},
}


def _theme(slug, version, css):
    # A package name and a checksum, so saving the row neither reads nor extracts it.
    return Theme.objects.create(
        name=slug,
        slug=slug,
        version=version,
        engine_min_version="1.0.0",
        author="Spwig",
        package_file=f"themes/packages/{slug}.zip",
        package_checksum="0" * 64,
        extracted_path="extracted",
        compiled_css=css,
    )


@pytest.fixture
def store(tmp_path, monkeypatch):
    """shop-theme at 1.0.0 (1.1.0 installed too) while other-theme is the active theme."""
    static = tmp_path / "components_data" / "static" / "design" / "themes"
    theme_dir = static / "shop-theme"
    for version in ("1.0.0", "1.1.0"):
        (theme_dir / version / "theme" / "css").mkdir(parents=True)
    (theme_dir / "current").symlink_to("1.0.0")
    registry_file = tmp_path / "registries" / "themes.json"
    registry_file.parent.mkdir()
    registry_file.write_text(json.dumps(REGISTRY))
    monkeypatch.setattr(tvm, "THEMES_STATIC", static)
    monkeypatch.setattr(tvm, "REGISTRY_FILE", registry_file)

    shop = _theme("shop-theme", "1.0.0", "/* shop 1.0.0 */")
    other = _theme("other-theme", "2.0.0", "/* other */")
    design_settings = GlobalDesignSettings.get_settings()
    design_settings.active_theme = other
    design_settings.save()

    def extract_theme(self):
        """Stand-in for unpacking the package: rebuild the CSS of self.version."""
        Theme.objects.filter(pk=self.pk).update(compiled_css=f"/* shop {self.version} */")
        return True

    monkeypatch.setattr(Theme, "extract_theme", extract_theme)
    return {"dir": theme_dir, "registry": registry_file, "shop": shop, "other": other}


def _assert_nothing_changed(store):
    shop = Theme.objects.get(pk=store["shop"].pk)
    assert os.readlink(store["dir"] / "current") == "1.0.0"
    assert not (store["dir"] / "current.tmp").is_symlink()
    assert json.loads(store["registry"].read_text()) == REGISTRY
    assert shop.version == "1.0.0"
    assert shop.compiled_css == "/* shop 1.0.0 */"
    assert GlobalDesignSettings.get_settings().active_theme_id == store["other"].pk


def _fail(*args, **kwargs):
    raise RuntimeError("injected failure")


def test_a_full_activation_changes_everything_together(store):
    result = ThemeVersionManager.activate_theme_version("shop-theme", "1.1.0")

    assert result["success"] is True, result
    shop = Theme.objects.get(pk=store["shop"].pk)
    assert os.readlink(store["dir"] / "current") == "1.1.0"
    registry = json.loads(store["registry"].read_text())
    assert registry["themes"]["shop-theme"]["current_version"] == "1.1.0"
    assert (shop.version, shop.compiled_css) == ("1.1.0", "/* shop 1.1.0 */")
    assert GlobalDesignSettings.get_settings().active_theme_id == shop.pk


def test_a_registry_that_cannot_be_saved_undoes_the_activation(store, monkeypatch):
    monkeypatch.setattr(ThemeVersionManager, "save_registry", staticmethod(_fail))

    assert ThemeVersionManager.activate_theme_version("shop-theme", "1.1.0")["success"] is False
    _assert_nothing_changed(store)


def test_a_theme_row_that_cannot_be_saved_undoes_the_activation(store, monkeypatch):
    real_save = Theme.save

    def save(self, *args, **kwargs):
        if kwargs.get("update_fields") == ["version"]:
            raise RuntimeError("injected failure")
        return real_save(self, *args, **kwargs)

    monkeypatch.setattr(Theme, "save", save)

    assert ThemeVersionManager.activate_theme_version("shop-theme", "1.1.0")["success"] is False
    _assert_nothing_changed(store)


def test_an_active_theme_that_cannot_be_saved_undoes_the_activation(store, monkeypatch):
    monkeypatch.setattr(GlobalDesignSettings, "save", _fail)

    assert ThemeVersionManager.activate_theme_version("shop-theme", "1.1.0")["success"] is False
    _assert_nothing_changed(store)


def test_css_that_cannot_be_built_undoes_the_activation(store, monkeypatch):
    def extract_theme(self):
        Theme.objects.filter(pk=self.pk).update(compiled_css="/* half written */")
        return False

    monkeypatch.setattr(Theme, "extract_theme", extract_theme)

    assert ThemeVersionManager.activate_theme_version("shop-theme", "1.1.0")["success"] is False
    _assert_nothing_changed(store)


def test_a_crash_while_building_the_css_undoes_the_activation(store, monkeypatch):
    def extract_theme(self):
        Theme.objects.filter(pk=self.pk).update(compiled_css="/* half written */")
        raise RuntimeError("injected failure")

    monkeypatch.setattr(Theme, "extract_theme", extract_theme)

    assert ThemeVersionManager.activate_theme_version("shop-theme", "1.1.0")["success"] is False
    _assert_nothing_changed(store)


def test_a_link_that_cannot_be_confirmed_undoes_the_activation(store, monkeypatch):
    monkeypatch.setattr(tvm, "_verify_current_link", _fail)

    assert ThemeVersionManager.activate_theme_version("shop-theme", "1.1.0")["success"] is False
    _assert_nothing_changed(store)


def test_a_cache_that_cannot_be_cleared_does_not_undo_the_activation(store, monkeypatch):
    class UnreachableCache:
        delete = delete_pattern = staticmethod(_fail)

    # Only the activation's own clean-up fails; the rest of the store's cache works.
    monkeypatch.setattr(tvm, "cache", UnreachableCache())

    result = ThemeVersionManager.activate_theme_version("shop-theme", "1.1.0")

    assert result["success"] is True, result
    assert os.readlink(store["dir"] / "current") == "1.1.0"
    assert Theme.objects.get(pk=store["shop"].pk).version == "1.1.0"
