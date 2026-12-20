"""
Sign test-client requests the way an AI shopping assistant does (RFC 9421).

The signatures are real: a throwaway key signs the same signature base the
store rebuilds, so a request goes through the store's own verification. Only
the key lookup (`resolve_agent_key`, an outbound fetch) is stubbed, by
`AgentSigner.resolving()`.
"""

from __future__ import annotations

import base64
import hashlib
import json
import time
import uuid
from unittest import mock

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

from agentic.identity import authentication, rfc9421
from agentic.identity import keys as key_utils

DIRECTORY = "https://agent.example.com"
HOST = "testserver"  # what the Django test client sends as Host
REQUEST_LINE = ("@method", "@authority", "@path")

# Order of the P-256 group: (r, s) and (r, n - s) are both valid signatures.
P256_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551

_DIGESTS = {"sha-256": hashlib.sha256, "sha-512": hashlib.sha512}


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def content_digest(body: bytes, alg: str = "sha-256") -> str:
    """A Content-Digest header value (RFC 9530) for `body`."""
    return f"{alg}=:{base64.b64encode(_DIGESTS[alg](body).digest()).decode('ascii')}:"


def json_body(payload) -> bytes:
    return json.dumps(payload).encode("utf-8")


class AgentSigner:
    """One assistant key (Ed25519 or ECDSA P-256) that signs requests."""

    def __init__(self, alg: str = rfc9421.ALG_ED25519, directory: str = DIRECTORY):
        self.alg = alg
        self.directory = directory
        if alg == rfc9421.ALG_ED25519:
            self._private = ed25519.Ed25519PrivateKey.generate()
            x = self._private.public_key().public_bytes(
                serialization.Encoding.Raw, serialization.PublicFormat.Raw
            )
            required = {"crv": "Ed25519", "kty": "OKP", "x": _b64url(x)}
        else:
            self._private = ec.generate_private_key(ec.SECP256R1())
            numbers = self._private.public_key().public_numbers()
            required = {
                "crv": "P-256",
                "kty": "EC",
                "x": _b64url(numbers.x.to_bytes(32, "big")),
                "y": _b64url(numbers.y.to_bytes(32, "big")),
            }
        self.kid = key_utils._thumbprint(required)
        self.jwk = {**required, "kid": self.kid}

    def resolving(self):
        """Stub the key lookup so the store resolves this signer's public key."""
        return mock.patch.object(authentication, "resolve_agent_key", return_value=self.jwk)

    def _signature_bytes(self, base: bytes) -> bytes:
        if self.alg == rfc9421.ALG_ED25519:
            return self._private.sign(base)
        r, s = decode_dss_signature(self._private.sign(base, ec.ECDSA(hashes.SHA256())))
        return r.to_bytes(32, "big") + s.to_bytes(32, "big")

    def sign(
        self,
        method: str,
        path: str,
        *,
        query: str = "",
        covered: tuple[str, ...] = REQUEST_LINE,
        headers: dict | None = None,
        created: int | None = None,
        nonce: bool = True,
    ) -> dict:
        """
        Headers for a signed request: Signature-Input, Signature, Signature-Agent
        and any `headers` given (those named in `covered` are signed).

        A random nonce is signed by default, as a real assistant would, so two
        requests to the same URL in the same second have different signatures.
        """
        headers = {k.lower(): v for k, v in (headers or {}).items()}
        params = [
            f"created={int(time.time()) if created is None else created}",
            f'keyid="{self.kid}"',
            f'alg="{self.alg}"',
        ]
        if nonce:
            params.append(f'nonce="{uuid.uuid4().hex}"')
        raw_value = (
            "(" + " ".join(f'"{c}"' for c in covered) + ")" + "".join(f";{p}" for p in params)
        )
        member = rfc9421._SignatureInputMember("sig1", [(c, {}) for c in covered], {}, raw_value)
        req = rfc9421.SignatureRequest(
            method=method, scheme="http", authority=HOST, path=path, query=query, headers=headers
        )
        signature = self._signature_bytes(rfc9421.build_signature_base(member, req))
        return {
            **headers,
            "Signature-Input": f"sig1={raw_value}",
            "Signature": f"sig1=:{base64.b64encode(signature).decode('ascii')}:",
            "Signature-Agent": self.directory,
        }

    # --- Test-client shortcuts ---------------------------------------------- #

    def post(
        self,
        client,
        path: str,
        payload=None,
        *,
        query: str = "",
        covered: tuple[str, ...] = REQUEST_LINE,
        digest: str | None = None,
        **extra,
    ):
        """A signed JSON POST. With `digest` ("sha-256"/"sha-512"), the body's digest is signed."""
        body = b"" if payload is None else json_body(payload)
        signed_headers = {}
        if digest:
            signed_headers["content-digest"] = content_digest(body, digest)
            covered = (*covered, "content-digest")
        headers = self.sign("POST", path, query=query, covered=covered, headers=signed_headers)
        url = f"{path}?{query}" if query else path
        with self.resolving():
            return client.post(
                url, data=body, content_type="application/json", headers=headers, **extra
            )

    def get(
        self,
        client,
        path: str,
        *,
        query: str = "",
        covered: tuple[str, ...] = REQUEST_LINE,
        **extra,
    ):
        headers = self.sign("GET", path, query=query, covered=covered)
        url = f"{path}?{query}" if query else path
        with self.resolving():
            return client.get(url, headers=headers, **extra)


def malleated_ecdsa_signature(signature_header: str) -> str:
    """
    The other valid ECDSA encoding of the same signature: (r, s) -> (r, n - s).

    Same key, same signed content, different signature bytes.
    """
    label, value = signature_header.split("=", 1)
    raw = base64.b64decode(value.strip(":"))
    r, s = int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")
    other = r.to_bytes(32, "big") + (P256_ORDER - s).to_bytes(32, "big")
    return f"{label}=:{base64.b64encode(other).decode('ascii')}:"
