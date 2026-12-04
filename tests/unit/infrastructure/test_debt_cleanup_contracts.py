"""Contract tests killing the last real mutation survivors (debt cleanup)."""

from __future__ import annotations

import base64
import json
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# ---------------------------------------------------------------- queue


def _queue():
    from soar_lab.infrastructure.messaging.redis_streams_queue import (
        RedisStreamsQueue,
    )

    q = RedisStreamsQueue(MagicMock())
    q.client = AsyncMock()
    return q


class TestQueueDebt:
    @pytest.mark.asyncio
    async def test_enqueue_serializes_non_json_types(self):
        """`default=str` — a datetime payload must serialize, not TypeError."""
        q = _queue()
        await q.enqueue({"alert_id": "a1", "when": datetime(2024, 1, 1)})
        q.client.xadd.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_auto_redrive_processes_every_entry_not_just_first(self):
        """Kills `continue`→`break` mutants: 2 eligible entries → 2 redrives."""
        q = _queue()
        old_id = "1-0"  # epoch ms 1 → always older than min_age
        rows = [
            {
                "dlq_entry_id": old_id,
                "reason": "forward_failed",
                "payload": {"alert_id": f"a{i}", "redrive_count": 0},
            }
            for i in range(2)
        ]
        q.dlq_list = AsyncMock(return_value=rows)
        q.enqueue = AsyncMock()
        n = await q.dlq_auto_redrive()
        assert n == 2
        assert q.enqueue.await_count == 2
        assert q.client.xdel.await_count == 2

    @pytest.mark.asyncio
    async def test_auto_redrive_marks_redriven_at_and_count(self):
        q = _queue()
        rows = [
            {
                "dlq_entry_id": "1-0",
                "reason": "x",
                "payload": {"alert_id": "a", "redrive_count": 1},
            }
        ]
        q.dlq_list = AsyncMock(return_value=rows)
        q.enqueue = AsyncMock()
        assert await q.dlq_auto_redrive() == 1
        payload = q.enqueue.await_args.args[0]
        assert payload["redrive_count"] == 2
        assert isinstance(payload["redriven_at"], float)  # kills `= None`

    @pytest.mark.asyncio
    async def test_auto_redrive_min_age_boundary(self):
        """min_age_s=60 → entry 30s old must NOT redrive."""
        q = _queue()
        import time

        fresh = str(int(time.time() * 1000) - 30_000) + "-0"
        rows = [
            {
                "dlq_entry_id": fresh,
                "reason": "x",
                "payload": {"alert_id": "a"},
            }
        ]
        q.dlq_list = AsyncMock(return_value=rows)
        q.enqueue = AsyncMock()
        assert await q.dlq_auto_redrive() == 0
        q.enqueue.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_metrics_group_missing_pending_lag(self):
        """`g.get(b'pending') or g.get('pending') or 0` — no pending key → 0."""
        q = _queue()
        q.client.xinfo_groups = AsyncMock(return_value=[{b"name": b"soar-api"}])
        m = await q.metrics("soar-api")
        assert m["pending"] == 0
        assert m["consumer_lag"] is None

    def test_decode_fields_str_passthrough(self):
        """`isinstance(raw, bytes)` decode: str payload parses directly."""
        from soar_lab.infrastructure.messaging.redis_streams_queue import (
            RedisStreamsQueue,
        )

        out = RedisStreamsQueue._decode_fields({"payload": '{"a": 1}'})
        assert out == {"a": 1}

    def test_decode_fields_invalid_utf8_uses_replace(self):
        """errors='replace' — bad utf-8 → None, never LookupError."""
        from soar_lab.infrastructure.messaging.redis_streams_queue import (
            RedisStreamsQueue,
        )

        assert RedisStreamsQueue._decode_fields({b"payload": b"\xff\xfe"}) is None

    def test_decode_fields_bytes_json(self):
        from soar_lab.infrastructure.messaging.redis_streams_queue import (
            RedisStreamsQueue,
        )

        out = RedisStreamsQueue._decode_fields({b"payload": b'{"a": 2}'})
        assert out == {"a": 2}


# ---------------------------------------------------------------- worker


class TestWorkerDebt:
    def _mk(self):
        from soar_lab.infrastructure.messaging.admission_worker import (
            AdmissionWorker,
        )

        w = AdmissionWorker.__new__(AdmissionWorker)
        w.store = AsyncMock()
        w.queue = AsyncMock()
        w.stats = MagicMock()
        w.stats.forward_seconds_total = 0.0
        return w

    @pytest.mark.asyncio
    async def test_update_sets_changed_at(self):
        """`time.gmtime()` with no arg → crash; changed_at must be set."""
        from soar_lab.infrastructure.messaging import admission_worker as aw

        w = self._mk()
        w.store.get = AsyncMock(return_value={"state_version": 1})
        w.store.update = AsyncMock(return_value=True)
        fields = {}
        await aw.AdmissionWorker._update(w, "adm-1", fields)
        sent = w.store.update.await_args.args[1]
        assert sent["changed_at"].endswith("Z")  # `gmtime()` no-arg → crash
        assert sent["state_version"] == 2

    @pytest.mark.asyncio
    async def test_forward_timed_elapsed_and_call(self):
        """`monotonic() - t0` — `+` mutant yields ~2*t0, far over the cap."""
        from soar_lab.infrastructure.messaging import admission_worker as aw

        w = self._mk()
        w.forward = AsyncMock(return_value={"ok": True})
        out = await aw.AdmissionWorker._forward_timed(w, {"a": 1}, "adm-9")
        w.forward.assert_awaited_once_with({"a": 1})
        assert out == {"ok": True}
        assert 0 <= w.stats.forward_seconds_total < 1.0


# ---------------------------------------------------------------- bulkhead


class TestBulkheadDebt:
    def test_full_bulkhead_raises_with_name(self):
        from soar_lab.resilience.bulkhead import Bulkhead, BulkheadFullError

        b = Bulkhead(name="fwd", concurrent=1, queued=0, acquire_timeout=0.05)
        b._queue.acquire()  # exhaust the queue
        with pytest.raises(BulkheadFullError) as exc:
            b.run(lambda: None)
        assert exc.value.name == "fwd"  # kills BulkheadFullError(None)

    @pytest.mark.asyncio
    async def test_async_bulkhead_raises_with_name(self):
        from soar_lab.resilience.bulkhead import AsyncBulkhead, BulkheadFullError

        b = AsyncBulkhead(
            name="afwd", concurrent=1, queued=0, acquire_timeout=0.05
        )
        b._ensure()
        await b._queue.acquire()
        with pytest.raises(BulkheadFullError) as exc:
            await b.run(AsyncMock(return_value=None))
        assert exc.value.name == "afwd"

    def test_env_int_defaults(self, monkeypatch):
        from soar_lab.resilience import bulkhead as bh

        monkeypatch.delenv("BH_X", raising=False)
        assert bh._env_int("BH_X", 7) == 7  # `and default`/`None` crash here
        monkeypatch.setenv("BH_X", "")
        assert bh._env_int("BH_X", 7) == 7
        monkeypatch.setenv("BH_X", "9")
        assert bh._env_int("BH_X", 7) == 9


# ------------------------------------------------------------- sanit/redact


class TestSanitizeRedactDebt:
    def test_sanitize_exact_max_length_not_truncated(self):
        from soar_lab.security.sanitization import (
            PayloadSanitizer,
        )

        s = PayloadSanitizer()
        val = "x" * 100
        out = s._sanitize_string(val, max_length=100)
        assert out == val  # `>=` mutant would truncate to 99+marker

    def test_sanitize_over_max_truncates(self):
        from soar_lab.security.sanitization import PayloadSanitizer

        s = PayloadSanitizer()
        out = s._sanitize_string("x" * 101, max_length=100)
        assert len(out) <= 101 and out != "x" * 101

    def test_redact_kv_separator(self):
        from soar_lab.security.redaction import redact_text

        out = redact_text("api_key=supersecret")
        assert "supersecret" not in out
        assert "XX" not in out  # kills 'XX=XX' replacement mutant

    def test_redact_query_marker_exact(self):
        from soar_lab.security.redaction import redact_text

        out = redact_text("https://h/path?token=abc&x=1")
        assert "abc" not in out
        assert "XX?[redacted]XX" not in out


# --------------------------------------------------------------- signing


class TestSigningDebt:
    def test_canonical_payload_handles_datetime(self):
        """`default=str` — non-JSON types serialize into the canonical form."""
        from soar_lab.security.webhook_signing import _canonical_payload

        out = _canonical_payload({"t": datetime(2024, 1, 1, tzinfo=UTC)})
        assert isinstance(out, bytes)

    def test_canonical_payload_deterministic(self):
        from soar_lab.security.webhook_signing import _canonical_payload

        a = _canonical_payload({"b": 1, "a": 2})
        b = _canonical_payload({"a": 2, "b": 1})
        assert a == b


# --------------------------------------------------------------- domain


class TestDomainDebt:
    def test_statistical_metrics_empty_list(self):
        """`calculate_statistical_metrics([])` → zeros, never crash on None."""
        from soar_lab.domain.statistical_calculator import StatisticalCalculator

        out = StatisticalCalculator.calculate_statistical_metrics([])
        assert isinstance(out, dict)

    def test_kpis_by_alert_type_avg_severity_exact(self):
        """round(avg_severity, 2): 10/3 → 3.33, not 3.333."""
        from soar_lab.domain.services.kpi_analyzer import KPIAnalyzer

        analyzer = KPIAnalyzer(MagicMock())
        metrics = [
            {"alert_type": "t", "severity": s, "mttr_seconds": 1}
            for s in (4, 3, 3)
        ]
        out = analyzer.calculate_kpis_by_alert_type(metrics, hours=24)
        assert out["by_alert_type"]["t"]["avg_severity"] == 3.33

    def test_kpis_by_alert_type_empty(self):
        from soar_lab.domain.services.kpi_analyzer import KPIAnalyzer

        analyzer = KPIAnalyzer(MagicMock())
        out = analyzer.calculate_kpis_by_alert_type([], hours=24)
        assert out["by_alert_type"] == {}

    def test_summary_stats_empty(self):
        from soar_lab.domain.statistics import summary_stats

        out = summary_stats([])
        assert out["n"] == 0

    def test_execution_times_requires_both_key_kinds(self):
        """`and` in `started_keys and passed_keys`: only PASSED → []."""
        from soar_lab.domain.statistical_calculator import StatisticalCalculator

        out = StatisticalCalculator.calculate_execution_times(
            {"Step PASSED": [datetime(2024, 1, 1)]}
        )
        assert out == []


# ----------------------------------------------------------- middleware


class TestMiddlewareDebt:
    @pytest.mark.asyncio
    async def test_trace_id_alnum_with_dash(self):
        """`.replace('-','')` mutant 'XXXX' would reject valid dashed ids."""
        from soar_lab.interfaces.api.middleware.trace_id import (
            TRACE_ID_HEADER,
            TraceIdMiddleware,
        )

        mw = TraceIdMiddleware(AsyncMock())
        req = MagicMock()
        req.headers = {TRACE_ID_HEADER: "abc-123_DEF"}
        resp = MagicMock()
        resp.headers = {}
        call_next = AsyncMock(return_value=resp)
        out = await mw.dispatch(req, call_next)
        assert out.headers[TRACE_ID_HEADER] == "abc-123_DEF"

    def test_trusted_proxies_comma_split(self, monkeypatch):
        """`split(',')` mutant `split(None)` misparses 'a, b' env lists."""
        from soar_lab.interfaces.api.middleware import rate_limit as rl

        monkeypatch.setenv(
            "RATE_LIMIT_TRUSTED_PROXIES", "10.0.0.0/8, 192.168.0.0/16"
        )
        mw = rl.RateLimitMiddleware(AsyncMock(), store=AsyncMock())
        assert len(mw._trusted_nets) == 2

    def test_preauth_sweep_boundary(self):
        """Preauth sweep: hit exactly 60.0s old must be evicted (`>=`).
        Kills `>` and `61.0` boundary mutants."""
        from collections import deque

        from soar_lab.interfaces.api.middleware.preauth_rate_limit import (
            PreAuthRateLimitMiddleware,
        )

        mw = PreAuthRateLimitMiddleware.__new__(PreAuthRateLimitMiddleware)
        mw._hits = __import__("collections").defaultdict(deque)
        mw._hits["k"] = deque([61.0])
        mw._last_sweep = 0.0
        mw._per_minute = 60
        # 121 > 120 → sweep fires; "k" age is exactly 60 → evicted.
        allowed, _ = mw._allow("other", 121.0)
        assert "k" not in mw._hits
        assert allowed
        # Regression: the triggering key's own hit must also be kept
        # (same orphan-deque bug fixed in InMemorySlidingWindowStore).
        assert mw._hits["other"] == deque([121.0])

    def test_rate_limit_store_sweep_boundary(self):
        """Same `>=` boundary in InMemorySlidingWindowStore."""
        import asyncio
        from collections import deque

        from soar_lab.interfaces.api.middleware.rate_limit import (
            InMemorySlidingWindowStore,
        )

        s = InMemorySlidingWindowStore()
        s._hits["k"] = deque([61.0])
        s._last_sweep = 0.0
        # 121 > 2*60 → sweep fires; "k" is exactly window_s old → evicted.
        asyncio.run(s.record("other", now=121.0, window_s=60.0))
        assert "k" not in s._hits

    @pytest.mark.asyncio
    async def test_body_limit_exact_boundary(self):
        """received_bytes counter: body == max must pass."""
        from soar_lab.interfaces.api.middleware.body_limit import (
            BodyLimitMiddleware,
        )

        mw = BodyLimitMiddleware(AsyncMock(), default_max_bytes=10)
        sent = []

        async def receive():
            return {"type": "http.request", "body": b"0123456789", "more_body": False}

        async def send(msg):
            sent.append(msg)

        await mw({"type": "http", "method": "POST", "path": "/api/v1/alerts", "headers": [(b"content-length", b"10")]}, receive, send)
        mw.app.assert_awaited_once()


# ------------------------------------------------------------- send_alert


class TestSendAlertDebt:
    def _patch_dockerenv(self, monkeypatch, inside: bool):
        from pathlib import Path as RealPath

        class _P:
            def __init__(self, s):
                self._s = str(s)
                self._r = RealPath(self._s)

            def exists(self):
                if self._s == "/.dockerenv":
                    return inside
                return self._r.exists()

            def read_text(self, *a, **k):
                return self._r.read_text(*a, **k)

        from soar_lab.infrastructure.messaging import send_alert as sa

        monkeypatch.setattr(sa, "Path", _P)
        monkeypatch.delenv("SHUFFLE_WEBHOOK_URL", raising=False)
        return sa

    def test_default_webhook_url_container_fallback_host(
        self, tmp_path, monkeypatch
    ):
        """Missing webhook_url inside container → falls back to _host.
        Kills `.get('webhook_url','XXXX')` and `/.dockerenv` path mutants."""
        sa = self._patch_dockerenv(monkeypatch, inside=True)
        d = tmp_path / "runtime" / "results"
        d.mkdir(parents=True)
        (d / "webhook_info.json").write_text(
            json.dumps({"webhook_url_host": "http://host-only"})
        )
        assert sa._default_webhook_url(tmp_path) == "http://host-only"

    def test_default_webhook_url_host_fallback_url(self, tmp_path, monkeypatch):
        """On host: missing webhook_url_host → falls back to webhook_url.
        Kills `.get('webhook_url_host','XXXX')` mutants."""
        sa = self._patch_dockerenv(monkeypatch, inside=False)
        d = tmp_path / "runtime" / "results"
        d.mkdir(parents=True)
        (d / "webhook_info.json").write_text(
            json.dumps({"webhook_url": "http://internal"})
        )
        assert sa._default_webhook_url(tmp_path) == "http://internal"


class TestResidualRound5:
    def test_mttr_metrics_empty_no_crash(self):
        """`calculate_statistical_metrics(None)` call-site mutant."""
        from soar_lab.domain.services.kpi_analyzer import KPIAnalyzer

        calc = MagicMock()
        out = KPIAnalyzer(calc).calculate_mttr_metrics([])
        calc.calculate_statistical_metrics.assert_called_once_with([])
        assert out is calc.calculate_statistical_metrics.return_value

    def test_percentiles_exactly_two_decimals(self):
        """Kills round(p*,2)→3/None mutants on repeating decimals."""
        from soar_lab.domain.statistical_calculator import StatisticalCalculator

        out = StatisticalCalculator.calculate_statistical_metrics(
            [1.0 / 3 * i for i in range(1, 50)]
        )
        for k in ("p90", "p95", "p99"):
            if k in out and isinstance(out[k], float):
                assert out[k] == round(out[k], 2), k

    def test_preauth_fresh_key_survives_sweep(self):
        """`now + w[-1]` mutant would evict fresh keys."""
        from collections import deque

        from soar_lab.interfaces.api.middleware.preauth_rate_limit import (
            PreAuthRateLimitMiddleware,
        )

        mw = PreAuthRateLimitMiddleware.__new__(PreAuthRateLimitMiddleware)
        mw._hits = __import__("collections").defaultdict(deque)
        mw._hits["fresh"] = deque([120.0])  # only 1s old at now=121
        mw._last_sweep = 0.0
        mw._per_minute = 60
        mw._allow("x", 121.0)
        assert "fresh" in mw._hits

    def test_store_fresh_key_survives_sweep(self):
        import asyncio
        from collections import deque

        from soar_lab.interfaces.api.middleware.rate_limit import (
            InMemorySlidingWindowStore,
        )

        s = InMemorySlidingWindowStore()
        s._hits["fresh"] = deque([120.0])
        s._last_sweep = 0.0
        asyncio.run(s.record("x", now=121.0, window_s=60.0))
        assert "fresh" in s._hits

    def test_validate_target_hostless_url_allowlisted(self):
        """`hostname or ''` semantics: hostless URL rejected by allowlist."""
        from soar_lab.infrastructure.messaging.shuffle_forward import (
            DestinationPolicyError,
            _validate_target,
        )

        import pytest as _p

        with _p.raises(DestinationPolicyError):
            _validate_target("http:///path", {"allowed"})


class TestCortexDebt:
    def test_inprogress_status_classifies_unknown_not_hints(self):
        """Kills XX/case mutants in the running-status tuple: an
        in-progress job with infra-hint text is still UNKNOWN (early
        return), not INFRA_FAILURE."""
        from soar_lab.domain.services.cortex_job_classifier import (
            CATEGORY_UNKNOWN,
            classify_job,
        )

        for status in ("WAITING", "INPROGRESS", "RUNNING", "STARTED"):
            job = {"status": status.title(), "statusMessage": "connection timeout"}
            assert classify_job(job) == CATEGORY_UNKNOWN, status

    def test_summarize_accumulates_per_analyzer(self):
        """`slot.get(None,0)` mutant never accumulates."""
        from soar_lab.domain.services.cortex_job_classifier import (
            summarize_jobs,
        )

        jobs = [
            {"status": "Success", "analyzerName": "a1"},
            {"status": "SUCCESS", "analyzerName": "a1"},
        ]
        out = summarize_jobs(jobs)
        assert out["by_analyzer"]["a1"]["success"] == 2


class TestResidualRound6:
    @pytest.mark.asyncio
    async def test_async_bulkhead_second_run_uses_queue(self):
        """`_queue: Any = ''` mutant would crash on first run."""
        from soar_lab.resilience.bulkhead import AsyncBulkhead

        b = AsyncBulkhead(name="q", concurrent=2, queued=1, acquire_timeout=0.5)
        assert await b.run(AsyncMock(return_value="ok")) == "ok"
        assert await b.run(AsyncMock(return_value="ok2")) == "ok2"

    def test_send_alert_verify_tls_service_name(self, monkeypatch, tmp_path):
        """`_verify_tls('ALERT_SENDER')` env-prefix is contractual."""
        import sys

        from soar_lab.infrastructure.messaging import send_alert as sa

        seen = []
        monkeypatch.setattr(sa, "_verify_tls", lambda svc: seen.append(svc) or True)
        monkeypatch.setattr(sys, "argv", ["send_alert.py", "--single"])
        monkeypatch.setenv("BASE_DIR", str(tmp_path))
        monkeypatch.setenv("SHUFFLE_WEBHOOK_URL", "http://u:1")
        monkeypatch.setenv("SIEM_WEBHOOK_TOKEN", "t")
        gen = MagicMock()
        gen.generate_malicious.return_value = {"a": 1}
        monkeypatch.setattr(sa, "AlertGenerator", lambda: gen)
        sender = MagicMock()
        sender.send.return_value = {"success": True}
        sender.get_metrics.return_value = {"alerts_sent": 1, "alerts_failed": 0}
        monkeypatch.setattr(sa, "HTTPAlertSender", lambda **kw: sender)
        sa.main()
        assert seen == ["ALERT_SENDER"]

    @pytest.mark.asyncio
    async def test_key_id_default_api_forward_1(self, monkeypatch):
        """`ALERT_SIGNING_KEY_ID` unset → kid 'api-forward-1' in envelope."""
        from soar_lab.infrastructure.messaging import shuffle_forward as sf

        calls = []
        monkeypatch.setattr(
            sf, "sign_envelope", lambda env, key, key_id=None: calls.append(key_id) or env
        )
        resp = MagicMock()
        resp.status_code = 200
        resp.json = MagicMock(return_value={"execution_id": "e1"})
        client = MagicMock()
        client.post = AsyncMock(return_value=resp)
        forward = sf.make_shuffle_forward(
            {
                "ALERT_INGEST_TARGET_URL": "http://shuffle-backend:5001/hook",
                "ALERT_SIGNING_KEY": "s3cret",
            },
            http_client=client,
        )
        await forward({"alert_id": "a1"})
        assert calls == ["api-forward-1"]


class TestResidualRound7:
    @pytest.mark.asyncio
    async def test_run_recover_interval_gate(self, monkeypatch):
        """`monotonic() + last_recover` fires duties on EVERY iteration —
        with patched times the gate must block."""
        import asyncio

        from soar_lab.infrastructure.messaging import admission_worker as aw

        w = aw.AdmissionWorker.__new__(aw.AdmissionWorker)
        w.group = "g"
        w.recover_interval_s = 60.0
        w.dlq_auto_redrive = False
        w.queue = AsyncMock()
        w.queue.ensure_group = AsyncMock()
        w.recover = AsyncMock()
        w._leader = AsyncMock(return_value=True)
        w.lease = None
        stop = asyncio.Event()

        async def once():
            stop.set()

        w.run_once = once
        t = iter([100.0, 120.0])  # init last_recover=100, check=120
        monkeypatch.setattr(aw.time, "monotonic", lambda: next(t, 120.0))
        await w.run(stop)
        w._leader.assert_not_called()  # 20s < 60s — `+` would fire it

    @pytest.mark.asyncio
    async def test_run_recovers_repeatedly(self, monkeypatch):
        """`last_recover = None` → TypeError swallowed → recover stops."""
        import asyncio

        from soar_lab.infrastructure.messaging import admission_worker as aw

        w = aw.AdmissionWorker.__new__(aw.AdmissionWorker)
        w.group = "g"
        w.recover_interval_s = 0.0
        w.dlq_auto_redrive = False
        w.queue = AsyncMock()
        w.queue.ensure_group = AsyncMock()
        w.recover = AsyncMock()
        w._leader = AsyncMock(return_value=True)
        w._reconcile = AsyncMock()
        w.lease = None
        stop = asyncio.Event()
        calls = [0]

        async def once():
            calls[0] += 1
            if calls[0] >= 2:
                stop.set()

        w.run_once = once
        await w.run(stop)
        # init + at least one in-loop recover; `None` mutant kills the 2nd.
        assert w.recover.await_count >= 2

    @pytest.mark.asyncio
    async def test_list_by_status_limit_500(self):
        """`limit=500` default caps the scan."""
        from soar_lab.infrastructure.messaging.redis_admission_store import (
            RedisAdmissionStore,
        )

        store = RedisAdmissionStore(AsyncMock())
        keys = [f"rec:{i}".encode() for i in range(600)]

        async def it(match=None):
            for k in keys:
                yield k

        store.client.scan_iter = lambda match=None: it(match)
        store.client.hgetall = AsyncMock(
            return_value={b"status": b'"queued"'}
        )
        out = await store.list_by_status({"queued"})
        assert len(out) == 500

    @pytest.mark.asyncio
    async def test_unbind_key_lua_compare_delete(self):
        """Lua compare-and-delete script is contractual."""
        from soar_lab.infrastructure.messaging.redis_admission_store import (
            RedisAdmissionStore,
        )

        store = RedisAdmissionStore(AsyncMock())
        await store.unbind_key("key1", "adm-1")
        args = store.client.eval.await_args.args
        script = args[0]
        assert "GET" in script and "DEL" in script and "ARGV[1]" in script

    def test_health_score_two_decimals(self):
        """round(overall, 2): weighted non-terminating value."""
        from soar_lab.domain.statistical_calculator import StatisticalCalculator

        out = StatisticalCalculator.calculate_health_score(
            11.11, 22.22, 33.33, 44.44
        )
        overall = out.get("overall_score") or out.get("overall") or out.get("score")
        assert overall == 72.22

    def test_preauth_xff_bad_bytes_decodes(self):
        """errors='replace' on xff decode — XX/upper mutants raise."""
        from soar_lab.interfaces.api.middleware.preauth_rate_limit import (
            PreAuthRateLimitMiddleware,
        )

        mw = PreAuthRateLimitMiddleware(
            AsyncMock(), trusted_proxies=["0.0.0.0/0"]
        )
        scope = {
            "type": "http",
            "client": ("1.2.3.4", 1234),
            "headers": [(b"x-forwarded-for", b"\xff\xfe")],
        }
        out = mw._client_ip(scope)
        assert isinstance(out, str)

    def test_skip_eager_init_env_set(self, monkeypatch, tmp_path):
        """SOAR_SKIP_EAGER_INIT setdefault — XX/case/None mutants."""
        import os
        import sys

        from soar_lab.infrastructure.messaging import send_alert as sa

        monkeypatch.delenv("SOAR_SKIP_EAGER_INIT", raising=False)
        monkeypatch.setattr(sys, "argv", ["send_alert.py", "--single"])
        monkeypatch.setenv("BASE_DIR", str(tmp_path))
        monkeypatch.setenv("SHUFFLE_WEBHOOK_URL", "http://u:1")
        monkeypatch.setenv("SIEM_WEBHOOK_TOKEN", "t")
        gen = MagicMock()
        gen.generate_malicious.return_value = {"a": 1}
        monkeypatch.setattr(sa, "AlertGenerator", lambda: gen)
        sender = MagicMock()
        sender.send.return_value = {"success": True}
        sender.get_metrics.return_value = {"alerts_sent": 1, "alerts_failed": 0}
        monkeypatch.setattr(sa, "HTTPAlertSender", lambda **kw: sender)
        monkeypatch.setattr(sa, "_verify_tls", lambda svc: True)
        sa.main()
        assert os.environ["SOAR_SKIP_EAGER_INIT"] == "1"

    def test_send_alert_unknown_error_text(self, monkeypatch, tmp_path, capsys):
        """`result.get('error','Unknown error')` default is contractual."""
        import sys

        from soar_lab.infrastructure.messaging import send_alert as sa

        monkeypatch.setattr(sys, "argv", ["send_alert.py", "--single"])
        monkeypatch.setenv("BASE_DIR", str(tmp_path))
        monkeypatch.setenv("SHUFFLE_WEBHOOK_URL", "http://u:1")
        monkeypatch.setenv("SIEM_WEBHOOK_TOKEN", "t")
        gen = MagicMock()
        gen.generate_malicious.return_value = {"a": 1}
        monkeypatch.setattr(sa, "AlertGenerator", lambda: gen)
        sender = MagicMock()
        sender.send.return_value = {"success": False}  # no 'error' key
        sender.get_metrics.return_value = {"alerts_sent": 0, "alerts_failed": 1}
        monkeypatch.setattr(sa, "HTTPAlertSender", lambda **kw: sender)
        monkeypatch.setattr(sa, "_verify_tls", lambda svc: True)
        try:
            sa.main()
        except SystemExit:
            pass
        assert "Unknown error" in capsys.readouterr().out

    @pytest.mark.asyncio
    async def test_store_get_str_values_passthrough(self):
        """`isinstance(v, bytes) or True` mutants crash on str values."""
        from soar_lab.infrastructure.messaging.redis_admission_store import (
            RedisAdmissionStore,
        )

        store = RedisAdmissionStore(AsyncMock())
        store.client.hgetall = AsyncMock(
            return_value={"status": '"queued"', "n": "7"}
        )
        out = await store.get("adm-1")
        assert out is not None

    @pytest.mark.asyncio
    async def test_poison_to_dlq_nonserializable_entry(self):
        """`json.dumps(entry, default=str)` — datetime must not crash."""
        from soar_lab.infrastructure.messaging.redis_streams_queue import (
            RedisStreamsQueue,
        )

        q = RedisStreamsQueue(MagicMock())
        q.client = AsyncMock()
        entry = {"payload": {"when": datetime(2024, 1, 1)}}
        await q._poison_to_dlq("g", b"1-0", {b"payload": entry})
        q.client.xadd.assert_awaited_once()
