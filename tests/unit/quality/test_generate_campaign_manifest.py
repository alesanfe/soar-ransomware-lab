#!/usr/bin/env python3
"""Unit tests for scripts/reports/generate_campaign_manifest.py (DAT-001..005)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent.parent
_spec = importlib.util.spec_from_file_location(
    "generate_campaign_manifest",
    ROOT / "scripts" / "reports" / "generate_campaign_manifest.py",
)
manifest_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(manifest_mod)


class TestCampaignStartTs:
    def test_parses_campaign_timestamp(self):
        from datetime import UTC, datetime

        ts = manifest_mod._campaign_start_ts("e2e-20261130-164929-4184cb67")
        assert ts is not None
        expected = datetime(2026, 11, 30, 16, 49, 29, tzinfo=UTC).timestamp()
        assert ts == expected

    def test_manual_campaign_returns_none(self):
        assert manifest_mod._campaign_start_ts("manual-abc12345") is None
        assert manifest_mod._campaign_start_ts(None) is None


class TestIterCampaignJsons:
    def _write(self, d: Path, name: str, data: dict) -> None:
        (d / name).write_text(json.dumps(data), encoding="utf-8")

    def test_strict_campaign_membership(self, tmp_path):
        self._write(tmp_path, "TC-01_a-x.json", {"tc_id": "TC-01", "campaign_id": "camp-A"})
        self._write(tmp_path, "TC-02_b-y.json", {"tc_id": "TC-02", "campaign_id": "camp-B"})
        self._write(tmp_path, "TC-03_c-z.json", {"tc_id": "TC-03"})  # legacy, no campaign
        self._write(tmp_path, "TC-04_d-w.json", {"tc_id": "TC-04", "campaign_id": "camp-A"})
        (tmp_path / "not_a_result.json").write_text("{}", encoding="utf-8")
        (tmp_path / "TC-05_broken.json").write_text("{bad", encoding="utf-8")

        got = [p.name for p, _ in manifest_mod._iter_campaign_jsons(tmp_path, "camp-A")]
        assert got == ["TC-01_a-x.json", "TC-04_d-w.json"]

    def test_none_campaign_yields_all_parseable(self, tmp_path):
        self._write(tmp_path, "TC-01_a-x.json", {"tc_id": "TC-01", "campaign_id": "camp-A"})
        self._write(tmp_path, "TC-03_c-z.json", {"tc_id": "TC-03"})
        got = [p.name for p, _ in manifest_mod._iter_campaign_jsons(tmp_path, None)]
        assert got == ["TC-01_a-x.json", "TC-03_c-z.json"]


class TestMergeJunitUnreported:
    def test_marks_matching_row_failed(self):
        rows = [
            {
                "tc_id": "TC-18",
                "test_name": "test_both_unavailable",
                "nodeid": "TC-18/test_resilience.py::TestResilience::test_both_unavailable",
                "overall_status": "passed",
            }
        ]
        agg = {
            "test_cases": [
                {
                    "tc_id": "TC-18",
                    "junit_unreported_errors": ["test_both_unavailable"],
                }
            ]
        }
        manifest_mod._merge_junit_unreported(rows, agg)
        assert rows[0]["overall_status"] == "failed"
        assert rows[0]["junit_unreported_errors"] == ["test_both_unavailable"]

    def test_synthetic_row_when_no_artifact(self):
        rows: list[dict] = []
        agg = {
            "test_cases": [
                {"tc_id": "TC-99", "junit_unreported_errors": ["test_ghost"]}
            ]
        }
        manifest_mod._merge_junit_unreported(rows, agg)
        assert len(rows) == 1
        assert rows[0]["overall_status"] == "failed"
        assert rows[0]["pytest_failed"] is True
        assert rows[0]["artifact"] is None

    def test_parametrized_name_matches_base(self):
        rows = [
            {
                "tc_id": "TC-16",
                "test_name": "test_error_rate_by_type",
                "nodeid": None,
                "overall_status": "passed",
            }
        ]
        agg = {
            "test_cases": [
                {
                    "tc_id": "TC-16",
                    "junit_unreported_errors": ["test_error_rate_by_type[SSL]"],
                }
            ]
        }
        manifest_mod._merge_junit_unreported(rows, agg)
        assert rows[0]["overall_status"] == "failed"


class TestTotals:
    def test_aggregator_status_totals_authoritative(self):
        rows = [
            {"tc_id": "TC-01", "overall_status": "passed", "test_type": "pipeline_e2e"},
            {"tc_id": "TC-02", "overall_status": "failed", "test_type": "ui_e2e"},
        ]
        agg = {
            "status_totals": {"passed": 1, "failed": 1},
            "junit_unreported": 2,
            "total_cases": 2,
        }
        t = manifest_mod._totals(rows, agg)
        assert t["test_cases"] == 2
        assert t["tests"] == 4  # 2 artifacts + 2 junit-unreported
        assert t["failed"] == 3  # 1 artifact + 2 junit
        assert t["errors"] == 2
        assert t["by_test_type"] == {"pipeline_e2e": 1, "ui_e2e": 1}
