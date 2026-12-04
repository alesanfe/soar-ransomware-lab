"""ATT&CK coverage domain rules — tag extraction and hit counting.

Pure domain logic (HEX-F1): knows which alert fields carry MITRE
technique/tactic tags and how to count coverage and response over a
corpus. Knows nothing about repositories, HTTP payloads or the
Navigator export format — the application use case owns orchestration
and output shaping.
"""

from collections import Counter
from collections.abc import Iterable
from typing import Any

__all__ = [
    "TACTIC_KEYS",
    "TECHNIQUE_KEYS",
    "accumulate_response",
    "count_coverage",
    "extract_tags",
]

TECHNIQUE_KEYS = ("mitre_techniques", "techniques")
TACTIC_KEYS = ("mitre_tactics", "tactics")


def _flatten(values: Any) -> list[str]:
    """Normalise a technique/tactic field to a flat list of strings."""
    if not values:
        return []
    if isinstance(values, str):
        return [values]
    if isinstance(values, Iterable):
        return [v for v in values if isinstance(v, str)]
    return []


def extract_tags(alert: dict[str, Any], keys: tuple[str, ...]) -> list[str]:
    """Pull a tag list from the alert root or its nested ``data`` payload."""
    for key in keys:
        found = _flatten(alert.get(key))
        if found:
            return found
    data = alert.get("data")
    if isinstance(data, dict):
        for key in keys:
            found = _flatten(data.get(key))
            if found:
                return found
    return []


def count_coverage(
    alerts: Iterable[dict[str, Any]],
) -> tuple[Counter[str], Counter[str], int, int]:
    """Count technique/tactic hits over a corpus.

    Returns:
        ``(techniques, tactics, alerts_with_techniques, total_alerts)``.
    """
    techniques: Counter[str] = Counter()
    tactics: Counter[str] = Counter()
    with_techniques = 0
    total = 0

    for alert in alerts:
        total += 1
        if not isinstance(alert, dict):
            continue
        alert_techniques = extract_tags(alert, TECHNIQUE_KEYS)
        if alert_techniques:
            with_techniques += 1
        techniques.update(alert_techniques)
        tactics.update(extract_tags(alert, TACTIC_KEYS))

    return techniques, tactics, with_techniques, total


def accumulate_response(
    alerts: Iterable[dict[str, Any]], responded_set: set[str]
) -> tuple[dict[str, dict[str, int]], int, int]:
    """Count alerts/responded per technique over the corpus.

    Returns:
        ``(per_technique, tagged_alerts, responded_alerts)`` where
        ``per_technique`` maps ``{tid: {"alerts": n, "responded": n}}``.
    """
    per_technique: dict[str, dict[str, int]] = {}
    responded_alerts = 0
    tagged_alerts = 0
    for alert in alerts:
        if not isinstance(alert, dict):
            continue
        techniques = extract_tags(alert, TECHNIQUE_KEYS)
        if not techniques:
            continue
        tagged_alerts += 1
        is_responded = str(alert.get("status") or "").lower() in responded_set  # pragma: no mutate
        if is_responded:
            responded_alerts += 1
        for tid in techniques:
            stats = per_technique.setdefault(tid, {"alerts": 0, "responded": 0})
            stats["alerts"] += 1
            if is_responded:
                stats["responded"] += 1
    return per_technique, tagged_alerts, responded_alerts
