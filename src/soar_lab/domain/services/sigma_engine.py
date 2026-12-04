"""Sigma detection engine — the matching semantics of the bounded
sigma-lite subset (F5, HEX-F1).

This is pure domain logic: given a *parsed* rule mapping and an alert
dict it answers "does the alert satisfy the rule?". It knows nothing
about YAML files, directories or the API surface — loading lives in the
application layer (``use_cases/sigma_eval.py``), which is also where
filesystem IO belongs.

Supported subset (honest bounds, fails loudly outside it):

- ``detection.<name>`` maps: ``field: value`` or ``field: [v1, v2]``
  (list = OR), with ``|contains``/``|startswith``/``|endswith``/``|re``
  /``|all``/``|gt``/``|gte``/``|lt``/``|lte`` modifiers.
- ``condition``: a single selection name, ``X and Y``, ``X or Y``, or
  ``1 of <prefix>*``.
- ``detection.keywords``: plain strings matched (OR) against the alert
  JSON — Sigma keyword-search equivalent.
"""

from __future__ import annotations

import json
import re
from contextlib import suppress
from typing import Any

__all__ = [
    "SigmaRule",
    "SigmaUnsupportedError",
    "check_supported_mods",
    "evaluate_rule",
]

_FIELD_RE = re.compile(r"^(?P<field>[\w.\[\]]+)(?P<mods>(\|\w+)*)$")

# Field modifiers the evaluator honours — anything else must fail loudly
# at load time instead of silently degrading to equality.
_SUPPORTED_MODS = frozenset(
    {"contains", "startswith", "endswith", "re", "all", "gt", "gte", "lt", "lte"}
)


class SigmaUnsupportedError(ValueError):
    """Rule uses a Sigma feature outside the supported subset."""


class SigmaRule(dict):
    """One loaded Sigma rule (raw YAML mapping + helpers)."""

    @property
    def title(self) -> str:
        return str(self.get("title") or "untitled")

    @property
    def level(self) -> str:
        return str(self.get("level") or "informational")


def check_supported_mods(rule_name: str, detection: dict[str, Any]) -> None:
    """Raise ``SigmaUnsupportedError`` when a detection field uses a
    modifier the evaluator does not implement."""
    for sel_name, spec in detection.items():
        if sel_name == "condition" or not isinstance(spec, dict):
            continue
        for key in spec:
            m = _FIELD_RE.match(str(key))
            mods = set(m.group("mods").strip("|").split("|")) if m and m.group("mods") else set()
            unknown = mods - _SUPPORTED_MODS
            if unknown:
                raise SigmaUnsupportedError(
                    f"{rule_name}: selection {sel_name!r} uses unsupported "
                    f"modifier(s) {sorted(unknown)}"
                )


def _get_field(alert: dict[str, Any], dotted: str) -> Any:
    """Resolve ``a.b.c`` against the alert (root then ``data``)."""
    for root in (alert, alert.get("data") if isinstance(alert.get("data"), dict) else {}):
        node: Any = root
        for part in dotted.split("."):
            if not isinstance(node, dict):
                node = None
                break
            node = node.get(part)
        if node is not None:
            return node
    return None


def _match_value(actual: Any, expected: Any, mods: list[str]) -> bool:
    if isinstance(expected, list):
        # List = OR over candidates (|all flips it to AND) — modifiers
        # are preserved so `field|contains: [a, b]` means "contains any".
        if "all" in mods:
            return all(_match_value(actual, e, mods) for e in expected)
        return any(_match_value(actual, e, mods) for e in expected)
    if isinstance(actual, (list, tuple)):
        # Alert field is a list (e.g. mitre_techniques): match when ANY
        # element satisfies the scalar comparison.
        return any(_match_value(a, expected, mods) for a in actual)
    return _match_scalar(actual, expected, mods)


def _match_scalar(actual: Any, expected: Any, mods: list[str]) -> bool:
    if "re" in mods:
        return isinstance(actual, str) and re.search(str(expected), actual) is not None
    if any(m in mods for m in ("gt", "gte", "lt", "lte")):
        with suppress(TypeError, ValueError):
            a, e = float(actual), float(expected)
            if "gt" in mods:
                return a > e
            if "gte" in mods:
                return a >= e
            if "lt" in mods:
                return a < e
            return a <= e
        return False
    if "contains" in mods:
        return str(expected).lower() in str(actual).lower()
    if "startswith" in mods:
        return str(actual).lower().startswith(str(expected).lower())
    if "endswith" in mods:
        return str(actual).lower().endswith(str(expected).lower())
    if isinstance(actual, (int, float)) and not isinstance(expected, bool):
        with suppress((TypeError, ValueError)):
            return actual == float(expected)
    return str(actual) == str(expected)


def _eval_condition(
    condition: str,
    selections: dict[str, dict],
    keywords: Any,
    alert: dict[str, Any],
    rule: SigmaRule,
) -> bool:
    if condition in selections:
        return _eval_selection(selections[condition], alert)
    if condition == "keywords":
        return _eval_keywords(keywords, alert)

    m = re.fullmatch(r"1 of ([\w*]+)", condition)
    if m:
        prefix = m.group(1).rstrip("*")
        hits = [
            _eval_selection(spec, alert)
            for name, spec in selections.items()
            if name.startswith(prefix)
        ]
        if not hits:
            raise SigmaUnsupportedError(
                f"{rule.title}: condition '{condition}' matches no selection"
            )
        return any(hits)

    for op in (" and ", " or "):
        if op in condition:
            parts = [p.strip() for p in condition.split(op)]
            results = [
                _eval_condition(part, selections, keywords, alert, rule) for part in parts
            ]
            return all(results) if op == " and " else any(results)

    raise SigmaUnsupportedError(f"{rule.title}: unsupported condition '{condition}'")


def _eval_selection(spec: dict, alert: dict[str, Any]) -> bool:
    for raw_field, expected in spec.items():
        m = _FIELD_RE.match(str(raw_field))
        if not m:
            raise SigmaUnsupportedError(f"bad field expression: {raw_field}")
        field = m.group("field")
        mods = [x for x in m.group("mods").split("|") if x]
        actual = _get_field(alert, field)
        if actual is None:
            return False
        if not _match_value(actual, expected, mods):
            return False
    return True


def _eval_keywords(keywords: Any, alert: dict[str, Any]) -> bool:
    if not keywords:
        return False
    blob = json.dumps(alert, default=str).lower()
    words = keywords if isinstance(keywords, list) else [keywords]
    return any(str(w).lower() in blob for w in words)


def evaluate_rule(rule: SigmaRule, alert: dict[str, Any]) -> bool:
    """Return True when the alert satisfies the rule's condition."""
    detection = rule.get("detection") or {}
    condition = str(detection.get("condition") or "").strip()
    if not condition:
        raise SigmaUnsupportedError(f"{rule.title}: missing condition")

    selections = {
        name: spec
        for name, spec in detection.items()
        if name != "condition" and isinstance(spec, dict)
    }
    keywords = detection.get("keywords")

    return _eval_condition(condition, selections, keywords, alert, rule)
