"""Operations-console routes: test jobs, service detail, alert search, telemetry.

These endpoints close the synchronous ``/tests/run`` antipattern (JOBS-*)
and surface the service/alert observability the ops console needs.
"""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi import Path as ApiPath
from pydantic import BaseModel, Field

from soar_lab.config.logging import get_logger

from .auth import require_api_auth

__all__ = ["register_ops_routes"]

logger = get_logger(__name__)
_AUTH = Depends(require_api_auth)


class JobCreateRequest(BaseModel):
    suite: str = Field(pattern="^(unit|integration|e2e|atomic|performance|security|smoke|all)$")


class TelemetryEvent(BaseModel):
    kind: str = Field(max_length=40)
    message: str = Field(default="", max_length=2000)
    detail: dict[str, Any] = Field(default_factory=dict)


class TelemetryBatch(BaseModel):
    events: list[TelemetryEvent] = Field(default_factory=list, max_length=50)


class DlqForwardRequest(BaseModel):
    dlq_entry_id: str = Field(max_length=64)
    target_stream: str = Field(pattern=r"^soar:[a-z0-9:_-]{1,80}$")


class DlqImportRequest(BaseModel):
    entries: list[dict[str, Any]] = Field(max_length=1000)
    reason: str = Field(default="imported", max_length=200)


class DlqRedriveLaterRequest(BaseModel):
    delay_s: int = Field(ge=5, le=86400)
    max_entries: int = Field(default=50, ge=1, le=500)


def register_ops_routes(app_instance: FastAPI) -> None:
    """Register operations-console endpoints."""

    # ---- Test job engine ----------------------------------------------

    @app_instance.post("/api/v1/tests/jobs", dependencies=[_AUTH], tags=["ops"])
    async def create_test_job(req: JobCreateRequest, request: Request) -> dict[str, Any]:
        engine = getattr(app_instance.state, "test_job_engine", None)
        if engine is None:
            raise HTTPException(503, "Test job engine is not available")
        user = getattr(request.state, "user", None) or "unknown"
        try:
            job = await engine.enqueue(req.suite, initiated_by=str(user))
        except ValueError as e:
            raise HTTPException(422, str(e)) from e
        return job.public()

    @app_instance.get("/api/v1/tests/jobs", dependencies=[_AUTH], tags=["ops"])
    async def list_test_jobs(
        limit: Annotated[int, Query(ge=1, le=1000)] = 50,
    ) -> dict[str, Any]:
        engine = getattr(app_instance.state, "test_job_engine", None)
        if engine is None:
            raise HTTPException(503, "Test job engine is not available")
        return {
            "queue_depth": engine.queue_depth(),
            "jobs": [j.public() for j in engine.list_jobs(limit)],
        }

    @app_instance.get("/api/v1/tests/jobs/{job_id}", dependencies=[_AUTH], tags=["ops"])
    async def get_test_job(job_id: str) -> dict[str, Any]:
        engine = getattr(app_instance.state, "test_job_engine", None)
        job = engine.get(job_id) if engine else None
        if job is None:
            raise HTTPException(404, "job not found")
        return job.public()

    @app_instance.get("/api/v1/tests/jobs/{job_id}/output", dependencies=[_AUTH], tags=["ops"])
    async def get_test_job_output(
        job_id: str, tail: Annotated[int, Query(ge=0, le=2000)] = 400
    ) -> dict[str, Any]:
        engine = getattr(app_instance.state, "test_job_engine", None)
        job = engine.get(job_id) if engine else None
        if job is None:
            raise HTTPException(404, "job not found")
        return {"job_id": job_id, "status": job.status, "output": engine.output(job_id, tail)}

    @app_instance.post("/api/v1/tests/jobs/{job_id}/cancel", dependencies=[_AUTH], tags=["ops"])
    async def cancel_test_job(job_id: str) -> dict[str, Any]:
        engine = getattr(app_instance.state, "test_job_engine", None)
        if engine is None:
            raise HTTPException(503, "Test job engine is not available")
        if not await engine.cancel(job_id):
            raise HTTPException(409, "job not found or already terminal")
        return {"cancelled": True, "job_id": job_id}

    @app_instance.post("/api/v1/tests/jobs/{job_id}/retry", dependencies=[_AUTH], tags=["ops"])
    async def retry_test_job(job_id: str, request: Request) -> dict[str, Any]:
        """JOBS-RETRY-001: re-enqueue the same suite, linked to the origin."""
        engine = getattr(app_instance.state, "test_job_engine", None)
        if engine is None:
            raise HTTPException(503, "Test job engine is not available")
        origin = engine.get(job_id)
        if origin is None:
            raise HTTPException(404, "job not found")
        if not origin.public()["is_terminal"]:
            raise HTTPException(409, "job is still running — cancel it first")
        user = getattr(request.state, "user", None) or "unknown"
        job = await engine.enqueue(origin.suite, initiated_by=str(user), retried_from=job_id)
        return job.public()

    @app_instance.get("/api/v1/tests/jobs/{job_id}/junit", dependencies=[_AUTH], tags=["ops"])
    async def get_test_job_junit(job_id: str) -> Any:
        """JOBS-ART-001: download the per-job JUnit artifact."""
        from fastapi.responses import FileResponse

        engine = getattr(app_instance.state, "test_job_engine", None)
        job = engine.get(job_id) if engine else None
        if job is None:
            raise HTTPException(404, "job not found")
        path = getattr(job, "junit_path", "")
        if not path or not Path(path).is_file():
            raise HTTPException(404, "junit artifact not available for this job")
        return FileResponse(path, media_type="application/xml", filename=f"{job_id}.xml")

    @app_instance.post(
        "/api/v1/tests/jobs/{job_id}/rerun-failed", dependencies=[_AUTH], tags=["ops"]
    )
    async def rerun_failed_tests(job_id: str, request: Request) -> dict[str, Any]:
        """JOBS-RERUN-001: re-run only the nodeids that failed — harvested
        from the job's junit artifact at run end."""
        engine = getattr(app_instance.state, "test_job_engine", None)
        if engine is None:
            raise HTTPException(503, "Test job engine is not available")
        origin = engine.get(job_id)
        if origin is None:
            raise HTTPException(404, "job not found")
        if not origin.public()["is_terminal"]:
            raise HTTPException(409, "job still running")
        nodeids = getattr(origin, "failed_nodeids", [])
        if not nodeids:
            raise HTTPException(404, "no failed tests recorded for this job")
        user = getattr(request.state, "user", None) or "unknown"
        job = await engine.enqueue(
            origin.suite, initiated_by=str(user), retried_from=job_id,
            failed_nodeids=nodeids,
        )
        return job.public()

    @app_instance.get("/api/v1/tests/trends", dependencies=[_AUTH], tags=["ops"])
    async def test_trends() -> dict[str, Any]:
        """JOBS-TREND-001: duration/coverage/pass-rate trend per suite —
        the comparator historical view the ops console draws from."""
        engine = getattr(app_instance.state, "test_job_engine", None)
        if engine is None:
            raise HTTPException(503, "Test job engine is not available")
        per_suite: dict[str, list[dict]] = {}
        for j in engine.list_jobs(1000):
            if j.status not in ("COMPLETED", "FAILED"):
                continue
            per_suite.setdefault(j.suite, []).append(
                {
                    "id": j.id,
                    "finished_at": j.finished_at,
                    "duration": j.duration,
                    "exit_code": j.exit_code,
                    "coverage": j.coverage,
                    "executed": j.executed,
                    "ok": j.exit_code == 0,
                }
            )
        for rows in per_suite.values():
            rows.sort(key=lambda r: r["finished_at"] or 0)
        return {"suites": per_suite}

    # ---- Service detail (docker socket proxy) --------------------------

    @app_instance.get("/services/detail", dependencies=[_AUTH], tags=["ops"])
    async def services_detail() -> dict[str, Any]:
        """Per-container detail: status, uptime, restarts, health, image.

        Read-only against the docker socket proxy — same adapter the
        network watcher uses; no docker socket is ever mounted.
        """
        client = getattr(app_instance.state, "docker_client", None)
        if client is None:
            raise HTTPException(503, "Docker client is not available")
        try:
            containers = client.containers.list(all=True)
        except Exception as e:
            raise HTTPException(503, f"Docker unreachable: {e}") from e
        now = time.time()
        out = []
        for c in containers:
            name = c.name
            if not name.startswith(("soar_", "soar-")):
                continue
            try:
                c.reload()
                st = c.attrs.get("State", {})
                started = st.get("StartedAt", "")
                uptime = None
                if started and st.get("Running"):
                    try:
                        from datetime import datetime

                        uptime = round(now - datetime.fromisoformat(started).timestamp())
                    except Exception:
                        uptime = None
                health = (st.get("Health") or {}).get("Status") or "none"
                out.append(
                    {
                        "name": name,
                        "status": c.status,
                        "running": bool(st.get("Running")),
                        "health": health,
                        "restarts": st.get("RestartCount", 0),
                        "uptime_s": uptime,
                        "image": (c.image.tags[0] if c.image.tags else c.image.short_id),
                        "oom_killed": bool(st.get("OOMKilled")),
                        "exit_code": st.get("ExitCode"),
                    }
                )
            except Exception:
                continue
        return {"count": len(out), "services": out}

    # ---- DLQ forward / import / scheduled redrive (Epic C) ---------------

    def _queue() -> Any:
        svc = getattr(app_instance.state, "admission_service", None)
        q = getattr(svc, "queue", None) if svc is not None else None
        if q is None:
            raise HTTPException(503, "Queue backend is not available")
        return q

    @app_instance.post("/api/v1/queue/dlq/forward", dependencies=[_AUTH], tags=["ops"])
    async def dlq_forward(body: DlqForwardRequest) -> dict[str, Any]:
        """C.16: move a DLQ entry to another stream (reprocessing/quarantine)."""
        ok = await _queue().dlq_forward(body.dlq_entry_id, body.target_stream)
        if not ok:
            raise HTTPException(404, "DLQ entry not found or payload unrecoverable")
        return {"forwarded": body.dlq_entry_id, "target": body.target_stream}

    @app_instance.post("/api/v1/queue/dlq/import", dependencies=[_AUTH], tags=["ops"])
    async def dlq_import(body: DlqImportRequest) -> dict[str, int]:
        """C.15: rehydrate a DLQ snapshot (e.g. taken before purge)."""
        return {"imported": await _queue().dlq_import(body.entries, body.reason)}

    @app_instance.post(
        "/api/v1/queue/dlq/redrive-later", dependencies=[_AUTH], tags=["ops"]
    )
    async def dlq_redrive_later(body: DlqRedriveLaterRequest) -> dict[str, Any]:
        """C.11: schedule a bounded mass redrive — one asyncio task, no
        external scheduler needed for the lab console."""

        async def _later() -> None:
            import asyncio as _a

            await _a.sleep(body.delay_s)
            queue = _queue()
            entries = await queue.dlq_list(count=body.max_entries)
            ok = 0
            for e in entries:
                try:
                    if await queue.dlq_redrive(e["dlq_entry_id"]):
                        ok += 1
                except Exception:
                    logger.debug("scheduled redrive entry failed", exc_info=True)
            logger.warning("scheduled DLQ redrive done: %d/%d", ok, len(entries))

        import asyncio as _a

        _a.create_task(_later())
        return {"scheduled_in_s": body.delay_s, "max_entries": body.max_entries}

    # ---- Service restart (Epic D) ----------------------------------------

    _ALLOWED_RESTART = re.compile(r"^soar[_-][a-z0-9_-]{1,60}$")

    @app_instance.post(
        "/api/v1/services/{name}/restart", dependencies=[_AUTH], tags=["ops"]
    )
    async def restart_service(
        name: str,
        reason: str = Query(..., min_length=5, max_length=300),
    ) -> dict[str, Any]:
        """Restart a lab container by name (EPIC-D ops action).

        Bounded by _ALLOWED_RESTART (soar_* only) and goes through the
        docker socket proxy's whitelisted POST verb — never the raw
        daemon socket. Rate-limited by the global middleware like every
        other mutating endpoint. O1.4: ``reason`` is mandatory — restarts
        without an auditable justification are rejected (422).
        """
        if not _ALLOWED_RESTART.match(name):
            raise HTTPException(422, "invalid service name")
        client = getattr(app_instance.state, "docker_client", None)
        if client is None:
            raise HTTPException(503, "Docker client is not available")
        try:
            c = client.containers.get(name)
            c.restart(timeout=10)
        except Exception as e:
            logger.warning("ops restart failed service=%s: %s", name, e)
            raise HTTPException(502, "restart failed") from e
        # O1.4: justification is audit-visible, not just the action.
        logger.warning("ops restart service=%s reason=%s", name, reason)
        return {"restarted": name}

    # ---- Frontend telemetry (Epic E core) -------------------------------

    @app_instance.post("/frontend/telemetry", dependencies=[_AUTH], tags=["ops"])
    async def frontend_telemetry(batch: TelemetryBatch) -> dict[str, int]:
        """Ingest browser telemetry: JS errors, WS reconnects, slow renders.

        Logged into the structured pipeline (→ Loki) with a hard cap so a
        noisy client cannot flood the log stream.
        """
        accepted = 0
        for ev in batch.events[:50]:
            try:
                logger.info(
                    "frontend-telemetry kind=%s message=%s detail=%s",
                    ev.kind,
                    ev.message[:200],
                    str(ev.detail)[:400],
                )
                accepted += 1
            except Exception:
                continue
        return {"accepted": accepted}


def _ops_extra_routes(app_instance: FastAPI) -> None:  # noqa: C901
    """Ola-4 endpoints: job export, trend alerts, DLQ diagnosis, service
    logs, decision comparison, permissions matrix. Kept in a second
    register function to keep each route file under size limits."""

    # ---- JOBS-EXPORT-001: HTML/JSON run export ---------------------------

    @app_instance.get(
        "/api/v1/tests/jobs/{job_id}/export", dependencies=[_AUTH], tags=["ops"]
    )
    async def export_job(
        job_id: str, fmt: Annotated[str, Query(pattern="^(json|html)$")] = "json"
    ) -> Any:
        engine = getattr(app_instance.state, "test_job_engine", None)
        if engine is None:
            raise HTTPException(503, "Test job engine is not available")
        job = engine.get(job_id)
        if job is None:
            raise HTTPException(404, "job not found")
        pub = job.public()
        pub["output_tail"] = engine.output(job_id, tail=400)
        if fmt == "json":
            from fastapi.responses import JSONResponse

            return JSONResponse(
                pub,
                headers={"Content-Disposition": f'attachment; filename="job-{job_id}.json"'},
            )
        from fastapi.responses import HTMLResponse

        def _esc(s: Any) -> str:
            import html as _h

            return _h.escape(str(s))

        rows = "".join(
            f"<tr><th>{_esc(k)}</th><td>{_esc(v)}</td></tr>" for k, v in pub.items()
            if k != "output_tail"
        )
        doc = (
            "<!doctype html><meta charset=utf-8><title>Job %s report</title>"
            "<style>body{font-family:sans-serif;max-width:960px;margin:2em auto}"
            "table{border-collapse:collapse}th,td{border:1px solid #ccc;"
            "padding:4px 8px;text-align:left}"
            "pre{background:#f5f5f5;padding:1em;overflow:auto}</style>"
            "<h1>Test job %s</h1><table>%s</table><h2>Output (tail)</h2><pre>%s</pre>"
            % (job_id, job_id, rows, _esc(pub["output_tail"]))
        )
        return HTMLResponse(
            doc,
            headers={"Content-Disposition": f'attachment; filename="job-{job_id}.html"'},
        )

    # ---- JOBS-ALERT-001: coverage-drop / duration-growth / regression ---

    @app_instance.get("/api/v1/tests/alerts", dependencies=[_AUTH], tags=["ops"])
    async def test_run_alerts() -> dict[str, Any]:
        """Compare the latest completed run per suite against the previous
        one: coverage drops >2pts, duration grows >50%, new failures."""
        engine = getattr(app_instance.state, "test_job_engine", None)
        if engine is None:
            raise HTTPException(503, "Test job engine is not available")
        done = [
            j for j in engine.list_jobs(limit=500)
            if j.public()["status"] in ("COMPLETED", "FAILED")
        ]
        alerts: list[dict[str, Any]] = []
        by_suite: dict[str, list[Any]] = {}
        for j in done:
            by_suite.setdefault(j.suite, []).append(j)
        for suite, runs in by_suite.items():
            if len(runs) < 2:
                continue
            latest, prev = runs[0], runs[1]
            if latest.coverage is not None and prev.coverage is not None:
                if prev.coverage - latest.coverage > 2.0:
                    alerts.append(
                        {"kind": "coverage_drop", "suite": suite,
                         "detail": f"{prev.coverage}% -> {latest.coverage}%",
                         "job": latest.id}
                    )
            if latest.duration and prev.duration:
                if latest.duration > prev.duration * 1.5:
                    alerts.append(
                        {"kind": "duration_growth", "suite": suite,
                         "detail": f"{prev.duration:.0f}s -> {latest.duration:.0f}s",
                         "job": latest.id}
                    )
            if latest.public()["status"] == "FAILED" and prev.public()["status"] == "COMPLETED":
                alerts.append(
                    {"kind": "regression", "suite": suite,
                     "detail": "latest run failed after a passing run",
                     "job": latest.id}
                )
        return {"alerts": alerts, "checked_suites": sorted(by_suite)}

    # ---- C.18 DLQ auto-diagnosis ----------------------------------------

    _DLQ_HINTS = {
        "json": "payload is not valid JSON — check the producer's serializer",
        "schema": "schema validation failed — diff the payload against "
        "AlertSubmission and fix the missing/typed field",
        "required": "a required field is missing — fix the upstream alert "
        "generator or add a default in the sanitizer",
        "timeout": "downstream timed out — check service health then redrive",
        "connection": "a dependency refused the connection — restart the "
        "service, then redrive",
        "signature": "HMAC signature rejected — rotate CALLBACK_HMAC_KEY "
        "consistently across producer and API",
        "permission": "RBAC denied the callback — check the service token scope",
    }

    @app_instance.get("/api/v1/queue/dlq/diagnose", dependencies=[_AUTH], tags=["ops"])
    async def dlq_diagnose() -> dict[str, Any]:
        """C.18/C.20: group DLQ entries by failure reason and attach a
        remediation hint per group — turns a red number into a runbook."""
        svc = getattr(app_instance.state, "admission_service", None)
        queue = getattr(svc, "queue", None) if svc is not None else None
        if queue is None:
            raise HTTPException(503, "Queue backend is not available")
        entries = await queue.dlq_list(count=500)
        groups: dict[str, dict[str, Any]] = {}
        for e in entries:
            reason = str(e.get("reason") or "unknown")
            key = reason.split(":")[0].lower()[:40]
            g = groups.setdefault(key, {"reason": key, "count": 0, "examples": []})
            g["count"] += 1
            if len(g["examples"]) < 3:
                g["examples"].append(e.get("dlq_entry_id"))
        for g in groups.values():
            hint = next(
                (v for k, v in _DLQ_HINTS.items() if k in g["reason"]),
                "unclassified failure — inspect the payload examples and "
                "the admission worker logs",
            )
            g["suggestion"] = hint
        return {"groups": sorted(groups.values(), key=lambda g: -g["count"]),
                "total": len(entries)}

    # ---- Service logs (read-only tail) ----------------------------------

    @app_instance.get(
        "/api/v1/services/{service_name}/logs", dependencies=[_AUTH], tags=["ops"]
    )
    async def service_logs(
        service_name: Annotated[str, ApiPath(pattern=r"^soar[_-][a-z0-9_-]{1,60}$")],
        tail: Annotated[int, Query(ge=1, le=2000)] = 200,
    ) -> dict[str, Any]:
        """Last N log lines for one container — read-only via the socket
        proxy adapter (same as /services/detail)."""
        if not re.fullmatch(r"soar[_-][a-z0-9_-]{1,60}", service_name):
            raise HTTPException(400, "invalid service name")
        client = getattr(app_instance.state, "docker_client", None)
        if client is None:
            raise HTTPException(503, "Docker client is not available")
        try:
            c = client.containers.get(service_name)
            logs = c.logs(tail=tail, timestamps=True)
            text = logs.decode("utf-8", errors="replace") if isinstance(logs, bytes) else str(logs)
        except Exception as e:
            raise HTTPException(404, f"service not found or logs unavailable: {e}") from e
        return {"service": service_name, "lines": text.splitlines()[-tail:]}

    # ---- B.12 Decision comparison ----------------------------------------

    @app_instance.get("/api/v1/decisions/compare", dependencies=[_AUTH], tags=["ops"])
    async def decisions_compare(
        ids: Annotated[
            str,
            Query(
                min_length=3,
                max_length=200,
                pattern=r"^[^,]*[^\s,][^,]*(,[^,]*[^\s,][^,]*)+$",
            ),
        ]
    ) -> dict[str, Any]:
        """B.12: fetch N decisions by execution/alert id and return a
        side-by-side diff of score, verdict and factors."""
        es = getattr(app_instance.state, "elasticsearch_client", None)
        if es is None:
            raise HTTPException(503, "Elasticsearch is not available")
        wanted = [i.strip() for i in ids.split(",") if i.strip()][:4]
        if len(wanted) < 2:
            raise HTTPException(400, "provide at least two ids")
        found: list[dict[str, Any]] = []
        for aid in wanted:
            try:
                doc = es.search_by_alert_id(aid, index="soar-alerts")
            except Exception:
                doc = None
            if doc:
                found.append(doc)
        if len(found) < 2:
            raise HTTPException(
                404, f"only {len(found)} of {len(wanted)} ids resolved"
            )
        keys = sorted({k for d in found for k in d})
        diff: dict[str, Any] = {}
        for k in keys:
            vals = [d.get(k) for d in found]
            if len({str(v) for v in vals}) > 1:
                diff[k] = {wanted[i]: found[i].get(k) for i in range(len(found))}
        return {"ids": wanted, "resolved": len(found), "diff": diff}

    # ---- RBAC-MATRIX-001: permissions matrix endpoint --------------------

    @app_instance.get(
        "/api/v1/auth/permissions-matrix", dependencies=[_AUTH], tags=["ops"]
    )
    async def permissions_matrix() -> dict[str, Any]:
        """Expose the fine-grained catalog (>100 permissions) and the
        default role matrix — the auditable answer to 'who can do what'."""
        from soar_lab.security.permissions import permission_matrix_report

        return permission_matrix_report()

def _ops_analytics_routes(app_instance: FastAPI) -> None:
    """Ola-5: anomaly detection + saturation prediction on real data.

    Anomalies: z-score of the current hour's alert volume against the
    trailing 24h histogram. Saturation: least-squares projection of
    queue depth samples to time-to-full against stream maxlen.
    """

    @app_instance.get("/api/v1/analytics/anomalies", dependencies=[_AUTH], tags=["ops"])
    async def alert_anomalies() -> dict[str, Any]:
        es = getattr(app_instance.state, "elasticsearch_client", None)
        if es is None:
            raise HTTPException(503, "Elasticsearch is not available")
        try:
            raw = es.search(
                query={"match_all": {}}, index="soar-alerts", size=0,
                aggs={"per_hour": {"date_histogram": {
                    "field": "@timestamp", "fixed_interval": "1h"}}},
            )
        except Exception as e:
            raise HTTPException(502, f"aggregation failed: {e}") from e
        buckets = raw.get("aggregations", {}).get("per_hour", {}).get("buckets", [])
        counts = [b.get("doc_count", 0) for b in buckets][-25:]
        if len(counts) < 3:
            return {"anomalies": [], "baseline_hours": len(counts)}
        baseline, current = counts[:-1], counts[-1]
        mean = sum(baseline) / len(baseline)
        var = sum((c - mean) ** 2 for c in baseline) / len(baseline)
        std = var ** 0.5 or 1.0
        z = (current - mean) / std
        anomalies = []
        if abs(z) >= 2.0:
            anomalies.append({
                "kind": "volume_spike" if z > 0 else "volume_drop",
                "current_hour": current, "baseline_mean": round(mean, 1),
                "z_score": round(z, 2),
            })
        return {"anomalies": anomalies, "baseline_hours": len(baseline),
                "current_hour": current, "baseline_mean": round(mean, 1),
                "z_score": round(z, 2)}

    @app_instance.get("/api/v1/analytics/saturation", dependencies=[_AUTH], tags=["ops"])
    async def saturation_forecast() -> dict[str, Any]:
        svc = getattr(app_instance.state, "admission_service", None)
        queue = getattr(svc, "queue", None) if svc is not None else None
        if queue is None:
            raise HTTPException(503, "Queue backend is not available")
        import asyncio as _a

        samples = []
        for _ in range(5):
            samples.append(await queue.depth())
            await _a.sleep(2)
        n = len(samples)
        xs = list(range(n))
        mx, my = sum(xs) / n, sum(samples) / n
        denom = sum((x - mx) ** 2 for x in xs) or 1.0
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, samples)) / denom
        maxlen = int(getattr(queue, "maxlen", 0) or 10000)
        current = samples[-1]
        headroom = max(maxlen - current, 0)
        eta_s = round(headroom / (slope / 2.0)) if slope > 0.01 else None
        return {
            "current_depth": current, "maxlen": maxlen,
            "fill_pct": round(100 * current / maxlen, 2),
            "slope_per_10s": round(slope * 5, 2),
            "eta_to_full_s": eta_s, "samples": samples,
            "verdict": ("growing" if slope > 0.01 else
                        "draining" if slope < -0.01 else "stable"),
        }


class GrantCreateRequest(BaseModel):
    sub: str = Field(min_length=1, max_length=80)
    permission: str = Field(max_length=80)  # "all" or catalog "res:act"
    ttl_seconds: int = Field(ge=30, le=86400)
    environment: str | None = Field(default=None, max_length=30)


def _ops_grant_routes(app_instance: FastAPI) -> None:
    """TEMP-PERSIST-001: admin CRUD over persisted environment grants."""

    def _svc() -> Any:
        svc = getattr(app_instance.state, "auth_service", None)
        if svc is None:
            raise HTTPException(503, "auth service unavailable")
        return svc

    @app_instance.post("/api/v1/auth/grants", dependencies=[_AUTH], tags=["ops"])
    async def grant_create(body: GrantCreateRequest, request: Request) -> dict:
        svc = _svc()
        store = svc._grant_store_or_none()
        if store is None:
            raise HTTPException(503, "grant store unavailable")
        if body.permission != "all":
            from soar_lab.security.permissions import FinePermission

            if body.permission not in {p.value for p in FinePermission}:
                raise HTTPException(400, "unknown permission")
        admin = getattr(request.state, "user", None) or "admin"
        rec = store.grant(body.sub, body.permission, body.environment,
                          body.ttl_seconds, str(admin))
        return {"grant": rec}

    @app_instance.get("/api/v1/auth/grants", dependencies=[_AUTH], tags=["ops"])
    async def grant_list(sub: Annotated[str, Query(min_length=1, max_length=80)]) -> dict:
        svc = _svc()
        store = svc._grant_store_or_none()
        if store is None:
            raise HTTPException(503, "grant store unavailable")
        return {"sub": sub, "grants": store.live(sub)}

    @app_instance.delete(
        "/api/v1/auth/grants/{sub}/{grant_id}", dependencies=[_AUTH], tags=["ops"]
    )
    async def grant_revoke(sub: str, grant_id: str) -> dict:
        svc = _svc()
        store = svc._grant_store_or_none()
        if store is None:
            raise HTTPException(503, "grant store unavailable")
        if not re.fullmatch(r"[a-zA-Z0-9@._-]{1,80}", sub + grant_id):
            raise HTTPException(400, "invalid id")
        if not store.revoke(sub, grant_id):
            raise HTTPException(404, "grant not found")
        return {"revoked": grant_id}
