"""Nothing that is only for the people who build Spwig may get into the image."""

from pathlib import Path

import pytest

RULES = [
    line.strip()
    for line in (Path(__file__).parents[2] / ".dockerignore").read_text().splitlines()
    if line.strip() and not line.startswith("#")
]


@pytest.mark.parametrize("rule", ["internal_tools/", ".claude/", ".keys/", "docs/", "backups/"])
def test_private_folders_stay_out_of_the_image(rule):
    """The image is sent to every merchant."""
    assert rule in RULES
    assert not [other for other in RULES if other.startswith(f"!{rule}")]


def test_env_files_stay_out_of_the_image_in_every_folder():
    """Without "**/", Docker only looks in the root of the project."""
    assert {"**/.env", "**/.env.*"} <= set(RULES)
    assert [rule for rule in RULES if rule.startswith("!") and ".env" in rule] == [
        "!**/.env.example"
    ]
