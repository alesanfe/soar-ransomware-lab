#!/usr/bin/env python3
"""Unit tests for scripts/quality/mutation_audit.py (ÉPICA 8 / MUT)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent.parent
_spec = importlib.util.spec_from_file_location(
    "mutation_audit", ROOT / "scripts" / "quality" / "mutation_audit.py"
)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


class TestModuleOf:
    def test_function_mutant(self):
        assert (
            mod._module_of("soar_lab.domain.services.stix_export.x_build_bundle__mutmut_3")
            == "soar_lab.domain.services.stix_export"
        )

    def test_class_method_mutant(self):
        assert (
            mod._module_of("soar_lab.domain.statistics.x__betacf__mutmut_2")
            == "soar_lab.domain.statistics"
        )

    def test_plain_module(self):
        assert mod._module_of("soar_lab.domain.models") == "soar_lab.domain.models"


class TestParseResultsTxt:
    def test_timeouts_only(self, tmp_path):
        f = tmp_path / "results.txt"
        f.write_text(
            "    mod.a.x_fn__mutmut_1: timeout\n"
            "    mod.b.x_fn__mutmut_2: timeout\n"
            "not a mutant line\n",
            encoding="utf-8",
        )
        assert mod.parse_results_txt(f) == {"mod.a.x_fn__mutmut_1", "mod.b.x_fn__mutmut_2"}

    def test_missing_file(self, tmp_path):
        assert mod.parse_results_txt(tmp_path / "nope.txt") == set()


class TestParseSurvivedDiffs:
    def test_extracts_diffs(self, tmp_path):
        f = tmp_path / "survived_partial.txt"
        f.write_text(
            "# mod.a.x_fn__mutmut_1: survived\n"
            "--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n-a\n+b\n"
            "# mod.b.x_fn__mutmut_2: survived\n"
            "--- a/y.py\n+++ b/y.py\n@@ -1 +1 @@\n-c\n+d\n",
            encoding="utf-8",
        )
        diffs = mod.parse_survived_diffs(f)
        assert set(diffs) == {"mod.a.x_fn__mutmut_1", "mod.b.x_fn__mutmut_2"}
        assert "@@ -1 +1 @@" in diffs["mod.a.x_fn__mutmut_1"]


class TestReconcile:
    def _results(self, survived):
        return {
            "summary": {"killed": 100, "survived": len(survived)},
            "survived_keys": survived,
            "modules": {},
        }

    def test_instability_detected(self):
        rec = mod.reconcile(
            self._results(["m.a", "m.b", "m.c"]),
            {"m.a"},  # m.a moved survived -> timeout
            {"tally": {"killed": 90, "timeout": 10}},
        )
        assert rec["survived_resolved_as_timeout"] == 1
        assert rec["survived_resolved_as_killed_or_unaccounted"] == 2
        assert any("verdict instability" in n for n in rec["notes"])

    def test_no_summary(self):
        rec = mod.reconcile(self._results([]), set(), None)
        assert rec["final_tally"] == {}


class TestPerModuleScores:
    def test_from_summary(self):
        summary = {
            "per_file": {
                "soar_lab/domain/foo.py": {"killed": 8, "timeout": 2},
                "soar_lab/domain/bar.py": {"killed": 5},
            }
        }
        rows = mod.per_module_scores(summary, {"modules": {}})
        assert len(rows) == 2
        foo = next(r for r in rows if r["module"].endswith("foo.py"))
        assert foo["total"] == 10
        assert foo["score_detected"] == 100.0
        assert foo["score_killed_only"] == 80.0
        assert foo["timeout_rate"] == 20.0

    def test_fallback_to_function_aggregates(self):
        results = {
            "modules": {
                "soar_lab.domain.foo.x_fn__mutmut_1": {"killed": 3, "survived": 1},
                "soar_lab.domain.foo.x_fn__mutmut_2": {"killed": 2},
            }
        }
        rows = mod.per_module_scores(None, results)
        assert len(rows) == 1
        assert rows[0]["module"] == "soar_lab.domain.foo"
        assert rows[0]["total"] == 6
        assert rows[0]["survived"] == 1


class TestManualSample:
    def test_stratified_and_deterministic(self):
        survived = [f"m.a{i}" for i in range(20)]
        timeouts = {f"m.a{i}" for i in range(10)} | {f"m.b{i}" for i in range(30)}
        diffs = {}
        s1 = mod.manual_sample(survived, timeouts, diffs, 10, seed=42)
        s2 = mod.manual_sample(survived, timeouts, diffs, 10, seed=42)
        assert s1 == s2
        assert len(s1) == 10
        unstable = [s for s in s1 if s["initial_verdict"] == "survived"]
        assert len(unstable) == 5  # half the sample

    def test_empty_inputs(self):
        assert mod.manual_sample([], set(), {}, 10, 1) == []


class TestAuditIntegration:
    def test_audit_runs_on_real_artifacts(self):
        a = mod.audit(sample=5, seed=1)
        assert a["totals"]["mutants"] > 0
        assert a["totals"]["score_detected_pct"] is not None
        assert a["per_module"]
        assert a["per_package"]
        assert len(a["manual_sample"]) <= 5
        md = mod.render_markdown(a)
        assert "Auditoría" in md
        assert "Muestreo manual" in md
