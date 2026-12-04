"""Sigma detection evaluation — bounded sigma-lite subset (F5).

pySigma + its ES backend is a heavy dependency for the lab; this module
implements the detection-relevant subset of the Sigma spec honestly.

HEX-F1: the matching semantics are domain logic — they live in
``soar_lab.domain.services.sigma_engine``. This use case owns the
boundary: loading ``*.yml`` rule files (filesystem + YAML = IO) and
aggregating the per-alert evaluation into the scan report.

- ``detection.<name>`` maps: ``field: value`` or ``field: [v1, v2]``
  (list = OR), with ``|contains``/``|startswith``/``|endswith``/``|re``
  /``|all``/``|gt``/``|gte``/``|lt``/``|lte`` modifiers.
- ``condition``: a single selection name, ``X and Y``, ``X or Y``, or
  ``1 of <prefix>*`` — the patterns real detection rules use most.
- ``detection.keywords``: plain strings matched (OR) against the alert
  JSON — Sigma keyword-search equivalent.
- Non-detection fields (``logsource``, ``level``, ``status``,
  ``falsepositives``) are carried as metadata only.

Anything outside that subset fails loudly at load time rather than
silently mis-evaluating — a partial match is worse than a clear error.
"""

from collections.abc import Iterable
from pathlib import Path
from typing import Any

import yaml

from soar_lab.domain.services.sigma_engine import (
    SigmaRule,
    SigmaUnsupportedError,
    evaluate_rule,
)
from soar_lab.domain.services.sigma_engine import (
    check_supported_mods as _check_supported_mods,
)

__all__ = [
    "SigmaRule",
    "SigmaUnsupportedError",
    "SigmaEvalUseCase",
    "_check_supported_mods",
]


class SigmaEvalUseCase:
    """Load Sigma rules and evaluate them against stored alerts."""

    def __init__(self, rules: Iterable[SigmaRule] | None = None) -> None:
        self._rules = list(rules or [])

    @staticmethod
    def load_rules(rules_dir: str | Path) -> list[SigmaRule]:
        """Load every ``*.yml``/``*.yaml`` under ``rules_dir``.

        Raises:
            SigmaUnsupportedError: when a rule needs an unsupported
                feature (correlations, aggregations, wildcards outside
                ``1 of <prefix>*``).
        """
        rules: list[SigmaRule] = []
        path = Path(rules_dir)
        if not path.is_dir():
            return rules
        for file in sorted(path.glob("*.y*ml")):
            data = yaml.safe_load(file.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or "detection" not in data:
                continue
            _check_supported_mods(file.name, data["detection"])
            rule = SigmaRule(data)
            rule["_source_file"] = file.name
            rules.append(rule)
        return rules

    @property
    def rules(self) -> list[SigmaRule]:
        return self._rules

    def evaluate(self, rule: SigmaRule, alert: dict[str, Any]) -> bool:
        """Return True when the alert satisfies the rule's condition."""
        return evaluate_rule(rule, alert)

    def scan(self, alerts: Iterable[dict[str, Any]], limit: int = 5000) -> dict[str, Any]:
        """Evaluate all loaded rules over the corpus.

        Returns per-rule ``{title, level, matches, match_rate}`` plus
        corpus totals — the lab's configurable-detection coverage.
        """
        corpus = [a for a in alerts if isinstance(a, dict)][: max(0, limit)]
        results: list[dict[str, Any]] = []
        for rule in self._rules:
            try:
                matches = sum(1 for a in corpus if self.evaluate(rule, a))
                error = None
            except SigmaUnsupportedError as e:
                matches, error = 0, str(e)
            results.append(
                {
                    "rule": rule.title,
                    "file": rule.get("_source_file"),
                    "level": rule.level,
                    "matches": matches,
                    "match_rate": round(100.0 * matches / len(corpus), 2) if corpus else 0.0,
                    "error": error,
                }
            )
        return {
            "rules_loaded": len(self._rules),
            "alerts_scanned": len(corpus),
            "results": results,
        }
