#!/usr/bin/env python3
"""AdmissionWorker edge coverage: recover failures, leader lease, reconcile."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from soar_lab.infrastructure.messaging.admission_worker import AdmissionWorker


class FakeQueue:
    def __init__(self):
        self.entries = []
        self.stale = []
        self.acked = []
        self.redrive_calls = []

    async def read(self, group, consumer, count, block_ms):
        if not self.entries:
            await asyncio.sleep(0.001)
        batch, self.entries = self.entries[:count], self.entries[count:]
        return batch

    async def ensure_group(self, group):
        return None

    async def claim_stale(self, group, consumer, min_idle_ms):
        return self.stale

    async def ack(self, group, entry_id):
        self.acked.append(entry_id)

    async def dead_letter(self, entry, reason):
        pass

    async def dlq_auto_redrive(self, max_redrives, min_age_s):
        self.redrive_calls.append((max_redrives, min_age_s))


class FakeStore:
    def __init__(self):
        self.records = {}

    async def update(self, aid, fields):
        self.records.setdefault(aid, {}).update(fields)

    async def get(self, aid):
        return self.records.get(aid)


def _worker(queue, store, fwd=None, **kw):
    fwd = fwd or (lambda alert: {"ok": True, "exec_id": "e", "status_code": 200})

    async def _f(alert):
        return fwd(alert)

    defaults = dict(poll_ms=1, recover_interval_s=0.0, concurrency=2)
    defaults.update(kw)
    return AdmissionWorker(queue=queue, store=store, forward=_f, **defaults)


class TestRecoverEdges:
    async def test_empty_stale_returns_zero(self):
        assert await _worker(FakeQueue(), FakeStore()).recover() == 0

    async def test_stale_exception_logged_not_raised(self):
        q = FakeQueue()
        q.stale = [("s1", {"admission_id": "a1", "alert": {}})]
        store = FakeStore()

        async def boom(alert):
            raise RuntimeError("forward exploded")

        w = _worker(q, store, fwd=boom)
        # _process catches forward errors internally only via _handle_failure;
        # a raw raise inside gather lands in results — recover must not raise.
        assert await w.recover() == 1


class TestLeader:
    async def test_no_lease_is_leader(self):
        assert await _worker(FakeQueue(), FakeStore())._leader() is True

    async def test_lease_held_exception(self):
        class L:
            async def held(self):
                raise RuntimeError("redis gone")

        assert await _worker(FakeQueue(), FakeStore(), lease=L())._leader() is False

    async def test_lease_not_held(self):
        class L:
            async def held(self):
                return False

        assert await _worker(FakeQueue(), FakeStore(), lease=L())._leader() is False

    async def test_fence_token_recorded(self):
        class L:
            fence_token = 42

            async def held(self):
                return True

        w = _worker(FakeQueue(), FakeStore(), lease=L())
        assert await w._leader() is True
        assert w._fence_token == 42


class TestReconcile:
    async def test_none_reconciler_noop(self):
        await _worker(FakeQueue(), FakeStore())._reconcile()  # no raise

    async def test_reconciler_result_updates_stats(self):
        async def rec():
            return {"enqueue_failed_repaired": 3}

        w = _worker(FakeQueue(), FakeStore(), reconciler=rec)
        await w._reconcile()
        assert w.stats.orphans_repaired_total == 3

    async def test_reconciler_exception_logged(self):
        async def boom():
            raise RuntimeError("x")

        w = _worker(FakeQueue(), FakeStore(), reconciler=boom)
        await w._reconcile()  # must not raise
        assert w.stats.orphans_repaired_total == 0


class TestRunLoop:
    async def test_leader_runs_recover_reconcile_redrive_and_releases_lease(self):
        q = FakeQueue()
        released = []

        class Lease:
            fence_token = 1

            async def held(self):
                return True

            async def release(self):
                released.append(True)

        reconciled = []

        async def rec():
            reconciled.append(True)
            return {"enqueue_failed_repaired": 1}

        w = _worker(q, FakeStore(), lease=Lease(), reconciler=rec, dlq_auto_redrive=True)
        stop = asyncio.Event()

        async def run_and_stop():
            task = asyncio.create_task(w.run(stop))
            await asyncio.sleep(0.15)
            stop.set()
            await asyncio.wait_for(task, timeout=5)

        await run_and_stop()
        assert reconciled
        assert q.redrive_calls  # auto-redrive ran under the lease
        assert released  # lease released on shutdown
        assert w.stats.orphans_repaired_total >= 1

    async def test_non_leader_skips_singleton_duties(self):
        q = FakeQueue()

        class Lease:
            async def held(self):
                return False

            async def release(self):
                pass

        rec_calls = []

        async def rec():
            rec_calls.append(True)

        w = _worker(q, FakeStore(), lease=Lease(), reconciler=rec, dlq_auto_redrive=True)
        stop = asyncio.Event()
        task = asyncio.create_task(w.run(stop))
        await asyncio.sleep(0.15)
        stop.set()
        await asyncio.wait_for(task, timeout=5)
        assert not rec_calls and not q.redrive_calls


class TestTerminalCheck:
    async def test_defer_when_store_unreadable(self):
        class BadStore(FakeStore):
            async def get(self, aid):
                raise RuntimeError("redis down")

        w = _worker(FakeQueue(), BadStore())
        assert await w._terminal_check("e1", "a1") == "defer"

    async def test_skip_when_terminal(self):
        store = FakeStore()
        store.records["a1"] = {"status": "forwarded"}
        q = FakeQueue()
        w = _worker(q, store)
        assert await w._terminal_check("e1", "a1") == "skip"
        assert w.stats.dedup_total == 1
        assert q.acked == ["e1"]

    async def test_process_when_pending(self):
        store = FakeStore()
        store.records["a1"] = {"status": "pending"}
        w = _worker(FakeQueue(), store)
        assert await w._terminal_check("e1", "a1") == "process"


class TestRunOnceBatch:
    async def test_run_once_processes_nonempty_batch(self):
        q = FakeQueue()
        q.entries = [
            ("e1", {"admission_id": "a1", "alert": {"title": "t"}}),
            ("e2", {"admission_id": "a2", "alert": {"title": "t"}}),
        ]
        store = FakeStore()
        store.records = {"a1": {"status": "pending"}, "a2": {"status": "pending"}}
        w = _worker(q, store)
        assert await w.run_once() == 2
        assert set(q.acked) == {"e1", "e2"}

    async def test_run_once_empty_batch_returns_zero(self):
        assert await _worker(FakeQueue(), FakeStore()).run_once() == 0


class TestKillMutants:
    """Targeted killers for surviving mutants: fence-token getattr default,
    rotation log text, iteration-failure log text, gmtime timestamp."""

    async def test_leader_lease_without_fence_token_attr(self):
        class L:
            async def held(self):
                return True

        # lease has NO fence_token attribute -> getattr default is required
        w = _worker(FakeQueue(), FakeStore(), lease=L())
        assert await w._leader() is True
        assert w._fence_token is None

    async def test_leader_token_rotation_warns_and_skips(self, caplog):
        class L:
            token = 1

            async def held(self):
                return True

            @property
            def fence_token(self):
                return self.token

        w = _worker(FakeQueue(), FakeStore(), lease=L())
        assert await w._leader() is True
        w.lease.token = 2  # rotated between cycles
        with caplog.at_level("WARNING"):
            assert await w._leader() is False
        assert "was lost and re-acquired" in caplog.text
        assert w._fence_token == 2

    async def test_run_iteration_failure_logged(self, caplog):
        class BadQ(FakeQueue):
            async def read(self, *a, **k):
                raise RuntimeError("stream dead")

        w = _worker(BadQ(), FakeStore())
        stop = asyncio.Event()
        task = asyncio.create_task(w.run(stop))
        await asyncio.sleep(0.05)
        stop.set()
        await asyncio.wait_for(task, timeout=5)
        # Exact message — a wrapped/mangled string ("XX...XX") still
        # CONTAINS the substring and would slip past an `in` assert.
        assert any(
            r.getMessage() == "Admission worker iteration failed"
            for r in caplog.records
        )

    async def test_update_changed_at_uses_gmtime(self, monkeypatch):
        import time as _t

        from soar_lab.infrastructure.messaging import admission_worker as aw

        store = FakeStore()
        store.records["a1"] = {"status": "pending"}
        w = _worker(FakeQueue(), store)
        fixed = _t.struct_time((2020, 1, 2, 3, 4, 5, 3, 2, 0))
        monkeypatch.setattr(aw.time, "gmtime", lambda *a: fixed)
        await w._update("a1", {"status": "forwarded"})
        assert store.records["a1"]["changed_at"] == "2020-01-02T03:04:05Z"


class TestRunLoopErrorSemantics:
    async def test_iteration_failure_sleeps_one_second(self, monkeypatch):
        """Backoff delay after a failed iteration is exactly 1s —
        kills sleep(1)→sleep(N) mutants and a missing await."""
        sleeps = []
        real_sleep = asyncio.sleep

        async def spy(d):
            sleeps.append(d)
            await real_sleep(0.001)

        monkeypatch.setattr(asyncio, "sleep", spy)

        class BadQ(FakeQueue):
            async def read(self, *a, **k):
                raise RuntimeError("stream dead")

        w = _worker(BadQ(), FakeStore())
        stop = asyncio.Event()
        task = asyncio.create_task(w.run(stop))
        await real_sleep(0.05)
        stop.set()
        await asyncio.wait_for(task, timeout=5)
        assert 1 in sleeps

    async def test_loop_continues_after_iteration_failure(self, monkeypatch):
        """A generic exception is swallowed by the loop — the worker
        keeps consuming; an except-narrowing mutant lets it escape
        and the entry is never processed."""
        processed = []
        real_sleep = asyncio.sleep
        monkeypatch.setattr(asyncio, "sleep", lambda d: real_sleep(0.001))

        class FlakyQ(FakeQueue):
            def __init__(self):
                super().__init__()
                self.calls = 0

            async def read(self, group, consumer, count, block_ms):
                self.calls += 1
                if self.calls == 1:
                    raise RuntimeError("boom")
                return await super().read(group, consumer, count, block_ms)

        q = FlakyQ()
        q.entries.append(("e1", {"alert": {"x": 1}, "admission_id": "a1"}))
        def _fwd(alert):
            processed.append(alert)
            return {"ok": True, "exec_id": "x", "status_code": 200}

        w = _worker(q, FakeStore(), fwd=_fwd)
        stop = asyncio.Event()
        task = asyncio.create_task(w.run(stop))
        for _ in range(200):
            if processed:
                break
            await real_sleep(0.01)
        stop.set()
        await asyncio.wait_for(task, timeout=5)
        assert processed and q.calls >= 2

    async def test_cancelled_error_propagates(self):
        """CancelledError must re-raise — a pass/return mutant leaves
        the worker spinning after cancel."""
        w = _worker(FakeQueue(), FakeStore())
        stop = asyncio.Event()
        task = asyncio.create_task(w.run(stop))
        await asyncio.sleep(0.02)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    async def test_recover_interval_throttles_leader_duties(self):
        """last_recover must refresh each iteration — a dropped update
        makes leader duties fire on EVERY loop."""
        q = FakeQueue()
        recover_count = {"n": 0}

        async def counting_claim(*a, **k):
            recover_count["n"] += 1
            return []

        q.claim_stale = counting_claim

        class Lease:
            async def held(self):
                return True

            async def release(self):
                pass

        w = _worker(q, FakeStore(), lease=Lease(), recover_interval_s=3600)
        stop = asyncio.Event()
        task = asyncio.create_task(w.run(stop))
        await asyncio.sleep(0.1)
        stop.set()
        await asyncio.wait_for(task, timeout=5)
        # initial recover() + zero interval-triggered (3600s never elapses)
        assert recover_count["n"] == 1

    async def test_forward_exception_log_carries_admission_id(self, caplog):
        """``_process`` mutmut_54 — ``_forward_timed`` must receive the
        real ``admission_id``: a ``None`` arg logs ``Forward failed for
        None`` and breaks operator triage."""
        q, store = FakeQueue(), FakeStore()
        q.enqueue = AsyncMock()

        def boom(alert):
            raise RuntimeError("kaboom")

        w = _worker(q, store, fwd=boom)
        with caplog.at_level("WARNING"):
            await w._process("e1", {"admission_id": "adm-77", "alert": {}})
        assert "Forward failed for adm-77" in caplog.text
        assert "Forward failed for None" not in caplog.text
