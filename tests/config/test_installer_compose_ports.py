"""Behind a host proxy the container's nginx is only reachable from the server itself.

In sidecar and subpath mode the container's nginx trusts X-Forwarded-For from private
networks, so a port published on every interface would let anyone who can reach it claim
any visitor address. Standalone serves the internet directly and keeps publishing openly.
"""

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

CONFIG_SH = Path(__file__).resolve().parents[2] / "deploy/scripts/lib/config.sh"
RUN = r"""
log_info() { :; }; log_ok() { :; }; log_warn() { :; }; log_error() { :; }
print_simple_box() { :; }
source "$1"
INSTALL_DIR="$2"; INSTALL_MODE="$3"; SUBPATH="$4"; DOMAIN=shop.example.com
write_docker_compose >/dev/null
cat "$INSTALL_DIR/docker-compose.yml"
"""


def _nginx_ports(tmp_path, mode, subpath=""):
    if not CONFIG_SH.exists():
        pytest.skip("the installer is not part of this checkout")
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("bash is not installed")
    result = subprocess.run(
        [bash, "-c", RUN, "run", str(CONFIG_SH), str(tmp_path), mode, subpath],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return yaml.safe_load(result.stdout)["services"]["nginx"]["ports"]


@pytest.mark.parametrize(
    "mode,subpath", [("sidecar", ""), ("standalone", "/shop")], ids=["sidecar", "subpath"]
)
def test_the_container_nginx_behind_a_host_proxy_is_published_on_the_server_only(
    tmp_path, mode, subpath
):
    ports = _nginx_ports(tmp_path, mode, subpath)

    assert ports and all(str(p).startswith("127.0.0.1:") for p in ports)


def test_standalone_nginx_is_still_published_for_the_internet(tmp_path):
    ports = _nginx_ports(tmp_path, "standalone")

    assert not any(str(p).startswith("127.0.0.1:") for p in ports)
