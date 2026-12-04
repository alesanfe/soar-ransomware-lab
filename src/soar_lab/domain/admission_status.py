"""Domain: admission lifecycle state machine (ADMISSION-004, HEX-F1).

The lifecycle rules of an admitted alert are domain policy — which
transitions are legal, which statuses are terminal — independent of the
queue technology or the API surface. They lived inside the
``alert_admission`` use case, which forced the Redis-backed worker
adapter (infrastructure) to import the application layer just to check
transitions. Extracted here so both sides depend on the domain.

Status semantics:
- ``queued``          — persisted, awaiting a worker claim
- ``forwarded``       — transport delivered (2xx), NOT yet processed
                        (``delivered`` alias kept for record readability)
- ``retry_scheduled`` — transient failure, requeue pending
- ``enqueue_failed``  — producer could not persist
- ``failed``          — processing error before a terminal outcome
- ``inconsistent``    — record state diverged (operator attention)
- ``dead``            — poisoned/DLQ; only operator redrive exits
- ``workflow_accepted``/``workflow_rejected`` — downstream verdicts
"""

from __future__ import annotations

__all__ = [
    "STATUS_QUEUED",
    "STATUS_FORWARDED",
    "STATUS_DELIVERED",
    "STATUS_DEAD",
    "STATUS_FAILED",
    "STATUS_ENQUEUE_FAILED",
    "STATUS_RETRY_SCHEDULED",
    "STATUS_WORKFLOW_ACCEPTED",
    "STATUS_WORKFLOW_REJECTED",
    "STATUS_INCONSISTENT",
    "TERMINAL_STATUSES",
    "TRANSITIONS",
    "check_transition",
]

STATUS_QUEUED = "queued"
STATUS_FORWARDED = "forwarded"  # transport delivered (2xx), NOT processed
STATUS_DELIVERED = STATUS_FORWARDED  # alias kept for record readability
STATUS_DEAD = "dead"
STATUS_FAILED = "failed"
STATUS_ENQUEUE_FAILED = "enqueue_failed"
STATUS_RETRY_SCHEDULED = "retry_scheduled"
STATUS_WORKFLOW_ACCEPTED = "workflow_accepted"
STATUS_WORKFLOW_REJECTED = "workflow_rejected"
STATUS_INCONSISTENT = "inconsistent"

TERMINAL_STATUSES = frozenset(
    {STATUS_FORWARDED, STATUS_DEAD, STATUS_WORKFLOW_ACCEPTED, STATUS_WORKFLOW_REJECTED}
)

TRANSITIONS: dict[str, frozenset[str]] = {
    STATUS_QUEUED: frozenset(
        {
            STATUS_FORWARDED,
            STATUS_RETRY_SCHEDULED,
            STATUS_DEAD,
            STATUS_INCONSISTENT,
            STATUS_QUEUED,  # attempts bookkeeping inside queued
        }
    ),
    STATUS_RETRY_SCHEDULED: frozenset(
        {STATUS_QUEUED, STATUS_FORWARDED, STATUS_DEAD, STATUS_INCONSISTENT}
    ),
    STATUS_ENQUEUE_FAILED: frozenset({STATUS_QUEUED, STATUS_INCONSISTENT, STATUS_DEAD}),
    STATUS_FORWARDED: frozenset({STATUS_WORKFLOW_ACCEPTED, STATUS_WORKFLOW_REJECTED}),
    STATUS_DEAD: frozenset({STATUS_QUEUED}),  # operator redrive only
    STATUS_INCONSISTENT: frozenset({STATUS_QUEUED, STATUS_DEAD}),
    STATUS_WORKFLOW_ACCEPTED: frozenset(),
    STATUS_WORKFLOW_REJECTED: frozenset({STATUS_DEAD}),  # operator review path
    STATUS_FAILED: frozenset({STATUS_QUEUED, STATUS_DEAD, STATUS_INCONSISTENT}),
}


def check_transition(frm: str | None, to: str) -> bool:
    """Return True when ``frm -> to`` is a legal lifecycle transition."""
    if frm is None or frm not in TRANSITIONS:
        return to == STATUS_QUEUED
    return to in TRANSITIONS[frm]
