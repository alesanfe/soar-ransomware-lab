"""Isolation mixin for E2E tests (E2E-ISO-001 / E2E-TIME-001 / E2E-TIME-002).

Provides:
- ``run_id`` — short unique namespace for this test run.
- ``uid(prefix)`` — collision-proof identifier for alert_ids, hosts, keys.
- ``timeout(kind)`` — centralized timeout accessor (see timeouts.py).
- ``wait_until`` — generic bounded poll with backoff and last-state
  diagnostics (replaces ad-hoc ``time.sleep`` + loop patterns).
"""

from __future__ import annotations

import os
import time
import uuid
from collections.abc import Callable
from datetime import datetime
from typing import Any

from .timeouts import timeout_for


class IsolationMixin:
    """Namespace, timeout and polling helpers shared by all E2E tests."""

    run_id: str
    POLL_INTERVAL: int

    def init_run_namespace(self) -> None:
        """Initialize the per-run namespace.

        Called from ``create_run_context`` — the ``run_id`` is a short
        uuid suffix (not a timestamp) so two parallel runs of the SAME
        test within one second cannot collide.
        """
        self.run_id = uuid.uuid4().hex[:8]

    def uid(self, prefix: str) -> str:
        """Return a unique ``{prefix}-{run_id}-{counter}`` identifier.

        Collision-free across calls within a run and across parallel runs.
        """
        if not getattr(self, "run_id", None):
            self.init_run_namespace()  # defensive: used before setup_method
        counter = getattr(self, "_uid_counter", 0) + 1
        self._uid_counter = counter
        return f"{prefix}-{self.run_id}-{counter}"

    def timeout(self, kind: str) -> int:
        """Centralized timeout accessor (E2E-TIME-002).

        Reads ``E2E_TIMEOUT_<KIND>`` env overrides, else the TIMEOUTS
        table.  Unknown kinds raise KeyError — inventing a timeout kind
        on the fly is exactly the drift this accessor exists to prevent.
        """
        env = getattr(self, "env", None) or {}
        merged = {**dict(os.environ), **env}
        return timeout_for(kind, merged)

    def wait_until(
        self,
        condition: Callable[[], Any],
        *,
        timeout: float | None = None,
        interval: float | None = None,
        backoff: float = 1.0,
        description: str = "condition",
        timeout_kind: str | None = None,
    ) -> Any:
        """Poll ``condition`` until truthy or the deadline expires.

        Args:
            condition: Zero-arg callable; its LAST returned value is
                included in the timeout message (diagnostics, TIME-001).
            timeout: Hard deadline in seconds.  If ``timeout_kind`` is
                given it overrides this via the centralized table.
            interval: Initial poll interval (default POLL_INTERVAL).
            backoff: Multiplicative backoff per iteration (1.0 = fixed).
            description: Human label used in the timeout message.
            timeout_kind: Optional TIMEOUTS key resolving ``timeout``.

        Returns:
            The truthy value returned by ``condition``.

        Raises:
            TimeoutError: Always on deadline — callers that want pytest
                semantics get a clear, stateful message either way.
        """
        if timeout_kind is not None:
            timeout = float(self.timeout(timeout_kind))
        if timeout is None:
            timeout = float(getattr(self, "WORKFLOW_TIMEOUT", 600))
        wait = float(interval if interval is not None else self.POLL_INTERVAL)
        deadline = time.monotonic() + timeout
        last: Any = None
        while True:
            last = condition()
            if last:
                return last
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Timeout after {timeout:.0f}s waiting for {description}. "
                    f"Last state: {last!r}"
                )
            time.sleep(min(wait, max(0.0, deadline - time.monotonic())))
            wait *= backoff

    def _execution_is_stale(self, execution: dict, max_age: int = 300) -> bool:
        """Return True if an EXECUTING execution is older than max_age
        seconds."""
        started_at = execution.get("started_at")
        if not started_at:
            # No start timestamp means we cannot prove it is fresh; assume
            # stale so it does not block the queue forever.
            return True

        parsers = (
            # Epoch seconds; Shuffle may store milliseconds since epoch
            lambda v: float(v) / 1000.0 if float(v) > 1e12 else float(v),
            # ISO 8601 timestamp string (Shuffle stores date strings)
            lambda v: datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp(),
        )
        started_ts = None
        for parse in parsers:
            try:
                started_ts = parse(started_at)
                break
            except (ValueError, TypeError, AttributeError):
                continue

        if started_ts is None:
            self._log(f"  ! Unparsable started_at={started_at!r} — treating execution as stale")
            return True

        return (time.time() - started_ts) > max_age

    def _orborus_queue_depth(self) -> int:
        """Return parked work in Orborus' internal queue.

        Returns -1 when the depth cannot be determined (query failure) so
        the caller keeps waiting instead of declaring the queue drained on
        inconclusive data. A missing index means no queue ever formed (0).
        """
        try:
            es_url = self.get_service_url("opensearch") or "https://opensearch:9200"
            r = self.s.get(f"{es_url}/workflowqueue-shuffle/_count", timeout=10)
            if r.status_code == 404:
                # Index absent = no queue has ever been formed — truly empty.
                return 0
            if r.status_code != 200:
                return -1
            return int(r.json().get("count", 0))
        except Exception:
            return -1

    def _wait_for_queue_drain(self, timeout: int = 900):
        """Wait until no workflow executions are still running/queued.

        Stale EXECUTING entries (workers timed out by Orborus but status
        not updated) are ignored so they do not block the test queue.
        Suites that measure wall-clock latency must drain first or they
        time inherited backlog, not their own submission.
        """
        if not self.workflow_id:
            return
        self._log(f"Waiting up to {timeout}s for pending executions to drain...")
        deadline = time.time() + timeout
        poll_errors = 0
        abort_errors = 0
        pending_statuses = {"EXECUTING", "QUEUED", "PENDING", "RUNNING"}
        while time.time() < deadline:
            try:
                execs = self.shuffle.get_workflow_executions(self.workflow_id)
                pending = []
                for e in execs:
                    status = e.get("status", "").upper()
                    if status not in pending_statuses:
                        continue
                    if status == "EXECUTING" and self._execution_is_stale(e):
                        self._log(
                            f"  + Ignoring stale EXECUTING execution "
                            f"{e.get('execution_id', '')[:8]}..."
                        )
                        try:
                            exec_id = e.get("execution_id", "")
                            abort_url = self.shuffle._url(
                                f"/api/v1/workflows/{self.workflow_id}/executions/{exec_id}/abort"
                            )
                            r = self.shuffle._session.get(abort_url, timeout=10)
                            if r.status_code == 200:
                                self._log(f"  + Aborted stale execution {exec_id[:8]}")
                            else:
                                self._log(
                                    f"  + Could not abort stale execution (HTTP {r.status_code}):"
                                )
                        except Exception as exc:
                            abort_errors += 1
                            assert (
                                abort_errors < 5
                            ), f"Stale execution abort failed {abort_errors} times: {exc}"
                            self._log(
                                f"  + Could not abort stale execution ({abort_errors}/5): {exc}"
                            )
                        continue
                    pending.append(e)
                # Orborus parks queued work in the `workflowqueue-shuffle`
                # index BEFORE an execution doc exists — executions polling
                # alone reports "drained" while items still wait for a worker
                # slot, and the next submission lands behind an invisible
                # backlog (surfaces as `Last state: None` timeouts).
                queue_count = self._orborus_queue_depth()
                if not pending and queue_count == 0:
                    self._log("Queue drained - no pending executions")
                    return
                if not pending:
                    if queue_count < 0:
                        self._log("  + Orborus queue depth unknown, waiting...")
                    else:
                        self._log(
                            f"  + {queue_count} items still parked in Orborus "
                            "internal queue, waiting..."
                        )
                else:
                    self._log(f"  + {len(pending)} executions still pending, waiting...")
            except Exception as e:
                poll_errors += 1
                assert poll_errors < 10, f"Execution status check failed {poll_errors} times: {e}"
                self._log(f"  + Could not check execution status ({poll_errors}/10): {e}")
            time.sleep(self.POLL_INTERVAL)
        self._log(f"WARNING: timed out after {timeout}s waiting for queue drain")
