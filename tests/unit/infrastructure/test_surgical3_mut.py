#!/usr/bin/env python3
"""Mutation-hardening round 5 — redis_streams auto-redrive, admission_worker
run-loop contracts and redis_admission_store logging/lua/scan boundaries."""

from __future__ import annotations

import asyncio
import logging
import time
from unittest.mock import AsyncMock, MagicMock

import pytest

from soar_lab.infrastructure.messaging.admission_worker import AdmissionWorker
from soar_lab.infrastructure.messaging.redis_admission_store import (
    RedisAdmissionStore,
)
from soar_lab.infrastructure.messaging.redis_streams_queue import RedisStreamsQueue


@pytest.fixture(autouse=True)
def _caplog_safe_logger_levels():
    """Keep caplog deterministic under pytest-randomly ordering.

    ``caplog.at_level`` only adjusts the root logger; if an earlier test in
    the random order raised a ``soar_lab.*`` logger's own level above
    ERROR (e.g. via ``setup_logging``/``SOAR_LOG_OVERRIDES``), the ERROR
    records are filtered before they can propagate and caplog sees
    nothing. Force the worker logger chain back to NOTSET/DEBUG for the
    duration of each test and restore afterwards.
    """
    names = [
        "soar_lab",
        "soar_lab.infrastructure",
        "soar_lab.infrastructure.messaging",
        "soar_lab.infrastructure.messaging.admission_worker",
    ]
    saved = {
        n: (logging.getLogger(n).level, logging.getLogger(n).propagate)
        for n in names
    }
    for n in names:
        lg = logging.getLogger(n)
        lg.setLevel(logging.NOTSET)
        lg.propagate = True
    yield
    for n, (lvl, prop) in saved.items():
        lg = logging.getLogger(n)
        lg.setLevel(lvl)
        lg.propagate = prop


# ── redis_streams_queue.dlq_auto_redrive ─────────────────────────────────────


class TestDlqAutoRedrive:
    def _queue(self, rows):
        c = MagicMock()
        c.xdel = AsyncMock()
        q = RedisStreamsQueue(c)
        q.dlq_list = AsyncMock(return_value=rows)
        q.enqueue = AsyncMock()
        return q, c

    def _row(self, age_ms, entry_ms=None, reason="forward_failed", payload=None):
        ms = entry_ms if entry_ms is not None else int(time.time() * 1000 - age_ms)
        return {
            "dlq_entry_id": f"{ms}-0",
            "reason": reason,
            "payload": payload if payload is not None else {"x": 1},
        }

    async def test_age_at_min_boundary_redrives(self):
        """Entry exactly min_age_s old is redriven (kills 61.0 default)."""
        q, c = self._queue([self._row(60_000)])
        n = await q.dlq_auto_redrive(min_age_s=60.0)
        assert n == 1
        q.enqueue.assert_awaited_once()

    async def test_fresh_entry_skipped(self):
        """Younger than min_age is skipped (kills entry_ms=None/1)."""
        q, _ = self._queue([self._row(1_000)])
        assert await q.dlq_auto_redrive(min_age_s=60.0) == 0

    async def test_decode_failed_continue_not_break(self):
        """decode_failed skips only itself (kills continue->break)."""
        q, _ = self._queue(
            [self._row(90_000, reason="decode_failed"), self._row(90_000)]
        )
        assert await q.dlq_auto_redrive(min_age_s=60.0) == 1

    async def test_max_redrives_cap(self):
        rows = [
            self._row(999_000, payload={"x": 1, "redrive_count": 3}),
            self._row(999_000),
        ]
        q, _ = self._queue(rows)
        assert await q.dlq_auto_redrive(min_age_s=1.0, max_redrives=3) == 1

    async def test_redrive_count_incremented(self):
        q, _ = self._queue([self._row(999_000, payload={"x": 1, "redrive_count": 1})])
        await q.dlq_auto_redrive(min_age_s=1.0)
        payload = q.enqueue.await_args.args[0]
        assert payload["redrive_count"] == 2
        assert payload["attempts"] == 0

    async def test_multi_dash_entry_id(self):
        """ms before the first dash (kills rsplit mutant on 'ms-0-x')."""
        now = int(time.time() * 1000)
        q, _ = self._queue(
            [{"dlq_entry_id": f"{now}-0-extra", "reason": "x", "payload": {"a": 1}}]
        )
        assert await q.dlq_auto_redrive(min_age_s=60.0) == 0

    async def test_unparseable_id_redrives(self):
        q, _ = self._queue(
            [{"dlq_entry_id": "nonsense", "reason": "x", "payload": {"a": 1}}]
        )
        assert await q.dlq_auto_redrive(min_age_s=60.0) == 1


# ── admission_worker run-loop contracts ──────────────────────────────────────


class TestWorkerRunLoop:
    def _worker(self, **kw):
        q = AsyncMock()
        s = AsyncMock()
        fwd = kw.pop("forward", AsyncMock(return_value={"ok": True}))
        w = AdmissionWorker(
            q, s, fwd, stale_ms=30_000, retry_cap_s=1.0, retry_base_s=0.001, **kw
        )
        return w, q, s, fwd

    async def test_run_once_exception_logs_admission_id(self, caplog):
        w, q, *_ = self._worker()
        q.read.return_value = [("1-0", {"alert": {}})]
        w._process = AsyncMock(side_effect=RuntimeError("boom"))
        with caplog.at_level(logging.ERROR):
            assert await w.run_once() == 1
        assert "admission ?" in caplog.text
        assert "failed unhandled — left pending for recover" in caplog.text

    async def test_recover_exception_logs_admission_id(self, caplog):
        w, q, *_ = self._worker()
        q.claim_stale.return_value = [("2-0", {})]
        w._process = AsyncMock(side_effect=RuntimeError("boom"))
        with caplog.at_level(logging.ERROR):
            assert await w.recover() == 1
        assert "Recovered entry 2-0 (admission ?) failed unhandled" in caplog.text

    async def test_run_no_recover_before_interval(self):
        """`monotonic() - last_recover` — kills the `+` mutation."""
        w, q, *_ = self._worker(recover_interval_s=9999.0)
        q.read.return_value = []
        calls = []

        async def rec():
            calls.append(1)
            return 0

        w.recover = rec
        stop = asyncio.Event()
        n = iter(range(3))

        async def one_iter():
            if next(n) >= 2:
                stop.set()
            return 0

        w.run_once = one_iter
        await w.run(stop)
        assert len(calls) == 1  # only the startup recover

    async def test_run_iteration_failure_logged(self, caplog):
        w, q, *_ = self._worker()
        stop = asyncio.Event()
        calls = iter([RuntimeError("x"), 0])

        async def one_iter():
            r = next(calls)
            if isinstance(r, Exception):
                raise r
            stop.set()
            return 0

        w.run_once = one_iter
        w.recover = AsyncMock(return_value=0)
        with caplog.at_level(logging.ERROR):
            await w.run(stop)
        assert "Admission worker iteration failed" in caplog.text

    async def test_run_missing_auto_redrive_attr_no_error(self, caplog):
        """getattr(queue,'dlq_auto_redrive',None) — kills 2-arg getattr."""
        w, q, *_ = self._worker(recover_interval_s=0.0, dlq_auto_redrive=True)
        del q.dlq_auto_redrive  # queue without the optional capability
        q.read.return_value = []
        stop = asyncio.Event()
        n = iter(range(2))

        async def one_iter():
            if next(n):
                stop.set()
            return 0

        w.run_once = one_iter
        with caplog.at_level(logging.ERROR):
            await w.run(stop)
        assert "iteration failed" not in caplog.text

    async def test_reconcile_failure_logged(self, caplog):
        w, *_ = self._worker()
        w.reconciler = AsyncMock(side_effect=RuntimeError("rc"))
        with caplog.at_level(logging.ERROR):
            await w._reconcile()
        assert "Admission reconciler failed" in caplog.text

    async def test_reconcile_counts_repairs(self):
        w, *_ = self._worker()
        w.reconciler = AsyncMock(return_value={"enqueue_failed_repaired": 3})
        await w._reconcile()
        assert w.stats.orphans_repaired_total == 3

    async def test_fence_rotation_warns_and_skips(self, caplog):
        w, *_ = self._worker()
        w.lease = MagicMock()
        w.lease.held = AsyncMock(return_value=True)
        w.lease.fence_token = 5
        w._fence_token = 3
        with caplog.at_level(logging.WARNING):
            assert await w._leader() is False
        assert "fence token rotated (3 -> 5)" in caplog.text


# ── redis_admission_store ────────────────────────────────────────────────────


class TestAdmissionStoreRound5:
    def _store(self):
        c = MagicMock()
        return RedisAdmissionStore(c, record_ttl_s=100), c

    async def test_update_vanished_warns_exact(self, caplog):
        s, c = self._store()
        c.exists = AsyncMock(return_value=0)
        with caplog.at_level(logging.WARNING):
            await s.update("adm-1", {"status": "sent"})
        assert "Admission adm-1 vanished before update {'status': 'sent'}" in caplog.text
        c.hset.assert_not_called()

    async def test_find_by_key_str_value(self):
        """str values pass through (kills decode-or-True mutant)."""
        s, c = self._store()
        c.get = AsyncMock(return_value="adm-9")
        assert await s.find_by_key("k") == "adm-9"
        c.get = AsyncMock(return_value=b"adm-9")
        assert await s.find_by_key("k") == "adm-9"

    async def test_list_by_status_limit_500(self):
        s, c = self._store()

        async def keys():
            for i in range(600):
                yield f"soar:admission:a{i}".encode()

        c.scan_iter = lambda match: keys()
        c.hgetall = AsyncMock(
            return_value={b"status": b'"enqueue_failed"'}
        )
        out = await s.list_by_status({"enqueue_failed"})
        assert len(out) == 500

    async def test_list_by_status_str_key(self):
        s, c = self._store()

        async def keys():
            yield "soar:admission:str"  # str, not bytes

        c.scan_iter = lambda match: keys()
        c.hgetall = AsyncMock(return_value={"status": '"sent"'})
        out = await s.list_by_status({"sent"})
        assert len(out) == 1

    async def test_unbind_key_lua_compare_and_delete(self):
        s, c = self._store()
        c.eval = AsyncMock()
        await s.unbind_key("k1", "adm-1")
        script, nkeys, key, arg = c.eval.await_args.args
        assert nkeys == 1
        assert key == "soar:admission:key:k1"
        assert arg == "adm-1"
        assert "GET" in script and "DEL" in script
