"""Test Job Engine — asynchronous pytest execution with persistence.

Replaces the synchronous ``POST /tests/run`` antipattern (HTTP request held
open for the whole suite, killed by the 60 s proxy read timeout) with a
formal job model: enqueue → state machine → incremental output → results.

Jobs persist through the ``JobStore`` port (Redis adapter in production)
so history survives API restarts; a job left RUNNING at shutdown is
marked INTERRUPTED on boot. Processes are spawned through the
``ProcessSpawner`` port — the engine never touches the subprocess API
directly. The lifecycle state machine and the ``TestJob`` record are
domain rules — they live in ``soar_lab.domain.test_jobs`` (HEX-F1).

Concurrency is bounded by ``MAX_CONCURRENT_JOBS`` (default 1: pytest runs
are heavyweight subprocesses on the same host).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import re
import time
import uuid
from pathlib import Path

from soar_lab.config.logging import get_logger
from soar_lab.domain.ports.infrastructure import JobStore, ProcessSpawner, SpawnedProcess
from soar_lab.domain.test_jobs import (
    SUITES,
    TERMINAL,
    VALID_TRANSITIONS,
    JobState,
    TestJob,
    can_transition,
)

__all__ = [
    "JobState",
    "TERMINAL",
    "VALID_TRANSITIONS",
    "TestJob",
    "TestJobEngine",
]

logger = get_logger(__name__)


def _failed_nodeids(junit_path: Path) -> list[str]:
    """Extract failed test nodeids from a junit.xml file."""
    import xml.etree.ElementTree as ET

    try:
        tree = ET.parse(junit_path)
    except ET.ParseError:
        return []
    out = []
    for case in tree.iter("testcase"):
        if case.find("failure") is not None or case.find("error") is not None:
            cls = case.get("classname", "")
            name = case.get("name", "")
            if name:
                out.append(f"{cls}::{name}" if cls else name)
    return out[:500]  # bound the rerun argv


# Progress markers parsed from pytest verbose output: ``tests/...::test_x PASSED``
_PROGRESS_RE = re.compile(r"^(tests/\S+)::(\S+)\s+(PASSED|FAILED|SKIPPED|ERROR)", re.M)


class TestJobEngine:
    """Owns the job lifecycle: enqueue → run pytest → incremental output."""

    def __init__(
        self,
        repo_root: str,
        job_store: JobStore | None = None,
        max_concurrent: int = 1,
        job_timeout: int = 3600,
        spawner: ProcessSpawner | None = None,
    ) -> None:
        self._root = repo_root
        self._store = job_store
        self._spawner = spawner
        self._sem = asyncio.Semaphore(max_concurrent)
        self._job_timeout = job_timeout
        self._jobs: dict[str, TestJob] = {}
        self._procs: dict[str, SpawnedProcess] = {}
        self._out_mem: dict[str, list[str]] = {}
        self._queue: asyncio.Queue[str] = asyncio.Queue()
        self._worker: asyncio.Task | None = None

    # ---- lifecycle ----------------------------------------------------

    async def start(self) -> None:
        """Restore persisted jobs; mark stranded RUNNING jobs INTERRUPTED."""
        await self._restore()
        self._worker = asyncio.create_task(self._drain())

    async def stop(self) -> None:
        for job_id, proc in list(self._procs.items()):
            with contextlib.suppress(ProcessLookupError):
                proc.kill()
            await self._transition(job_id, JobState.INTERRUPTED)
        if self._worker:
            self._worker.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._worker

    async def _restore(self) -> None:
        if not self._store:
            return
        try:
            rows = await self._store.load_all()
        except Exception as e:
            logger.warning("test-job restore failed: %s", e)
            return
        for d in rows:
            try:
                job = TestJob(**{k: v for k, v in d.items() if k in TestJob.__dataclass_fields__})
            except Exception:
                continue
            if job.status in ("QUEUED", "STARTING", "RUNNING", "FINISHING"):
                job.status = JobState.INTERRUPTED
                job.finished_at = job.finished_at or time.time()
                job.error = job.error or "api restarted mid-run"
                await self._persist(job)
            self._jobs[job.id] = job

    # ---- public API ----------------------------------------------------

    async def enqueue(
        self,
        suite: str,
        initiated_by: str = "unknown",
        retried_from: str = "",
        failed_nodeids: list[str] | None = None,
    ) -> TestJob:
        if suite not in SUITES:
            raise ValueError(f"Unknown suite '{suite}'; allowed: {sorted(SUITES)}")
        job = TestJob(
            id=uuid.uuid4().hex[:12],
            suite=suite,
            initiated_by=initiated_by,
            retried_from=retried_from,
            failed_nodeids=list(failed_nodeids or []),
        )
        self._jobs[job.id] = job
        self._out_mem[job.id] = []
        await self._queue.put(job.id)
        job.position = self._queue.qsize()
        await self._persist(job)
        return job

    def get(self, job_id: str) -> TestJob | None:
        return self._jobs.get(job_id)

    def list_jobs(self, limit: int = 100) -> list[TestJob]:
        jobs = sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)
        return jobs[: max(1, min(limit, 1000))]

    def queue_depth(self) -> int:
        return self._queue.qsize()

    async def cancel(self, job_id: str) -> bool:
        job = self._jobs.get(job_id)
        if not job or job.status in TERMINAL:
            return False
        proc = self._procs.get(job_id)
        if proc is not None:
            with contextlib.suppress(ProcessLookupError):
                proc.kill()
        await self._transition(job_id, JobState.CANCELLED)
        return True

    def output(self, job_id: str, tail: int = 400) -> str:
        chunks = self._out_mem.get(job_id, [])
        text = "".join(chunks)
        return text[-max(1, min(tail, 2000)) * 200 :] if tail else text

    # ---- worker --------------------------------------------------------

    async def _drain(self) -> None:
        while True:
            job_id = await self._queue.get()
            async with self._sem:
                job = self._jobs.get(job_id)
                if not job or job.status in TERMINAL:
                    continue
                await self._run(job)

    async def _run(self, job: TestJob) -> None:
        await self._transition(job.id, JobState.STARTING)
        job.started_at = time.time()
        junit_dir = Path(self._root) / "reports/validation/results/testjobs"
        junit_dir.mkdir(parents=True, exist_ok=True)
        junit_path = junit_dir / f"{job.id}.xml"
        job.junit_path = str(junit_path)
        # Suite→argv map mirrors the Makefile targets — the naive
        # "pytest tests/ -m smoke" attempt collects e2e files that use
        # unregistered markers and dies at collection.
        suite_args = {
            "unit": ["tests/unit", "--cov=src/soar_lab"],
            "integration": ["tests/integration", "--no-cov"],
            "e2e": ["tests/e2e", "--no-cov"],
            "atomic": ["tests/atomic", "--no-cov"],
            "performance": ["tests/performance", "--no-cov"],
            "security": ["tests/security", "--no-cov"],
            "smoke": [
                "tests/integration/test_smoke.py",
                "-m", "smoke or smoke_critical or smoke_high or smoke_medium or requires_docker",
                "--no-cov",
            ],
            "all": ["tests/", "--no-cov"],
        }
        cmd = [
            "python", "-m", "pytest",
            *(job.failed_nodeids or suite_args[job.suite]),
            "-v", "--tb=short",
            f"--junitxml={junit_path}",
        ]
        await self._transition(job.id, JobState.RUNNING)
        if self._spawner is None:
            job.error = "process spawner not wired — inject ProcessSpawner at bootstrap"
            await self._transition(job.id, JobState.FAILED)
            return
        try:
            proc = await self._spawner.spawn(cmd, cwd=self._root)
        except Exception as e:
            job.error = str(e)
            await self._transition(job.id, JobState.FAILED)
            return
        self._procs[job.id] = proc
        try:
            await self._pump(job, proc)
            job.exit_code = proc.returncode if proc.returncode is not None else -1
            if job.status not in TERMINAL:
                # FINISHING is the only legal exit from RUNNING — the state
                # machine rejects RUNNING→COMPLETED directly.
                await self._transition(job.id, JobState.FINISHING)
                await self._transition(
                    job.id, JobState.COMPLETED if job.exit_code == 0 else JobState.FAILED
                )
        except TimeoutError:
            with contextlib.suppress(ProcessLookupError):
                proc.kill()
            await self._transition(job.id, JobState.TIMEOUT)
        finally:
            self._procs.pop(job.id, None)
            job.duration = (job.finished_at or time.time()) - (job.started_at or time.time())
            await self._persist(job)

    async def _pump(self, job: TestJob, proc: SpawnedProcess) -> None:
        deadline = time.monotonic() + self._job_timeout
        assert proc.stdout is not None
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError(f"job {job.id} exceeded {self._job_timeout}s")
            line = await proc.stdout.readline()
            if not line:
                break
            text = line.decode("utf-8", errors="replace")
            self._out_mem[job.id].append(text)
            m = _PROGRESS_RE.search(text)
            if m:
                job.executed += 1
                if job.executed % 10 == 0:
                    await self._persist(job)
        # Parse coverage out of the run so trend/coverage-drop alerts have
        # data — the unit suite emits "TOTAL ... NN%" from pytest-cov.
        tail = self.output(job.id, tail=0)[-8000:]
        cov = re.search(r"TOTAL\s+\d+\s+\d+\s+(?:\d+\s+)?(\d+)%", tail)
        if cov:
            job.coverage = float(cov.group(1))
        # JOBS-RERUN-001: harvest failed nodeids from the junit artifact so
        # /rerun-failed can re-run exactly them.
        if job.junit_path and Path(job.junit_path).is_file():
            job.failed_nodeids = _failed_nodeids(Path(job.junit_path))

    # ---- state / persistence -------------------------------------------

    async def _transition(self, job_id: str, new: str) -> None:
        job = self._jobs.get(job_id)
        if not job:
            return
        if not can_transition(job.status, new):
            if job.status not in TERMINAL:
                logger.debug("test-job %s: illegal %s->%s ignored", job_id, job.status, new)
            return
        job.status = new
        if new in TERMINAL:
            job.finished_at = time.time()
        await self._persist(job)

    async def _persist(self, job: TestJob) -> None:
        if not self._store:
            return
        try:
            await self._store.save(job.id, json.dumps(job.public()))
        except Exception as e:
            logger.debug("test-job persist failed for %s: %s", job.id, e)
