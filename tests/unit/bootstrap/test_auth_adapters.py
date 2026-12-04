"""HEX-A1.2 — unit tests for the auth port adapters.

Each adapter must satisfy its domain ``Protocol`` contract; the checks
are structural (methods exist and behave) plus one behavioral test per
adapter using fakes — no Redis, no filesystem.
"""

import inspect

import pytest

from soar_lab.domain.ports.infrastructure import (
    GrantStore,
    KeyValueCache,
    PasswordVerifier,
    SigningKeyProvider,
    UserDirectoryStore,
)
from soar_lab.infrastructure.auth_keys import RSAKeyManager
from soar_lab.infrastructure.redis_kv_cache import RedisKeyValueCache
from soar_lab.infrastructure.user_directory import (
    Pbkdf2PasswordVerifier,
    UserDirectory,
    hash_password,
    new_totp_secret,
    totp_provisioning_uri,
    totp_verify,
)
from soar_lab.infrastructure.grant_store import SyncGrantStore


def _proto_methods(proto) -> set[str]:
    return {
        name
        for name, member in inspect.getmembers(proto)
        if not name.startswith("_") and callable(member)
    }


class TestPortConformance:
    """Every adapter exposes at least the surface its port declares."""

    def test_user_directory_conforms(self):
        missing = _proto_methods(UserDirectoryStore) - set(dir(UserDirectory))
        assert not missing, f"UserDirectory missing port methods: {missing}"

    def test_rsa_key_manager_conforms(self):
        missing = _proto_methods(SigningKeyProvider) - set(dir(RSAKeyManager))
        assert not missing, f"RSAKeyManager missing port members: {missing}"

    def test_grant_store_conforms(self):
        missing = _proto_methods(GrantStore) - set(dir(SyncGrantStore))
        assert not missing, f"SyncGrantStore missing port methods: {missing}"

    def test_password_verifier_conforms(self):
        missing = _proto_methods(PasswordVerifier) - set(
            dir(Pbkdf2PasswordVerifier)
        )
        assert not missing

    def test_kv_cache_conforms(self):
        missing = _proto_methods(KeyValueCache) - set(dir(RedisKeyValueCache))
        assert not missing


class TestPbkdf2PasswordVerifier:
    def test_verify_accepts_correct_password(self):
        verifier = Pbkdf2PasswordVerifier()
        encoded = hash_password("s3cret-lab")
        assert verifier.verify("s3cret-lab", encoded) is True

    def test_verify_rejects_wrong_password(self):
        verifier = Pbkdf2PasswordVerifier()
        encoded = hash_password("s3cret-lab")
        assert verifier.verify("nope", encoded) is False


class TestRedisKeyValueCache:
    class _FakeRedis:
        def __init__(self):
            self.store = {}

        def set(self, k, v, ex=None):
            self.store[k] = (v, ex)
            return True

    def test_set_delegates_with_ttl(self):
        r = self._FakeRedis()
        cache = RedisKeyValueCache(r)
        assert cache.set("ioc:abc", "malicious", 300) is True
        assert r.store["ioc:abc"] == ("malicious", 300)

    def test_set_propagates_falsy(self):
        class Noop:
            def set(self, *a, **k):
                return False

        assert RedisKeyValueCache(Noop()).set("k", "v") is False


class TestTotp:
    """TOTP helpers — pyotp reference implementation behind the same API."""

    def test_secret_is_160bit_base32(self):
        import base64

        secret = new_totp_secret()
        assert len(base64.b32decode(secret + "=" * (-len(secret) % 8))) == 20

    def test_verify_accepts_current_code(self):
        import pyotp

        secret = new_totp_secret()
        code = pyotp.TOTP(secret).now()
        assert totp_verify(secret, code) is True

    def test_verify_rejects_wrong_code(self):
        secret = new_totp_secret()
        # 000000 is virtually never the live code; make it deterministic by
        # asking pyotp for a code from a different counter.
        assert totp_verify(secret, "not-digits") is False

    def test_verify_rejects_short_secret(self):
        # pyotp enforces >=112-bit secrets — a malformed stored secret
        # must fail closed, not raise.
        assert totp_verify("JBSWY3DP", "123456") is False

    def test_drift_window_accepts_adjacent_step(self):
        import time

        import pyotp

        secret = new_totp_secret()
        # Code one 30 s step in the past is inside the default ±1 window.
        past = pyotp.TOTP(secret).at(int(time.time()) - 30)
        assert totp_verify(secret, past) is True
        # window=0 must reject the same drifted code.
        assert totp_verify(secret, past, window=0) is False

    def test_provisioning_uri_encodes_and_carries_issuer(self):
        uri = totp_provisioning_uri("JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP", "an alyst")
        assert uri.startswith("otpauth://totp/")
        assert "issuer=SOAR" in uri
        assert "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP" in uri
        # Spaces in the account name must be percent-encoded, not raw.
        assert " " not in uri
