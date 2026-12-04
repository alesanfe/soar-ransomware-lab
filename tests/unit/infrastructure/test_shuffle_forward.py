#!/usr/bin/env python3
"""Coverage for shuffle_forward: egress validation, retry classification,
signed envelope forwarding."""

import pytest
import requests

from soar_lab.infrastructure.messaging.shuffle_forward import (
    DestinationPolicyError,
    _classify,
    _validate_target,
    make_shuffle_forward,
)


class TestValidateTarget:
    def test_malformed_url(self):
        with pytest.raises(DestinationPolicyError, match="malformed"):
            _validate_target("http://[bad", None)

    def test_scheme_not_allowed(self):
        with pytest.raises(DestinationPolicyError, match="scheme"):
            _validate_target("ftp://h/x", None)

    def test_credentials_forbidden(self):
        with pytest.raises(DestinationPolicyError, match="credentials"):
            _validate_target("http://u:p@h/x", None)

    def test_host_not_in_allowlist(self):
        with pytest.raises(DestinationPolicyError, match="allowlist"):
            _validate_target("http://evil/x", {"shuffle-backend"})

    def test_allowed(self):
        assert _validate_target("http://ok/x", {"ok"}) == "http://ok/x"


class TestClassify:
    def test_timeout(self):
        r = _classify(None, requests.Timeout())
        assert r == {"error_code": "DOWNSTREAM_TIMEOUT", "retryable": True}

    def test_conn_error(self):
        r = _classify(None, requests.ConnectionError())
        assert r == {"error_code": "DOWNSTREAM_UNAVAILABLE", "retryable": True}

    def test_other_exc(self):
        assert _classify(None, RuntimeError())["error_code"] == "FORWARD_ERROR"

    def test_none_status(self):
        assert _classify(None, None)["error_code"] == "FORWARD_ERROR"

    def test_429(self):
        assert _classify(429, None)["error_code"] == "DOWNSTREAM_RATE_LIMITED"

    def test_5xx(self):
        assert _classify(503, None)["error_code"] == "DOWNSTREAM_5XX"

    def test_rejected(self):
        assert _classify(422, None) == {
            "error_code": "DOWNSTREAM_REJECTED",
            "retryable": False,
        }

    def test_2xx_ok(self):
        assert _classify(200, None) == {"error_code": None, "retryable": False}

    def test_other_status(self):
        assert _classify(301, None)["error_code"] == "DOWNSTREAM_HTTP_301"


class _Cfg:
    def __init__(self, kv):
        self.kv = kv

    def get(self, k):
        return self.kv.get(k)


class TestResolveTargetUrl:
    def test_env_url_wins(self):
        from soar_lab.infrastructure.messaging.shuffle_forward import resolve_target_url

        cfg = _Cfg({"SHUFFLE_WEBHOOK_URL": "http://env/hook"})
        assert resolve_target_url(cfg) == "http://env/hook"

    def test_webhook_info_file(self, tmp_path, monkeypatch):
        import soar_lab.infrastructure.messaging.shuffle_forward as sf

        info = tmp_path / "webhook_info.json"
        info.write_text('{"webhook_url": "http://file/hook"}', encoding="utf-8")
        monkeypatch.setattr(sf, "WEBHOOK_INFO_PATHS", [str(tmp_path / "nope"), str(info)])
        assert sf.resolve_target_url(_Cfg({})) == "http://file/hook"

    def test_bad_json_falls_through_to_default(self, tmp_path, monkeypatch, caplog):
        import soar_lab.infrastructure.messaging.shuffle_forward as sf

        bad = tmp_path / "webhook_info.json"
        bad.write_text("{invalid", encoding="utf-8")
        monkeypatch.setattr(sf, "WEBHOOK_INFO_PATHS", [str(bad)])
        assert sf.resolve_target_url(_Cfg({})) == sf.SHUFFLE_WEBHOOK_DEFAULT

    def test_missing_file_warns_and_defaults(self, monkeypatch, caplog):
        import soar_lab.infrastructure.messaging.shuffle_forward as sf

        monkeypatch.setattr(sf, "WEBHOOK_INFO_PATHS", ["/nonexistent/x.json"])
        with caplog.at_level("WARNING"):
            url = sf.resolve_target_url(_Cfg({}))
        assert url == sf.SHUFFLE_WEBHOOK_DEFAULT
        assert "falling back" in caplog.text


class TestForwardClientLifecycle:
    async def test_owned_client_created_closed_and_reopened(self, monkeypatch):
        import soar_lab.infrastructure.messaging.shuffle_forward as sf

        created = []

        class FakeClient:
            def __init__(self, default_timeout):
                self.closed = False
                created.append(self)

            async def post_json(self, target, payload, timeout):
                return 200, {"execution_id": "e1"}

            async def close(self):
                self.closed = True

        monkeypatch.setattr(sf, "AioHTTPClient", FakeClient)
        fwd = sf.make_shuffle_forward(
            _Cfg({"ALERT_INGEST_TARGET_URL": "http://x"}), http_client=None
        )
        res = await fwd({"alert_id": "a"})
        assert res["ok"] is True and res["exec_id"] == "e1"
        assert len(created) == 1
        await fwd.aclose()
        assert created[0].closed is True
        await fwd.aclose()  # idempotent
        res = await fwd({"alert_id": "b"})
        assert res["ok"] is True
        assert len(created) == 2  # reopened after close

    async def test_post_exception_returns_structured_error(self):
        class BadClient:
            async def post_json(self, target, payload, timeout):
                raise requests.Timeout("boom")

        fwd = make_shuffle_forward(
            _Cfg({"ALERT_INGEST_TARGET_URL": "http://x"}), http_client=BadClient()
        )
        res = await fwd({"alert_id": "a"})
        assert res["ok"] is False
        assert res["status_code"] is None
        assert res["error_code"] == "DOWNSTREAM_TIMEOUT"
        assert res["retryable"] is True

    async def test_forward_unsigned_no_security_block(self):
        sent = {}

        class Client:
            async def post_json(self, target, payload, timeout):
                sent.update(payload)
                return 200, {}

        fwd = make_shuffle_forward(
            _Cfg({"ALERT_INGEST_TARGET_URL": "http://x"}), http_client=Client()
        )
        res = await fwd({"alert_id": "a"})
        assert res["ok"] is True
        assert "security" not in sent
        assert sent["schema_version"] == "1.0"


class TestForwardSigning:
    async def test_signing_key_produces_security_block(self):
        sent = {}

        class Client:
            async def post_json(self, target, payload, timeout):
                sent.update(payload)
                return 200, {"ok": True}

        cfg = _Cfg(
            {
                "ALERT_INGEST_TARGET_URL": "http://shuffle/hook",
                "ALERT_SIGNING_KEY": "k" * 40,
                "ALERT_SIGNING_KEY_ID": "kid-1",
            }
        )
        fwd = make_shuffle_forward(cfg, http_client=Client())
        res = await fwd({"alert_id": "a1"})
        assert res["ok"] is True
        assert "security" in sent  # signed envelope


class TestForwardTargetRotation:
    async def test_target_resolved_per_forward(self, monkeypatch):
        # Regression 2026-11-15: webhook trigger ids rotate on every
        # init-webhook; a URL resolved once at boot points at a dead hook.
        # forward() must re-resolve so rotation heals without an API recreate.
        import soar_lab.infrastructure.messaging.shuffle_forward as sf

        cfg = _Cfg({"ALERT_INGEST_TARGET_URL": "http://hook/old"})
        seen: list[str] = []

        class Client:
            async def post_json(self, target, payload, timeout):
                seen.append(target)
                return 200, {"ok": True}

        fwd = sf.make_shuffle_forward(cfg, http_client=Client())
        await fwd({"alert_id": "a"})
        cfg.kv["ALERT_INGEST_TARGET_URL"] = "http://hook/new"
        await fwd({"alert_id": "b"})
        assert seen == ["http://hook/old", "http://hook/new"]

    async def test_webhook_info_rotation_followed(self, tmp_path, monkeypatch):
        import soar_lab.infrastructure.messaging.shuffle_forward as sf

        info = tmp_path / "webhook_info.json"
        info.write_text('{"webhook_url": "http://hook/v1"}', encoding="utf-8")
        monkeypatch.setattr(sf, "WEBHOOK_INFO_PATHS", [str(info)])
        seen: list[str] = []

        class Client:
            async def post_json(self, target, payload, timeout):
                seen.append(target)
                return 200, {"ok": True}

        fwd = sf.make_shuffle_forward(_Cfg({}), http_client=Client())
        await fwd({"alert_id": "a"})
        info.write_text('{"webhook_url": "http://hook/v2"}', encoding="utf-8")
        await fwd({"alert_id": "b"})
        assert seen == ["http://hook/v1", "http://hook/v2"]


class _OkClient:
    def __init__(self):
        self.sent = {}

    async def post_json(self, target, payload, timeout):
        self.sent.update(payload)
        return 200, {"execution_id": "e1"}


class TestForwardKillMutants:
    """Kill the surviving make_shuffle_forward mutants — exact envelope
    fields, closed-state resets, allowlist re-validation, status
    boundary, default=str serialization and exact log messages."""

    async def test_envelope_carries_alert_fields(self):
        c = _OkClient()
        fwd = make_shuffle_forward(
            _Cfg({"ALERT_INGEST_TARGET_URL": "http://x"}), http_client=c
        )
        await fwd(
            {
                "alert_id": "a1",
                "delivery_id": "dlv-9",
                "attempt": 3,
                "idempotency_key": "ik-7",
            }
        )
        assert c.sent["event_id"] == "a1"
        assert c.sent["delivery_id"] == "dlv-9"
        assert c.sent["attempt"] == 3
        assert c.sent["idempotency_key"] == "ik-7"

    async def test_second_aclose_closes_reopened_client(self, monkeypatch):
        import soar_lab.infrastructure.messaging.shuffle_forward as sf

        created = []

        class FakeClient:
            def __init__(self, default_timeout):
                self.closed = False
                created.append(self)

            async def post_json(self, *a, **k):
                return 200, {}

            async def close(self):
                self.closed = True

        monkeypatch.setattr(sf, "AioHTTPClient", FakeClient)
        fwd = sf.make_shuffle_forward(_Cfg({"ALERT_INGEST_TARGET_URL": "http://x"}))
        await fwd({"alert_id": "a"})
        await fwd.aclose()
        await fwd({"alert_id": "b"})  # reopen -> closed flag must reset
        await fwd.aclose()
        assert created[1].closed is True

    async def test_per_forward_allowlist_enforced(self):
        c = _OkClient()
        cfg = _Cfg(
            {
                "ALERT_INGEST_TARGET_URL": "http://good/x",
                "ALERT_INGEST_ALLOWED_HOSTS": "good",
            }
        )
        fwd = make_shuffle_forward(cfg, http_client=c)
        cfg.kv["ALERT_INGEST_TARGET_URL"] = "http://evil/x"  # rotate to bad host
        res = await fwd({"alert_id": "a"})
        assert res["ok"] is False
        assert not c.sent  # never posted

    async def test_status_300_is_not_ok(self):
        class C300:
            async def post_json(self, *a, **k):
                return 300, {}

        fwd = make_shuffle_forward(
            _Cfg({"ALERT_INGEST_TARGET_URL": "http://x"}), http_client=C300()
        )
        res = await fwd({"alert_id": "a"})
        assert res["ok"] is False
        assert res["error_code"] == "DOWNSTREAM_HTTP_300"

    async def test_envelope_json_default_str(self):
        import datetime

        c = _OkClient()
        fwd = make_shuffle_forward(
            _Cfg({"ALERT_INGEST_TARGET_URL": "http://x"}), http_client=c
        )
        res = await fwd({"alert_id": "a", "when": datetime.datetime(2024, 1, 1)})
        assert res["ok"] is True
        assert c.sent["when"] == "2024-01-01 00:00:00"

    async def test_exception_before_target_logs_exact(self, caplog):
        class C:
            async def post_json(self, *a, **k):
                return 200, {}

        fwd = make_shuffle_forward(
            _Cfg({"ALERT_INGEST_TARGET_URL": "http://x"}), http_client=C()
        )
        loop: dict = {}
        loop["self"] = loop  # circular -> json.dumps raises before target set
        res = await fwd({"alert_id": "a", "payload": loop})
        assert res["ok"] is False
        assert any(
            r.getMessage() == "forward to http://unknown failed: ValueError"
            for r in caplog.records
        )

    def test_credentials_error_exact_message(self):
        with pytest.raises(DestinationPolicyError) as ei:
            _validate_target("http://u:p@h/x", None)
        assert str(ei.value) == "credentials in forward URL are forbidden"

    def test_missing_file_exact_warning(self, monkeypatch, caplog):
        import soar_lab.infrastructure.messaging.shuffle_forward as sf

        monkeypatch.setattr(sf, "WEBHOOK_INFO_PATHS", ["/nonexistent/x.json"])
        with caplog.at_level("WARNING"):
            sf.resolve_target_url(_Cfg({}))
        assert any(
            r.getMessage()
            == "No webhook_info.json found — falling back to default webhook URL"
            for r in caplog.records
        )

    def test_factory_logs_exact_target(self, caplog):
        import logging

        from soar_lab.infrastructure.messaging.shuffle_forward import redact_url

        with caplog.at_level(logging.INFO):
            make_shuffle_forward(
                _Cfg({"ALERT_INGEST_TARGET_URL": "http://x"}), http_client=_OkClient()
            )
        assert any(
            r.getMessage() == f"Admission worker forwards alerts to {redact_url('http://x')}"
            for r in caplog.records
        )
