#!/usr/bin/env python3
"""Summarize a G3 campaign: per-test outcomes across runs → flakiness stats.

Usage: g3_summarize.py <campaign_dir>   (expects run-i/junit.xml + exit_code)
Writes summary.json + summary.md into the same dir.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET


def main() -> int:
    out = sys.argv[1]
    runs = sorted(
        d for d in os.listdir(out) if d.startswith("run-") and os.path.isdir(os.path.join(out, d))
    )
    per_test: dict[str, dict[str, str]] = {}
    for run in runs:
        xf = os.path.join(out, run, "junit.xml")
        if not os.path.exists(xf):
            continue
        try:
            root = ET.parse(xf).getroot()
        except ET.ParseError:
            continue
        for tc in root.iter("testcase"):
            key = f"{tc.get('classname')}::{tc.get('name')}"
            if tc.find("skipped") is not None:
                res = "skipped"
            elif tc.find("failure") is not None or tc.find("error") is not None:
                res = "FAIL"
            else:
                res = "pass"
            per_test.setdefault(key, {})[run] = res

    total = len(per_test)
    flaky = {k: v for k, v in per_test.items() if len(set(v.values()) - {"skipped"}) > 1}
    hard_fail = {
        k: v for k, v in per_test.items() if set(v.values()) - {"skipped"} == {"FAIL"}
    }
    always_pass = total - len(flaky) - len(hard_fail)
    run_rc = {}
    for r in runs:
        rc_file = os.path.join(out, r, "exit_code")
        if os.path.exists(rc_file):
            run_rc[r] = open(rc_file).read().strip()

    summary = {
        "runs": runs,
        "total_tests": total,
        "always_pass": always_pass,
        "flaky": len(flaky),
        "hard_fail": len(hard_fail),
        "flakiness_pct": round(100 * len(flaky) / total, 2) if total else None,
        "run_exit_codes": run_rc,
    }
    with open(os.path.join(out, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    with open(os.path.join(out, "summary.md"), "w") as f:
        f.write("# G3 repeatability campaign\n\n")
        f.write(f"- Runs: {len(runs)} — exit codes: {run_rc}\n")
        f.write(
            f"- Tests: {total} | always-pass: {always_pass} | flaky: {len(flaky)} "
            f"({summary['flakiness_pct']}%) | hard-fail: {len(hard_fail)}\n"
        )
        gate = "PASS" if not flaky and not hard_fail and len(runs) >= 3 else "FAIL"
        f.write(f"- Gate 3 (flakiness crítica 0 % / global < 1 %, 3 runs verdes): **{gate}**\n\n")
        for title, group in (("Flaky", flaky), ("Hard failures", hard_fail)):
            if group:
                f.write(f"## {title}\n\n")
                for k, v in sorted(group.items()):
                    f.write(f"- `{k}` → {v}\n")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
