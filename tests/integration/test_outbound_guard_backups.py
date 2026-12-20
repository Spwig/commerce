"""
Remote backup destinations never reach the store's own network.

Staff set an S3-compatible endpoint or an SFTP host. SFTP connects to the
address the outbound guard checked (paramiko is handed that socket); the S3
client is checked but looks the name up again itself. Both run here against
the fake network in tests/outbound_net.py, with SFTP's own socket recorded too.
"""

import ipaddress
import socket

import pytest

from tests.outbound_net import (
    PUBLIC_A,
    FakeNetwork,
    LocalServers,
    install,
    make_tls_material,
)

pytestmark = [pytest.mark.django_db]

METADATA = "169.254.169.254"
# Private container networks, where the test database and cache live.
_CONTAINER_NETWORK = ipaddress.ip_network("172.16.0.0/12")


@pytest.fixture(scope="module")
def local_servers(tmp_path_factory):
    ca_path, cert_path, key_path = make_tls_material(tmp_path_factory.mktemp("tls"))
    servers = LocalServers(cert_path, key_path)
    servers.ca_path = ca_path
    yield servers
    servers.close()


@pytest.fixture
def net(local_servers, monkeypatch):
    local_servers.site.reset()
    network = FakeNetwork(local_servers)
    install(network, monkeypatch, local_servers.ca_path)
    return network


@pytest.fixture
def sftp_dials(net, monkeypatch):
    """Record the TCP connections the SFTP provider opens itself, and open none for real.

    A dial to the public test address gets one end of a local socket pair whose
    other end is closed at once, so paramiko fails reading the SSH banner
    without anything leaving this machine. Every other dial is refused.
    """
    dialled = []
    peers = []

    def create_connection(address, *args, **kwargs):
        dialled.append((address[0], address[1]))
        if address[0] != PUBLIC_A:
            raise ConnectionRefusedError(f"test network: nothing at {address[0]}")
        ours, theirs = socket.socketpair()
        theirs.close()
        peers.append(ours)
        return ours

    real_connect = socket.socket.connect

    def connect(sock, address):
        # Any other connection (paramiko resolving the name itself, say) is
        # recorded and refused. Only the test database and cache, on the
        # container network, are let through.
        host = address[0] if isinstance(address, tuple) else str(address)
        try:
            container_network = ipaddress.ip_address(host.split("%")[0]) in _CONTAINER_NETWORK
        except ValueError:
            container_network = False
        if not container_network:
            dialled.append((host, address[1] if isinstance(address, tuple) else None))
            raise ConnectionRefusedError(f"test network: nothing at {host}")
        return real_connect(sock, address)

    monkeypatch.setattr(socket, "create_connection", create_connection)
    monkeypatch.setattr(socket.socket, "connect", connect)
    yield dialled
    for sock in peers:
        sock.close()


def _sftp(hostname, port=22):
    from management.storage_providers.sftp_provider import SFTPStorageProvider

    return SFTPStorageProvider(
        credentials={"hostname": hostname, "port": port, "username": "u", "password": "p"},
        settings={"remote_directory": "/backups/"},
    )


def _s3(endpoint_url):
    from management.storage_providers.s3_provider import S3StorageProvider

    return S3StorageProvider(
        credentials={"access_key_id": "key", "secret_access_key": "secret"},
        settings={"bucket": "backups", "endpoint_url": endpoint_url, "region": "us-east-1"},
    )


# ---------------------------------------------------------------------------
# SFTP
# ---------------------------------------------------------------------------


def test_an_sftp_backup_is_dialled_only_at_the_address_checked_for_its_host(net, sftp_dials):
    from management.storage_providers.base import GENERIC_CONNECTION_FAILURE

    # Public when checked; loopback to any later lookup of the name.
    net.add("nas.example", PUBLIC_A, "127.0.0.1")

    result = _sftp("nas.example").test_connection()

    assert sftp_dials == [(PUBLIC_A, 22)]
    assert net.lookups == [("check", "nas.example")]
    # What the far end said (here: nothing) is not shown to staff.
    assert result.success is False
    assert result.message == GENERIC_CONNECTION_FAILURE


@pytest.mark.parametrize("allow_private", [False, True], ids=["default", "private-allowed"])
@pytest.mark.parametrize(
    "host",
    [
        pytest.param(METADATA, id="metadata"),
        pytest.param("2852039166", id="metadata-decimal"),
        pytest.param("0xa9.0xfe.0xa9.0xfe", id="metadata-hex"),
        pytest.param("::ffff:169.254.169.254", id="metadata-ipv4-mapped"),
        pytest.param("fd00:ec2::254", id="aws-ipv6-metadata"),
        pytest.param("100.100.100.200", id="alibaba-metadata"),
        pytest.param("fe80::1", id="ipv6-link-local"),
        pytest.param("metadata.example", id="name-to-metadata"),
    ],
)
def test_an_sftp_backup_never_reaches_a_metadata_address(
    host, allow_private, settings, net, sftp_dials
):
    from management.storage_providers.base import ADDRESS_NOT_ALLOWED

    settings.SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS = allow_private
    net.add("metadata.example", METADATA)

    result = _sftp(host).test_connection()

    assert result.message == ADDRESS_NOT_ALLOWED
    assert sftp_dials == []


def test_an_sftp_backup_on_the_lan_is_dialled_only_with_the_setting(settings, net, sftp_dials):
    from management.storage_providers.base import ADDRESS_NOT_ALLOWED

    net.add("nas.example", "10.0.0.5")

    settings.SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS = False
    refused = _sftp("nas.example").test_connection()
    assert refused.message == ADDRESS_NOT_ALLOWED
    assert sftp_dials == []

    settings.SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS = True
    _sftp("nas.example").test_connection()
    assert sftp_dials == [("10.0.0.5", 22)]


@pytest.mark.parametrize("port", [0, 65536, -1])
def test_an_sftp_backup_with_an_impossible_port_is_not_dialled(port, net, sftp_dials):
    net.add("nas.example", PUBLIC_A)

    result = _sftp("nas.example", port=port).test_connection()

    assert result.success is False
    assert sftp_dials == []


# ---------------------------------------------------------------------------
# S3-compatible endpoints
# ---------------------------------------------------------------------------


def test_an_s3_endpoint_on_the_lan_is_used_only_with_the_setting(settings, net):
    from management.storage_providers.base import ADDRESS_NOT_ALLOWED

    net.add("minio.example", "10.0.0.5")

    settings.SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS = False
    assert _s3("http://minio.example:9000").test_connection().message == ADDRESS_NOT_ALLOWED
    assert net.dialled == []

    settings.SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS = True
    result = _s3("http://minio.example:9000").test_connection()
    assert result.success is False  # nothing listens in the test network
    assert set(net.dialled) == {("10.0.0.5", 9000)}


@pytest.mark.parametrize("allow_private", [False, True], ids=["default", "private-allowed"])
def test_an_s3_endpoint_on_a_metadata_address_is_never_contacted(allow_private, settings, net):
    from management.storage_providers.base import ADDRESS_NOT_ALLOWED

    settings.SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS = allow_private

    for endpoint in (f"http://{METADATA}", "http://[fd00:ec2::254]", "http://2852039166"):
        assert _s3(endpoint).test_connection().message == ADDRESS_NOT_ALLOWED

    assert net.dialled == []


@pytest.mark.xfail(
    strict=True,
    reason="Known gap, by design for now: the S3 endpoint is checked but not pinned, because "
    "the S3 client looks the name up again itself. A name that answers a public address to "
    "the check and 127.0.0.1 a moment later is dialled at 127.0.0.1.",
)
def test_an_s3_endpoint_whose_name_rebinds_after_the_check_is_never_dialled_at_loopback(net):
    net.rebinding("minio.example", check=PUBLIC_A, connect="127.0.0.1")

    _s3("http://minio.example:9000").test_connection()

    assert "127.0.0.1" not in net.hosts_dialled()
