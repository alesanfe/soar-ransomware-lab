#!/usr/bin/env python3
"""Unit tests for application/use_cases/test_job_engine — async job lifecycle."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from soar_lab.application.use_cases.test_job_engine import (
    JobState,
    TestJobEngine,
    _failed_nodeids,
)


class _Stdout:
    def __init__(self, lines):
        self._lines = list(lines)

    async def readline(self):
        await asyncio.sleep(0)
        return self._lines.pop(0) if self._lines else b""


class _Proc:
    def __init__(self, lines, rc=0):
        self.stdout = _Stdout(lines)
        self.returncode = rc
        self.killed = False

    def kill(self):
        self.killed = True


class _Spawner:
    def __init__(self, proc=None, error=None):
        self.proc = proc
        self.error = error
        self.calls = []

    async def spawn(self, cmd, cwd=None):
        self.calls.append((cmd, cwd))
        if self.error:
            raise self.error
        return self.proc


class _Store:
    def __init__(self, rows=()):
        self.saved = []
        self._rows = list(rows)
        self.fail = False

    async def save(self, job_id, payload):
        if self.fail:
            raise RuntimeError("redis down")
        self.saved.append((job_id, payload))

    async def load_all(self):
        return list(self._rows)


def _engine(tmp_path, spawner=None, store=None, **kw):
    return TestJobEngine(
        repo_root=str(tmp_path),
        job_store=store,
        spawner=spawner,
        **kw,
    )


JUNIT = """<?xml version="1.0"?><testsuite>
<testcase classname="t.a" name="ok"/>
<testcase classname="t.a" name="bad"><failure/></testcase>
<testcase name="orphan_err"><error/></testcase>
</testsuite>"""


class TestFailedNodeids:
    def test_extracts_failures_and_errors(self, tmp_path):
        p = tmp_path / "j.xml"
        p.write_text(JUNIT)
        assert _failed_nodeids(p) == ["t.a::bad", "orphan_err"]

    def test_malformed_xml_empty(self, tmp_path):
        p = tmp_path / "j.xml"
        p.write_text("not xml <<<")
        assert _failed_nodeids(p) == []


class TestLifecycle:
    async def test_enqueue_validation_and_defaults(self, tmp_path):
        e = _engine(tmp_path)
        with pytest.raises(ValueError, match="Unknown suite"):
            await e.enqueue("bogus")
        job = await e.enqueue("unit", initiated_by="me")
        assert job.suite == "unit" and job.position >= 1
        assert e.get(job.id) is job
        assert e.queue_depth() == 1
        assert e.list_jobs(5)[0].id == job.id

    async def test_list_jobs_bounded_and_sorted(self, tmp_path):
        e = _engine(tmp_path)
        j1 = await e.enqueue("unit")
        j2 = await e.enqueue("e2e")
        assert e.list_jobs(1)[0].id in (j1.id, j2.id)
        assert e.list_jobs(5000)[0].id == j2.id  # newest first

    async def test_cancel_terminal_and_running(self, tmp_path):
        e = _engine(tmp_path)
        assert not await e.cancel("ghost")
        job = await e.enqueue("unit")
        job.status = JobState.COMPLETED
        assert not await e.cancel(job.id)
        job.status = JobState.RUNNING
        proc = _Proc([])
        e._procs[job.id] = proc
        assert await e.cancel(job.id)
        assert proc.killed
        assert e.get(job.id).status == JobState.CANCELLED

    def test_output_tail(self, tmp_path):
        e = _engine(tmp_path)
        e._out_mem["j"] = ["a" * 100, "b" * 100]
        assert e.output("j", tail=1).endswith("b" * 100)
        assert e.output("j", tail=0) == "a" * 100 + "b" * 100
        assert e.output("ghost") == ""

    async def test_persist_failure_swallowed(self, tmp_path):
        store = _Store()
        store.fail = True
        e = _engine(tmp_path, store=store)
        job = await e.enqueue("unit")  # persist raises -> logged, not raised
        assert job.id in e._jobs


class TestRun:
    async def test_run_success_transitions(self, tmp_path):
        lines = [b"tests/x.py::t1 PASSED\n"] * 25 + [
            b"TOTAL  100   10   90%\n",
            b"",
        ]
        proc = _Proc(lines, rc=0)
        spawner = _Spawner(proc)
        store = _Store()
        e = _engine(tmp_path, spawner=spawner, store=store)
        await e.start()
        job = await e.enqueue("unit", initiated_by="me")
        for _ in range(100):
            await asyncio.sleep(0.05)
            if e.get(job.id).status in ("COMPLETED", "FAILED"):
                break
        await e.stop()
        j = e.get(job.id)
        assert j.status == JobState.COMPLETED
        assert j.exit_code == 0 and j.coverage == 90.0
        assert j.executed == 25 and j.duration >= 0
        assert j.junit_path.endswith(f"{job.id}.xml")
        cmd, cwd = spawner.calls[0]
        assert "tests/unit" in cmd and cwd == str(tmp_path)
        assert store.saved  # persisted through lifecycle

    async def test_run_failed_nodeids_argv(self, tmp_path):
        proc = _Proc([], rc=1)
        spawner = _Spawner(proc)
        e = _engine(tmp_path, spawner=spawner)
        await e.start()
        job = await e.enqueue("unit", failed_nodeids=["t::a", "t::b"])
        for _ in range(100):
            await asyncio.sleep(0.05)
            if e.get(job.id).status in ("COMPLETED", "FAILED"):
                break
        await e.stop()
        cmd = spawner.calls[0][0]
        assert "t::a" in cmd and "tests/unit" not in cmd
        assert e.get(job.id).status == JobState.FAILED

    async def test_run_spawn_error_fails(self, tmp_path):
        spawner = _Spawner(error=RuntimeError("docker gone"))
        e = _engine(tmp_path, spawner=spawner)
        await e.start()
        job = await e.enqueue("unit")
        for _ in range(100):
            await asyncio.sleep(0.05)
            if e.get(job.id).status == "FAILED":
                break
        await e.stop()
        assert e.get(job.id).error == "docker gone"

    async def test_run_no_spawner_fails_honestly(self, tmp_path):
        e = _engine(tmp_path, spawner=None)
        await e.start()
        job = await e.enqueue("unit")
        for _ in range(100):
            await asyncio.sleep(0.05)
            if e.get(job.id).status == "FAILED":
                break
        await e.stop()
        assert "spawner not wired" in e.get(job.id).error

    async def test_run_timeout(self, tmp_path):
        class _Hang:
            async def readline(self):
                await asyncio.sleep(60)

        proc = _Proc([], rc=0)
        proc.stdout = _Hang()
        e = _engine(tmp_path, spawner=_Spawner(proc), job_timeout=0)
        await e.start()
        job = await e.enqueue("unit")
        for _ in range(100):
            await asyncio.sleep(0.05)
            if e.get(job.id).status == "TIMEOUT":
                break
        await e.stop()
        assert e.get(job.id).status == JobState.TIMEOUT
        assert proc.killed

    async def test_junit_harvested_on_finish(self, tmp_path):
        junit_dir = tmp_path / "reports/validation/results/testjobs"

        class _SlowOut:
            def __init__(self):
                self._n = 0

            async def readline(self):
                self._n += 1
                await asyncio.sleep(0.15)
                return b""

        proc = _Proc([], rc=1)
        proc.stdout = _SlowOut()
        e = _engine(tmp_path, spawner=_Spawner(proc))
        await e.start()
        job = await e.enqueue("unit")
        await asyncio.sleep(0.1)
        # write the junit file mid-run
        junit_dir.mkdir(parents=True, exist_ok=True)
        (junit_dir / f"{job.id}.xml").write_text(JUNIT)
        for _ in range(100):
            await asyncio.sleep(0.05)
            if e.get(job.id).status == "FAILED":
                break
        await e.stop()
        assert e.get(job.id).failed_nodeids == ["t.a::bad", "orphan_err"]


class TestRestore:
    async def test_restore_marks_stranded_interrupted(self, tmp_path):
        rows = [
            {
                "id": "j1",
                "suite": "unit",
                "status": "RUNNING",
                "created_at": 1.0,
            },
            {"id": "j2", "suite": "e2e", "status": "COMPLETED", "created_at": 1.0},
            {"bogus": "row"},  # skipped
        ]
        store = _Store(rows)
        e = _engine(tmp_path, store=store)
        await e.start()
        await e.stop()
        assert e.get("j1").status == JobState.INTERRUPTED
        assert e.get("j1").error == "api restarted mid-run"
        assert e.get("j2").status == "COMPLETED"

    async def test_restore_store_down(self, tmp_path):
        store = _Store()
        store.load_all = AsyncMock(side_effect=RuntimeError("redis down"))
        e = _engine(tmp_path, store=store)
        await e.start()
        await e.stop()
        assert e.list_jobs() == []

    async def test_stop_kills_inflight(self, tmp_path):
        class _Hang:
            async def readline(self):
                await asyncio.sleep(60)

        proc = _Proc([], rc=0)
        proc.stdout = _Hang()
        e = _engine(tmp_path, spawner=_Spawner(proc), job_timeout=3600)
        await e.start()
        job = await e.enqueue("unit")
        await asyncio.sleep(0.3)
        await e.stop()
        assert proc.killed
        assert e.get(job.id).status in (JobState.INTERRUPTED, JobState.TIMEOUT)


class TestJobPublic:
    """``TestJob.public()`` — kills the ``is_terminal`` mutants:
    value→None, key→XX/uppercase, ``in``→``not in``."""

    def test_is_terminal_true_for_terminal_states(self):
        from soar_lab.domain.test_jobs import TERMINAL, JobState, TestJob

        for st in sorted(TERMINAL):
            assert TestJob(id="j", suite="unit", status=st).public()["is_terminal"] is True

        running = TestJob(id="j", suite="unit", status=JobState.RUNNING).public()
        assert running["is_terminal"] is False
        assert "is_terminal" in running
