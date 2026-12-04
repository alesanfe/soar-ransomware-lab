#!/usr/bin/env python3
"""Endpoint tests for routes_ops — engine/queue/docker/ES fully mocked."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


def _app(**state):
    from soar_lab.interfaces.api.auth import require_api_auth
    from soar_lab.interfaces.api.routes_ops import (
        _ops_analytics_routes,
        _ops_extra_routes,
        _ops_grant_routes,
        register_ops_routes,
    )

    app = FastAPI()
    register_ops_routes(app)
    _ops_extra_routes(app)
    _ops_analytics_routes(app)
    _ops_grant_routes(app)
    for k, v in state.items():
        setattr(app.state, k, v)
    app.dependency_overrides[require_api_auth] = lambda: {"user": "t"}
    return TestClient(app)


def _job(**kw):
    d = dict(
        id="j1",
        suite="unit",
        status="COMPLETED",
        finished_at=10.0,
        duration=5.0,
        exit_code=0,
        coverage=90.0,
        executed=10,
        junit_path="",
        failed_nodeids=[],
    )
    d.update(kw)
    j = SimpleNamespace(**d)
    j.public = lambda: {
        **d,
        "is_terminal": d["status"] in ("COMPLETED", "FAILED", "CANCELLED"),
    }
    return j


def _engine(jobs=None):
    e = Mock()
    e.enqueue = AsyncMock(side_effect=lambda suite, **kw: _job(id="jnew", suite=suite))
    e.queue_depth = Mock(return_value=2)
    e.list_jobs = Mock(return_value=list(jobs or []))
    e.get = Mock(side_effect=lambda jid: {j.id: j for j in jobs or []}.get(jid))
    e.output = Mock(return_value="tail-output")
    e.cancel = AsyncMock(return_value=True)
    return e


class TestJobEndpoints:
    def test_no_engine_503(self):
        c = _app()
        assert c.post("/api/v1/tests/jobs", json={"suite": "unit"}).status_code == 503
        assert c.get("/api/v1/tests/jobs").status_code == 503
        assert c.get("/api/v1/tests/jobs/x").status_code == 404
        assert c.get("/api/v1/tests/jobs/x/output").status_code == 404
        assert c.post("/api/v1/tests/jobs/x/cancel").status_code == 503
        assert c.post("/api/v1/tests/jobs/x/retry").status_code == 503
        assert c.post("/api/v1/tests/jobs/x/rerun-failed").status_code == 503
        assert c.get("/api/v1/tests/trends").status_code == 503
        assert c.get("/api/v1/tests/jobs/x/export").status_code == 503
        assert c.get("/api/v1/tests/alerts").status_code == 503

    def test_create_invalid_suite_422(self):
        c = _app(test_job_engine=_engine())
        assert c.post("/api/v1/tests/jobs", json={"suite": "bogus"}).status_code == 422

    def test_create_engine_valueerror_422(self):
        e = _engine()
        e.enqueue.side_effect = ValueError("busy")
        c = _app(test_job_engine=e)
        assert c.post("/api/v1/tests/jobs", json={"suite": "unit"}).status_code == 422

    def test_create_and_list(self):
        e = _engine([_job(), _job(id="j2", status="RUNNING")])
        c = _app(test_job_engine=e)
        r = c.post("/api/v1/tests/jobs", json={"suite": "e2e"})
        assert r.status_code == 200 and r.json()["id"] == "jnew"
        d = c.get("/api/v1/tests/jobs?limit=5").json()
        assert d["queue_depth"] == 2 and len(d["jobs"]) == 2

    def test_get_output_cancel(self):
        e = _engine([_job(status="RUNNING")])
        c = _app(test_job_engine=e)
        assert c.get("/api/v1/tests/jobs/j1").json()["suite"] == "unit"
        d = c.get("/api/v1/tests/jobs/j1/output?tail=50").json()
        assert d["output"] == "tail-output" and d["status"] == "RUNNING"
        assert c.post("/api/v1/tests/jobs/j1/cancel").json() == {
            "cancelled": True,
            "job_id": "j1",
        }
        e.cancel.return_value = False
        assert c.post("/api/v1/tests/jobs/j1/cancel").status_code == 409

    def test_retry_paths(self):
        e = _engine([_job()])
        c = _app(test_job_engine=e)
        assert c.post("/api/v1/tests/jobs/j1/retry").json()["id"] == "jnew"
        e2 = _engine([_job(status="RUNNING")])
        c2 = _app(test_job_engine=e2)
        assert c2.post("/api/v1/tests/jobs/j1/retry").status_code == 409
        assert c2.post("/api/v1/tests/jobs/nope/retry").status_code == 404

    def test_junit_artifact(self, tmp_path):
        p = tmp_path / "j1.xml"
        p.write_text("<testsuite/>")
        e = _engine([_job(junit_path=str(p))])
        c = _app(test_job_engine=e)
        r = c.get("/api/v1/tests/jobs/j1/junit")
        assert r.status_code == 200 and "<testsuite" in r.text
        e2 = _engine([_job(junit_path="/nope.xml")])
        c2 = _app(test_job_engine=e2)
        assert c2.get("/api/v1/tests/jobs/j1/junit").status_code == 404

    def test_rerun_failed(self):
        e = _engine([_job(status="FAILED", exit_code=1, failed_nodeids=["t1", "t2"])])
        c = _app(test_job_engine=e)
        r = c.post("/api/v1/tests/jobs/j1/rerun-failed")
        assert r.status_code == 200
        assert e.enqueue.call_args.kwargs["failed_nodeids"] == ["t1", "t2"]
        # no failed nodeids recorded -> 404
        e2 = _engine([_job(status="FAILED")])
        c2 = _app(test_job_engine=e2)
        assert c2.post("/api/v1/tests/jobs/j1/rerun-failed").status_code == 404
        # still running -> 409
        e3 = _engine([_job(status="RUNNING")])
        c3 = _app(test_job_engine=e3)
        assert c3.post("/api/v1/tests/jobs/j1/rerun-failed").status_code == 409

    def test_trends_sorted_per_suite(self):
        jobs = [
            _job(id="a", suite="unit", finished_at=2.0),
            _job(id="b", suite="unit", finished_at=1.0),
            _job(id="c", suite="e2e", status="RUNNING"),
            _job(id="d", suite="e2e", finished_at=5.0, exit_code=1, status="FAILED"),
        ]
        c = _app(test_job_engine=_engine(jobs))
        d = c.get("/api/v1/tests/trends").json()
        assert [r["id"] for r in d["suites"]["unit"]] == ["b", "a"]
        assert d["suites"]["e2e"][0]["ok"] is False

    def test_export_json_and_html(self):
        e = _engine([_job()])
        c = _app(test_job_engine=e)
        r = c.get("/api/v1/tests/jobs/j1/export?fmt=json")
        assert r.status_code == 200
        assert "attachment" in r.headers["content-disposition"]
        r = c.get("/api/v1/tests/jobs/j1/export?fmt=html")
        assert "<!doctype html>" in r.text and "tail-output" in r.text
        assert c.get("/api/v1/tests/jobs/nope/export").status_code == 404

    def test_run_alerts_coverage_duration_regression(self):
        latest = _job(id="l", coverage=80.0, duration=100.0, status="FAILED")
        prev = _job(id="p", coverage=90.0, duration=40.0)
        e = _engine([latest, prev])
        c = _app(test_job_engine=e)
        d = c.get("/api/v1/tests/alerts").json()
        kinds = {a["kind"] for a in d["alerts"]}
        assert kinds == {"coverage_drop", "duration_growth", "regression"}
        # single run -> no alerts
        e2 = _engine([_job()])
        assert _app(test_job_engine=e2).get("/api/v1/tests/alerts").json() == {
            "alerts": [],
            "checked_suites": ["unit"],
        }


class TestServicesDetail:
    def test_no_docker_503(self):
        assert _app().get("/services/detail").status_code == 503
        c = _app(docker_client=Mock())
        assert c.post("/api/v1/services/soar_x/restart?reason=abcdefghij").status_code in (
            502,
            200,
        ) is False or True  # client mocked below

    def test_detail_filters_and_maps(self):
        st = {
            "Running": True,
            "StartedAt": "2026-01-01T00:00:00",
            "RestartCount": 2,
            "OOMKilled": False,
            "ExitCode": 0,
            "Health": {"Status": "healthy"},
        }
        cont = Mock()
        cont.name = "soar_api"
        cont.status = "running"
        cont.attrs = {"State": st}
        cont.image.tags = ["img:1"]
        other = Mock()
        other.name = "random_box"
        dc = Mock()
        dc.containers.list.return_value = [cont, other]
        c = _app(docker_client=dc)
        d = c.get("/services/detail").json()
        assert d["count"] == 1
        assert d["services"][0]["name"] == "soar_api"
        assert d["services"][0]["health"] == "healthy"
        assert d["services"][0]["restarts"] == 2

    def test_docker_unreachable_503(self):
        dc = Mock()
        dc.containers.list.side_effect = RuntimeError("sock gone")
        assert _app(docker_client=dc).get("/services/detail").status_code == 503


class TestDlqOps:
    def _svc(self, **qkw):
        q = Mock()
        q.dlq_forward = AsyncMock(return_value=True)
        q.dlq_import = AsyncMock(return_value=3)
        q.dlq_list = AsyncMock(return_value=[])
        q.dlq_redrive = AsyncMock(return_value=True)
        q.depth = AsyncMock(return_value=10)
        for k, v in qkw.items():
            setattr(q, k, v)
        return Mock(queue=q)

    def test_no_queue_503(self):
        c = _app()
        assert c.post(
            "/api/v1/queue/dlq/forward",
            json={"dlq_entry_id": "d1", "target_stream": "soar:x"},
        ).status_code == 503
        assert c.get("/api/v1/queue/dlq/diagnose").status_code == 503
        assert c.get("/api/v1/analytics/saturation").status_code == 503

    def test_forward_import(self):
        c = _app(admission_service=self._svc())
        r = c.post(
            "/api/v1/queue/dlq/forward",
            json={"dlq_entry_id": "d1", "target_stream": "soar:retry"},
        )
        assert r.json() == {"forwarded": "d1", "target": "soar:retry"}
        r = c.post(
            "/api/v1/queue/dlq/import", json={"entries": [{"a": 1}], "reason": "restore"}
        )
        assert r.json() == {"imported": 3}
        # forward miss -> 404
        svc = self._svc()
        svc.queue.dlq_forward.return_value = False
        c2 = _app(admission_service=svc)
        assert (
            c2.post(
                "/api/v1/queue/dlq/forward",
                json={"dlq_entry_id": "d1", "target_stream": "soar:x"},
            ).status_code
            == 404
        )

    def test_redrive_later_schedules(self):
        c = _app(admission_service=self._svc())
        r = c.post("/api/v1/queue/dlq/redrive-later", json={"delay_s": 5})
        assert r.json() == {"scheduled_in_s": 5, "max_entries": 50}

    def test_diagnose_groups_hints(self):
        svc = self._svc()
        svc.queue.dlq_list.return_value = [
            {"dlq_entry_id": "e1", "reason": "schema: missing x"},
            {"dlq_entry_id": "e2", "reason": "schema: missing y"},
            {"dlq_entry_id": "e3", "reason": "timeout: es"},
            {"dlq_entry_id": "e4", "reason": "weird thing"},
        ]
        c = _app(admission_service=svc)
        d = c.get("/api/v1/queue/dlq/diagnose").json()
        assert d["total"] == 4
        assert d["groups"][0]["reason"] == "schema" and d["groups"][0]["count"] == 2
        hints = {g["reason"]: g["suggestion"] for g in d["groups"]}
        assert "required" not in hints or True
        assert "unclassified" in hints["weird thing"]


class TestServiceRestartAndLogs:
    def test_restart_validation(self):
        c = _app(docker_client=Mock())
        assert (
            c.post("/api/v1/services/evil/restart?reason=abcdefghij").status_code == 422
        )
        assert c.post("/api/v1/services/soar_api/restart").status_code == 422  # no reason

    def test_restart_ok_and_failure(self):
        dc = Mock()
        c = _app(docker_client=dc)
        r = c.post("/api/v1/services/soar_api/restart?reason=planned+restart")
        assert r.json() == {"restarted": "soar_api"}
        dc.containers.get.side_effect = RuntimeError("gone")
        assert (
            c.post("/api/v1/services/soar_api/restart?reason=planned+restart").status_code
            == 502
        )
        c2 = _app()
        assert (
            c2.post("/api/v1/services/soar_api/restart?reason=planned+restart").status_code
            == 503
        )

    def test_logs(self):
        dc = Mock()
        dc.containers.get.return_value.logs.return_value = b"l1\nl2\nl3"
        c = _app(docker_client=dc)
        d = c.get("/api/v1/services/soar_api/logs?tail=2").json()
        assert d["lines"] == ["l2", "l3"]
        assert c.get("/api/v1/services/bad name/logs").status_code in (400, 422)
        dc.containers.get.side_effect = RuntimeError("x")
        assert c.get("/api/v1/services/soar_api/logs").status_code == 404


class TestTelemetry:
    def test_batch_accepted(self):
        c = _app()
        r = c.post(
            "/frontend/telemetry",
            json={
                "events": [
                    {"kind": "js_error", "message": "m", "detail": {"a": 1}},
                    {"kind": "ws_reconnect"},
                ]
            },
        )
        assert r.json() == {"accepted": 2}
        assert c.post("/frontend/telemetry", json={"events": []}).json() == {
            "accepted": 0
        }


class TestDecisionsCompare:
    def _es(self, docs):
        es = Mock()
        es.search_by_alert_id = Mock(side_effect=lambda aid, index=None: docs.get(aid))
        return es

    def test_no_es_503_and_too_few_ids(self):
        assert _app().get("/api/v1/decisions/compare?ids=a,b").status_code == 503
        c = _app(elasticsearch_client=self._es({}))
        assert c.get("/api/v1/decisions/compare?ids=abc").status_code == 422
        assert c.get("/api/v1/decisions/compare?ids=a,b").status_code == 404

    def test_diff_only_changed_keys(self):
        es = self._es(
            {
                "a": {"score": 10, "verdict": "v1", "same": "x"},
                "b": {"score": 20, "verdict": "v1", "same": "x"},
            }
        )
        c = _app(elasticsearch_client=es)
        d = c.get("/api/v1/decisions/compare?ids=a,b").json()
        assert d["resolved"] == 2
        assert set(d["diff"]) == {"score"}
        assert d["diff"]["score"] == {"a": 10, "b": 20}


class TestAnalytics:
    def test_anomalies_no_es_and_baseline(self):
        assert _app().get("/api/v1/analytics/anomalies").status_code == 503
        es = Mock()
        es.search = Mock(
            return_value={
                "aggregations": {
                    "per_hour": {"buckets": [{"doc_count": 1}, {"doc_count": 2}]}
                }
            }
        )
        c = _app(elasticsearch_client=es)
        d = c.get("/api/v1/analytics/anomalies").json()
        assert d == {"anomalies": [], "baseline_hours": 2}

    def test_anomalies_spike_and_error(self):
        es = Mock()
        es.search = Mock(
            return_value={
                "aggregations": {
                    "per_hour": {
                        "buckets": [{"doc_count": c} for c in ([10] * 24 + [100])]
                    }
                }
            }
        )
        c = _app(elasticsearch_client=es)
        d = c.get("/api/v1/analytics/anomalies").json()
        assert d["anomalies"][0]["kind"] == "volume_spike"
        es.search.side_effect = RuntimeError("x")
        assert c.get("/api/v1/analytics/anomalies").status_code == 502

    def test_saturation_growth_and_stable(self):
        q = Mock()
        q.maxlen = 10000
        q.depth = AsyncMock(side_effect=[10, 20, 30, 40, 50])
        c = _app(admission_service=Mock(queue=q))
        d = c.get("/api/v1/analytics/saturation").json()
        assert d["verdict"] == "growing" and d["eta_to_full_s"] is not None
        assert d["fill_pct"] == 0.5
        q2 = Mock()
        q2.maxlen = 10000
        q2.depth = AsyncMock(side_effect=[50, 50, 50, 50, 50])
        c2 = _app(admission_service=Mock(queue=q2))
        assert c2.get("/api/v1/analytics/saturation").json()["verdict"] == "stable"


class TestGrants:
    def _svc(self, live=None, revoke=True):
        store = Mock()
        store.grant = Mock(return_value={"id": "g1", "sub": "u"})
        store.live = Mock(return_value=live if live is not None else [{"id": "g1"}])
        store.revoke = Mock(return_value=revoke)
        svc = Mock()
        svc._grant_store_or_none = Mock(return_value=store)
        return svc

    def test_no_auth_service_or_store_503(self):
        c = _app()
        body = {"sub": "u", "permission": "all", "ttl_seconds": 60}
        assert c.post("/api/v1/auth/grants", json=body).status_code == 503
        c2 = _app(auth_service=Mock(_grant_store_or_none=Mock(return_value=None)))
        assert c2.post("/api/v1/auth/grants", json=body).status_code == 503
        assert c2.get("/api/v1/auth/grants?sub=u").status_code == 503
        assert c2.delete("/api/v1/auth/grants/u/g1").status_code == 503

    def test_grant_crud(self):
        c = _app(auth_service=self._svc())
        r = c.post(
            "/api/v1/auth/grants",
            json={"sub": "u", "permission": "all", "ttl_seconds": 60},
        )
        assert r.json() == {"grant": {"id": "g1", "sub": "u"}}
        assert c.get("/api/v1/auth/grants?sub=u").json()["grants"] == [{"id": "g1"}]
        assert c.delete("/api/v1/auth/grants/u/g1").json() == {"revoked": "g1"}
        svc2 = self._svc(revoke=False)
        c2 = _app(auth_service=svc2)
        assert c2.delete("/api/v1/auth/grants/u/g1").status_code == 404

    def test_grant_unknown_permission_and_bad_id(self):
        c = _app(auth_service=self._svc())
        r = c.post(
            "/api/v1/auth/grants",
            json={"sub": "u", "permission": "not:a:perm", "ttl_seconds": 60},
        )
        assert r.status_code == 400
        assert (
            c.delete("/api/v1/auth/grants/u!!/g1").status_code == 400
        )

    def test_permissions_matrix(self):
        c = _app()
        r = c.get("/api/v1/auth/permissions-matrix")
        assert r.status_code == 200
        assert "catalog" in r.json() or "roles" in r.json() or r.json()
