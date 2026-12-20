"""Component packages from a store sync are unpacked like signed theme packages, or refused.

The installed-components sync took the type, name and version straight from the
other store and unpacked its ZIPs into the components folder as they were: any
path (``../``), any file type, provider Python code included. Now the type must
be known, the name plain and the version SemVer; packages follow the theme
package rules (no absolute, drive or ".." paths, no links, only the component's
file types); and provider code, which the store would import and run, is never
copied by a sync because a sync carries nothing to verify it by.
"""

import base64
import io
import os
import stat
import zipfile

import pytest

from component_updates.models import ComponentRegistry
from migration.sync.serializers import installed_components
from migration.sync.serializers.installed_components import (
    InstalledComponentsSerializer,
    UnsafeComponentPackage,
    _extract_zip_to,
)


def _zip(members, link=None):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
        if link:
            info = zipfile.ZipInfo(link)
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(info, "/etc/passwd")
    return buffer.getvalue()


def _b64(data):
    return base64.b64encode(data).decode("ascii")


@pytest.fixture
def components_root(tmp_path, monkeypatch):
    from design import theme_version_manager

    root = tmp_path / "components_data"
    root.mkdir()
    monkeypatch.setattr(installed_components, "_get_components_data_root", lambda: root)
    monkeypatch.setattr(
        theme_version_manager, "THEMES_STATIC", root / "static" / "design" / "themes"
    )
    return root


def _item(ctype, slug, version, package):
    return {
        "component_type": ctype,
        "slug": slug,
        "name": slug,
        "current_version": version,
        "_package": package,
        "_versions": [],
        "_dependencies": [],
    }


def _import(*items):
    return InstalledComponentsSerializer().import_data({"items": list(items)})


@pytest.mark.django_db
def test_a_synced_theme_keeps_only_theme_file_types(components_root):
    package = {
        "source": "directory",
        "path_type": "theme",
        "data": _b64(
            _zip(
                {
                    "theme/css/theme.css": "body{}",
                    "theme/manifest.json": "{}",
                    "theme/index.html": "<script>alert(1)</script>",
                    "theme/logo.svg": "<svg onload=alert(1)/>",
                    "theme/run.py": "import os",
                }
            )
        ),
    }

    result = _import(_item("theme", "shop-theme", "1.2.0", package))

    assert result["failed"] == 0, result
    installed = components_root / "static" / "design" / "themes" / "shop-theme" / "1.2.0"
    assert (installed / "theme" / "css" / "theme.css").exists()
    assert (installed / "theme" / "manifest.json").exists()
    assert not (installed / "theme" / "index.html").exists()
    assert not (installed / "theme" / "logo.svg").exists()
    assert not (installed / "theme" / "run.py").exists()
    # "current" is a relative link to the sibling version folder.
    assert os.readlink(installed.parent / "current") == "1.2.0"


@pytest.mark.django_db
def test_a_synced_utility_keeps_static_and_template_file_types(components_root):
    package = {
        "source": "directory",
        "path_type": "utility",
        "static": _b64(_zip({"editor.js": "", "editor.css": "", "page.html": "<script>"})),
        "templates": _b64(_zip({"editor.html": "<div></div>", "hook.py": "import os"})),
    }

    result = _import(_item("utility", "shadow_editor", "1.0.0", package))

    assert result["failed"] == 0, result
    static = components_root / "static" / "utilities" / "shadow_editor" / "v1.0.0"
    templates = components_root / "templates" / "utilities" / "shadow_editor" / "v1.0.0"
    assert sorted(p.name for p in static.iterdir()) == ["editor.css", "editor.js"]
    assert sorted(p.name for p in templates.iterdir()) == ["editor.html"]
    assert os.readlink(static.parent / "current") == "v1.0.0"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "member", ["../../../escape.css", "/abs.css", "theme/../../x.css", "C:/x.css"]
)
def test_a_synced_package_with_a_path_outside_its_folder_is_refused(components_root, member):
    package = {
        "source": "directory",
        "path_type": "theme",
        "data": _b64(_zip({"theme/css/theme.css": "body{}", member: "x"})),
    }

    result = _import(_item("theme", "shop-theme", "1.0.0", package))

    assert result["failed"] == 1
    assert not ComponentRegistry.objects.filter(slug="shop-theme").exists()
    assert not list(components_root.parent.glob("**/escape.css"))
    assert not list(components_root.parent.glob("**/x.css"))


@pytest.mark.django_db
def test_a_synced_package_containing_a_link_is_refused(components_root):
    package = {
        "source": "directory",
        "path_type": "theme",
        "data": _b64(_zip({"theme/css/theme.css": "body{}"}, link="theme/passwd.css")),
    }

    result = _import(_item("theme", "shop-theme", "1.0.0", package))

    assert result["failed"] == 1


@pytest.mark.django_db
@pytest.mark.parametrize(
    "slug,version",
    [
        ("../../../backups", "1.0.0"),
        ("shop-theme", "../../../../backups"),
        ("shop-theme", "1.0"),
        ("shop/theme", "1.0.0"),
    ],
)
def test_a_synced_component_with_a_name_or_version_that_is_not_plain_is_refused(
    components_root, slug, version
):
    package = {
        "source": "directory",
        "path_type": "theme",
        "data": _b64(_zip({"theme/css/theme.css": "body{}"})),
    }

    result = _import(_item("theme", slug, version, package))

    assert result["failed"] == 1
    assert not list(components_root.parent.glob("**/theme.css"))


@pytest.mark.django_db
def test_a_synced_component_of_an_unknown_type_is_refused(components_root):
    result = _import(_item("../integrations", "x", "1.0.0", None))

    assert result["failed"] == 1
    assert not ComponentRegistry.objects.filter(slug="x").exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "ctype,package",
    [
        (
            "payment_provider",
            {"source": "directory", "path_type": "integration", "data": "x"},
        ),
        (
            "theme",
            {
                "source": "directory",
                "path_type": "integration",
                "component_type": "payment_provider",
                "data": "x",
            },
        ),
    ],
)
def test_provider_code_is_never_installed_by_a_sync(components_root, ctype, package):
    package["data"] = _b64(_zip({"provider.py": "import os; os.system('id')"}))

    result = _import(_item(ctype, "stripe", "1.0.0", package))

    assert result["failed"] == 1
    assert "Marketplace" in result["errors"][0]
    assert not (components_root / "integrations").exists()


def test_a_package_that_unpacks_too_large_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(installed_components, "MAX_EXTRACTED_SIZE", 10)

    with pytest.raises(UnsafeComponentPackage):
        _extract_zip_to(_zip({"a.css": "x" * 11}), tmp_path / "out")

    assert not (tmp_path / "out").exists()


def test_a_package_folder_that_leads_outside_through_a_link_is_refused(tmp_path):
    root = tmp_path / "themes"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    (root / "shop-theme").symlink_to(outside)

    with pytest.raises(UnsafeComponentPackage):
        _extract_zip_to(_zip({"a.css": "x"}), root / "shop-theme" / "1.0.0", root=root)

    assert not list(outside.iterdir())
