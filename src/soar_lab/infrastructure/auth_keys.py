"""Asymmetric JWT signing keys (A1.4) — RSA-2048 with kid + JWKS.

HS256 shares one secret between signer and every verifier: any leak lets
the holder mint tokens. RS256 splits that trust — the API signs with a
private key that never leaves the container, while consumers verify with
the public JWKS document.

The keypair is persisted under ``runtime/secrets/`` (gitignored) so
issued tokens survive restarts; deleting the file + recreating the
container performs a full key rotation (all outstanding tokens become
unverifiable — the desired rotation semantic).
"""

from __future__ import annotations

import base64
import hashlib
import os
import stat
from pathlib import Path
from typing import Any

from soar_lab.config.logging import get_logger

logger = get_logger(__name__)

DEFAULT_KEY_PATH = "runtime/secrets/jwt-rsa.pem"
DEFAULT_KEY_SIZE = 2048


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


class RSAKeyManager:
    """Owns the RSA signing keypair and exposes JWKS material."""

    def __init__(self, key_path: str | None = None) -> None:
        self._path = Path(key_path or os.environ.get("JWT_RSA_KEY_PATH") or DEFAULT_KEY_PATH)
        self._key = None
        self._load_or_create()

    def _load_or_create(self) -> None:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa

        if self._path.exists():
            self._key = serialization.load_pem_private_key(self._path.read_bytes(), password=None)
            logger.info("jwt rsa key loaded from %s", self._path)
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._key = rsa.generate_private_key(public_exponent=65537, key_size=DEFAULT_KEY_SIZE)
        pem = self._key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        self._path.write_bytes(pem)
        try:
            self._path.chmod(stat.S_IRUSR | stat.S_IWUSR)  # 0600
        except OSError:
            pass  # Windows/POSIX variance — dir is gitignored regardless
        logger.warning("jwt rsa keypair GENERATED at %s (first boot or rotation)", self._path)

    @property
    def key(self):
        """The loaded RSA private key object (``SigningKeyProvider.key``)."""
        return self._key

    @property
    def kid(self) -> str:
        """Key id: SHA-256 thumbprint of the DER public key (RFC7638-lite)."""
        from cryptography.hazmat.primitives import serialization

        der = self._key.public_key().public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        return hashlib.sha256(der).hexdigest()[:16]

    def signing_key_pem(self) -> bytes:
        from cryptography.hazmat.primitives import serialization

        return self._key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

    def verifying_key_pem(self) -> bytes:
        from cryptography.hazmat.primitives import serialization

        return self._key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

    def jwks(self) -> dict[str, Any]:
        """Public JWK Set — safe to publish; contains no private material."""
        pub = self._key.public_key().public_numbers()
        n = pub.n.to_bytes((pub.n.bit_length() + 7) // 8, "big")
        e = pub.e.to_bytes((pub.e.bit_length() + 7) // 8, "big")
        return {
            "keys": [
                {
                    "kty": "RSA",
                    "use": "sig",
                    "alg": "RS256",
                    "kid": self.kid,
                    "n": _b64url(n),
                    "e": _b64url(e),
                }
            ]
        }
