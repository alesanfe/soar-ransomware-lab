#!/usr/bin/env python3
"""Unit tests for scripts/reports/generate_objectives_matrix.py (TRA-001..006)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
_spec = importlib.util.spec_from_file_location(
    "generate_objectives_matrix",
    ROOT / "scripts" / "reports" / "generate_objectives_matrix.py",
)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


def _registry(*objectives: dict) -> dict:
    return {"schema_version": 1, "objectives": list(objectives)}


def _agg(test_cases: list[dict], campaign_id: str = "e2e-test") -> dict:
    return {"test_cases": test_cases, "campaign_id": campaign_id}


class TestObjectiveTcRefs:
    def test_extracts_plain_and_kpi_refs(self):
        obj = {"tests": ["TC-00 smoke", "TC-KPI-01 dashboard", "make up"]}
        assert mod._objective_tc_refs(obj) == ["TC-00", "TC-KPI-01"]

    def test_dedupes_and_sorts(self):
        obj = {"tests": ["TC-31 and TC-31 again", "TC-05", "TC-KPI-02"]}
        assert mod._objective_tc_refs(obj) == ["TC-05", "TC-31", "TC-KPI-02"]

    def test_no_tests_returns_empty(self):
        assert mod._objective_tc_refs({}) == []
        assert mod._objective_tc_refs({"tests": ["make up", "make health"]}) == []


class TestEvaluate:
    def test_closed_obj_with_passing_tc_is_verified(self):
        reg = _registry(
            {
                "id": 1,
                "title": "Obj",
                "status": "closed",
                "tests": ["TC-01"],
                "evidence": [{"path": "pytest.ini", "kind": "file"}],
            }
        )
        agg = _agg([{"tc_id": "TC-01", "all_passed": True}])
        matrix = mod.evaluate(reg, agg)
        obj = matrix["objectives"][0]
        assert obj["verified_closed"] is True
        assert obj["tc_results"] == [
            {"tc_id": "TC-01", "all_passed": True, "reports_by_status": None}
        ]
        assert matrix["problems"] == []

    def test_closed_obj_with_failing_tc_is_problem(self):
        reg = _registry(
            {
                "id": 2,
                "title": "Obj",
                "status": "closed",
                "tests": ["TC-02"],
                "evidence": [],
            }
        )
        agg = _agg([{"tc_id": "TC-02", "all_passed": False}])
        matrix = mod.evaluate(reg, agg)
        assert matrix["objectives"][0]["verified_closed"] is False
        assert any("TC-02" in p and "not all_passed" in p for p in matrix["problems"])

    def test_closed_obj_with_missing_tc_artifact_is_problem(self):
        reg = _registry(
            {
                "id": 3,
                "title": "Obj",
                "status": "closed",
                "tests": ["TC-KPI-01"],
                "evidence": [],
            }
        )
        agg = _agg([{"tc_id": "TC-01", "all_passed": True}])
        matrix = mod.evaluate(reg, agg)
        row = matrix["objectives"][0]["tc_results"][0]
        assert row["status"] == "no_artifact"
        assert any("TC-KPI-01" in p and "no campaign artifact" in p for p in matrix["problems"])

    def test_partial_obj_does_not_raise_problems(self):
        reg = _registry(
            {
                "id": 4,
                "title": "Obj",
                "status": "partial",
                "tests": ["TC-99"],
                "evidence": [{"path": "does/not/exist.xyz", "kind": "file"}],
            }
        )
        matrix = mod.evaluate(reg, _agg([]))
        assert matrix["problems"] == []
        assert matrix["objectives"][0]["missing_evidence"] == ["does/not/exist.xyz"]

    def test_status_counts(self):
        reg = _registry(
            {"id": 1, "title": "a", "status": "closed", "tests": [], "evidence": []},
            {"id": 2, "title": "b", "status": "partial", "tests": [], "evidence": []},
            {"id": 3, "title": "c", "status": "pending", "tests": [], "evidence": []},
            {"id": 4, "title": "d", "status": "not_applicable", "tests": [], "evidence": []},
        )
        matrix = mod.evaluate(reg, _agg([]))
        assert matrix["status_counts"] == {
            "closed": 1,
            "partial": 1,
            "pending": 1,
            "not_applicable": 1,
        }


class TestEvidenceStatus:
    def test_file_kind(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
        (tmp_path / "a.txt").write_text("x", encoding="utf-8")
        ok, _ = mod._evidence_status({"path": "a.txt", "kind": "file"})
        assert ok is True
        ok, detail = mod._evidence_status({"path": "missing.txt", "kind": "file"})
        assert ok is False and "missing" in detail

    def test_glob_kind(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
        (tmp_path / "TC-01_x.json").write_text("{}", encoding="utf-8")
        (tmp_path / "TC-02_y.json").write_text("{}", encoding="utf-8")
        ok, detail = mod._evidence_status({"path": "TC-*_*.json", "kind": "glob"})
        assert ok is True and "2 match" in detail

    def test_dir_kind(self, tmp_path, monkeypatch):
        monkeypatch.setattr(mod, "REPO_ROOT", tmp_path)
        d = tmp_path / "sub"
        d.mkdir()
        (d / "f.txt").write_text("x", encoding="utf-8")
        ok, detail = mod._evidence_status({"path": "sub", "kind": "dir"})
        assert ok is True and "1 file" in detail


class TestMarkdown:
    def test_marks_verified_and_problems(self):
        reg = _registry(
            {
                "id": 9,
                "title": "Verified",
                "status": "closed",
                "tests": ["TC-01"],
                "evidence": [{"path": "pytest.ini", "kind": "file"}],
            },
            {
                "id": 10,
                "title": "Broken",
                "status": "closed",
                "tests": ["TC-02"],
                "evidence": [],
            },
        )
        agg = _agg(
            [
                {"tc_id": "TC-01", "all_passed": True},
                {"tc_id": "TC-02", "all_passed": False},
            ]
        )
        matrix = mod.evaluate(reg, agg)
        md = mod._md(matrix)
        assert "# Matriz de evidencia de objetivos SMART" in md
        assert "✅" in md
        assert "## Problemas de coherencia" in md
        assert "TC-02" in md


class TestRegistryFile:
    def test_real_registry_is_valid_json_with_20_objectives(self):
        data = json.loads(mod.REGISTRY.read_text(encoding="utf-8"))
        assert str(data["schema_version"]) == "1.0"
        assert len(data["objectives"]) == 20
        ids = [o["id"] for o in data["objectives"]]
        assert ids == list(range(1, 21))
