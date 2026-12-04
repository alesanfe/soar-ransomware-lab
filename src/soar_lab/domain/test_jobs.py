"""Test-job domain model — the job lifecycle state machine (JOBS-001).

Pure domain rules (HEX-F1): which states exist, which transitions are
legal, and the ``TestJob`` record itself. The engine that drives jobs
through the machine (queueing, subprocess pumping, persistence) lives
in ``application/use_cases/test_job_engine.py`` — the rules that make
a transition legal live here so the adapter/worker layers share one
source of truth.

A job may only move forward through ``VALID_TRANSITIONS`` — no
resurrecting a terminal job.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from typing import Any

__all__ = [
    "TERMINAL",
    "SUITES",
    "VALID_TRANSITIONS",
    "JobState",
    "TestJob",
    "can_transition",
]

TERMINAL = frozenset({"COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "INTERRUPTED"})
VALID_TRANSITIONS = {
    "QUEUED": {"STARTING", "CANCELLED"},
    "STARTING": {"RUNNING", "CANCELLED", "FAILED"},
    "RUNNING": {"FINISHING", "CANCELLED", "FAILED", "TIMEOUT", "INTERRUPTED"},
    "FINISHING": {"COMPLETED", "FAILED", "CANCELLED", "TIMEOUT"},
}
SUITES = ("unit", "integration", "e2e", "atomic", "performance", "security", "smoke", "all")


class JobState:
    QUEUED = "QUEUED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    FINISHING = "FINISHING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    TIMEOUT = "TIMEOUT"
    CANCELLED = "CANCELLED"
    INTERRUPTED = "INTERRUPTED"


def can_transition(current: str, new: str) -> bool:
    """Return True when ``current -> new`` is a legal forward transition.

    Terminal states reject everything; a state not present in
    ``VALID_TRANSITIONS`` has no legal exits.
    """
    if current in TERMINAL:
        return False
    return new in VALID_TRANSITIONS.get(current, set())


@dataclass
class TestJob:
    id: str
    suite: str
    status: str = JobState.QUEUED
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    finished_at: float | None = None
    initiated_by: str = "unknown"
    exit_code: int | None = None
    duration: float | None = None
    coverage: float | None = None
    error: str = ""
    executed: int = 0  # tests observed in output so far
    position: int = 0  # queue position snapshot
    junit_path: str = ""  # per-job JUnit artifact (JOBS-ART-001)
    retried_from: str = ""  # job id this job retries (JOBS-RETRY-001)
    failed_nodeids: list[str] = field(default_factory=list)  # JOBS-RERUN-001

    def public(self) -> dict[str, Any]:
        d = asdict(self)
        d["is_terminal"] = self.status in TERMINAL
        return d
