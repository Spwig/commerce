"""
A fake network for tests of server-side fetches of user-supplied URLs.

It reproduces what an attacker controls when the store fetches a URL they
chose, and records what the store actually did:

- **Scripted DNS.** A named host can answer one address to the address check
  (any lookup made outside urllib3's connect step) and another to the connect
  step itself (urllib3's own lookup just before it opens the socket). That
  split is exactly what a DNS-rebinding attacker controls. Each check can also
  get a different answer, for redirect hops that are checked again.
- **A recording socket** for every connection urllib3 opens: the address and
  port actually dialled are kept in ``dialled``. A dial to one of the public
  test addresses is carried to a local test server; anything else (loopback,
  private, metadata, any other public address) is refused, so nothing leaves
  this machine whatever the code under test does.
- **Local HTTP and HTTPS servers** that answer per Host header, record each
  request and the TLS server name (SNI) the client sent, and can stream large
  bodies. The HTTPS certificate covers ``TLS_NAMES`` and is signed by a test
  CA that the tests trust through REQUESTS_CA_BUNDLE.
"""

from __future__ import annotations

import datetime
import errno
import socket
import ssl
import threading
import time
import types
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

# Two globally routable addresses the fake network carries to the local
# servers. Nothing ever connects to them for real: every dial goes through the
# recording socket, which refuses whatever it does not route.
PUBLIC_A = "93.184.216.34"
PUBLIC_B = "93.184.215.14"
PUBLIC_ADDRESSES = (PUBLIC_A, PUBLIC_B)

# Names the test server's certificate is valid for. Any other name gets a
# certificate that does not match it.
TLS_NAMES = (
    "hooks.example",
    "licences.example",
    "agent.example",
    "forms.example",
    "shop.example",
    "www.shop.example",
    "next.example",
    "cdn.example",
    "media.example",
    "sso.example",
    "idp.example",
    "collector.example",
    "translate.example",
    "geo.example",
    "rebind.example",
    "acme.myshopify.com",
)

# Domains that exist only in this fake network: never looked up for real.
_FAKE_SUFFIXES = (".example", ".test", ".invalid", ".myshopify.com")

_real_getaddrinfo = socket.getaddrinfo
_real_socket = socket.socket

MB = 1024 * 1024


def addrinfo(*addresses, port=0):
    """A getaddrinfo() result listing ``addresses`` as TCP endpoints."""
    infos = []
    for address in addresses:
        if ":" in address:
            infos.append(
                (socket.AF_INET6, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (address, port, 0, 0))
            )
        else:
            infos.append(
                (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (address, port))
            )
    return infos


def _name(host) -> str:
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    return str(host or "").lower().rstrip(".")


@dataclass
class Reply:
    """What a local test server answers to one request."""

    status: int = 200
    headers: dict = field(default_factory=dict)
    body: bytes = b"{}"
    # Stream this many bytes as the body instead of ``body``, without a
    # Content-Length (the body ends when the connection closes).
    stream_bytes: int = 0
    # Declare this Content-Length while streaming (a server announcing a large body).
    declared_length: int | None = None
    # Pause this long between streamed chunks (a server trickling its reply).
    chunk_delay: float = 0.0


def redirect(location, status=302):
    """A redirect reply to ``location``."""
    return Reply(status=status, headers={"Location": location}, body=b"")


class _Site:
    """Replies by host (and optionally path) and a record of what was asked."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.replies = {}
        self.requests = []
        self.sni = []
        self.tls_failures = 0
        self.bytes_sent = 0

    def reply_for(self, host, path):
        bare_path = path.split("?", 1)[0]
        for key in ((host, bare_path), host):
            if key in self.replies:
                reply = self.replies[key]
                return reply() if callable(reply) else reply
        return Reply()


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def _serve(self):
        site = self.server.site
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        host_header = self.headers.get("Host") or ""
        host = urlsplit(f"//{host_header}").hostname or ""
        site.requests.append(
            {
                "method": self.command,
                "path": self.path,
                "host": host_header,
                "headers": dict(self.headers),
                "body": body,
                "tls": self.server.tls,
            }
        )
        reply = site.reply_for(host, self.path)
        self.send_response(reply.status)
        for name, value in reply.headers.items():
            self.send_header(name, value)
        if reply.stream_bytes:
            if reply.declared_length is not None:
                self.send_header("Content-Length", str(reply.declared_length))
        else:
            self.send_header("Content-Length", str(len(reply.body)))
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            if reply.stream_bytes:
                chunk = b"x" * 65536
                while site.bytes_sent < reply.stream_bytes:
                    self.wfile.write(chunk)
                    site.bytes_sent += len(chunk)
                    if reply.chunk_delay:
                        time.sleep(reply.chunk_delay)
            else:
                self.wfile.write(reply.body)
                site.bytes_sent += len(reply.body)
        except (BrokenPipeError, ConnectionResetError, ssl.SSLError, OSError):
            # The client stopped reading and closed the connection.
            pass

    # http.server dispatches on these names.
    do_GET = do_POST = do_HEAD = do_PUT = do_PATCH = do_DELETE = _serve  # noqa: N815

    def log_message(self, *args):
        pass


class _HTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    tls = False

    def __init__(self, site):
        self.site = site
        super().__init__(("127.0.0.1", 0), _Handler)


class _HTTPSServer(_HTTPServer):
    tls = True

    def __init__(self, site, context):
        self.context = context
        super().__init__(site)

    def get_request(self):
        sock, address = self.socket.accept()
        sock.settimeout(10)
        wrapped = self.context.wrap_socket(sock, server_side=True, do_handshake_on_connect=False)
        return wrapped, address

    def finish_request(self, request, client_address):
        try:
            request.do_handshake()
        except (ssl.SSLError, OSError):
            # The client refused the certificate (or gave up): nothing was asked.
            self.site.tls_failures += 1
            return
        super().finish_request(request, client_address)


def make_tls_material(directory: Path, names=TLS_NAMES):
    """Write a test CA and a server certificate for ``names``; return (ca, cert, key) paths."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    now = datetime.datetime.now(datetime.UTC)
    ca_key = ec.generate_private_key(ec.SECP256R1())
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Outbound guard test CA")])
    ca_cert = (
        x509.CertificateBuilder()
        .subject_name(ca_name)
        .issuer_name(ca_name)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False
        )
        .sign(ca_key, hashes.SHA256())
    )
    key = ec.generate_private_key(ec.SECP256R1())
    cert = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, names[0])]))
        .issuer_name(ca_name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=30))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName(n) for n in names]), critical=False
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False
        )
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .sign(ca_key, hashes.SHA256())
    )
    ca_path, cert_path, key_path = (directory / n for n in ("ca.pem", "server.pem", "server.key"))
    ca_path.write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return ca_path, cert_path, key_path


class LocalServers:
    """An HTTP and an HTTPS server on the loopback address sharing one script."""

    def __init__(self, cert_path, key_path):
        self.site = _Site()
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert_path, key_path)
        context.sni_callback = self._record_sni
        self.http = _HTTPServer(self.site)
        self.https = _HTTPSServer(self.site, context)
        self._threads = [
            threading.Thread(target=server.serve_forever, daemon=True)
            for server in (self.http, self.https)
        ]
        for thread in self._threads:
            thread.start()

    def _record_sni(self, ssl_socket, server_name, context):
        self.site.sni.append(server_name)

    def close(self):
        for server in (self.http, self.https):
            server.shutdown()
            server.server_close()


class FakeNetwork:
    """Scripted DNS and a recording socket in front of the local servers; see the module docstring."""

    def __init__(self, servers: LocalServers):
        self.servers = servers
        self.site = servers.site
        self._names = {}
        self.dialled = []
        self.lookups = []
        self.bytes_received = 0
        self._routes = {}
        self._timeouts = set()
        for address in PUBLIC_ADDRESSES:
            self._routes[(address, 80)] = ("127.0.0.1", servers.http.server_port)
            self._routes[(address, 443)] = ("127.0.0.1", servers.https.server_port)

    # -- DNS ---------------------------------------------------------------

    def add(self, host, *check_answers, connect=None):
        """Script ``host``: successive address checks get ``check_answers`` (the last repeats).

        Each answer is an address or a tuple of addresses. ``connect`` is what
        urllib3's own lookup gets when it is about to open the socket;
        by default the last check answer.
        """
        answers = [a if isinstance(a, tuple) else (a,) for a in check_answers] or [(PUBLIC_A,)]
        at_connect = connect if connect is not None else answers[-1]
        self._names[_name(host)] = {
            "check": answers,
            "connect": at_connect if isinstance(at_connect, tuple) else (at_connect,),
        }

    def rebinding(self, host, *, check=PUBLIC_A, connect="127.0.0.1"):
        """Script ``host`` to pass every address check and point elsewhere at connect time."""
        self.add(host, check, connect=connect)

    def check_lookup(self, host, port=None, *args, **kwargs):
        name = _name(host)
        if name in self._names:
            self.lookups.append(("check", name))
            answers = self._names[name]["check"]
            answer = answers.pop(0) if len(answers) > 1 else answers[0]
            return addrinfo(*answer, port=port or 0)
        if name.endswith(_FAKE_SUFFIXES):
            raise socket.gaierror(socket.EAI_NONAME, "Name or service not known")
        return _real_getaddrinfo(host, port, *args, **kwargs)

    def connect_lookup(self, host, port=None, *args, **kwargs):
        name = _name(host)
        if name in self._names:
            self.lookups.append(("connect", name))
            return addrinfo(*self._names[name]["connect"], port=port or 0)
        if name.endswith(_FAKE_SUFFIXES):
            raise socket.gaierror(socket.EAI_NONAME, "Name or service not known")
        return _real_getaddrinfo(host, port, *args, **kwargs)

    # -- Sockets -----------------------------------------------------------

    def serve_at(self, address, port=80):
        """Carry dials to ``address:port`` (an internal address, say) to a local server.

        Port 443 goes to the HTTPS server, any other port to the HTTP one.
        """
        server = self.servers.https if port == 443 else self.servers.http
        self._routes[(address, port)] = ("127.0.0.1", server.server_port)

    def time_out_at(self, address, port):
        """Make a dial to ``address:port`` time out, as a host that never answers would."""
        self._timeouts.add((address, port))

    def route(self, host, port):
        return self._routes.get((host, port))

    def socket_class(self):
        net = self

        class RecordingSocket(_real_socket):
            def connect(self, address):
                host, port = address[0], address[1]
                net.dialled.append((host, port))
                if (host, port) in net._timeouts:
                    raise TimeoutError("timed out")
                target = net.route(host, port)
                if target is None:
                    raise ConnectionRefusedError(
                        errno.ECONNREFUSED, f"test network: nothing at {host}:{port}"
                    )
                return super().connect(target)

            def recv_into(self, buffer, nbytes=0, flags=0):
                count = super().recv_into(buffer, nbytes, flags)
                net.bytes_received += count
                return count

            def recv(self, bufsize, flags=0):
                data = super().recv(bufsize, flags)
                net.bytes_received += len(data)
                return data

        return RecordingSocket

    def socket_module(self):
        """A stand-in for the socket module urllib3 connects through."""
        shim = types.ModuleType("socket")
        shim.__dict__.update({k: v for k, v in vars(socket).items() if not k.startswith("__")})
        shim.getaddrinfo = self.connect_lookup
        shim.socket = self.socket_class()
        return shim

    # -- Assertions helpers -------------------------------------------------

    def hosts_dialled(self):
        """The addresses dialled, in order."""
        return [host for host, _port in self.dialled]

    def requests_to(self, host):
        """The requests the local servers received for ``host``."""
        return [r for r in self.site.requests if urlsplit(f"//{r['host']}").hostname == host]


def _counting_tls_reads(net: FakeNetwork):
    """An SSLSocket.recv_into that adds what a client reads from the test servers to ``net``."""
    real_recv_into = ssl.SSLSocket.recv_into
    ports = {net.servers.http.server_port, net.servers.https.server_port}

    def recv_into(self, buffer, nbytes=None, flags=0):
        count = real_recv_into(self, buffer, nbytes, flags)
        if not self.server_side:
            try:
                if self.getpeername()[1] in ports:
                    net.bytes_received += count
            except OSError:
                pass
        return count

    return recv_into


def install(net: FakeNetwork, monkeypatch, ca_path):
    """Put ``net`` in front of every lookup and every connection urllib3 makes."""
    import urllib3.util.connection

    monkeypatch.setattr(socket, "getaddrinfo", net.check_lookup)
    monkeypatch.setattr(urllib3.util.connection, "socket", net.socket_module())
    # TLS reads bypass the recording socket (the SSL socket replaces it).
    monkeypatch.setattr(ssl.SSLSocket, "recv_into", _counting_tls_reads(net))
    for variable in (
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "NO_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
        "no_proxy",
        "CURL_CA_BUNDLE",
    ):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("REQUESTS_CA_BUNDLE", str(ca_path))
