"""PERF-001: alert admission routes.

``POST /api/v1/alerts`` returns 202 with an ``admission_id`` and a
``status_url``; the alert is forwarded to Shuffle asynchronously by the
admission worker. ``GET /api/v1/alerts/{admission_id}`` exposes the
admission lifecycle (queued -> forwarded/dead; then the workflow
verdict via callback -> workflow_accepted / workflow_rejected).

QUEUE-002: the DLQ is operator-visible and recoverable — ``GET`` lists
poisoned entries, ``POST .../redrive`` re-enqueues one, ``DELETE`` purges.

VAL-001/002 + CONTRACT-001/003: the alert payload is validated by
``AlertIngestSchema`` against the shared contract (``contracts/``):
severity is normalized to the canonical 0..4 scale, ``schema_version``
is pinned, IP/hostname formats are checked, extras are bounded and
free-text fields go through ``PayloadSanitizer`` (INPUT-001).
"""

from __future__ import annotations

import ipaddress
import logging
import os
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from soar_lab.application.use_cases.alert_admission import (
    AdmissionValidationError,
    BackpressureError,
    IdempotencyConflictError,
    QueueUnavailableError,
)
from soar_lab.domain.alert_generator import AlertGenerator
from soar_lab.domain.severity import (
    DEFAULT_SEVERITY,
    SEVERITY_NAMES,
    SeverityContractError,
    normalize_severity,
)
from soar_lab.security.sanitization import PayloadSanitizer

from .auth import require_api_auth

logger = logging.getLogger(__name__)

# D13: verdict distribution for /metrics — rejection_rate and outcome
# mix are scrapeable instead of buried in admission records.
_verdict_counts: dict[str, int] = {}


def workflow_verdict_counters() -> dict[str, int]:
    """Return a snapshot of workflow-verdict counters by outcome."""
    return dict(_verdict_counts)


# Lucene query_string metacharacters — user input is escaped so ``q`` is
# searched literally. Without this a malformed query (e.g. ``q={``) makes
# Elasticsearch return 400, which the route surfaces as a 502.
_LUCENE_SPECIALS = re.compile(r'([+\-=&|><!(){}\[\]^"~*?:\\/])')


def _escape_query_string(text: str) -> str:
    return _LUCENE_SPECIALS.sub(r"\\\1", text)


_AUTH = Depends(require_api_auth)
_sanitizer = PayloadSanitizer()

_CONTRACT_VERSIONS = {"1.0"}  # contracts/versions.json — bump together
_HOSTNAME_RE = re.compile(
    r"^(?=.{1,253}$)[A-Za-z0-9]([A-Za-z0-9_.-]*[A-Za-z0-9])?$"
)
_MAX_EXTRA_KEYS = 64
_MAX_EXTRA_STR = 4096
_SANITIZED_FIELDS = ("description", "title", "source", "alert_type", "event_type")


def _check_ip(value: str) -> str:
    ipaddress.ip_address(value)  # raises ValueError on garbage
    return value


class AlertIngestSchema(BaseModel):
    """CONTRACT-001/003 + INPUT-004: validated alert envelope.

    ``extra="allow"`` is kept for heterogeneous simulator payloads but
    is now *bounded*: unknown keys are counted and size-capped instead
    of forwarded blindly. Known fields validate against the shared
    contract in ``contracts/alert.schema.json``.
    """

    model_config = ConfigDict(extra="allow", str_strip_whitespace=True)

    schema_version: str = Field(default="1.0", max_length=16)
    alert_id: str | None = Field(default=None, max_length=128)
    idempotency_key: str | None = Field(default=None, max_length=256)
    title: str | None = Field(default=None, max_length=512)
    description: str | None = Field(default=None, max_length=8192)
    source: str | None = Field(default=None, max_length=128)
    alert_type: str | None = Field(default=None, max_length=128)
    event_type: str | None = Field(default=None, max_length=128)
    severity: int | str | None = Field(default=None)
    hostname: str | None = Field(default=None, max_length=253)
    src_ip: str | None = Field(default=None, max_length=45)
    hash: str | None = Field(default=None, max_length=128)
    domain: str | None = Field(default=None, max_length=253)
    url: str | None = Field(default=None, max_length=2048)
    trace_id: str | None = Field(default=None, max_length=64)
    detection_time: str | None = Field(default=None, max_length=64)
    mitre_techniques: list[str] | None = Field(default=None, max_length=64)

    @field_validator("schema_version")
    @classmethod
    def _known_version(cls, v: str) -> str:
        if v not in _CONTRACT_VERSIONS:
            raise ValueError(f"unknown schema_version {v!r} (supported: {_CONTRACT_VERSIONS})")
        return v

    @field_validator("severity", mode="before")
    @classmethod
    def _severity_bounds(cls, v: int | str | None) -> int | str | None:
        # CONTRACT-001: same table as normalize_inputs.py — nothing the
        # API admits can be dropped downstream on severity alone.
        if v is None:
            return v  # normalized to DEFAULT_SEVERITY in to_alert_dict
        try:
            return normalize_severity(v)
        except SeverityContractError as exc:
            raise ValueError(str(exc)) from exc

    @field_validator("hash")
    @classmethod
    def _hash_shape(cls, v: str | None) -> str | None:
        if v is not None and len(v) not in (32, 40, 64):
            raise ValueError("hash must be MD5/SHA1/SHA256 length")
        return v

    @field_validator("src_ip")
    @classmethod
    def _src_ip_valid(cls, v: str | None) -> str | None:
        if v is not None:
            _check_ip(v)
        return v

    @field_validator("hostname", "domain")
    @classmethod
    def _hostname_shape(cls, v: str | None) -> str | None:
        if v is not None and not _HOSTNAME_RE.match(v):
            raise ValueError("invalid hostname/domain shape")
        return v

    @model_validator(mode="after")
    def _bound_extras(self) -> "AlertIngestSchema":
        extras = self.model_extra or {}
        if len(extras) > _MAX_EXTRA_KEYS:
            raise ValueError(f"too many extra fields ({len(extras)} > {_MAX_EXTRA_KEYS})")
        for k, v in extras.items():
            if isinstance(v, str) and len(v) > _MAX_EXTRA_STR:
                raise ValueError(f"extra field {k!r} exceeds {_MAX_EXTRA_STR} chars")
        return self

    def to_alert_dict(self) -> dict[str, Any]:
        data = self.model_dump(exclude_none=True)
        # Contract normalization happens at the edge, once:
        data["severity"] = (
            normalize_severity(data["severity"])
            if "severity" in data
            else DEFAULT_SEVERITY
        )
        # INPUT-001: free-text fields are sanitized BEFORE the payload is
        # queued/forwarded — this is the real ingest path, not a test seam.
        for field in _SANITIZED_FIELDS:
            if isinstance(data.get(field), str):
                data[field] = _sanitizer.sanitize(data[field])
        return data


class RedriveRequest(BaseModel):
    """Request body for redriving a dead-lettered alert."""

    dlq_entry_id: Annotated[str, Field(min_length=1, max_length=64)]


class DlqPurgeResult(BaseModel):
    """Result of a dead-letter queue purge operation."""

    purged: int


class WorkflowCallback(BaseModel):
    """CONTRACT-004: signed workflow verdict on a delivered admission."""

    model_config = ConfigDict(extra="forbid")
    admission_id: Annotated[str, Field(min_length=1, max_length=64)]
    outcome: Annotated[str, Field(pattern="^(accepted|rejected)$")]
    reason: str | None = Field(default=None, max_length=512)
    event_id: str | None = Field(default=None, max_length=128)


class SimulateRequest(BaseModel):
    """Simulator trigger — synthetic alert through the real pipeline.

    Module-level, not nested: a class defined inside
    ``register_ingest_routes`` leaves an unresolvable ForwardRef that
    breaks ``/openapi.json`` generation AND skips request validation
    (verified live 2026-11-15).
    """

    model_config = ConfigDict(extra="forbid")
    alert_type: Annotated[
        str, Field(pattern="^(malicious|benign)$")
    ] = "malicious"


def register_ingest_routes(
    app_instance: FastAPI,
    admission_service: Any = None,
) -> None:
    """Register alert admission endpoints on the app.

    ``admission_service`` is the application use case
    (``AlertAdmissionUseCase``); when ``None`` the endpoints return 503 —
    admission is considered a core capability, not an optional extra.
    """

    def _service() -> Any:
        svc = admission_service or getattr(app_instance.state, "admission_service", None)
        if svc is None:
            raise HTTPException(status_code=503, detail="Alert admission is not available")
        return svc

    def _queue() -> Any:
        queue = getattr(_service(), "queue", None)
        if queue is None:
            raise HTTPException(status_code=503, detail="Queue backend is not available")
        return queue

    @app_instance.post(
        "/api/v1/alerts",
        status_code=202,
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="Admit an alert for asynchronous processing",
    )
    async def admit_alert(
        alert: AlertIngestSchema,
        idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    ) -> dict[str, Any]:
        # I1.1: the standard header drives exactly-once admission — retries
        # with the same key deduplicate, the same key over different
        # content conflicts (409), matching RFC draft semantics.
        try:
            return await _service().admit(
                alert.to_alert_dict(), idempotency_key=idempotency_key)
        except IdempotencyConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except AdmissionValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except (BackpressureError, QueueUnavailableError) as exc:
            # PERF-003/B4: saturated or unavailable queue -> explicit
            # retryable 503; the record (when persisted) is reconcilable.
            raise HTTPException(
                status_code=503,
                detail=str(exc),
                headers={"Retry-After": "5"},
            ) from exc

    @app_instance.post(
        "/api/v1/alerts/simulate",
        status_code=202,
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="Generate a synthetic alert and admit it",
    )
    async def simulate_alert(req: SimulateRequest | None = None) -> dict[str, Any]:
        """Drive one generated alert through the real admission path.

        Same pipeline as ``POST /api/v1/alerts`` (schema validation,
        idempotency, queue backpressure) — the UI's "Simulate" button and
        ``make simulate-*`` exercise identical code, not a bypass.
        """
        generator = AlertGenerator()
        raw = (
            generator.generate_malicious()
            if req is None or req.alert_type == "malicious"
            else generator.generate_benign()
        )
        try:
            return await _service().admit(AlertIngestSchema(**raw).to_alert_dict())
        except AdmissionValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except IdempotencyConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except (BackpressureError, QueueUnavailableError) as exc:
            raise HTTPException(
                status_code=503,
                detail=str(exc),
                headers={"Retry-After": "5"},
            ) from exc

    from soar_lab.security.webhook_signing import (
        InMemoryNonceStore,
        RedisNonceStore,
        SignatureError,
        verify_request,
    )

    _nonce_store = InMemoryNonceStore()

    def _nonce_backend() -> Any:
        # RedisNonceStore.claim awaits client.set(...): only a coroutine-
        # based (redis.asyncio) client works. The sync client published as
        # app.state.redis_client constructs fine but fails inside claim
        # with TypeError -> NONCE_STORE_DOWN -> permanent 401 on every
        # signed callback (live-verified before this fix).
        import inspect

        for attr in ("async_redis_client", "redis_client"):
            rc = getattr(app_instance.state, attr, None)
            if rc is None:
                continue
            try:
                if not inspect.iscoroutinefunction(getattr(rc, "set", None)):
                    continue
                return RedisNonceStore(rc)
            except Exception:
                pass
        return _nonce_store

    async def _require_callback_signature(request: Request) -> None:
        """HMAC-003: signed-callback gate — enforced when CALLBACK_HMAC_KEY
        is provisioned; token-only otherwise (documented lab mode)."""
        cp = request.app.state.config_provider
        secret = str(cp.get("CALLBACK_HMAC_KEY") or "") if cp else ""
        if not secret:
            return  # unsigned lab mode — scope token still required (_AUTH)
        prev = str(cp.get("CALLBACK_HMAC_KEY_PREV") or "") if cp else ""

        def resolver(key_id: str):
            cur_id = str(cp.get("CALLBACK_HMAC_KEY_ID") or "wf-callback-1")
            if key_id == cur_id:
                return secret
            if prev and key_id != cur_id:
                return (prev, True)
            return None

        body = await request.body()
        try:
            await verify_request(
                resolver,
                method=request.method,
                path=request.url.path,
                headers=request.headers,
                body=body,
                nonce_store=_nonce_backend(),
            )
        except SignatureError as exc:
            _sig_metrics["rejections"] += 1
            raise HTTPException(status_code=401, detail="invalid signature") from exc
        _sig_metrics["accepted"] += 1

    _sig_metrics = {"accepted": 0, "rejections": 0}

    @app_instance.post(
        "/api/v1/alerts/callback",
        status_code=200,
        dependencies=[_AUTH, Depends(_require_callback_signature)],
        tags=["ingest"],
        summary="CONTRACT-004: workflow verdict callback (callback scope + HMAC)",
    )
    async def workflow_callback(body: WorkflowCallback) -> dict[str, Any]:
        svc = _service()
        record = await svc.record_workflow_verdict(
            body.admission_id, body.outcome, body.reason or ""
        )
        if record is None:
            raise HTTPException(status_code=404, detail="Unknown admission_id")
        outcome = (body.outcome or "unknown").strip().lower() or "unknown"
        _verdict_counts[outcome] = _verdict_counts.get(outcome, 0) + 1
        return {"admission_id": body.admission_id, "status": record.get("status")}

    @app_instance.get(
        "/api/v1/alerts/search",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="Search the soar-alerts index",
    )
    async def alerts_search(
        q: str | None = Query(default=None, max_length=200),
        alert_id: str | None = Query(default=None, max_length=120),
        status: str | None = Query(default=None, max_length=40),
        hostname: str | None = Query(default=None, max_length=120),
        limit: int = Query(default=50, ge=1, le=200),
    ) -> dict[str, Any]:
        """Ops-center alert search (EPIC-B) — declared BEFORE the
        ``{admission_id}`` route so the literal wins over the param."""
        es = getattr(app_instance.state, "elasticsearch_client", None)
        if es is None:
            raise HTTPException(status_code=503, detail="Elasticsearch is not available")
        must: list[dict] = []
        if alert_id:
            must.append({"term": {"alert_id": alert_id}})
        if status:
            must.append({"term": {"status": status}})
        if hostname:
            must.append({"term": {"hostname": hostname}})
        q = (q or "").strip()
        if q:
            must.append(
                {"query_string": {"query": _escape_query_string(q), "default_field": "*"}}
            )
        try:
            raw = es.search(
                query={"bool": {"must": must or [{"match_all": {}}]}},
                index="soar-alerts",
                size=limit,
                sort=[{"@timestamp": {"order": "desc", "unmapped_type": "date"}}],
            )
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"search failed: {e}") from e
        hits = raw.get("hits", {}).get("hits", [])
        return {
            "total": raw.get("hits", {}).get("total", {}),
            "alerts": [h.get("_source", {}) | {"_id": h.get("_id")} for h in hits],
        }

    @app_instance.get(
        "/api/v1/alerts/aggregations",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="Alert aggregations for ops dashboards",
    )
    async def alerts_aggregations(hours: int = 24) -> dict[str, Any]:
        """EPIC-B: terms + histogram — feeds grouping, heatmaps and the
        time-range picker (P28). ``hours`` bounds the @timestamp window;
        the histogram interval adapts so 15m..30d stay readable."""
        hours = max(1, min(hours, 24 * 30))
        es = getattr(app_instance.state, "elasticsearch_client", None)
        if es is None:
            raise HTTPException(status_code=503, detail="Elasticsearch is not available")
        interval = "1m" if hours <= 1 else "5m" if hours <= 3 else "1h" if hours <= 48 else "1d"
        try:
            raw = es.search(
                query={
                    "range": {"@timestamp": {"gte": f"now-{hours}h"}},
                },
                index="soar-alerts",
                size=0,
                aggs={
                    "by_type": {"terms": {"field": "alert_type", "size": 15}},
                    "by_status": {"terms": {"field": "status", "size": 15}},
                    "by_host": {"terms": {"field": "hostname", "size": 15}},
                    "by_technique": {"terms": {"field": "mitre_techniques", "size": 15}},
                    "per_hour": {
                        "date_histogram": {
                            "field": "@timestamp",
                            "fixed_interval": interval,
                        }
                    },
                },
            )
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"aggregation failed: {e}") from e
        aggs = raw.get("aggregations", {})

        def _buckets(a: dict) -> list[dict]:
            return [
                {"key": b.get("key"), "count": b.get("doc_count")}
                for b in a.get("buckets", [])
            ]

        return {
            "by_type": _buckets(aggs.get("by_type", {})),
            "by_status": _buckets(aggs.get("by_status", {})),
            "by_host": _buckets(aggs.get("by_host", {})),
            "by_technique": _buckets(aggs.get("by_technique", {})),
            "per_hour": [
                {"ts": b.get("key_as_string") or b.get("key"), "count": b.get("doc_count")}
                for b in aggs.get("per_hour", {}).get("buckets", [])
            ],
            "hours": hours,
            "interval": interval,
        }

    @app_instance.get(
        "/api/v1/alerts/{alert_id}/timeline",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="Per-alert processing timeline",
    )
    async def alert_timeline(alert_id: str) -> dict[str, Any]:
        """EPIC-B.8: reconstruct the alert's journey — every stage the
        pipeline recorded, in order. Built from the soar-alerts doc plus
        whatever stage fields the workflow wrote."""
        es = getattr(app_instance.state, "elasticsearch_client", None)
        if es is None:
            raise HTTPException(status_code=503, detail="Elasticsearch is not available")
        try:
            doc = es.search_by_alert_id(alert_id, index="soar-alerts")
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"lookup failed: {e}") from e
        if doc is None:
            raise HTTPException(status_code=404, detail="alert not found")
        stages: list[dict[str, Any]] = []
        for field_name, label in (
            ("detection_time", "detected"),
            ("timestamp", "received"),
            ("@timestamp", "indexed"),
        ):
            ts = doc.get(field_name)
            if ts:
                stages.append({"stage": label, "ts": ts, "source": field_name})
        seen = set()
        ordered = []
        for s in stages:
            if s["ts"] not in seen:
                seen.add(s["ts"])
                ordered.append(s)
        ordered.sort(key=lambda s: str(s["ts"]))
        ordered.append({"stage": "status", "value": doc.get("status", "unknown")})
        return {"alert_id": alert_id, "stages": ordered, "document": doc}

    @app_instance.get(
        "/api/v1/alerts/{admission_id}",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="Admission status for an alert",
    )
    async def admission_status(admission_id: str) -> dict[str, Any]:
        record = await _service().status(admission_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Unknown admission_id")
        return record

    # ------------------------------------------------------------------
    # QUEUE-002 / QUEUE-006: DLQ lifecycle + queue metrics (all authed)
    # ------------------------------------------------------------------

    @app_instance.get(
        "/api/v1/queue/dlq",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="List dead-lettered admission entries",
    )
    async def dlq_list(count: Annotated[int, Query(ge=1, le=1000)] = 50) -> dict[str, Any]:
        queue = _queue()
        return {
            "size": await queue.dlq_size(),
            "entries": await queue.dlq_list(min(count, 200)),
        }

    @app_instance.post(
        "/api/v1/queue/dlq/redrive",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="Redrive a dead-lettered entry back to the admission stream",
    )
    async def dlq_redrive(body: RedriveRequest) -> dict[str, Any]:
        ok = await _queue().dlq_redrive(body.dlq_entry_id)
        if not ok:
            raise HTTPException(status_code=404, detail="DLQ entry not found or unrecoverable")
        return {"redriven": True, "dlq_entry_id": body.dlq_entry_id}

    @app_instance.delete(
        "/api/v1/queue/dlq",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="Purge the admission dead-letter queue",
    )
    async def dlq_purge() -> DlqPurgeResult:
        return DlqPurgeResult(purged=await _queue().dlq_purge())

    @app_instance.get(
        "/api/v1/queue/metrics",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="Admission queue metrics (depth, lag, dlq size)",
    )
    async def queue_metrics() -> dict[str, Any]:
        return await _queue().metrics()

    @app_instance.get(
        "/api/v1/audit",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="AUTH-004: bounded auth/RBAC audit trail (admin only)",
    )
    async def audit_trail(limit: Annotated[int, Query(ge=0, le=1000)] = 200) -> dict[str, Any]:
        svc = getattr(app_instance.state, "auth_service", None)
        events = list(getattr(svc, "audit", None).events) if svc and svc.audit else []
        tail = min(limit, 1000)
        return {"size": len(events), "events": events[len(events) - tail :]}

    @app_instance.get(
        "/api/v1/audit/export",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="O1.8: signed audit export — events + RS256 signature (admin only)",
    )
    async def audit_export(limit: Annotated[int, Query(ge=0, le=1000)] = 200) -> dict[str, Any]:
        """Export the audit tail signed with the JWT RSA key — tamper-
        evident hand-off for external review (the hash chain already
        links events; the signature binds the export to this server)."""
        import base64
        import hashlib
        import json as _json

        svc = getattr(app_instance.state, "auth_service", None)
        events = list(getattr(svc, "audit", None).events) if svc and svc.audit else []
        tail = events[len(events) - min(limit, 1000) :]
        canonical = _json.dumps(tail, sort_keys=True, separators=(",", ":")).encode()
        km = getattr(svc, "_rsa_key_manager", None) if svc else None
        km = km() if callable(km) else km
        if km is None:
            raise HTTPException(status_code=503, detail="signing keys unavailable")
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import padding

        sig = km._key.sign(  # noqa: SLF001 — same-package key manager
            canonical, padding.PKCS1v15(), hashes.SHA256()
        )
        return {
            "events": tail,
            "count": len(tail),
            "sha256": hashlib.sha256(canonical).hexdigest(),
            "signature": base64.b64encode(sig).decode(),
            "alg": "RS256",
            "kid": km.kid,
            "verify": "verify signature over sha256(events) with /.well-known/jwks.json",
        }

    @app_instance.get(
        "/api/v1/config/certs",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="S1.5: lab certificate expiry monitor (admin only)",
    )
    async def cert_expiry() -> dict[str, Any]:
        """Days-to-expiry per mounted cert with 30/15/7-day severity
        buckets — the feed a Prometheus rule or dashboard consumes."""
        from cryptography import x509

        certs_dir = Path(os.environ.get("LAB_CERTS_DIR", "/app/certs"))
        out, soonest = [], None
        now = datetime.now(UTC)
        for crt in sorted(certs_dir.glob("*.crt")) + sorted(certs_dir.glob("*.pem")):
            try:
                c = x509.load_pem_x509_certificate(crt.read_bytes())
                days = (c.not_valid_after_utc - now).days
                sev = (
                    "ok" if days > 30
                    else "warn" if days > 15
                    else "alert" if days > 7
                    else "critical"
                )
                out.append({"file": crt.name, "days_left": days, "severity": sev,
                            "expires": c.not_valid_after_utc.isoformat(),
                            "subject": c.subject.rfc4514_string()[:120]})
                if soonest is None or days < soonest:
                    soonest = days
            except Exception as exc:  # pragma: no cover — malformed mount
                out.append({"file": crt.name, "error": type(exc).__name__})
        return {"certs": out, "soonest_days_left": soonest,
                "thresholds": {"warn": 30, "alert": 15, "critical": 7}}

    @app_instance.get(
        "/api/v1/config",
        dependencies=[_AUTH],
        tags=["ingest"],
        summary="BL-CFG: effective runtime configuration, secrets redacted (admin only)",
    )
    async def config_dump() -> dict[str, Any]:
        """Expose the effective config with secrets redacted by default."""
        svc = getattr(app_instance.state, "config_provider", None)
        if svc is None:
            return {"values": {}, "redacted": True}
        get_all = getattr(svc, "get_all", None)
        if get_all is None:
            return {"values": {}, "redacted": True}
        return {"values": get_all(), "redacted": True}


# Kept importable for the contract tests: the severity table the workflow
# must mirror (contracts/severity.schema.json + domain.severity).
__all__ = [
    "AlertIngestSchema",
    "WorkflowCallback",
    "register_ingest_routes",
    "SEVERITY_NAMES",
]
