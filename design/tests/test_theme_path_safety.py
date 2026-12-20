"""A theme version names a folder: it can never lead outside the theme.

Activation used to take any version string and point the theme's ``current``
link at ``<theme>/<version>``, so ``../../../../backups`` linked the backups into
the static folder, and the link stayed even though activation then failed. Static
file collection (which follows links) published what it pointed to at the next
start. Theme packages also became static files as they were, HTML included.
"""

import io
import os
import zipfile

import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.contrib.messages.storage.cookie import CookieStorage
from django.test import RequestFactory, override_settings

from design import theme_version_manager as tvm
from design.theme_version_manager import ThemeVersionManager

TRAVERSALS = ["../../../../../backups", "../other-theme/1.0.0", "/etc", "1.0.0/../../x", ""]


@pytest.fixture
def themes(tmp_path, monkeypatch):
    """A themes folder with one theme (1.0.0 and 1.1.0, current -> 1.0.0) and a private folder."""
    static = tmp_path / "components_data" / "static" / "design" / "themes"
    theme = static / "shop-theme"
    for version in ("1.0.0", "1.1.0"):
        (theme / version / "theme" / "css").mkdir(parents=True)
        (theme / version / "theme" / "manifest.json").write_text("{}")
    (theme / "current").symlink_to("1.0.0")
    private = tmp_path / "backups"
    private.mkdir()
    (private / "store.sql").write_text("secret")
    monkeypatch.setattr(tvm, "THEMES_STATIC", static)
    monkeypatch.setattr(tvm, "REGISTRY_FILE", tmp_path / "registries" / "themes.json")
    return theme


@pytest.mark.parametrize("version", TRAVERSALS)
def test_activation_refuses_a_version_that_is_not_a_theme_version(themes, version):
    result = ThemeVersionManager.activate_theme_version(
        "shop-theme", version, update_active_theme=False
    )

    assert result["success"] is False
    assert os.readlink(themes / "current") == "1.0.0"
    assert not (themes / "current.tmp").is_symlink()


def test_activation_refuses_a_version_folder_that_is_a_link_outside(themes, tmp_path):
    (themes / "2.0.0").symlink_to(tmp_path / "backups")

    result = ThemeVersionManager.activate_theme_version(
        "shop-theme", "2.0.0", update_active_theme=False
    )

    assert result["success"] is False
    assert os.readlink(themes / "current") == "1.0.0"


def test_a_failed_activation_puts_the_previous_link_back(themes, monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(ThemeVersionManager, "save_registry", staticmethod(fail))
    tvm.REGISTRY_FILE.parent.mkdir(parents=True)
    tvm.REGISTRY_FILE.write_text('{"version": "1.0", "themes": {"shop-theme": {}}}')

    result = ThemeVersionManager.activate_theme_version(
        "shop-theme", "1.1.0", update_active_theme=False
    )

    assert result["success"] is False
    assert os.readlink(themes / "current") == "1.0.0"


def test_activation_still_flips_to_a_real_version(themes):
    result = ThemeVersionManager.activate_theme_version(
        "shop-theme", "1.1.0", update_active_theme=False
    )

    assert result["success"] is True, result
    assert os.readlink(themes / "current") == "1.1.0"


@pytest.mark.parametrize("version", ["../../../../../backups", "1.0.0/.."])
def test_rollback_refuses_a_version_that_is_not_a_theme_version(themes, version):
    result = ThemeVersionManager.rollback_theme("shop-theme", version)

    assert result["success"] is False
    assert os.readlink(themes / "current") == "1.0.0"


@pytest.mark.django_db
def test_uninstall_refuses_a_version_outside_the_theme(themes, tmp_path):
    result = ThemeVersionManager.uninstall_theme("shop-theme", "../../../../../backups")

    assert result["success"] is False
    assert (tmp_path / "backups" / "store.sql").exists()


@pytest.mark.django_db
@pytest.mark.parametrize("view_name,field", [("activate", "version"), ("rollback", "to_version")])
def test_theme_views_answer_400_to_a_path_as_version(themes, view_name, field):
    from design import unified_theme_views

    view = getattr(unified_theme_views, f"{view_name}_theme_ajax")
    request = RequestFactory().post("/", {field: "../../../../../backups"})
    request.user = get_user_model().objects.create_superuser("owner", "owner@test.invalid", "x")
    request._messages = CookieStorage(request)

    response = view(request, slug="shop-theme")

    assert response.status_code == 400
    assert os.readlink(themes / "current") == "1.0.0"


def test_links_leading_outside_a_theme_are_removed_at_start(themes, tmp_path):
    (themes / "current").unlink()
    (themes / "current").symlink_to("../../../../../backups")
    (themes / "current.tmp").symlink_to(tmp_path / "backups")

    removed = tvm.remove_escaping_theme_links()

    assert sorted(removed) == ["shop-theme/current", "shop-theme/current.tmp"]
    assert not (themes / "current").is_symlink()
    assert (tmp_path / "backups" / "store.sql").exists()


def test_links_inside_a_theme_are_kept_at_start(themes):
    (themes / "1.1.0-link").symlink_to(themes / "1.1.0")

    assert tvm.remove_escaping_theme_links() == []
    assert os.readlink(themes / "current") == "1.0.0"


def test_files_a_theme_may_not_publish_are_removed_at_start(themes, tmp_path):
    files = themes / "1.0.0" / "theme"
    (files / "css" / "theme.css").write_text("body{}")
    (files / "page.html").write_text("<script>alert(1)</script>")
    (files / "icons").mkdir()
    (files / "icons" / "logo.svg").write_text("<svg onload=alert(1)/>")
    (files / "css" / "linked.css").symlink_to(tmp_path / "backups" / "store.sql")
    (files / "linked-folder").symlink_to(tmp_path / "backups")

    removed = tvm.remove_unexpected_theme_files()

    assert sorted(removed) == [
        "shop-theme/1.0.0/theme/css/linked.css",
        "shop-theme/1.0.0/theme/icons/logo.svg",
        "shop-theme/1.0.0/theme/linked-folder",
        "shop-theme/1.0.0/theme/page.html",
    ]
    assert (files / "css" / "theme.css").exists()
    assert (files / "manifest.json").exists()
    assert (tmp_path / "backups" / "store.sql").exists()


def test_the_start_up_check_never_follows_a_linked_theme_folder(themes, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / "1.0.0" / "theme").mkdir(parents=True)
    (elsewhere / "1.0.0" / "theme" / "keep.html").write_text("not a theme")
    (elsewhere / "system-link").symlink_to("/")
    (themes.parent / "swapped").symlink_to(elsewhere)

    assert tvm.remove_escaping_theme_links() == []
    assert tvm.remove_unexpected_theme_files() == []
    assert (elsewhere / "system-link").is_symlink()
    assert (elsewhere / "1.0.0" / "theme" / "keep.html").exists()


def test_the_start_up_check_stops_at_a_linked_folder_above_the_themes(tmp_path, monkeypatch):
    real = tmp_path / "real-design"
    (real / "themes" / "shop-theme").mkdir(parents=True)
    (real / "themes" / "shop-theme" / "current").symlink_to("/")
    static = tmp_path / "components_data" / "static"
    static.mkdir(parents=True)
    (static / "design").symlink_to(real)
    monkeypatch.setattr(tvm, "THEMES_STATIC", static / "design" / "themes")

    assert tvm.remove_escaping_theme_links() == []
    assert (real / "themes" / "shop-theme" / "current").is_symlink()


def test_static_collection_skips_links_that_lead_outside_components_data(themes, tmp_path):
    from component_updates.finders import ComponentStaticFinder

    (themes / "1.0.0" / "theme" / "css" / "theme.css").write_text("body{}")
    (themes / "evil").symlink_to("../../../../../backups")

    with override_settings(BASE_DIR=tmp_path):
        finder = ComponentStaticFinder()
        listed = {path for path, _storage in finder.list([])}
        found = finder.find("design/themes/shop-theme/evil/store.sql")

    assert "design/themes/shop-theme/current/theme/css/theme.css" in listed
    assert not [path for path in listed if path.endswith("store.sql")]
    assert found == ""


def _zip(members):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    buffer.seek(0)
    return zipfile.ZipFile(buffer)


@pytest.mark.parametrize("name", ["../evil.css", "/abs.css", "theme/../../x.css", "C:/x.css"])
def test_a_theme_package_with_a_path_outside_its_folder_is_refused(name):
    with pytest.raises(tvm.InvalidThemePackage):
        tvm.theme_package_members(_zip({"theme/css/theme.css": "body{}", name: "x"}))


def test_a_theme_package_keeps_only_theme_file_types():
    archive = _zip(
        {
            "theme/css/theme.css": "body{}",
            "theme/tokens.json": "{}",
            "theme/js/theme.js": "",
            "theme/preview.webp": "x",
            "theme/page.html": "<script>alert(1)</script>",
            "theme/logo.svg": "<svg onload=alert(1)/>",
            "theme/run.py": "",
        }
    )

    kept = sorted(info.filename for info in tvm.theme_package_members(archive))

    assert kept == [
        "theme/css/theme.css",
        "theme/js/theme.js",
        "theme/preview.webp",
        "theme/tokens.json",
    ]


def test_installing_a_theme_version_leaves_out_other_file_types(themes, tmp_path):
    package = tmp_path / "package"
    (package / "theme" / "css").mkdir(parents=True)
    (package / "theme" / "css" / "theme.css").write_text("body{}")
    (package / "theme" / "index.html").write_text("<script>alert(1)</script>")

    result = ThemeVersionManager.install_theme_version("shop-theme", "2.0.0", package)

    assert result["success"] is True, result
    installed = themes / "2.0.0" / "theme"
    assert (installed / "css" / "theme.css").exists()
    assert not (installed / "index.html").exists()


@pytest.mark.django_db
@pytest.mark.parametrize("superuser,read_only", [(False, True), (True, False)])
def test_only_a_superuser_can_replace_a_theme_package(superuser, read_only):
    from design.admin import ThemeAdmin
    from design.theme_models import Theme

    request = RequestFactory().get("/")
    request.user = get_user_model()(is_staff=True, is_superuser=superuser, is_active=True)

    readonly = ThemeAdmin(Theme, AdminSite()).get_readonly_fields(request, obj=None)

    assert ("package_file" in readonly) is read_only
