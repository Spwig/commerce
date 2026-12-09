"""
The compose files we ship must not open internal services or paid files to the network.

Docker publishes ports on every network interface, past most firewalls, and the services
behind them have no or default passwords in a source install.
"""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE_FILES = [
    "docker-compose.yml",
    "docker-compose.prod.yml",
    "deploy/bundle/docker-compose.yml",
]
# The web server and the app behind it are meant to be reached.
PUBLIC_SERVICES = {"nginx", "web", "shop"}


def _compose(name):
    path = ROOT / name
    if not path.exists():
        pytest.skip(f"{name} is not part of this checkout")
    return path.read_text()


@pytest.mark.parametrize("name", COMPOSE_FILES)
def test_internal_services_are_only_published_on_the_server_itself(name):
    services = yaml.safe_load(_compose(name))["services"]
    exposed = {
        f"{service}: {port}"
        for service, config in services.items()
        if service not in PUBLIC_SERVICES
        for port in config.get("ports", [])
        if not str(port).startswith(("127.0.0.1:", "${INTERNAL_BIND_ADDRESS:-127.0.0.1}:"))
    }
    assert not exposed


@pytest.mark.parametrize("name", [*COMPOSE_FILES, "deploy/scripts/lib/config.sh"])
def test_the_bucket_for_paid_downloads_is_never_public(name):
    public = re.findall(
        r"mc anonymous set (?:download|public|upload) \S+/digital-assets", _compose(name)
    )
    assert not public
