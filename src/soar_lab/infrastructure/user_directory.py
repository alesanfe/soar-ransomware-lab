"""User directory (A1.1/A1.2/A1.3/A1.6) — Redis-backed identity store.

Replaces the single env-var credential pair with a real directory:
per-user UUID, role, status (active/disabled), PBKDF2-SHA256 password
hashes (NIST SP 800-132 — the stdlib KDF; bcrypt/argon2 are not in the
image), TOTP MFA material and active-session tracking.

When Redis is unavailable the directory reports ``None`` and the auth
service falls back to the documented env break-glass account — auth
never hard-fails on infrastructure loss, but every fallback is logged.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid
from typing import Any

import pyotp

from soar_lab.config.logging import get_logger

logger = get_logger(__name__)

# OWASP cheat-sheet floor for PBKDF2-HMAC-SHA256.
_PBKDF2_ITERATIONS = 310_000
_HASH_ALG = "pbkdf2-sha256"
_USER_PREFIX = "udir:user:"
_ID_PREFIX = "udir:id:"
_SEED_FLAG = "udir:seeded"
_SESS_PREFIX = "udir:sess:"
_TOTP_STEP_S = 30
_TOTP_DIGITS = 6
_MFA_PREFIX = "udir:mfa:"
_RC_PREFIX = "udir:rc:"


def hash_password(password: str, *, iterations: int = _PBKDF2_ITERATIONS) -> str:
    """PBKDF2-HMAC-SHA256 encoded ``alg$iter$salt$hash`` (all b64url)."""
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    def b64(b: bytes) -> str:
        return base64.urlsafe_b64encode(b).decode().rstrip("=")
    return f"{_HASH_ALG}${iterations}${b64(salt)}${b64(dk)}"


def verify_password(password: str, encoded: str) -> bool:
    """Constant-time verify against the ``alg$iter$salt$hash`` format."""
    try:
        alg, iters, salt_b64, hash_b64 = encoded.split("$")
        if alg != _HASH_ALG:
            return False
        def pad(s: str) -> str:
            return s + "=" * (-len(s) % 4)
        salt = base64.urlsafe_b64decode(pad(salt_b64))
        expected = base64.urlsafe_b64decode(pad(hash_b64))
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, int(iters))
        return hmac.compare_digest(dk, expected)
    except Exception:
        return False


# ---- RFC 6238 TOTP (pyotp — reference implementation) -----------------------


def totp_verify(secret_b32: str, code: str, *, window: int = 1) -> bool:
    """Verify a 6-digit TOTP within ±window timesteps (clock drift)."""
    code = (code or "").strip().replace(" ", "")
    if not code.isdigit():
        return False
    try:
        totp = pyotp.TOTP(secret_b32, digits=_TOTP_DIGITS, interval=_TOTP_STEP_S)
    except ValueError:
        # Malformed/short base32 secret — treat as verification failure.
        return False
    return totp.verify(code, valid_window=window)


def new_totp_secret() -> str:
    """160-bit base32 secret — meets pyotp's ≥112-bit minimum."""
    return pyotp.random_base32()


def totp_provisioning_uri(secret_b32: str, username: str, *, issuer: str = "SOAR") -> str:
    """Canonical ``otpauth://`` URI for authenticator enrollment.

    ``pyotp`` percent-encodes the account label — usernames containing
    spaces, ``@`` or ``&`` cannot corrupt the URI (unlike manual string
    interpolation).
    """
    return pyotp.TOTP(secret_b32, digits=_TOTP_DIGITS, interval=_TOTP_STEP_S).provisioning_uri(
        name=username, issuer_name=issuer
    )


class UserDirectory:
    """Redis-backed user records + sessions + MFA material."""

    def __init__(self, redis_client: Any) -> None:
        self._r = redis_client

    # -- records --------------------------------------------------------------

    def _key(self, username: str) -> str:
        return f"{_USER_PREFIX}{username.lower()}"

    def get(self, username: str) -> dict[str, Any] | None:
        try:
            raw = self._r.get(self._key(username))
            return json.loads(raw) if raw else None
        except Exception:
            logger.debug("user directory read failed", exc_info=True)
            return None

    def _put(self, rec: dict[str, Any]) -> None:
        rec["updated_at"] = time.time()
        self._r.set(self._key(rec["username"]), json.dumps(rec))
        self._r.set(f"{_ID_PREFIX}{rec['id']}", rec["username"])

    def list_users(self) -> list[dict[str, Any]]:
        out = []
        for key in self._r.scan_iter(f"{_USER_PREFIX}*"):
            raw = self._r.get(key)
            if raw:
                rec = json.loads(raw)
                rec.pop("pwd_hash", None)
                out.append(rec)
        return out

    # -- bootstrap / CRUD -----------------------------------------------------

    def bootstrap(self, username: str, password: str, role: str) -> bool:
        """Seed the first admin from env creds — runs exactly once."""
        try:
            if self._r.get(_SEED_FLAG):
                return False
        except Exception:
            return False
        self.create_user(username, password, role, actor="bootstrap")
        try:
            self._r.set(_SEED_FLAG, "1")
        except Exception:
            pass
        logger.warning("user directory seeded from env account '%s'", username)
        return True

    def create_user(
        self, username: str, password: str, role: str, *, actor: str = "admin"
    ) -> dict[str, Any]:
        username = username.strip().lower()
        if not username or len(password) < 8:
            raise ValueError("username required and password >= 8 chars")
        if self.get(username):
            raise ValueError(f"user '{username}' already exists")
        rec = {
            "id": str(uuid.uuid4()),
            "username": username,
            "role": role,
            "status": "active",
            "pwd_hash": hash_password(password),
            "pwd_changed_at": time.time(),
            "last_login": None,
            "mfa_enabled": False,
            "created_at": time.time(),
            "updated_at": time.time(),
            "created_by": actor,
        }
        self._put(rec)
        return {k: v for k, v in rec.items() if k != "pwd_hash"}

    def verify(self, username: str, password: str) -> dict[str, Any] | None:
        """Return the user record on success, None on any failure."""
        rec = self.get(username)
        if not rec or rec.get("status") != "active":
            return None
        if not verify_password(password, rec.get("pwd_hash", "")):
            return None
        return rec

    def set_status(self, username: str, status: str, *, actor: str) -> bool:
        rec = self.get(username)
        if not rec or status not in ("active", "disabled", "locked"):
            return False
        rec["status"] = status
        rec["status_by"] = actor
        self._put(rec)
        return True

    def change_password(self, username: str, new_password: str) -> bool:
        if len(new_password) < 8:
            return False
        rec = self.get(username)
        if not rec:
            return False
        rec["pwd_hash"] = hash_password(new_password)
        rec["pwd_changed_at"] = time.time()
        self._put(rec)
        return True

    def touch_login(self, username: str) -> None:
        rec = self.get(username)
        if rec:
            rec["last_login"] = time.time()
            self._put(rec)

    # -- MFA (A1.3) --------------------------------------------------------------

    def mfa_secret(self, username: str) -> str | None:
        try:
            raw = self._r.get(f"{_MFA_PREFIX}{username.lower()}")
            return raw.decode() if isinstance(raw, bytes) else raw
        except Exception:
            return None

    def mfa_enroll(self, username: str) -> tuple[str, list[str]]:
        """Generate a TOTP secret + 5 single-use recovery codes (shown once)."""
        username = username.lower()
        secret = new_totp_secret()
        codes = [secrets.token_hex(4) for _ in range(5)]
        self._r.set(f"{_MFA_PREFIX}{username}", secret)
        pipe = self._r.pipeline()
        for c in codes:
            pipe.set(f"{_RC_PREFIX}{username}:{hashlib.sha256(c.encode()).hexdigest()}", "1")
        pipe.execute()
        rec = self.get(username)
        if rec:
            rec["mfa_enabled"] = True
            self._put(rec)
        return secret, codes

    def mfa_disable(self, username: str) -> None:
        username = username.lower()
        self._r.delete(f"{_MFA_PREFIX}{username}")
        for key in list(self._r.scan_iter(f"{_RC_PREFIX}{username}:*")):
            self._r.delete(key)
        rec = self.get(username)
        if rec:
            rec["mfa_enabled"] = False
            self._put(rec)

    def mfa_verify(self, username: str, code: str) -> bool:
        """TOTP match or burn a single-use recovery code."""
        username = username.lower()
        secret = self.mfa_secret(username)
        if secret and totp_verify(secret, code):
            return True
        dig = hashlib.sha256((code or "").strip().encode()).hexdigest()
        key = f"{_RC_PREFIX}{username}:{dig}"
        try:
            if self._r.get(key):
                self._r.delete(key)  # recovery codes are single-use
                return True
        except Exception:
            pass
        return False

    # -- sessions (A1.6) ---------------------------------------------------------

    def session_track(self, username: str, jti: str, ttl_s: int, max_sessions: int = 5) -> None:
        """Register an active session; evict the oldest beyond the cap."""
        username = username.lower()
        now = time.time()
        self._r.set(f"{_SESS_PREFIX}{username}:{jti}", str(now), ex=ttl_s)
        keys = list(self._r.scan_iter(f"{_SESS_PREFIX}{username}:*"))
        if len(keys) > max_sessions:
            oldest = sorted(
                keys, key=lambda k: float(self._r.get(k) or 0)
            )[: len(keys) - max_sessions]
            for k in oldest:
                j = k.decode().rsplit(":", 1)[-1] if isinstance(k, bytes) else k.rsplit(":", 1)[-1]
                self._r.delete(k)
                self._r.set(f"udir:revoked:{j}", "evicted", ex=ttl_s)

    def session_revoke(self, username: str, jti: str, ttl_s: int) -> None:
        username = username.lower()
        self._r.delete(f"{_SESS_PREFIX}{username}:{jti}")
        self._r.set(f"udir:revoked:{jti}", "logout", ex=ttl_s)

    def is_revoked(self, jti: str | None) -> bool:
        if not jti:
            return False
        try:
            return bool(self._r.get(f"udir:revoked:{jti}"))
        except Exception:
            return False

    def sessions(self, username: str) -> list[str]:
        out = []
        for key in self._r.scan_iter(f"{_SESS_PREFIX}{username.lower()}:*"):
            k = key.decode() if isinstance(key, bytes) else key
            out.append(k.rsplit(":", 1)[-1])
        return out


class Pbkdf2PasswordVerifier:
    """``PasswordVerifier`` adapter — PBKDF2 constant-time check.

    Thin wrapper over the module-level ``verify_password`` so the
    application layer can receive a ``.verify(password, hash)`` object
    instead of importing infrastructure functions.
    """

    def verify(self, password: str, encoded_hash: str) -> bool:
        return verify_password(password, encoded_hash)
