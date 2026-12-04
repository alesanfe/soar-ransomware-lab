#!/usr/bin/env python3
"""Unit tests for scripts/reports/generate_e2e_report.py.

BUG-029: ``mttd_median`` used ``sorted(v)[len(v)//2]`` — the upper-middle
element — instead of the true median (mean of the two central values for
even-length samples), silently overstating MTTD.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent.parent.parent
_spec = importlib.util.spec_from_file_location(
    "generate_e2e_report", ROOT / "scripts" / "reports" / "generate_e2e_report.py"
)
report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(report)


def _mttd_payload(diffs: list[float]) -> dict:
    """soar-alerts hits producing the given MTTD diffs (seconds)."""
    hits = []
    for i, diff in enumerate(diffs):
        ts = f"2024-01-01T00:{i:02d}:00"
        dt = f"2024-01-01T00:{i:02d}:{int(diff):02d}"
        hits.append({"_source": {"detection_time": dt, "timestamp": ts}})
    return {"hits": {"hits": hits}}


class TestMttdMedian:
    def test_even_sample_uses_true_median(self):
        """[10,20,30,40] -> real median 25.0, not upper element 30."""

        def fake_es_post(index, body):
            if index == "soar-alerts" and "detection_time" in str(body):
                return _mttd_payload([10, 20, 30, 40])
            return {}

        with patch.object(report, "_es_post", side_effect=fake_es_post):
            result = report.fetch_security_metrics()
        assert result["mttd_median"] == 25.0

    def test_odd_sample_unaffected(self):
        def fake_es_post(index, body):
            if index == "soar-alerts" and "detection_time" in str(body):
                return _mttd_payload([10, 20, 30])
            return {}

        with patch.object(report, "_es_post", side_effect=fake_es_post):
            result = report.fetch_security_metrics()
        assert result["mttd_median"] == 20


# ---------------------------------------------------------------------------
# REP-004/REP-005: fetch_test_results — status model, campaign filter, warnings
# ---------------------------------------------------------------------------


def _write_result(directory: Path, name: str, data: dict, mtime: float | None = None) -> Path:
    path = directory / name
    path.write_text(__import__("json").dumps(data), encoding="utf-8")
    if mtime is not None:
        import os

        os.utime(path, (mtime, mtime))
    return path


def _v11_result(
    test_name: str = "test_x",
    *,
    overall: str = "passed",
    test_status: str = "PASSED",
    evidence_status: str = "complete",
    test_type: str = "pipeline_e2e",
    campaign_id: str | None = "camp-A",
    tc_id: str = "TC-99",
    pytest_failed: bool = False,
    nodeid: str | None = None,
    passed: int = 3,
    failed: int = 0,
    total: int = 3,
    elapsed: float = 1.0,
) -> dict:
    return {
        "schema_version": "1.1",
        "tc_id": tc_id,
        "test_name": test_name,
        "nodeid": nodeid,
        "correlation_id": f"e2e-{test_name}-abc123",
        "campaign_id": campaign_id,
        "test_type": test_type,
        "test_status": test_status,
        "evidence_status": evidence_status,
        "overall_status": overall,
        "status": "PASSED" if overall == "passed" else "FAILED",
        "outcome": "passed" if overall == "passed" else "failed",
        "pytest_failed": pytest_failed,
        "elapsed_s": elapsed,
        "passed": passed,
        "failed": failed,
        "total": total,
    }


class TestFetchTestResultsStatusModel:
    """REP-003/REP-004: overall_status is authoritative; evidence gaps are
    distinct from functional failures; legacy fields still work."""

    def _run(self, tmp_path, files: list[tuple[str, dict, float | None]]):
        for name, data, mtime in files:
            _write_result(tmp_path, name, data, mtime)
        with patch.object(report, "RESULTS_DIR", tmp_path):
            return report.fetch_test_results()

    def test_ui_test_without_pipeline_evidence_passes(self, tmp_path):
        """REP-003 core case: ui_e2e test PASSED pytest, evidence n/a -> TC ok."""
        res = self._run(
            tmp_path,
            [
                (
                    "TC-28_e2e-test_thehive_login-aaa.json",
                    _v11_result(
                        "test_thehive_login",
                        overall="passed",
                        evidence_status="not_applicable",
                        test_type="ui_e2e",
                    ),
                    None,
                )
            ],
        )
        tc = res["test_cases"][0]
        assert tc["all_passed"] is True
        assert tc["test_types"] == ["ui_e2e"]
        assert res["status_totals"]["passed"] == 1

    def test_pipeline_missing_required_evidence_is_evidence_gap(self, tmp_path):
        res = self._run(
            tmp_path,
            [
                (
                    "TC-01_e2e-test_x-bbb.json",
                    _v11_result(
                        "test_x",
                        overall="evidence_incomplete",
                        evidence_status="incomplete",
                        test_type="pipeline_e2e",
                    ),
                    None,
                )
            ],
        )
        tc = res["test_cases"][0]
        assert tc["all_passed"] is False
        assert tc["has_evidence_gap"] is True
        assert res["status_totals"]["evidence_incomplete"] == 1

    def test_pytest_failure_never_passes(self, tmp_path):
        res = self._run(
            tmp_path,
            [
                (
                    "TC-01_e2e-test_y-ccc.json",
                    _v11_result(
                        "test_y",
                        overall="failed",
                        test_status="FAILED",
                        evidence_status="complete",
                    ),
                    None,
                )
            ],
        )
        assert res["test_cases"][0]["all_passed"] is False
        assert res["status_totals"]["failed"] == 1

    def test_contradiction_pytest_failed_but_passed_warns(self, tmp_path):
        res = self._run(
            tmp_path,
            [
                (
                    "TC-01_e2e-test_z-ddd.json",
                    _v11_result("test_z", overall="passed", pytest_failed=True),
                    None,
                )
            ],
        )
        assert any("contradiction" in w for w in res["warnings"])

    def test_unknown_test_type_warns(self, tmp_path):
        res = self._run(
            tmp_path,
            [
                (
                    "TC-01_e2e-test_w-eee.json",
                    _v11_result("test_w", test_type="bogus_type"),
                    None,
                )
            ],
        )
        assert any("unknown test_type" in w for w in res["warnings"])

    def test_unrecognized_status_treated_as_failure(self, tmp_path):
        """Every status field unrecognizable -> unknown -> counts as failure."""
        weird = _v11_result("test_v")
        weird["overall_status"] = "weird_status"
        weird["status"] = "???"
        weird["outcome"] = "???"
        res = self._run(tmp_path, [("TC-01_e2e-test_v-fff.json", weird, None)])
        assert res["test_cases"][0]["all_passed"] is False
        assert res["status_totals"]["unknown"] == 1

    def test_malformed_json_counted_and_warned(self, tmp_path):
        (tmp_path / "TC-01_e2e-test_bad-ggg.json").write_text("{not json", encoding="utf-8")
        with patch.object(report, "RESULTS_DIR", tmp_path):
            res = report.fetch_test_results()
        assert res["malformed_count"] == 1
        assert any("could not be parsed" in w for w in res["warnings"])

    def test_legacy_json_without_new_fields_still_works(self, tmp_path):
        """Historical artifacts (schema 1.0) keep working via status fallback."""
        legacy = {
            "tc_id": "TC-01",
            "test_name": "test_legacy",
            "correlation_id": "e2e-test_legacy-old",
            "status": "PASSED",
            "outcome": "passed",
            "elapsed_s": 2.0,
            "passed": 1,
            "failed": 0,
            "total": 1,
        }
        res = self._run(tmp_path, [("TC-01_e2e-test_legacy-old.json", legacy, None)])
        assert res["test_cases"][0]["all_passed"] is True
        assert any("no campaign_id" in w for w in res["warnings"])

    def test_legacy_failed_status_fails(self, tmp_path):
        legacy = {
            "tc_id": "TC-01",
            "test_name": "test_legacy_fail",
            "status": "FAILED",
            "passed": 0,
            "failed": 1,
            "total": 1,
        }
        res = self._run(
            tmp_path, [("TC-01_e2e-test_legacy_fail-old.json", legacy, None)]
        )
        assert res["test_cases"][0]["all_passed"] is False


class TestFetchTestResultsCampaignFilter:
    """REP-006: only the newest campaign_id is aggregated."""

    def test_only_newest_campaign_aggregated(self, tmp_path):
        import os

        old = _v11_result("test_old", campaign_id="camp-OLD", tc_id="TC-01")
        new = _v11_result("test_new", campaign_id="camp-NEW", tc_id="TC-02")
        _write_result(tmp_path, "TC-01_e2e-test_old-x.json", old, mtime=1000.0)
        _write_result(tmp_path, "TC-02_e2e-test_new-x.json", new, mtime=2000.0)
        # artifact without campaign_id, older than campaign
        legacy = {"tc_id": "TC-03", "test_name": "test_leg", "status": "PASSED"}
        _write_result(tmp_path, "TC-03_e2e-test_leg-x.json", legacy, mtime=500.0)
        with patch.object(report, "RESULTS_DIR", tmp_path):
            res = report.fetch_test_results()
        tc_ids = {tc["tc_id"] for tc in res["test_cases"]}
        assert tc_ids == {"TC-02"}
        assert res["campaign_id"] == "camp-NEW"
        assert res["excluded_artifacts"] == 2

    def test_newer_unknown_artifact_warns(self, tmp_path):
        new = _v11_result("test_new", campaign_id="camp-NEW", tc_id="TC-02")
        stray = {"tc_id": "TC-09", "test_name": "test_stray", "status": "PASSED"}
        _write_result(tmp_path, "TC-02_e2e-test_new-x.json", new, mtime=1000.0)
        _write_result(tmp_path, "TC-09_e2e-test_stray-x.json", stray, mtime=3000.0)
        with patch.object(report, "RESULTS_DIR", tmp_path):
            res = report.fetch_test_results()
        tc_ids = {tc["tc_id"] for tc in res["test_cases"]}
        assert tc_ids == {"TC-02"}
        assert any("no campaign_id" in w and "excluded" in w for w in res["warnings"])


class TestFetchTestResultsDedupe:
    def test_latest_run_wins_per_test_name(self, tmp_path):
        fail_old = _v11_result("test_dup", overall="failed", tc_id="TC-05")
        pass_new = _v11_result("test_dup", overall="passed", tc_id="TC-05")
        _write_result(tmp_path, "TC-05_e2e-test_dup-a.json", fail_old, mtime=1000.0)
        _write_result(tmp_path, "TC-05_e2e-test_dup-b.json", pass_new, mtime=2000.0)
        with patch.object(report, "RESULTS_DIR", tmp_path):
            res = report.fetch_test_results()
        tc = res["test_cases"][0]
        assert tc["all_passed"] is True
        assert tc["num_reports"] == 1

    def test_parametrized_variants_with_nodeid_all_kept(self, tmp_path):
        """REP-004 fix: same test_name + distinct nodeids = distinct tests.

        TC-16's ``test_error_rate_by_type[HTTP|timeout|SSL|parsing|retry]``
        share one test_name; keying dedup on test_name alone collapsed 5
        variants into 1 and could hide a failed parameter.
        """
        for i, param in enumerate(("HTTP", "timeout", "SSL")):
            data = _v11_result(
                "test_error_rate_by_type",
                tc_id="TC-16",
                nodeid=f"TC-16/test_error_rate.py::TestErrorRate::test_error_rate_by_type[{param}]",
            )
            _write_result(
                tmp_path,
                f"TC-16_e2e-test_ert-{param}.json",
                data,
                mtime=1000.0 + i,
            )
        with patch.object(report, "RESULTS_DIR", tmp_path):
            res = report.fetch_test_results()
        tc = res["test_cases"][0]
        assert tc["num_reports"] == 3
        assert tc["all_passed"] is True

    def test_same_nodeid_latest_run_wins(self, tmp_path):
        nodeid = "TC-16/test_x.py::TestX::test_p[1]"
        fail_old = _v11_result("test_p", overall="failed", tc_id="TC-16", nodeid=nodeid)
        pass_new = _v11_result("test_p", overall="passed", tc_id="TC-16", nodeid=nodeid)
        _write_result(tmp_path, "TC-16_e2e-test_p-a.json", fail_old, mtime=1000.0)
        _write_result(tmp_path, "TC-16_e2e-test_p-b.json", pass_new, mtime=2000.0)
        with patch.object(report, "RESULTS_DIR", tmp_path):
            res = report.fetch_test_results()
        tc = res["test_cases"][0]
        assert tc["all_passed"] is True
        assert tc["num_reports"] == 1

    def test_skipped_does_not_fail_but_is_flagged(self, tmp_path):
        res_data = _v11_result(
            "test_skip",
            overall="skipped",
            test_status="SKIPPED",
            evidence_status="not_applicable",
            test_type="ui_e2e",
        )
        with patch.object(report, "RESULTS_DIR", tmp_path):
            _write_result(tmp_path, "TC-07_e2e-test_skip-x.json", res_data)
            res = report.fetch_test_results()
        tc = res["test_cases"][0]
        assert tc["all_passed"] is True
        assert tc["has_skip"] is True
        assert res["status_totals"]["skipped"] == 1


# ---------------------------------------------------------------------------
# REP-004: junit cross-check — setup/teardown deaths without artifacts
# ---------------------------------------------------------------------------


def _junit_xml(tc_cases: list[tuple[str, str]]) -> str:
    """Minimal junit XML: list of (name, kind) where kind in ok/failure/error."""
    body = ""
    for name, kind in tc_cases:
        if kind == "ok":
            body += f'<testcase classname="T" name="{name}" time="1.0"/>'
        else:
            body += (
                f'<testcase classname="T" name="{name}" time="1.0">'
                f"<{kind} message='x'/></testcase>"
            )
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        f'<testsuites><testsuite name="s">{body}</testsuite></testsuites>'
    )


class TestJunitCrossCheck:
    """REP-004: junit failures without result artifacts must surface."""

    CAMPAIGN = "e2e-20240101-000000-deadbeef"

    def _run(self, tmp_path, results: Path, junit_files: dict[str, tuple[str, float]]):
        junit_dir = tmp_path / "junit"
        junit_dir.mkdir(exist_ok=True)
        for name, (content, mtime) in junit_files.items():
            p = junit_dir / name
            p.write_text(content, encoding="utf-8")
            import os

            os.utime(p, (mtime, mtime))
        with (
            patch.object(report, "RESULTS_DIR", results),
            patch.object(report, "JUNIT_DIR", junit_dir),
        ):
            return report.fetch_test_results()

    def test_junit_error_without_artifact_fails_tc(self, tmp_path):
        """Teardown timeout -> no artifact -> junit error must mark TC failed."""
        results = tmp_path / "results"
        results.mkdir()
        # 4 passed artifacts for TC-18 (the 5th died in teardown)
        for i, name in enumerate(
            ["test_a", "test_b", "test_c", "test_d"]
        ):
            _write_result(
                results,
                f"TC-18_e2e-{name}-{i:04d}.json",
                _v11_result(name, campaign_id=self.CAMPAIGN, tc_id="TC-18"),
            )
        junit = _junit_xml(
            [
                ("test_a", "ok"),
                ("test_b", "ok"),
                ("test_c", "ok"),
                ("test_d", "ok"),
                ("test_both_unavailable", "error"),
            ]
        )
        # campaign starts 2024-01-01 00:00 UTC -> ts
        import datetime as _dt

        since = _dt.datetime(2024, 1, 1, tzinfo=_dt.UTC).timestamp()
        res = self._run(
            tmp_path,
            results,
            {"junit-tc-18-20240101-010000.xml": (junit, since + 100)},
        )
        tc = next(t for t in res["test_cases"] if t["tc_id"] == "TC-18")
        assert tc["all_passed"] is False
        assert tc["junit_unreported_errors"] == ["test_both_unavailable"]
        assert res["junit_unreported"] == 1
        assert any("junit failure" in w for w in res["warnings"])

    def test_junit_failure_covered_by_artifact_not_flagged(self, tmp_path):
        """A junit failure whose artifact also failed is already counted."""
        results = tmp_path / "results"
        results.mkdir()
        _write_result(
            results,
            "TC-05_e2e-test_x-0001.json",
            _v11_result(
                "test_x",
                campaign_id=self.CAMPAIGN,
                tc_id="TC-05",
                overall="failed",
                test_status="FAILED",
            ),
        )
        junit = _junit_xml([("test_x", "failure")])
        import datetime as _dt

        since = _dt.datetime(2024, 1, 1, tzinfo=_dt.UTC).timestamp()
        res = self._run(
            tmp_path,
            results,
            {"junit-tc-05-20240101-010000.xml": (junit, since + 100)},
        )
        tc = res["test_cases"][0]
        assert tc["all_passed"] is False  # artifact failure already counted
        assert "junit_unreported_errors" not in tc
        assert res["junit_unreported"] == 0

    def test_junit_file_older_than_campaign_ignored(self, tmp_path):
        results = tmp_path / "results"
        results.mkdir()
        _write_result(
            results,
            "TC-05_e2e-test_x-0001.json",
            _v11_result("test_x", campaign_id=self.CAMPAIGN, tc_id="TC-05"),
        )
        junit = _junit_xml([("test_old", "error")])
        import datetime as _dt

        since = _dt.datetime(2024, 1, 1, tzinfo=_dt.UTC).timestamp()
        res = self._run(
            tmp_path,
            results,
            {"junit-tc-05-20231231-235959.xml": (junit, since - 100)},
        )
        assert res["junit_unreported"] == 0
        assert res["test_cases"][0]["all_passed"] is True

    def test_parametrized_junit_name_matches_nodeid_artifact(self, tmp_path):
        """nodeid artifacts match junit param ids exactly; a different param
        that died without an artifact is still flagged."""
        results = tmp_path / "results"
        results.mkdir()
        _write_result(
            results,
            "TC-16_e2e-test_rate-0001.json",
            _v11_result(
                "test_rate",
                campaign_id=self.CAMPAIGN,
                tc_id="TC-16",
                nodeid="TC-16/test_rate.py::TestRate::test_rate[case-A]",
            ),
        )
        import datetime as _dt

        since = _dt.datetime(2024, 1, 1, tzinfo=_dt.UTC).timestamp()
        # junit: case-A passed artifact exists; case-B errored with none.
        junit = _junit_xml(
            [("test_rate[case-A]", "ok"), ("test_rate[case-B]", "error")]
        )
        res = self._run(
            tmp_path,
            results,
            {"junit-tc-16-20240101-010000.xml": (junit, since + 100)},
        )
        tc = res["test_cases"][0]
        assert tc["all_passed"] is False
        assert tc["junit_unreported_errors"] == ["test_rate[case-B]"]

    def test_parametrized_junit_error_with_passed_artifact_flagged(self, tmp_path):
        """Teardown-death case: artifact written during teardown says PASSED
        but junit recorded the error — the junit verdict wins."""
        results = tmp_path / "results"
        results.mkdir()
        _write_result(
            results,
            "TC-16_e2e-test_rate-0001.json",
            _v11_result(
                "test_rate",
                campaign_id=self.CAMPAIGN,
                tc_id="TC-16",
                nodeid="TC-16/test_rate.py::TestRate::test_rate[case-A]",
            ),
        )
        import datetime as _dt

        since = _dt.datetime(2024, 1, 1, tzinfo=_dt.UTC).timestamp()
        junit = _junit_xml([("test_rate[case-A]", "error")])
        res = self._run(
            tmp_path,
            results,
            {"junit-tc-16-20240101-010000.xml": (junit, since + 100)},
        )
        tc = res["test_cases"][0]
        assert tc["all_passed"] is False
        assert tc["junit_unreported_errors"] == ["test_rate[case-A]"]
        assert res["junit_unreported"] == 1

    def test_parametrized_junit_error_with_failed_artifact_not_double_counted(
        self, tmp_path
    ):
        """junit error whose artifact already reports failure is covered."""
        results = tmp_path / "results"
        results.mkdir()
        _write_result(
            results,
            "TC-16_e2e-test_rate-0001.json",
            _v11_result(
                "test_rate",
                campaign_id=self.CAMPAIGN,
                tc_id="TC-16",
                overall="failed",
                test_status="FAILED",
                nodeid="TC-16/test_rate.py::TestRate::test_rate[case-A]",
            ),
        )
        import datetime as _dt

        since = _dt.datetime(2024, 1, 1, tzinfo=_dt.UTC).timestamp()
        junit = _junit_xml([("test_rate[case-A]", "error")])
        res = self._run(
            tmp_path,
            results,
            {"junit-tc-16-20240101-010000.xml": (junit, since + 100)},
        )
        tc = res["test_cases"][0]
        assert tc["all_passed"] is False  # artifact failure already counted
        assert "junit_unreported_errors" not in tc
        assert res["junit_unreported"] == 0

    def test_junit_latest_verdict_wins_on_rerun(self, tmp_path):
        """A junit error cleared by a later passing junit file is not flagged."""
        results = tmp_path / "results"
        results.mkdir()
        _write_result(
            results,
            "TC-18_e2e-test_both_unavailable-0001.json",
            _v11_result(
                "test_both_unavailable",
                campaign_id=self.CAMPAIGN,
                tc_id="TC-18",
            ),
        )
        import datetime as _dt

        since = _dt.datetime(2024, 1, 1, tzinfo=_dt.UTC).timestamp()
        res = self._run(
            tmp_path,
            results,
            {
                "junit-tc-18-20240101-010000.xml": (
                    _junit_xml([("test_both_unavailable", "error")]),
                    since + 100,
                ),
                "junit-tc-18-20240101-020000.xml": (
                    _junit_xml([("test_both_unavailable", "ok")]),
                    since + 200,
                ),
            },
        )
        assert res["junit_unreported"] == 0
        assert res["test_cases"][0]["all_passed"] is True

    def test_tc_with_only_junit_failures_gets_synthetic_entry(self, tmp_path):
        """Whole TC errored before any artifact -> still reported."""
        results = tmp_path / "results"
        results.mkdir()
        _write_result(
            results,
            "TC-05_e2e-test_x-0001.json",
            _v11_result("test_x", campaign_id=self.CAMPAIGN, tc_id="TC-05"),
        )
        junit = _junit_xml([("test_whole_dir", "error")])
        import datetime as _dt

        since = _dt.datetime(2024, 1, 1, tzinfo=_dt.UTC).timestamp()
        res = self._run(
            tmp_path,
            results,
            {
                "junit-tc-05-20240101-010000.xml": (junit, since + 100),
                "junit-tc-42-20240101-010000.xml": (
                    _junit_xml([("test_boom", "failure")]),
                    since + 100,
                ),
            },
        )
        by_id = {t["tc_id"]: t for t in res["test_cases"]}
        assert "TC-42" in by_id
        assert by_id["TC-42"]["all_passed"] is False
        assert by_id["TC-42"]["num_reports"] == 0
        assert by_id["TC-42"]["junit_unreported_errors"] == ["test_boom"]
        assert res["junit_unreported"] == 2
