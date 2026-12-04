#!/usr/bin/env python3
"""Gap-fill tests for auth_service — injected-port paths the legacy
suite misses (RS256, directory login, grants hydration, revocation)."""

import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from soar_lab.application.use_cases.auth_service import AuthService
from soar_lab.auth.models import Permission, Role
from soar_lab.common.exceptions import AuthError


def _cfg(vals=None):
    vals = vals or {}
    cfg = Mock()
    cfg.get = Mock(side_effect=lambda k, d=None: vals.get(k, d))
    return cfg


def _tokens():
    tp = Mock()
    tp.create_token = Mock(return_value="tok")
    tp.verify_token = Mock(return_value={"user": "u", "jti": "j1"})
    return tp


def _svc(cfg_vals=None, **kw):
    return AuthService(
        config_provider=_cfg(cfg_vals),
        token_provider=_tokens(),
        **kw,
    )


class TestKeyManagerAndMfa:
    def test_rsa_key_manager_injected(self):
        km = Mock()
        svc = _svc(signing_keys=km)
        assert svc._rsa_key_manager() is km
        assert _svc()._rsa_key_manager() is None

    def test_mfa_required_flag_and_roles(self):
        assert _svc({"WEB_UI_MFA_REQUIRED": "true"}).mfa_required_for("u", "viewer")
        svc = _svc({"WEB_UI_MFA_REQUIRED": "privileged"})
        assert svc.mfa_required_for("u", Role.ADMIN.value)
        assert svc.mfa_required_for("u", Role.OPERATOR.value)
        assert not svc.mfa_required_for("u", "viewer")
        assert not _svc({"WEB_UI_MFA_REQUIRED": "off"}).mfa_required_for("u", "admin")

    def test_user_record_none_without_directory(self):
        assert _svc().user_record("u") is None
        d = Mock()
        d.get = Mock(return_value={"role": "analyst"})
        assert _svc(user_directory=d).user_record("u") == {"role": "analyst"}


class TestGrantHydration:
    def _store(self, recs):
        s = Mock()
        s.live = Mock(return_value=recs)
        return s

    def _user(self, role=Role.VIEWER):
        return SimpleNamespace(id="u1", username="u", role=role, temp_permissions=[])

    def test_hydrates_matching_env_grants(self):
        recs = [
            {
                "permission": "all",
                "granted_at": 1,
                "expires_at": 9999999999,
                "granted_by": "a",
                "environment": "lab",
            },
            {
                "permission": "alerts:read",
                "granted_at": 1,
                "expires_at": 9999999999,
                "environment": "prod",  # wrong env — filtered
            },
        ]
        svc = _svc({"DEPLOY_ENV": "lab"}, grant_store=self._store(recs))
        u = self._user()
        svc._hydrate_grants(u)
        assert len(u.temp_permissions) == 1
        assert u.temp_permissions[0].permission == Permission.ALL

    def test_store_exception_swallowed(self):
        s = Mock()
        s.live = Mock(side_effect=RuntimeError("redis down"))
        svc = _svc(grant_store=s)
        u = self._user()
        svc._hydrate_grants(u)
        assert u.temp_permissions == []

    def test_access_endpoint_grant_all_and_prefixes(self):
        recs = [
            {
                "permission": "all",
                "granted_at": 1,
                "expires_at": time.time() + 100,
                "environment": None,
            }
        ]
        svc = _svc({"DEPLOY_ENV": "lab"}, grant_store=self._store(recs))
        u = self._user(role=Role.VIEWER)
        assert svc.can_access_endpoint(u, "/api/v1/anything", "DELETE")  # grant=all
        # admin bypass
        u2 = self._user(role=Role.ADMIN)
        assert svc.can_access_endpoint(u2, "/api/v1/x", "POST")
        # viewer: admin prefix denied, telemetry allowed, jobs POST denied
        u3 = self._user(role=Role.VIEWER)
        svc3 = _svc({"DEPLOY_ENV": "lab"})
        assert not svc3.can_access_endpoint(u3, "/api/v1/audit", "GET")
        assert not svc3.can_access_endpoint(u3, "/api/v1/auth/grants", "GET")
        assert svc3.can_access_endpoint(u3, "/frontend/telemetry", "POST")
        assert not svc3.can_access_endpoint(u3, "/api/v1/tests/jobs", "POST")
        assert svc3.can_access_endpoint(u3, "/api/v1/tests/jobs", "GET")
        assert svc3.can_access_endpoint(u3, "/auth/verify", "POST")


class TestVerifyUser:
    def test_directory_login_success(self):
        d = Mock()
        d.verify = Mock(return_value={"username": "u", "role": "analyst"})
        svc = _svc(user_directory=d)
        assert svc.verify_credentials("U ", "pw")

    def test_hashed_env_login(self):
        verifier = Mock()
        verifier.verify = Mock(return_value=True)
        svc = _svc(
            {
                "web_ui_user": "admin",
                "web_ui_password": "x",
                "web_ui_password_hash": "pbkdf2-sha256$1$a$h",
            },
            password_verifier=verifier,
        )
        assert svc.verify_credentials("admin", "pw")

    def test_break_glass_when_user_unknown_in_directory(self):
        d = Mock()
        d.verify = Mock(return_value=None)
        d.list_users = Mock(return_value=[{"username": "other"}])
        d.get = Mock(return_value=None)
        svc = _svc(
            {"web_ui_user": "admin", "web_ui_password": "pw"}, user_directory=d
        )
        assert svc.verify_credentials("admin", "pw")
        assert any(e["action"] == "break_glass_login" for e in svc.audit.events)

    def test_known_directory_user_no_break_glass(self):
        d = Mock()
        d.verify = Mock(return_value=None)
        d.list_users = Mock(return_value=[{"username": "admin"}])
        d.get = Mock(return_value={"username": "admin"})
        svc = _svc(
            {"web_ui_user": "admin", "web_ui_password": "pw"}, user_directory=d
        )
        assert not svc.verify_credentials("admin", "pw")


class TestJwtRs256:
    def _keys(self):
        km = Mock()
        km.signing_key_pem = Mock(return_value=b"priv")
        km.verifying_key_pem = Mock(return_value=b"pub")
        km.kid = "k1"
        return km

    def test_create_rs256_and_session_track(self):
        d = Mock()
        svc = _svc(
            {"JWT_ALGORITHM": "RS256", "JWT_EXPIRATION_MINUTES": 30,
             "JWT_MAX_SESSIONS": 3, "WEB_UI_ROLE": "analyst"},
            signing_keys=self._keys(),
            user_directory=d,
        )
        tok = svc.create_jwt_token("u")
        assert tok == "tok"
        kw = svc.token_provider.create_token.call_args
        assert kw.args[3] == "RS256"
        assert kw.kwargs["headers"] == {"kid": "k1"}
        assert "jti" in kw.kwargs["extra_claims"]
        d.session_track.assert_called_once()
        d.touch_login.assert_called_once_with("u")

    def test_rs256_no_keys_500(self):
        svc = _svc({"JWT_ALGORITHM": "RS256"})
        with pytest.raises(AuthError, match="unavailable"):
            svc.create_jwt_token("u")

    def test_hs256_session_track_swallows_directory_errors(self):
        d = Mock()
        d.session_track = Mock(side_effect=RuntimeError("down"))
        svc = _svc({"jwt_secret_key": "s" * 40}, user_directory=d)
        assert svc.create_jwt_token("u") == "tok"

    def test_verify_rs256_and_bad_alg(self, monkeypatch):
        import jwt as _jwt

        svc = _svc(signing_keys=self._keys())
        monkeypatch.setattr(
            _jwt, "get_unverified_header", lambda t: {"alg": "RS256"}
        )
        assert svc.verify_jwt_token("t") == {"user": "u", "jti": "j1"}
        monkeypatch.setattr(
            _jwt, "get_unverified_header", lambda t: {"alg": "none"}
        )
        with pytest.raises(AuthError):
            svc.verify_jwt_token("t")
        monkeypatch.setattr(
            _jwt, "get_unverified_header", Mock(side_effect=Exception("bad"))
        )
        with pytest.raises(AuthError):
            svc.verify_jwt_token("t")

    def test_verify_revoked_jti_401(self, monkeypatch):
        import jwt as _jwt

        d = Mock()
        d.is_revoked = Mock(return_value=True)
        svc = _svc({"jwt_secret_key": "s" * 40}, user_directory=d)
        monkeypatch.setattr(_jwt, "get_unverified_header", lambda t: {"alg": "HS256"})
        with pytest.raises(AuthError, match="revoked"):
            svc.verify_jwt_token("t")
        assert any(e["action"] == "revoked_token_used" for e in svc.audit.events)


class TestRevokeToken:
    def test_revoke_by_jti(self, monkeypatch):
        import jwt as _jwt

        d = Mock()
        svc = _svc(user_directory=d)
        monkeypatch.setattr(
            _jwt, "decode", lambda t, options=None: {"jti": "j9", "exp": time.time() + 60, "sub": "u"}
        )
        assert svc.revoke_token("tok", by="admin")
        d.session_revoke.assert_called_once()
        assert d.session_revoke.call_args.args[1] == "j9"
        assert any(e["action"] == "token_revoked" for e in svc.audit.events)

    def test_revoke_edge_cases(self, monkeypatch):
        import jwt as _jwt

        svc = _svc()
        monkeypatch.setattr(_jwt, "decode", Mock(side_effect=Exception("bad")))
        assert not svc.revoke_token("x")
        monkeypatch.setattr(_jwt, "decode", lambda t, options=None: {"sub": "u"})
        assert not svc.revoke_token("x")  # no jti
        monkeypatch.setattr(_jwt, "decode", lambda t, options=None: {"jti": "j"})
        assert not svc.revoke_token("x")  # no directory
