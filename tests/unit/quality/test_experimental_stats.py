#!/usr/bin/env python3
"""Unit tests for soar_lab.domain.experimental_stats (ÉPICA 5 / EXP)."""

from __future__ import annotations

import importlib.util
import json
import statistics
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(ROOT / "src"))

from soar_lab.domain import experimental_stats as es  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "kpi_experiment_analysis",
    ROOT / "scripts" / "reports" / "kpi_experiment_analysis.py",
)
kpi_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(kpi_mod)


class TestCleanValues:
    def test_filters_invalid(self):
        assert es.clean_values([1, 2.5, 0, -3, 3600, 4000, None, "x", float("nan")]) == [
            1.0,
            2.5,
        ]

    def test_empty(self):
        assert es.clean_values([]) == []
        assert es.clean_values([None, "bad"]) == []


class TestFullDistribution:
    def test_known_sample(self):
        d = es.full_distribution([1, 2, 3, 4, 5])
        assert d["n"] == 5
        assert d["mean"] == 3.0
        assert d["median"] == 3.0
        assert d["min"] == 1.0
        assert d["max"] == 5.0
        assert d["std"] == pytest.approx(statistics.stdev([1, 2, 3, 4, 5]), abs=1e-3)
        assert d["iqr"] is not None and d["iqr"] > 0
        assert d["histogram"]["bin_count"] >= 5
        assert sum(d["histogram"]["counts"]) == 5

    def test_empty_shape(self):
        d = es.full_distribution([])
        assert d["n"] == 0
        assert d["mean"] is None
        assert d["histogram"] is None

    def test_constant_sample(self):
        d = es.full_distribution([7.0] * 10)
        assert d["std"] == 0.0
        assert d["skewness"] is None
        assert d["kurtosis"] is None
        assert d["histogram"]["bin_count"] == 1

    def test_outliers_counted(self):
        d = es.full_distribution([10.0] * 20 + [1000.0])
        assert d["outliers_tukey"] >= 1


class TestBootstrapCi:
    def test_deterministic(self):
        vals = [float(i) for i in range(1, 101)]
        a = es.bootstrap_ci(vals, "mean", n_boot=500, seed=42)
        b = es.bootstrap_ci(vals, "mean", n_boot=500, seed=42)
        assert a == b
        assert a["ci_low"] < a["estimate"] < a["ci_high"]

    def test_different_seed_may_differ(self):
        vals = [float(i) for i in range(1, 101)]
        a = es.bootstrap_ci(vals, "mean", n_boot=500, seed=1)
        b = es.bootstrap_ci(vals, "mean", n_boot=500, seed=2)
        # CIs should be close but not necessarily identical
        assert abs(a["estimate"] - b["estimate"]) < 1e-9

    def test_statistics(self):
        vals = [1.0, 2.0, 3.0, 4.0, 5.0]
        for stat in ("mean", "median", "p90"):
            ci = es.bootstrap_ci(vals, stat, n_boot=200, seed=1)
            assert ci["estimate"] is not None
            assert ci["method"] == "percentile"

    def test_empty_and_single(self):
        empty = es.bootstrap_ci([], "mean")
        assert empty["estimate"] is None
        single = es.bootstrap_ci([5.0], "mean", n_boot=100)
        assert single["ci_low"] == single["estimate"] == 5.0

    def test_bad_statistic_raises(self):
        with pytest.raises(ValueError):
            es.bootstrap_ci([1.0, 2.0], "bogus")


class TestImprovementVsBaseline:
    def test_fast_pipeline_large_improvement(self):
        r = es.improvement_vs_baseline([10.0] * 50, 3600.0, n_boot=500, seed=1)
        assert r["improvement"] == pytest.approx((3600 - 10) / 3600, abs=1e-3)
        assert r["speedup_x"] == pytest.approx(360.0, abs=1.0)
        assert r["improvement_ci_low"] <= r["improvement"] <= r["improvement_ci_high"]

    def test_slow_pipeline_small_improvement(self):
        r = es.improvement_vs_baseline([3000.0] * 50, 3600.0, n_boot=500, seed=1)
        assert 0 < r["improvement"] < 0.2

    def test_empty(self):
        r = es.improvement_vs_baseline([], 3600.0)
        assert r["improvement"] is None
        assert r["n"] == 0

    def test_worse_than_baseline(self):
        r = es.improvement_vs_baseline([4000.0] * 50, 3600.0, n_boot=200, seed=1)
        # clean_values drops >=3600, so all get filtered -> empty
        assert r["n"] == 0


class TestKpiAnalysisScript:
    def _docs(self):
        return [
            {
                "alert_id": f"a{i}",
                "alert_type": "ransomware" if i % 2 else "benign",
                "severity": i % 3 + 1,
                "decision": "contain" if i % 2 else "observe",
                "verdict": "malicious" if i % 2 else "benign",
                "success": True,
                "containment_executed": bool(i % 2),
                "mttr_seconds": 5.0 + (i % 20),
                "reception_time_s": 1.0,
                "analysis_time_s": 2.0,
                "case_creation_time_s": 1.5,
                "containment_time_s": 3.0,
            }
            for i in range(60)
        ]

    def test_analyze_end_to_end(self):
        result = kpi_mod.analyze(self._docs(), n_boot=200, seed=7)
        assert result["meta"]["docs_with_mttr"] == 60
        assert result["mttr_overall"]["distribution"]["n"] == 60
        assert result["mttr_overall"]["ci_mean"]["estimate"] is not None
        assert result["baseline_comparison"]["primary"]["improvement"] is not None
        assert "severity" in str(result["by_severity"].keys()).lower() or result[
            "by_severity"
        ]
        assert result["sensitivity"], "sensitivity section empty"
        assert result["success_rates"]["overall"]["n"] == 60

    def test_analyze_empty_docs(self):
        result = kpi_mod.analyze([], n_boot=100, seed=1)
        assert result["meta"]["total_docs"] == 0
        assert result["mttr_overall"]["distribution"]["n"] == 0
        assert result["baseline_comparison"]["primary"]["improvement"] is None

    def test_render_markdown_smoke(self):
        result = kpi_mod.analyze(self._docs(), n_boot=100, seed=3)
        md = kpi_mod.render_markdown(result)
        assert "MTTR" in md
        assert "Metodología" in md
        assert "bootstrap" in md.lower()

    def test_input_json_roundtrip(self, tmp_path):
        dump = tmp_path / "dump.json"
        dump.write_text(json.dumps(self._docs()), encoding="utf-8")
        docs = kpi_mod.fetch_metrics_docs(str(dump))
        assert len(docs) == 60
        result = kpi_mod.analyze(docs, n_boot=100, seed=5)
        assert result["meta"]["docs_with_mttr"] == 60
