"""A utility version names a folder: it can never lead outside the utility.

Utilities use the same ``current`` link scheme as themes, so they get the same
check: the version must be SemVer (with an optional "v") and stay in its folder.
"""

import os

import pytest

from component_updates import utility_version_manager as uvm
from component_updates.utility_version_manager import UtilityVersionManager


@pytest.fixture
def utilities(tmp_path, monkeypatch):
    static = tmp_path / "components_data" / "static" / "utilities"
    (static / "color_picker" / "v1.0.0").mkdir(parents=True)
    (static / "color_picker" / "v1.1.0").mkdir()
    (static / "color_picker" / "current").symlink_to("v1.0.0")
    (tmp_path / "backups").mkdir()
    monkeypatch.setattr(uvm, "UTILITIES_STATIC", static)
    monkeypatch.setattr(uvm, "UTILITIES_TEMPLATES", tmp_path / "components_data" / "templates")
    monkeypatch.setattr(uvm, "REGISTRY_FILE", tmp_path / "registries" / "utilities.json")
    monkeypatch.setattr(
        "component_updates.utility_discovery.invalidate_utility_cache", lambda: None
    )
    return static / "color_picker"


@pytest.mark.parametrize("version", ["../../../../../backups", "v1.0.0/..", "/etc", ""])
def test_activation_refuses_a_version_that_is_not_a_utility_version(utilities, version):
    result = UtilityVersionManager.activate_utility_version("color_picker", version)

    assert result["success"] is False
    assert os.readlink(utilities / "current") == "v1.0.0"


def test_activation_still_flips_to_a_real_version(utilities):
    result = UtilityVersionManager.activate_utility_version("color-picker", "v1.1.0")

    assert result["success"] is True, result
    assert os.readlink(utilities / "current") == "v1.1.0"


def test_uninstall_refuses_a_version_outside_the_utility(utilities, tmp_path):
    result = UtilityVersionManager.uninstall_utility("color_picker", "../../../../../backups")

    assert result["success"] is False
    assert (tmp_path / "backups").is_dir()
