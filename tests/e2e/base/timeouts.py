"""Centralized E2E timeouts (E2E-TIME-002).

One table, one accessor: ``self.timeout("workflow")``.  Every value can be
overridden via ``E2E_TIMEOUT_<KIND>`` env vars, and every poll loop should
derive its deadline from here instead of embedding magic numbers.

Initial values follow the table in docs/18 §8 (E2E-TIME-002).
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from typing import Any

# Seconds per operation class.  Justification is carried in the comment —
# a timeout without a reason is a magic number with a name.
TIMEOUTS: dict[str, int] = {
    "api_local": 5,  # loopback/localhost HTTP round-trip
    "http_default": 30,  # generic in-cluster HTTP call
    "healthcheck": 60,  # service readiness after (re)start
    "case_creation": 120,  # TheHive case visible after workflow step
    "workflow": 300,  # normal Shuffle workflow end-to-end
    "workflow_terminal_probe": 180,  # give an invalid-input execution a chance to terminate
    "workflow_slow": 600,  # workflow with Cortex analyzer fan-out
    "workflow_mass": 1500,  # ~12 concurrent workflows (2 Orborus waves) on Desktop
    "workflow_storm": 1800,  # 10+ alert storms at ~150-180s/exec serial drain (TC-26 backpressure parity)
    "cortex_analyzer": 120,  # single analyzer job
    "misp_query": 60,  # MISP attribute/event search
    "misp_restart": 900,  # JVM recycles (MISP, Cortex) — measured 8-14min cold-start under load
    "es_index": 30,  # document visible after refresh
    "loki_ingest": 90,  # promtail ship + Loki index latency
    "loki_ingest_load": 180,  # worker spawn + promtail ship + ingest under load
    "cleanup": 120,  # transactional cleanup budget
    "queue_drain": 240,  # Shuffle queue drain under load
}

ENV_PREFIX = "E2E_TIMEOUT_"


def timeout_for(kind: str, env: dict[str, str] | None = None) -> int:
    """Return the configured timeout for ``kind`` (seconds).

    Resolution order: explicit env override → TIMEOUTS table → KeyError
    (an unknown kind is a programming error, not a config issue).
    """
    source = env if env is not None else os.environ
    override = source.get(f"{ENV_PREFIX}{kind.upper()}")
    if override is not None:
        return int(override)
    if kind not in TIMEOUTS:
        raise KeyError(f"Unknown timeout kind '{kind}'. Registered: {sorted(TIMEOUTS)}")
    return TIMEOUTS[kind]


def poll_until(
    condition: Callable[[], Any],
    *,
    timeout: float,
    interval: float = 2.0,
) -> Any:
    """Soft poll for module-level helpers that have no ``self``.

    Returns the last ``condition()`` value: truthy on success, the final
    (falsy) value on deadline — callers keep their own assert/degrade
    semantics.  ``IsolationMixin.wait_until`` is the raising variant for
    test methods; this is the shared primitive for helpers outside classes.
    The single ``while`` lives here in ``base/`` — outside the TC-*
    manual-poll ratchet scope (E2E-TIME-001).
    """
    deadline = time.monotonic() + timeout
    last: Any = None
    while True:
        last = condition()
        if last or time.monotonic() >= deadline:
            return last
        time.sleep(min(interval, max(0.0, deadline - time.monotonic())))


def request_with_429_retry(
    send: Callable[[], Any],
    *,
    max_wait: float = 80.0,
    cap: float = 70.0,
) -> Any:
    """Issue ``send()``; while the response is HTTP 429 and ``max_wait``
    seconds remain, honour ``Retry-After`` (capped at ``cap``) and re-send.

    Rate limits are shared per-IP, so a 429 right after a burst row is
    transient throttle rather than the row's verdict — a bounded retry
    keeps the contract honest without hanging on a real outage
    (E2E-TIME-001).  Callers that EXPECT 429 as the verdict must not use
    this — gate it on the expected status at the call site.
    """
    resp = send()
    deadline = time.monotonic() + max_wait
    while getattr(resp, "status_code", None) == 429 and time.monotonic() < deadline:
        retry_after = float(resp.headers.get("Retry-After") or 5.0)
        time.sleep(min(retry_after, cap) + 0.5)
        resp = send()
    return resp
