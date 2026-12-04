"""Contract suites per driven port (HEX-G1).

Run against every adapter — an adapter that fails its contract is not
a legal substitution for the port, regardless of unit-test coverage.
"""

import pytest

from soar_lab.infrastructure.redis_kv_cache import RedisKeyValueCache
from soar_lab.infrastructure.user_directory import (
    Pbkdf2PasswordVerifier,
    hash_password,
)


# ---------------------------------------------------------------------
# KeyValueCache contract
# ---------------------------------------------------------------------

class KeyValueCacheContract:
    """``KeyValueCache`` port: set/get semantics for ephemeral KV."""

    def make_adapter(self):  # pragma: no cover - abstract factory
        raise NotImplementedError

    def test_set_returns_truthy_on_success(self):
        cache = self.make_adapter()
        assert cache.set("k1", "v1") is not False

    def test_set_accepts_optional_ttl(self):
        cache = self.make_adapter()
        assert cache.set("k2", "v2", ttl_seconds=60) is not False

    def test_set_accepts_none_ttl(self):
        cache = self.make_adapter()
        assert cache.set("k3", "v3", ttl_seconds=None) is not False


class _FakeRedis:
    def __init__(self):
        self.store = {}

    def set(self, k, v, ex=None):
        self.store[k] = (v, ex)
        return True


class TestRedisKeyValueCacheContract(KeyValueCacheContract):
    def make_adapter(self):
        return RedisKeyValueCache(_FakeRedis())


# ---------------------------------------------------------------------
# PasswordVerifier contract
# ---------------------------------------------------------------------

class PasswordVerifierContract:
    """``PasswordVerifier`` port: constant-time hash checking."""

    def make_adapter(self):  # pragma: no cover - abstract factory
        raise NotImplementedError

    def make_hash(self, password: str) -> str:
        raise NotImplementedError

    def test_accepts_correct_password(self):
        v = self.make_adapter()
        assert v.verify("pw", self.make_hash("pw")) is True

    def test_rejects_wrong_password(self):
        v = self.make_adapter()
        assert v.verify("other", self.make_hash("pw")) is False

    def test_rejects_malformed_hash(self):
        v = self.make_adapter()
        assert v.verify("pw", "not-a-real-hash") is False


class TestPbkdf2PasswordVerifierContract(PasswordVerifierContract):
    def make_adapter(self):
        return Pbkdf2PasswordVerifier()

    def make_hash(self, password: str) -> str:
        return hash_password(password)


# ---------------------------------------------------------------------
# GrantStore contract
# ---------------------------------------------------------------------

class GrantStoreContract:
    """``GrantStore`` port: live grants are non-expired and
    subject-scoped."""

    def make_adapter(self):  # pragma: no cover - abstract factory
        raise NotImplementedError

    def test_live_returns_list_for_unknown_subject(self):
        store = self.make_adapter()
        grants = store.live("nobody-here")
        assert isinstance(grants, list)

    def test_granted_record_appears_in_live(self):
        store = self.make_adapter()
        store.grant("alice", "read_cases", None, 3600, "root")
        grants = store.live("alice")
        assert any(g.get("permission") == "read_cases" for g in grants)

    def test_expired_grant_not_live(self):
        store = self.make_adapter()
        store.grant("bob", "all", None, -1, "root")
        assert not any(g.get("permission") == "all" for g in store.live("bob"))


class _FakeHashRedis:
    """Minimal hash-capable Redis double for the grant store."""

    def __init__(self):
        self.hashes = {}

    def hset(self, key, field, value):
        self.hashes.setdefault(key, {})[field] = value

    def hgetall(self, key):
        return dict(self.hashes.get(key, {}))

    def hdel(self, key, *fields):
        h = self.hashes.get(key, {})
        n = 0
        for f in fields:
            if f in h:
                del h[f]
                n += 1
        return n


class TestSyncGrantStoreContract(GrantStoreContract):
    def make_adapter(self):
        from soar_lab.infrastructure.grant_store import SyncGrantStore

        return SyncGrantStore(_FakeHashRedis())
