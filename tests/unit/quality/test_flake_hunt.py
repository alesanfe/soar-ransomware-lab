#!/usr/bin/env python3
"""Unit tests for scripts/perf/flake_hunt.py (REPOD-005)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent.parent
_spec = importlib.util.spec_from_file_location(
    "flake_hunt", ROOT / "scripts" / "perf" / "flake_hunt.py"
)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)

_JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" tests="3">
<testcase classname="TC-01.mod" name="test_a" time="0.1"/>
<testcase classname="TC-01.mod" name="test_b" time="0.2"><failure message="boom">trace</failure></testcase>
<testcase classname="TC-01.mod" name="test_c" time="0.1"><skipped message="n/a"/></testcase>
</testsuite></testsuites>
"""


class TestParseJunit:
    def test_verdicts(self, tmp_path):
        p = tmp_path / "junit.xml"
        p.write_text(_JUNIT, encoding="utf-8")
        v = mod._parse_junit(p)
        assert v["TC-01.mod::test_a"] == "passed"
        assert v["TC-01.mod::test_b"] == "failed"
        assert v["TC-01.mod::test_c"] == "skipped"

    def test_error_tag(self, tmp_path):
        p = tmp_path / "junit.xml"
        p.write_text(
            '<testsuite><testcase classname="c" name="n"><error message="e"/></testcase></testsuite>',
            encoding="utf-8",
        )
        assert mod._parse_junit(p)["c::n"] == "error"

    def test_broken_xml_returns_empty(self, tmp_path):
        p = tmp_path / "junit.xml"
        p.write_text("{not xml", encoding="utf-8")
        assert mod._parse_junit(p) == {}


class TestAnalyze:
    def test_flake_detection(self):
        runs = [
            {"run": 0, "verdicts": {"t1": "passed", "t2": "failed"}, "randomly_seed": 11},
            {"run": 1, "verdicts": {"t1": "failed", "t2": "failed"}, "randomly_seed": 22},
        ]
        a = mod._analyze(runs)
        assert len(a["flakes"]) == 1
        assert a["flakes"][0]["test"] == "t1"
        assert a["flakes"][0]["seeds"] == [11, 22]
        assert a["consistently_failed"] == ["t2"]

    def test_stable_suite_has_no_flakes(self):
        runs = [
            {"run": i, "verdicts": {"t1": "passed", "t2": "passed"}, "randomly_seed": i}
            for i in range(3)
        ]
        a = mod._analyze(runs)
        assert a["flakes"] == []
        assert a["tests_seen"] == 2

    def test_absent_in_one_run_is_flake(self):
        runs = [
            {"run": 0, "verdicts": {"t1": "passed"}},
            {"run": 1, "verdicts": {}},
        ]
        a = mod._analyze(runs)
        assert any(f["test"] == "t1" for f in a["flakes"])
