#!/usr/bin/env python3
"""Unit tests for infrastructure/user_directory — Redis-backed identity store."""

from unittest.mock import Mock

import pytest

from soar_lab.infrastructure.user_directory import (
    Pbkdf2PasswordVerifier,
    UserDirectory,
    hash_password,
    new_totp_secret,
    totp_provisioning_uri,
    totp_verify,
    verify_password,
)


class _FakeRedis:
    """In-memory stand-in for the Redis surface the directory uses."""

    def __init__(self):
        self._data = {}

    def get(self, key):
        return self._data.get(key)

    def set(self, key, value, ex=None, nx=False):
        if nx and key in self._data:
            return None
        self._data[key] = value
        return True

    def delete(self, *keys):
        n = 0
        for k in keys:
            n += self._data.pop(k, None) is not None
        return n

    def scan_iter(self, match="*"):
        prefix = match.rstrip("*")
        return [k for k in list(self._data) if k.startswith(prefix)]

    def pipeline(self):
        outer = self
        class _Pipe:
            def set(self, key, value):
                outer._data[key] = value
                return self

            def execute(self):
                return True

        return _Pipe()


def _dir():
    return UserDirectory(_FakeRedis())


class TestPasswordHash:
    def test_roundtrip_and_tamper(self):
        h = hash_password("correct horse battery")
        assert h.startswith("pbkdf2-sha256$310000$")
        assert verify_password("correct horse battery", h)
        assert not verify_password("wrong", h)

    def test_malformed_encodings_rejected(self):
        assert not verify_password("x", "")
        assert not verify_password("x", "a$b$c")
        assert not verify_password("x", "argon2$1$c2FsdA==$aGFzaA==")
        assert not verify_password("x", "pbkdf2-sha256$abc$c2FsdA==$aGFzaA==")

    def test_adapter_delegates(self):
        h = hash_password("pw123456")
        assert Pbkdf2PasswordVerifier().verify("pw123456", h)


class TestTotp:
    def test_verify_current_code(self):
        import pyotp

        secret = new_totp_secret()
        code = pyotp.TOTP(secret).now()
        assert totp_verify(secret, code)
        assert not totp_verify(secret, "000000")

    def test_rejects_non_digits_and_bad_secret(self):
        assert not totp_verify(new_totp_secret(), "abcdef")
        assert not totp_verify("!!!bad", "123456")
        assert not totp_verify("A", "123456")  # too-short b32 -> ValueError path

    def test_provisioning_uri_encodes(self):
        uri = totp_provisioning_uri(new_totp_secret(), "analyst@soar.local")
        assert uri.startswith("otpauth://totp/")
        assert "SOAR" in uri


class TestCrud:
    def test_bootstrap_once(self):
        d = _dir()
        assert d.bootstrap("admin", "password123", "admin")
        assert not d.bootstrap("admin", "password123", "admin")

    def test_bootstrap_redis_down_returns_false(self):
        r = _FakeRedis()
        r.get = Mock(side_effect=RuntimeError("down"))
        d = UserDirectory(r)
        assert not d.bootstrap("admin", "password123", "admin")

    def test_create_get_list_verify(self):
        d = _dir()
        rec = d.create_user("Alice", "password123", "analyst")
        assert rec["username"] == "alice" and "pwd_hash" not in rec
        assert d.get("ALICE")["role"] == "analyst"
        users = d.list_users()
        assert len(users) == 1 and "pwd_hash" not in users[0]
        assert d.verify("alice", "password123") is not None
        assert d.verify("alice", "wrong") is None

    def test_create_validation(self):
        d = _dir()
        with pytest.raises(ValueError):
            d.create_user("", "password123", "analyst")
        with pytest.raises(ValueError):
            d.create_user("u", "short", "analyst")
        d.create_user("u", "password123", "analyst")
        with pytest.raises(ValueError, match="already exists"):
            d.create_user("u", "password123", "analyst")

    def test_verify_inactive_and_missing(self):
        d = _dir()
        assert d.verify("ghost", "x") is None
        d.create_user("u", "password123", "analyst")
        d.set_status("u", "disabled", actor="a")
        assert d.verify("u", "password123") is None

    def test_set_status(self):
        d = _dir()
        assert not d.set_status("ghost", "active", actor="a")
        d.create_user("u", "password123", "analyst")
        assert not d.set_status("u", "bogus", actor="a")
        assert d.set_status("u", "locked", actor="a")
        assert d.get("u")["status"] == "locked"

    def test_change_password(self):
        d = _dir()
        assert not d.change_password("ghost", "newpass123")
        d.create_user("u", "password123", "analyst")
        assert not d.change_password("u", "short")
        assert d.change_password("u", "newpassword1")
        assert d.verify("u", "newpassword1") is not None
        assert d.verify("u", "password123") is None

    def test_touch_login(self):
        d = _dir()
        d.touch_login("ghost")  # no-op
        d.create_user("u", "password123", "analyst")
        d.touch_login("u")
        assert d.get("u")["last_login"] is not None

    def test_get_redis_down_returns_none(self):
        r = _FakeRedis()
        r.get = Mock(side_effect=RuntimeError("down"))
        assert UserDirectory(r).get("u") is None


class TestMfa:
    def test_enroll_verify_totp_and_recovery(self):
        import pyotp

        d = _dir()
        d.create_user("u", "password123", "analyst")
        secret, codes = d.mfa_enroll("u")
        assert d.mfa_secret("u") == secret
        assert d.get("u")["mfa_enabled"]
        assert d.mfa_verify("u", pyotp.TOTP(secret).now())
        # recovery code single-use
        assert d.mfa_verify("u", codes[0])
        assert not d.mfa_verify("u", codes[0])
        assert not d.mfa_verify("u", "deadbeef")

    def test_enroll_without_user_record(self):
        d = _dir()
        secret, codes = d.mfa_enroll("ghost")
        assert d.mfa_secret("ghost") == secret

    def test_disable_clears_material(self):
        d = _dir()
        d.create_user("u", "password123", "analyst")
        d.mfa_enroll("u")
        d.mfa_disable("u")
        assert d.mfa_secret("u") is None
        assert not d.get("u")["mfa_enabled"]
        d.mfa_disable("ghost")  # no-op

    def test_mfa_secret_redis_down(self):
        r = _FakeRedis()
        r.get = Mock(side_effect=RuntimeError("down"))
        assert UserDirectory(r).mfa_secret("u") is None

    def test_recovery_redis_down_returns_false(self):
        r = _FakeRedis()
        d = UserDirectory(r)
        # get for rc raises inside mfa_verify's try
        def _get(k):
            if "udir:mfa:" in k:
                return None
            raise RuntimeError("down")

        r.get = _get
        assert not d.mfa_verify("u", "whatever")


class TestSessions:
    def test_track_list_revoke(self):
        d = _dir()
        d.session_track("u", "jti1", ttl_s=60)
        d.session_track("u", "jti2", ttl_s=60)
        assert sorted(d.sessions("u")) == ["jti1", "jti2"]
        d.session_revoke("u", "jti1", ttl_s=60)
        assert d.sessions("u") == ["jti2"]
        assert d.is_revoked("jti1")
        assert not d.is_revoked("jti2")
        assert not d.is_revoked(None)

    def test_eviction_over_cap(self):
        d = _dir()
        for i in range(7):
            d.session_track("u", f"j{i}", ttl_s=60, max_sessions=5)
            import time as _t

            _t.sleep(0.001)
        sess = d.sessions("u")
        assert len(sess) == 5
        assert "j0" not in sess and "j1" not in sess  # oldest evicted
        assert d.is_revoked("j0")

    def test_is_revoked_redis_down(self):
        r = _FakeRedis()
        r.get = Mock(side_effect=RuntimeError("down"))
        assert not UserDirectory(r).is_revoked("j")
