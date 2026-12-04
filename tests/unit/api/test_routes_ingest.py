#!/usr/bin/env python3
"""Endpoint tests for routes_ingest — admission service fully mocked."""

from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from soar_lab.application.use_cases.alert_admission import (
    AdmissionValidationError,
    BackpressureError,
    IdempotencyConflictError,
    QueueUnavailableError,
)


def _app(svc=None, **state):
    from soar_lab.interfaces.api.auth import require_api_auth
    from soar_lab.interfaces.api.routes_ingest import register_ingest_routes

    app = FastAPI()
    register_ingest_routes(app, admission_service=svc)
    for k, v in state.items():
        setattr(app.state, k, v)
    app.dependency_overrides[require_api_auth] = lambda: {"user": "t"}
    return TestClient(app)


def _svc():
    svc = Mock()
    svc.admit = AsyncMock(return_value={"admission_id": "a1", "status_url": "/x"})
    svc.status = AsyncMock(return_value=None)
    svc.record_workflow_verdict = AsyncMock(return_value=None)
    svc.queue = Mock()
    return svc


class TestSchemaValidators:
    def test_bad_version_ip_hash_hostname_extras(self):
        from soar_lab.interfaces.api.routes_ingest import AlertIngestSchema

        with pytest.raises(Exception, match="schema_version"):
            AlertIngestSchema(schema_version="9.9")
        with pytest.raises(Exception):
            AlertIngestSchema(src_ip="999.999.1.1")
        with pytest.raises(Exception, match="hash"):
            AlertIngestSchema(hash="abc")
        with pytest.raises(Exception, match="hostname"):
            AlertIngestSchema(hostname="-bad-")
        with pytest.raises(Exception, match="extra"):
            AlertIngestSchema(**{f"k{i}": "x" for i in range(70)})
        with pytest.raises(Exception, match="extra"):
            AlertIngestSchema(big="y" * 5000)

    def test_to_alert_dict_normalizes_and_sanitizes(self):
        from soar_lab.interfaces.api.routes_ingest import AlertIngestSchema

        d = AlertIngestSchema(title="t").to_alert_dict()
        assert d["severity"] == 2  # DEFAULT_SEVERITY
        d = AlertIngestSchema(severity="high").to_alert_dict()
        assert d["severity"] == 3


class TestAdmitEndpoint:
    def test_service_unavailable_503(self):
        assert _app(svc=None).post("/api/v1/alerts", json={}).status_code == 503

    def test_accepted_202(self):
        r = _app(svc=_svc()).post("/api/v1/alerts", json={"title": "t"})
        assert r.status_code == 202

    @pytest.mark.parametrize(
        "exc,code",
        [
            (AdmissionValidationError("bad"), 422),
            (IdempotencyConflictError("dup"), 409),
            (BackpressureError("full"), 503),
            (QueueUnavailableError("down"), 503),
        ],
    )
    def test_error_mapping(self, exc, code):
        svc = _svc()
        svc.admit.side_effect = exc
        r = _app(svc=svc).post("/api/v1/alerts", json={})
        assert r.status_code == code
        if code == 503:
            assert r.headers.get("Retry-After") == "5"


class TestSimulateEndpoint:
    """POST /api/v1/alerts/simulate — generated alert through admit()."""

    def test_malicious_admits_generated_alert(self):
        svc = _svc()
        r = _app(svc=svc).post(
            "/api/v1/alerts/simulate", json={"alert_type": "malicious"}
        )
        assert r.status_code == 202
        admitted = svc.admit.call_args.args[0]
        assert admitted["alert_type"] == "ransomware"
        assert admitted["severity"] in (2, 3)

    def test_benign_and_empty_default(self):
        svc = _svc()
        r = _app(svc=svc).post("/api/v1/alerts/simulate", json={"alert_type": "benign"})
        assert r.status_code == 202
        assert svc.admit.call_args.args[0]["alert_type"] == "benign"
        # No body at all -> malicious default
        r = _app(svc=svc).post("/api/v1/alerts/simulate")
        assert r.status_code == 202
        assert svc.admit.call_args.args[0]["alert_type"] == "ransomware"

    def test_invalid_alert_type_422_and_extra_forbidden(self):
        r = _app(svc=_svc()).post("/api/v1/alerts/simulate", json={"alert_type": "evil"})
        assert r.status_code == 422
        r = _app(svc=_svc()).post(
            "/api/v1/alerts/simulate", json={"alert_type": "malicious", "x": 1}
        )
        assert r.status_code == 422

    def test_simulate_error_mapping(self):
        svc = _svc()
        svc.admit.side_effect = BackpressureError("full")
        r = _app(svc=svc).post("/api/v1/alerts/simulate", json={})
        assert r.status_code == 503 and r.headers.get("Retry-After") == "5"

    @pytest.mark.parametrize(
        "exc,code",
        [
            (AdmissionValidationError("bad"), 422),
            (IdempotencyConflictError("dup"), 409),
        ],
    )
    def test_simulate_error_mapping_4xx(self, exc, code):
        svc = _svc()
        svc.admit.side_effect = exc
        r = _app(svc=svc).post("/api/v1/alerts/simulate", json={})
        assert r.status_code == code

    def test_simulate_service_unavailable(self):
        assert _app(svc=None).post("/api/v1/alerts/simulate", json={}).status_code == 503

    def test_openapi_generation_resolves_simulate_model(self):
        """Regression: a route-local Pydantic class leaves an unresolvable
        ForwardRef — /openapi.json 500s and request validation is skipped
        entirely (verified live 2026-11-15)."""
        r = _app(svc=_svc()).get("/openapi.json")
        assert r.status_code == 200
        assert "/api/v1/alerts/simulate" in r.json()["paths"]


class TestCallbackAndStatus:
    def test_callback_404_and_ok(self):
        svc = _svc()
        svc.record_workflow_verdict.side_effect = [None, {"status": "workflow_accepted"}]
        c = _app(svc=svc, config_provider=Mock(get=Mock(return_value=None)))
        body = {"admission_id": "a1", "outcome": "accepted"}
        assert c.post("/api/v1/alerts/callback", json=body).status_code == 404
        r = c.post("/api/v1/alerts/callback", json=body)
        assert r.json()["status"] == "workflow_accepted"

    def test_status_404_and_record(self):
        svc = _svc()
        svc.status.side_effect = [{"x": 1}, None]
        c = _app(svc=svc)
        assert c.get("/api/v1/alerts/a1").json() == {"x": 1}
        assert c.get("/api/v1/alerts/nope").status_code == 404


class TestQueueEndpoints:
    def test_dlq_and_metrics(self):
        svc = _svc()
        svc.queue.dlq_size = AsyncMock(return_value=2)
        svc.queue.dlq_list = AsyncMock(return_value=[{"id": "d1"}])
        svc.queue.dlq_redrive = AsyncMock(side_effect=[True, False])
        svc.queue.dlq_purge = AsyncMock(return_value=3)
        svc.queue.metrics = AsyncMock(return_value={"depth": 5})
        c = _app(svc=svc)

        r = c.get("/api/v1/queue/dlq")
        assert r.json() == {"size": 2, "entries": [{"id": "d1"}]}
        assert c.post("/api/v1/queue/dlq/redrive", json={"dlq_entry_id": "d1"}).json() == {
            "redriven": True,
            "dlq_entry_id": "d1",
        }
        assert c.post("/api/v1/queue/dlq/redrive", json={"dlq_entry_id": "x"}).status_code == 404
        assert c.delete("/api/v1/queue/dlq").json() == {"purged": 3}
        assert c.get("/api/v1/queue/metrics").json() == {"depth": 5}

    def test_queue_missing_503(self):
        svc = _svc()
        svc.queue = None
        assert _app(svc=svc).get("/api/v1/queue/dlq").status_code == 503


class TestAlertSearch:
    """GET /api/v1/alerts/search — ES-backed ops-center search."""

    def _es(self):
        es = Mock()
        es.search = Mock(
            return_value={
                "hits": {
                    "total": {"value": 1},
                    "hits": [{"_id": "d1", "_source": {"alert_id": "A1"}}],
                }
            }
        )
        return es

    def test_no_es_503(self):
        assert _app(svc=_svc()).get("/api/v1/alerts/search").status_code == 503

    def test_search_builds_terms_and_returns(self):
        es = self._es()
        c = _app(svc=_svc(), elasticsearch_client=es)
        r = c.get("/api/v1/alerts/search?alert_id=A1&status=open&hostname=h1&q=foo&limit=5")
        assert r.status_code == 200
        assert r.json()["alerts"] == [{"alert_id": "A1", "_id": "d1"}]
        must = es.search.call_args.kwargs["query"]["bool"]["must"]
        assert {"term": {"alert_id": "A1"}} in must
        assert {"term": {"status": "open"}} in must
        assert {"term": {"hostname": "h1"}} in must
        assert any("query_string" in m for m in must)
        assert es.search.call_args.kwargs["size"] == 5

    def test_match_all_when_no_filters(self):
        es = self._es()
        c = _app(svc=_svc(), elasticsearch_client=es)
        assert c.get("/api/v1/alerts/search").status_code == 200
        assert es.search.call_args.kwargs["query"]["bool"]["must"] == [{"match_all": {}}]

    def test_es_error_502(self):
        es = self._es()
        es.search.side_effect = RuntimeError("es down")
        c = _app(svc=_svc(), elasticsearch_client=es)
        r = c.get("/api/v1/alerts/search")
        assert r.status_code == 502 and "es down" in r.json()["detail"]

    def test_q_is_escaped_before_query_string(self):
        """Lucene metacharacters in ``q`` must not reach ES raw — an
        unbalanced ``{`` used to surface as a downstream 502."""
        es = self._es()
        c = _app(svc=_svc(), elasticsearch_client=es)
        r = c.get("/api/v1/alerts/search?q=%7B%22a%22%3A%7D")
        assert r.status_code == 200
        must = es.search.call_args.kwargs["query"]["bool"]["must"]
        qs = next(m["query_string"]["query"] for m in must if "query_string" in m)
        assert qs == r"\{\"a\"\:\}"
        # whitespace-only q is ignored rather than sent to ES
        es.search.reset_mock()
        assert c.get("/api/v1/alerts/search?q=%20%20").status_code == 200
        assert es.search.call_args.kwargs["query"]["bool"]["must"] == [{"match_all": {}}]


class TestAlertAggregations:
    def _es(self, aggs=None):
        es = Mock()
        es.search = Mock(
            return_value={
                "aggregations": aggs
                or {
                    "by_type": {"buckets": [{"key": "ransomware", "doc_count": 4}]},
                    "by_status": {"buckets": []},
                    "by_host": {"buckets": [{"key": "ws1", "doc_count": 2}]},
                    "by_technique": {"buckets": []},
                    "per_hour": {
                        "buckets": [{"key": 1, "key_as_string": "t0", "doc_count": 3}]
                    },
                }
            }
        )
        return es

    def test_no_es_503(self):
        assert _app(svc=_svc()).get("/api/v1/alerts/aggregations").status_code == 503

    def test_buckets_and_intervals(self):
        es = self._es()
        c = _app(svc=_svc(), elasticsearch_client=es)
        r = c.get("/api/v1/alerts/aggregations?hours=2")
        d = r.json()
        assert r.status_code == 200
        assert d["by_type"] == [{"key": "ransomware", "count": 4}]
        assert d["by_host"] == [{"key": "ws1", "count": 2}]
        assert d["per_hour"] == [{"ts": "t0", "count": 3}]
        assert d["interval"] == "5m"
        # range window honored
        rng = es.search.call_args.kwargs["query"]["range"]["@timestamp"]["gte"]
        assert rng == "now-2h"

    @pytest.mark.parametrize(
        "hours,interval",
        [(1, "1m"), (3, "5m"), (24, "1h"), (48, "1h"), (49, "1d"), (9999, "1d")],
    )
    def test_interval_ladder_and_clamp(self, hours, interval):
        es = self._es()
        c = _app(svc=_svc(), elasticsearch_client=es)
        d = c.get(f"/api/v1/alerts/aggregations?hours={hours}").json()
        assert d["interval"] == interval
        assert d["hours"] == min(hours, 720)

    def test_es_error_502(self):
        es = self._es()
        es.search.side_effect = RuntimeError("boom")
        c = _app(svc=_svc(), elasticsearch_client=es)
        assert c.get("/api/v1/alerts/aggregations").status_code == 502


class TestAlertTimeline:
    def _es(self, doc):
        es = Mock()
        es.search_by_alert_id = Mock(return_value=doc)
        return es

    def test_no_es_503(self):
        assert _app(svc=_svc()).get("/api/v1/alerts/A1/timeline").status_code == 503

    def test_not_found_404(self):
        c = _app(svc=_svc(), elasticsearch_client=self._es(None))
        assert c.get("/api/v1/alerts/nope/timeline").status_code == 404

    def test_stages_deduped_sorted_status_appended(self):
        doc = {
            "detection_time": "2026-01-01T00:00:02Z",
            "timestamp": "2026-01-01T00:00:01Z",
            "@timestamp": "2026-01-01T00:00:02Z",  # dup ts -> deduped
            "status": "done",
        }
        c = _app(svc=_svc(), elasticsearch_client=self._es(doc))
        d = c.get("/api/v1/alerts/A1/timeline").json()
        stages = [s["stage"] for s in d["stages"]]
        assert stages == ["received", "detected", "status"]
        assert d["stages"][-1]["value"] == "done"
        assert d["document"]["status"] == "done"

    def test_es_error_502(self):
        es = self._es(None)
        es.search_by_alert_id.side_effect = RuntimeError("x")
        c = _app(svc=_svc(), elasticsearch_client=es)
        assert c.get("/api/v1/alerts/A1/timeline").status_code == 502

    def test_doc_without_timestamps_yields_status_only(self):
        c = _app(svc=_svc(), elasticsearch_client=self._es({"status": "open"}))
        d = c.get("/api/v1/alerts/A1/timeline").json()
        assert d["stages"] == [{"stage": "status", "value": "open"}]


class TestAuditExport:
    def _svc_with_keys(self):
        from types import SimpleNamespace

        from cryptography.hazmat.primitives.asymmetric import rsa

        km = SimpleNamespace(
            _key=rsa.generate_private_key(public_exponent=65537, key_size=2048),
            kid="k1",
        )
        svc = Mock()
        svc.audit = Mock(events=[{"e": 1}, {"e": 2}, {"e": 3}])
        svc._rsa_key_manager = km
        return svc

    def test_no_keymanager_503(self):
        c = _app(svc=_svc())
        c.app.state.auth_service = Mock(audit=Mock(events=[]), _rsa_key_manager=None)
        assert c.get("/api/v1/audit/export").status_code == 503

    def test_signed_export(self):
        import base64
        import hashlib
        import json as _json

        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding

        svc = self._svc_with_keys()
        c = _app(svc=_svc())
        c.app.state.auth_service = svc
        r = c.get("/api/v1/audit/export?limit=2")
        assert r.status_code == 200
        d = r.json()
        assert d["count"] == 2 and d["events"] == [{"e": 2}, {"e": 3}]
        canonical = _json.dumps(
            [{"e": 2}, {"e": 3}], sort_keys=True, separators=(",", ":")
        ).encode()
        assert d["sha256"] == hashlib.sha256(canonical).hexdigest()
        # signature verifies with the public key
        pub = svc._rsa_key_manager._key.public_key()
        pub.verify(
            base64.b64decode(d["signature"]),
            canonical,
            padding.PKCS1v15(),
            hashes.SHA256(),
        )
        assert d["alg"] == "RS256" and d["kid"] == "k1"

    def test_callable_keymanager_resolved(self):
        svc = self._svc_with_keys()
        real_km = svc._rsa_key_manager
        svc._rsa_key_manager = lambda: real_km  # callable -> invoked
        c = _app(svc=_svc())
        c.app.state.auth_service = svc
        assert c.get("/api/v1/audit/export").status_code == 200


class TestCertExpiry:
    def _write_cert(self, path, days_left):
        import datetime as dt

        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        now = dt.datetime.now(dt.UTC)
        cert = (
            x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "t")]))
            .issuer_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "t")]))
            .public_key(key.public_key())
            .serial_number(1)
            .not_valid_before(now - dt.timedelta(days=1))
            .not_valid_after(now + dt.timedelta(days=days_left))
            .sign(key, hashes.SHA256())
        )
        path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))

    def test_empty_dir(self, tmp_path, monkeypatch):
        monkeypatch.setenv("LAB_CERTS_DIR", str(tmp_path))
        c = _app(svc=_svc())
        d = c.get("/api/v1/config/certs").json()
        assert d == {
            "certs": [],
            "soonest_days_left": None,
            "thresholds": {"warn": 30, "alert": 15, "critical": 7},
        }

    def test_severity_buckets_and_soonest(self, tmp_path, monkeypatch):
        for days, name in [(40, "a.crt"), (20, "b.crt"), (10, "c.pem"), (3, "d.crt")]:
            self._write_cert(tmp_path / name, days)
        monkeypatch.setenv("LAB_CERTS_DIR", str(tmp_path))
        c = _app(svc=_svc())
        d = c.get("/api/v1/config/certs").json()
        sev = {e["file"]: e["severity"] for e in d["certs"]}
        assert sev == {"a.crt": "ok", "b.crt": "warn", "c.pem": "alert", "d.crt": "critical"}
        assert d["soonest_days_left"] == min(e["days_left"] for e in d["certs"])
        assert all("subject" in e and "expires" in e for e in d["certs"])

    def test_malformed_cert_recorded_not_raised(self, tmp_path, monkeypatch):
        (tmp_path / "bad.crt").write_bytes(b"not a cert")
        monkeypatch.setenv("LAB_CERTS_DIR", str(tmp_path))
        c = _app(svc=_svc())
        d = c.get("/api/v1/config/certs").json()
        assert d["certs"] == [{"file": "bad.crt", "error": "ValueError"}]


class TestAuditAndConfig:
    def test_audit_trail_variants(self):
        c = _app(svc=_svc())
        # no auth_service -> empty
        assert c.get("/api/v1/audit").json() == {"size": 0, "events": []}
        c.app.state.auth_service = Mock(audit=Mock(events=[{"e": i} for i in range(3)]))
        r = c.get("/api/v1/audit?limit=2").json()
        assert r["size"] == 3 and len(r["events"]) == 2

    def test_config_dump_variants(self):
        c = _app(svc=_svc())
        assert c.get("/api/v1/config").json() == {"values": {}, "redacted": True}
        c.app.state.config_provider = object()  # no get_all
        assert c.get("/api/v1/config").json() == {"values": {}, "redacted": True}
        c.app.state.config_provider = Mock(get_all=Mock(return_value={"A": "1"}))
        assert c.get("/api/v1/config").json()["values"] == {"A": "1"}


class TestSchemaValidPaths:
    def test_valid_ip_version_severity_none_hostname(self):
        from soar_lab.interfaces.api.routes_ingest import AlertIngestSchema

        s = AlertIngestSchema(
            schema_version="1.0",
            src_ip="10.0.0.1",
            severity=None,
            hostname="web-01",
            domain="example.com",
        )
        assert s.src_ip == "10.0.0.1"

    def test_valid_hash_lengths_accepted(self):
        from soar_lab.interfaces.api.routes_ingest import AlertIngestSchema

        assert AlertIngestSchema(hash="a" * 32).hash == "a" * 32
        assert AlertIngestSchema(hash="b" * 64).hash == "b" * 64
        assert AlertIngestSchema(src_ip=None).src_ip is None

    def test_invalid_severity_raises_value_error(self):
        from soar_lab.interfaces.api.routes_ingest import AlertIngestSchema

        with pytest.raises(Exception):
            AlertIngestSchema(severity="bogus-tier")

    def test_short_extra_fields_pass_model_validator(self):
        from soar_lab.interfaces.api.routes_ingest import AlertIngestSchema

        s = AlertIngestSchema(title="t", custom_field="ok", num=1)
        assert s.title == "t"


class TestNonceBackendFallback:
    def test_redis_nonce_store_ctor_error_falls_back(self, monkeypatch):
        import soar_lab.interfaces.api.routes_ingest as ri
        from soar_lab.security.webhook_signing import sign_request

        class BoomStore:
            def __init__(self, *a, **kw):
                raise RuntimeError("ctor fail")

        monkeypatch.setattr(
            "soar_lab.security.webhook_signing.RedisNonceStore", BoomStore
        )
        secret = "s" * 40
        cp = Mock()
        cp.get = Mock(
            side_effect=lambda k: {
                "CALLBACK_HMAC_KEY": secret,
                "CALLBACK_HMAC_KEY_ID": "wf-callback-1",
            }.get(k)
        )
        app = FastAPI()
        svc = _svc()
        svc.record_workflow_verdict = AsyncMock(return_value={"status": "ok"})
        ri.register_ingest_routes(app, admission_service=svc)
        app.state.config_provider = cp
        app.state.redis_client = object()  # truthy -> attempts RedisNonceStore
        from soar_lab.interfaces.api.auth import require_api_auth

        app.dependency_overrides[require_api_auth] = lambda: {"user": "t"}
        body = b'{"admission_id":"a1","outcome":"accepted"}'
        headers = sign_request(
            secret,
            method="POST",
            path="/api/v1/alerts/callback",
            body=body,
            key_id="wf-callback-1",
        )
        headers["content-type"] = "application/json"
        # falls back to the in-memory nonce store -> signature still verifies
        r = TestClient(app).post(
            "/api/v1/alerts/callback", content=body, headers=headers
        )
        assert r.status_code == 200

    def test_sync_redis_client_falls_back(self, monkeypatch):
        """Regression: app.state.redis_client is the SYNC client (used by
        sync stores). RedisNonceStore.claim awaits client.set -> TypeError
        inside claim -> NONCE_STORE_DOWN -> every signed callback 401'd
        (observed live before the coroutine-client gate)."""
        import soar_lab.interfaces.api.routes_ingest as ri
        from soar_lab.security.webhook_signing import sign_request

        class SyncRedis:
            def set(self, *a, **kw):  # sync signature — must be skipped
                return True

        secret = "s" * 40
        cp = Mock()
        cp.get = Mock(
            side_effect=lambda k: {
                "CALLBACK_HMAC_KEY": secret,
                "CALLBACK_HMAC_KEY_ID": "wf-callback-1",
            }.get(k)
        )
        app = FastAPI()
        svc = _svc()
        svc.record_workflow_verdict = AsyncMock(return_value={"status": "ok"})
        ri.register_ingest_routes(app, admission_service=svc)
        app.state.config_provider = cp
        app.state.redis_client = SyncRedis()  # sync — must NOT reach the store
        from soar_lab.interfaces.api.auth import require_api_auth

        app.dependency_overrides[require_api_auth] = lambda: {"user": "t"}
        body = b'{"admission_id":"a1","outcome":"accepted"}'
        headers = sign_request(
            secret, method="POST", path="/api/v1/alerts/callback",
            body=body, key_id="wf-callback-1",
        )
        headers["content-type"] = "application/json"
        r = TestClient(app).post(
            "/api/v1/alerts/callback", content=body, headers=headers
        )
        assert r.status_code == 200

    def test_async_redis_client_preferred(self, monkeypatch):
        """app.state.async_redis_client (published by the admission
        worker lifecycle) is the nonce backend when present — verified
        via a spy store recording which client it wrapped."""
        import soar_lab.interfaces.api.routes_ingest as ri
        from soar_lab.security.webhook_signing import sign_request

        seen = {}

        class SpyStore:
            def __init__(self, client):
                seen["client"] = client

            async def claim(self, nonce, ttl_s=660):
                return True

        monkeypatch.setattr(
            "soar_lab.security.webhook_signing.RedisNonceStore", SpyStore
        )
        secret = "s" * 40
        cp = Mock()
        cp.get = Mock(
            side_effect=lambda k: {
                "CALLBACK_HMAC_KEY": secret,
                "CALLBACK_HMAC_KEY_ID": "wf-callback-1",
            }.get(k)
        )

        class AsyncRedis:
            async def set(self, *a, **kw):
                return True

        class SyncRedis:
            def set(self, *a, **kw):
                return True

        app = FastAPI()
        svc = _svc()
        svc.record_workflow_verdict = AsyncMock(return_value={"status": "ok"})
        ri.register_ingest_routes(app, admission_service=svc)
        app.state.config_provider = cp
        app.state.redis_client = SyncRedis()  # sync present but must lose
        async_client = AsyncRedis()
        app.state.async_redis_client = async_client
        from soar_lab.interfaces.api.auth import require_api_auth

        app.dependency_overrides[require_api_auth] = lambda: {"user": "t"}
        body = b'{"admission_id":"a1","outcome":"accepted"}'
        headers = sign_request(
            secret, method="POST", path="/api/v1/alerts/callback",
            body=body, key_id="wf-callback-1",
        )
        headers["content-type"] = "application/json"
        r = TestClient(app).post(
            "/api/v1/alerts/callback", content=body, headers=headers
        )
        assert r.status_code == 200
        assert seen["client"] is async_client


class TestCallbackSignatureGate:
    def _app_with_hmac(self, cp, redis_client=None):
        from soar_lab.interfaces.api.auth import require_api_auth
        from soar_lab.interfaces.api.routes_ingest import register_ingest_routes

        app = FastAPI()
        svc = _svc()
        svc.record_workflow_verdict = AsyncMock(
            return_value={"status": "forwarded"}
        )
        register_ingest_routes(app, admission_service=svc)
        app.state.config_provider = cp
        if redis_client is not None:
            app.state.redis_client = redis_client
        app.dependency_overrides[require_api_auth] = lambda: {"user": "t"}
        return TestClient(app)

    def test_no_hmac_key_passes_through(self):
        cp = Mock()
        cp.get = Mock(return_value=None)
        r = self._app_with_hmac(cp).post(
            "/api/v1/alerts/callback", json={"admission_id": "a1", "outcome": "accepted"}
        )
        assert r.status_code == 200

    def test_bad_signature_401(self):
        cp = Mock()
        cp.get = Mock(
            side_effect=lambda k: "s" * 40 if k == "CALLBACK_HMAC_KEY" else None
        )
        r = self._app_with_hmac(cp).post(
            "/api/v1/alerts/callback",
            json={"admission_id": "a1", "outcome": "accepted"},
            headers={
                "X-SOAR-Signature-Version": "v1",
                "X-SOAR-Key-Id": "wf-callback-1",
                "X-SOAR-Timestamp": "1",
                "X-SOAR-Nonce": "n",
                "X-SOAR-Content-SHA256": "0" * 64,
                "X-SOAR-Signature": "v1=" + "0" * 64,
            },
        )
        assert r.status_code == 401

    def test_valid_signature_200_with_redis_nonce(self):
        from soar_lab.security.webhook_signing import sign_request

        secret = "s" * 40
        cp = Mock()
        cp.get = Mock(
            side_effect=lambda k: {
                "CALLBACK_HMAC_KEY": secret,
                "CALLBACK_HMAC_KEY_ID": "wf-callback-1",
            }.get(k)
        )
        body = b'{"admission_id":"a1","outcome":"accepted"}'
        headers = sign_request(
            secret,
            method="POST",
            path="/api/v1/alerts/callback",
            body=body,
            key_id="wf-callback-1",
        )

        class FakeRedis:
            async def set(self, *a, **kw):
                return True

        headers["content-type"] = "application/json"
        r = self._app_with_hmac(cp, redis_client=FakeRedis()).post(
            "/api/v1/alerts/callback", content=body, headers=headers
        )
        assert r.status_code == 200

    def test_nonce_backend_falls_back_on_redis_error(self):
        from soar_lab.security.webhook_signing import sign_request

        secret = "s" * 40
        cp = Mock()
        cp.get = Mock(
            side_effect=lambda k: {
                "CALLBACK_HMAC_KEY": secret,
                "CALLBACK_HMAC_KEY_ID": "wf-callback-1",
            }.get(k)
        )
        body = b'{"admission_id":"a1","outcome":"accepted"}'
        headers = sign_request(
            secret,
            method="POST",
            path="/api/v1/alerts/callback",
            body=body,
            key_id="wf-callback-1",
        )

        class ExplodingRedis:
            async def set(self, *a, **kw):
                raise RuntimeError("down")

        # RedisNonceStore raising inside claim -> 401, not a crash
        r = self._app_with_hmac(cp, redis_client=ExplodingRedis()).post(
            "/api/v1/alerts/callback", content=body, headers=headers
        )
        assert r.status_code == 401

    def test_unknown_key_id_resolver_returns_none_401(self):
        from soar_lab.security.webhook_signing import sign_request

        secret = "s" * 40
        cp = Mock()
        cp.get = Mock(
            side_effect=lambda k: {
                "CALLBACK_HMAC_KEY": secret,
                "CALLBACK_HMAC_KEY_ID": "wf-callback-1",
            }.get(k)
        )
        body = b'{"admission_id":"a1","outcome":"accepted"}'
        headers = sign_request(
            secret,
            method="POST",
            path="/api/v1/alerts/callback",
            body=body,
            key_id="unknown-kid",
        )
        headers["content-type"] = "application/json"
        r = self._app_with_hmac(cp).post(
            "/api/v1/alerts/callback", content=body, headers=headers
        )
        assert r.status_code == 401

    def test_prev_key_rotation_grace_verifies(self):
        from soar_lab.security.webhook_signing import sign_request

        prev = "p" * 40
        cp = Mock()
        cp.get = Mock(
            side_effect=lambda k: {
                "CALLBACK_HMAC_KEY": "s" * 40,
                "CALLBACK_HMAC_KEY_ID": "wf-callback-2",
                "CALLBACK_HMAC_KEY_PREV": prev,
            }.get(k)
        )
        body = b'{"admission_id":"a1","outcome":"accepted"}'
        headers = sign_request(
            prev,
            method="POST",
            path="/api/v1/alerts/callback",
            body=body,
            key_id="wf-callback-1",
        )
        headers["content-type"] = "application/json"
        r = self._app_with_hmac(cp).post(
            "/api/v1/alerts/callback", content=body, headers=headers
        )
        assert r.status_code == 200
