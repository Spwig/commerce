"""
The CI workflows make their own keys for each run and never write one into the file.

A key written into a workflow is public, and stores have been set up from copies of CI
settings. Settings refuse every key published in this repository with DEBUG off.
"""

from pathlib import Path

import pytest
import yaml

from core.secret_key import (
    OTHER_PUBLISHED_SECRET_KEYS,
    PUBLISHED_EMAIL_ENCRYPTION_KEYS,
    PUBLISHED_SECRET_KEY_MARKS,
    PUBLISHED_SECRET_KEYS,
)

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.y*ml"))
KEY_VARIABLES = {"SPWIG_SECRET_KEY", "DJANGO_SECRET_KEY", "SECRET_KEY", "EMAIL_ENCRYPTION_KEY"}
PUBLISHED = (
    *PUBLISHED_SECRET_KEYS,
    *OTHER_PUBLISHED_SECRET_KEYS,
    *PUBLISHED_EMAIL_ENCRYPTION_KEYS,
    *PUBLISHED_SECRET_KEY_MARKS,
)


def _env_blocks(node):
    """Every ``env:`` mapping in a workflow: at the top, in jobs, steps and services."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "env" and isinstance(value, dict):
                yield value
            yield from _env_blocks(value)
    elif isinstance(node, list):
        for item in node:
            yield from _env_blocks(item)


def test_there_are_workflows_to_check():
    assert any(path.name == "test.yml" for path in WORKFLOWS)


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: path.name)
@pytest.mark.parametrize("index", range(len(PUBLISHED)))
def test_no_workflow_contains_a_published_key(path, index):
    assert PUBLISHED[index] not in path.read_text()


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: path.name)
def test_no_workflow_writes_a_key_into_an_env_block(path):
    """Keys come from a step that makes them for the run, not from the file."""
    written = {
        variable: value
        for env in _env_blocks(yaml.safe_load(path.read_text()))
        for variable, value in env.items()
        if variable in KEY_VARIABLES and not str(value).strip().startswith("${{")
    }
    assert not written
