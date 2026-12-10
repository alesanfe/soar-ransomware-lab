#!/usr/bin/env python3
"""Gap-fill tests: RSAKeyManager, SyncGrantStore, LocalSecretProvider,
RedisTaxiiObjectStore, FileLogReader tail/stream paths."""

import asyncio
import json
import time
from unittest.mock import Mock

import pytest


class TestRSAKeyManager:
    def test_generates_persists_and_reloads(self, tmp_path):
        from soar_lab.infrastructure.auth_keys import RSAKeyManager

        p = tmp_path / "k.pem"
        km = RSAKeyManager(str(p))
        assert p.exists()
        km2 = RSAKeyManager(str(p))  # loads persisted
        assert km.kid == km2.kid  # same key -> same thumbprint
        assert len(km.kid) == 16

    def test_pem_and_jwks(self, tmp_path):
        from soar_lab.infrastructure.auth_keys import RSAKeyManager

        km = RSAKeyManager(str(tmp_path / "k.pem"))
        assert km.key is not None
        assert km.signing_key_pem().startswith(b"-----BEGIN")
        assert km.verifying_key_pem().startswith(b"-----BEGIN PUBLIC KEY")
        jwks = km.jwks()
        k = jwks["keys"][0]
        assert k["kty"] == "RSA" and k["alg"] == "RS256" and k["kid"] == km.kid
        assert k["n"] and k["e"] == "AQAB"


class _SyncRedis:
    def __init__(self):
        self.hashes = {}

    def hset(self, key, field, value):
        self.hashes.setdefault(key, {})[field] = value

    def hgetall(self, key):
        return dict(self.hashes.get(key, {}))

    def hdel(self, key, *fields):
        n = 0
        for f in fields:
            n += self.hashes.get(key, {}).pop(f, None) is not None
        return n


class TestSyncGrantStore:
    def _store(self):
        from soar_lab.infrastructure.grant_store import SyncGrantStore

        return SyncGrantStore(_SyncRedis())

    def test_grant_live_revoke(self):
        s = self._store()
        rec = s.grant("u", "all", "lab", 3600, "admin")
        assert rec["expires_at"] > time.time()
        live = s.live("u")
        assert live[0]["id"] == rec["id"] and live[0]["granted_by"] == "admin"
        assert s.revoke("u", rec["id"])
        assert not s.revoke("u", rec["id"])
        assert s.live("u") == []

    def test_live_prunes_expired_and_bad_json(self):
        s = self._store()
        r = s._r
        key = s._key("u")
        r.hset(key, "dead", "not json{")
        r.hset(key, "exp", json.dumps({"expires_at": 1}))
        r.hset(key, "ok", json.dumps({"expires_at": time.time() + 99, "environment": None}))
        live = s.live("u")
        assert [g["id"] for g in live] == ["ok"]
        assert r.hgetall(key) == {"ok": r.hgetall(key)["ok"]}  # dead pruned

    def test_environment_filter(self):
        s = self._store()
        s.grant("u", "p1", "prod", 3600, "a")
        s.grant("u", "p2", None, 3600, "a")
        live = s.live("u", environment="lab")
        assert {g["permission"] for g in live} == {"p2"}
        live = s.live("u", environment="prod")
        assert {g["permission"] for g in live} == {"p1", "p2"}


class TestLocalSecretProvider:
    def test_resolution_order(self, tmp_path, monkeypatch):
        from soar_lab.infrastructure.local_secret_provider import LocalSecretProvider

        f = tmp_path / "sfile"
        f.write_text("  from-file\n")
        monkeypatch.setenv("MY_KEY_FILE", str(f))
        monkeypatch.setenv("MY_KEY", "from-env")
        p = LocalSecretProvider(secrets_dir=str(tmp_path / "empty"))
        assert p.get_secret("MY_KEY") == "from-file"  # _FILE wins
        monkeypatch.delenv("MY_KEY_FILE")
        assert p.get_secret("MY_KEY") == "from-env"  # env fallback
        assert p.backend == "local-env-file"

    def test_secrets_dir_file(self, tmp_path):
        from soar_lab.infrastructure.local_secret_provider import LocalSecretProvider

        (tmp_path / "db_pass").write_text("s3cret")
        p = LocalSecretProvider(secrets_dir=str(tmp_path))
        assert p.get_secret("DB_PASS") == "s3cret"

    def test_fail_closed_and_name_validation(self, tmp_path, monkeypatch):
        from soar_lab.infrastructure.local_secret_provider import LocalSecretProvider

        p = LocalSecretProvider(secrets_dir=str(tmp_path))
        with pytest.raises(KeyError, match="not available"):
            p.get_secret("NOPE")
        with pytest.raises(KeyError, match="invalid"):
            p.get_secret("9bad")
        with pytest.raises(KeyError, match="invalid"):
            p.get_secret("a;b")

    def test_secret_names_no_values(self, tmp_path, monkeypatch):
        from soar_lab.infrastructure.local_secret_provider import LocalSecretProvider

        (tmp_path / "api_token").write_text("x")
        monkeypatch.setenv("VAULT_KEY_FILE", "/run/secrets/vault")
        p = LocalSecretProvider(secrets_dir=str(tmp_path))
        names = p.secret_names()
        assert "VAULT_KEY" in names and "API_TOKEN" in names


class _TaxiiRedis:
    def __init__(self):
        self.lists = {}
        self.strings = {}
        self.ttls = {}

    def lrange(self, key, a, b):
        return list(self.lists.get(key, []))

    def rpush(self, key, v):
        self.lists.setdefault(key, []).append(v)

    def set(self, key, v):
        self.strings[key] = v

    def expire(self, key, ttl):
        self.ttls[key] = ttl

    def get(self, key):
        return self.strings.get(key)


class TestRedisTaxiiStore:
    def test_roundtrip(self):
        from soar_lab.infrastructure.messaging.redis_taxii_store import (
            RedisTaxiiObjectStore,
        )

        s = RedisTaxiiObjectStore(_TaxiiRedis())
        s.append_object("c1", '{"a":1}')
        s.append_object("c1", b'{"b":2}'.decode())
        assert s.list_objects("c1") == ['{"a":1}', '{"b":2}']
        s.set_status("s1", "payload", 3600)
        assert s.get_status("s1") == "payload"
        assert s._redis.ttls["taxii:w:status:s1"] == 3600
        assert s.get_status("missing") is None
        assert s.list_objects("empty") == []

    def test_bytes_decoded(self):
        from soar_lab.infrastructure.messaging.redis_taxii_store import (
            RedisTaxiiObjectStore,
        )

        s = RedisTaxiiObjectStore(_TaxiiRedis())
        s._redis.lists["taxii:w:c:objects"] = [b'{"x":1}']
        s._redis.strings["taxii:w:status:s"] = b"raw"
        assert s.list_objects("c") == ['{"x":1}']
        assert s.get_status("s") == "raw"


class TestFileLogReader:
    def _reader(self, tmp_path):
        from soar_lab.infrastructure.file_log_reader import FileLogReader

        ps = Mock()
        ps.notify_log_file = tmp_path / "notify.log"
        return FileLogReader(ps)

    def test_read_missing_and_small(self, tmp_path):
        r = self._reader(tmp_path)
        assert r.read_log_file(str(tmp_path / "nope.log")) == ""
        f = tmp_path / "small.log"
        f.write_text("line1\nline2\n")
        assert r.read_log_file(str(f)) == "line1\nline2\n"

    def test_read_bounded_tail(self, tmp_path):
        r = self._reader(tmp_path)
        f = tmp_path / "big.log"
        # Bytes, not text: the tail path reads raw binary — text mode would
        # translate to \r\n on Windows and make the fixture platform-dependent.
        f.write_bytes(b"header\n" + b"x" * 5000 + b"\nlast\n")
        out = r.read_log_file(str(f), max_bytes=100)
        assert out.endswith("last\n") and "header" not in out

    def test_read_error_returns_empty(self, tmp_path):
        r = self._reader(tmp_path)
        d = tmp_path / "adir"
        d.mkdir()
        assert r.read_log_file(str(d)) == ""  # is-dir read fails -> ""

    async def test_stream_backlog_then_follow(self, tmp_path):
        r = self._reader(tmp_path)
        f = tmp_path / "live.log"
        f.write_text("old line\n")
        gen = r.stream_logs(str(f), poll_interval=0.01, backlog_lines=10)
        first = await gen.__anext__()
        assert first["message"].endswith("old line")
        f.write_text("old line\nnew line ERROR happened\n")
        second = await asyncio.wait_for(gen.__anext__(), timeout=2)
        assert "new line" in second["message"]
        await gen.aclose()

    async def test_stream_missing_file_waits(self, tmp_path):
        r = self._reader(tmp_path)
        f = tmp_path / "late.log"
        gen = r.stream_logs(str(f), poll_interval=0.01)
        f.write_text("arrived\n")
        entry = await asyncio.wait_for(gen.__anext__(), timeout=2)
        assert "arrived" in entry["message"]
        await gen.aclose()


class TestRedisTaxiiStoreExact:
    def test_lrange_args_and_passthrough(self):
        from soar_lab.infrastructure.messaging.redis_taxii_store import (
            RedisTaxiiObjectStore,
        )

        class Spy:
            def __init__(self):
                self.calls = []

            def lrange(self, key, a, b):
                self.calls.append((key, a, b))
                return [b"a", "b"]

        r = Spy()
        out = RedisTaxiiObjectStore(r).list_objects("c9")
        assert r.calls == [("taxii:w:c9:objects", 0, -1)]
        assert out == ["a", "b"]

    def test_decode_replace_on_invalid_bytes(self):
        from soar_lab.infrastructure.messaging.redis_taxii_store import (
            RedisTaxiiObjectStore,
        )

        class R:
            def lrange(self, key, a, b):
                return [b"\xffbad"]

        # "replace" error handler — strict decode mutant raises
        assert RedisTaxiiObjectStore(R()).list_objects("c") == ["\ufffdbad"]

    def test_get_status_replaces_invalid_utf8(self):
        from soar_lab.infrastructure.messaging.redis_taxii_store import (
            RedisTaxiiObjectStore,
        )

        class R:
            def get(self, key):
                return b"\xff\xfebad"

        # strict-decode or bogus-handler mutants raise instead of replacing
        assert RedisTaxiiObjectStore(R()).get_status("s") == "\ufffd\ufffdbad"

    def test_get_status_none_vs_payload_types(self):
        from soar_lab.infrastructure.messaging.redis_taxii_store import (
            RedisTaxiiObjectStore,
        )

        class R:
            strings = {"taxii:w:status:b": b"bb", "taxii:w:status:s": "ss"}

            def get(self, key):
                return self.strings.get(key)

        s = RedisTaxiiObjectStore(R())
        assert s.get_status("missing") is None
        assert s.get_status("b") == "bb"
        assert s.get_status("s") == "ss"
