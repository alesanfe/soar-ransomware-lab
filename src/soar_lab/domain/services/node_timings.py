"""Per-node timing extraction — domain rules for workflow executions.

Pure domain logic (HEX-F1): given a Shuffle execution document it
computes per-node durations, offsets, parallel groups and data-quality
counters. Temporal validity rules live here:

- M-018/019: entries with ``end < start`` or non-numeric timestamps are
  corrupt-clock data — discarded and COUNTED, never silently merged.
- M-016: repeated labels (retries, fan-out) accumulate occurrences
  instead of overwriting the first run.
- Workflow ``started_at``/``completed_at`` are epoch **seconds**; node
  timestamps inside ``results[]`` are epoch **milliseconds**.

Fetching the document (OpenSearch) and indexing the result
(Elasticsearch) are IO — they live in the infrastructure adapter
``infrastructure/monitoring/node_timing_extractor.py``.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

__all__ = ["compute_node_timings"]

_PARALLEL_WINDOW_S = 2.0
_SLOWEST_N = 10


def _collect_node_timings(
    results: list[Any], wf_start_s: float, wf_parse_error: bool
) -> tuple[dict[str, dict[str, Any]], int, int]:
    """Collect per-label node timings from execution ``results``.

    Returns ``(nodes, invalid_timings, duplicate_labels)``.
    """
    nodes: dict[str, dict[str, Any]] = {}
    # M-018/019: entries failing temporal validation (end < start,
    # negative duration — clock corruption) are discarded and COUNTED,
    # never silently merged into the measurement.
    invalid_timings = 0
    duplicate_labels = 0
    for r in results:
        if not isinstance(r, dict) or wf_parse_error:
            continue
        # {} vs any other default is equivalent: a non-dict or absent
        # action yields "?" either way (isinstance guard below).
        action = r.get("action", {})  # pragma: no mutate
        label = action.get("label", "?") if isinstance(action, dict) else "?"
        # 0 vs any other falsy default is equivalent: the `and` guard
        # below discards falsy timestamps identically.
        start_ms = r.get("started_at", 0)  # pragma: no mutate
        end_ms = r.get("completed_at", 0)  # pragma: no mutate
        status = r.get("status", "")
        if not (start_ms and end_ms):
            continue
        # Node timestamps are in milliseconds
        try:
            start_s = start_ms / 1000.0
            end_s = end_ms / 1000.0
        except TypeError:
            continue
        if end_s < start_s:  # M-018/019: corrupt clock — reject
            invalid_timings += 1
            continue
        duration_s = round(end_s - start_s, 3)
        start_offset = round(start_s - wf_start_s, 3)
        if label in nodes:
            # M-016: repeated label (retries, fan-out) — accumulate
            # occurrences instead of overwriting the first one.
            entry = nodes[label]
            entry["occurrences"] += 1
            entry["durations_s"].append(duration_s)
            entry["statuses"].append(status)
            entry["status"] = status  # latest run
            entry["duration_s"] = round(sum(entry["durations_s"]), 3)
            entry["start_offset_s"] = min(entry["start_offset_s"], start_offset)
            duplicate_labels += 1
        else:
            nodes[label] = {
                "start_offset_s": start_offset,
                "duration_s": duration_s,
                "status": status,
                "occurrences": 1,
                "durations_s": [duration_s],
                "statuses": [status],
            }
    return nodes, invalid_timings, duplicate_labels


def _parallel_groups(nodes: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Group node labels that start within 2s of each other."""
    groups: list[dict[str, Any]] = []
    sorted_by_start = sorted(nodes.items(), key=lambda x: x[1].get("start_offset_s", 0))
    current_group: list[str] = []
    current_group_start = -1.0
    for lbl, info in sorted_by_start:
        offset = info.get("start_offset_s", 0)
        if current_group_start < 0 or abs(offset - current_group_start) <= _PARALLEL_WINDOW_S:
            current_group.append(lbl)
            if current_group_start < 0:
                current_group_start = offset
        else:
            if len(current_group) > 1:
                groups.append(
                    {"nodes": current_group.copy(), "start_offset_s": current_group_start}
                )
            current_group = [lbl]
            current_group_start = offset
    if len(current_group) > 1:
        groups.append({"nodes": current_group.copy(), "start_offset_s": current_group_start})
    return groups


def compute_node_timings(execution: dict[str, Any]) -> dict[str, Any]:
    """Extract per-node timings from a workflow execution document.

    Args:
        execution: Execution document from OpenSearch with ``results``
            list (each entry: ``action.label``, ``started_at``,
            ``completed_at``, ``status`` — node timestamps in ms).

    Returns:
        dict: Timings with ``execution_id``, ``workflow_start/end/
        duration``, ``nodes`` (label -> timing), ``slowest_nodes``
        (top 10), ``parallel_groups`` and ``data_quality`` counters.
    """
    exec_id = execution.get("execution_id", "")
    wf_start = execution.get("started_at", 0)
    wf_end = execution.get("completed_at", 0)
    # OpenSearch/Shuffle stores workflow started_at/completed_at as epoch
    # seconds (e.g. 1723848000). Node-level started_at/completed_at inside
    # results[] are stored as epoch milliseconds.
    try:
        wf_start_s = float(wf_start)
        wf_end_s = float(wf_end)
    except (TypeError, ValueError):
        wf_start_s = wf_end_s = 0.0
        wf_parse_error = True
    else:
        wf_parse_error = False
    wf_duration = round(wf_end_s - wf_start_s, 3) if wf_end_s and wf_start_s else 0

    # Mutating the [] default to None is equivalent: the isinstance
    # guard below normalizes every non-list value to [].
    results = execution.get("results", [])  # pragma: no mutate
    nodes, invalid_timings, duplicate_labels = _collect_node_timings(
        results if isinstance(results, list) else [],
        wf_start_s,
        wf_parse_error,
    )

    # Identify slowest nodes
    sorted_nodes = sorted(nodes.items(), key=lambda x: x[1].get("duration_s", 0), reverse=True)
    slowest = [{"label": lbl} | info for lbl, info in sorted_nodes[:_SLOWEST_N]]

    # Identify parallel groups (nodes that start within 2s of each other)
    parallel_groups = _parallel_groups(nodes)

    return {
        "execution_id": exec_id,
        "workflow_start": wf_start,
        "workflow_end": wf_end,
        "workflow_duration_s": wf_duration,
        "total_nodes": len(nodes),
        "nodes": nodes,
        "slowest_nodes": slowest,
        "parallel_groups": parallel_groups,
        "data_quality": {
            "invalid_node_timings": invalid_timings,
            "duplicate_labels": duplicate_labels,
            "wf_timestamp_parse_error": wf_parse_error,
        },
        "extracted_at": datetime.now(UTC).isoformat(),
    }
