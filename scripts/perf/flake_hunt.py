#!/usr/bin/env python3
"""Flaky-test hunter for repeated suite runs (ÉPICA 4 / REPOD-005).

Runs a pytest selection ``--runs`` times inside ``soar_api`` (or any command
via ``--cmd``), parses each JUnit XML, and reports the per-test verdict
matrix plus the list of flaky tests (any test whose verdict differs between
runs — pass↔fail, error↔pass, skip appearing/disappearing).

Designed for the "20 consecutive campaigns of the critical suite" protocol:
each invocation is one campaign leg; concatenate ``--runs`` legs or re-run
the script until the required count is reached.  A flake is labelled,
reproduced (its nodeid + the seeds of the divergent runs are printed) and
must be fixed before the suite is declared stable.

Usage (inside container or host)::

    python scripts/perf/flake_hunt.py --runs 5 \
        --target "tests/integration/test_smoke.py -m smoke_critical" \
        --out reports/perf/flake-hunt.json

    # arbitrary command mode (e.g. host-side TC-28):
    python scripts/perf/flake_hunt.py --runs 3 \
        --cmd "python -m pytest tests/e2e/TC-28 -q" \
        --out reports/perf/flake-hunt-tc28.json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

_VERDICT_RANK = {"passed": 0, "skipped": 1, "failed": 2, "error": 3}


def _parse_junit(path: Path) -> dict[str, str]:
    """Return {nodeid-or-name: verdict} for one junit file."""
    verdicts: dict[str, str] = {}
    try:
        tree = ET.parse(path)
    except ET.ParseError:
        return verdicts
    for case in tree.iter("testcase"):
        name = case.get("name", "")
        cls = case.get("classname", "")
        nodeid = f"{cls}::{name}" if cls else name
        if case.find("failure") is not None:
            verdict = "failed"
        elif case.find("error") is not None:
            verdict = "error"
        elif case.find("skipped") is not None:
            verdict = "skipped"
        else:
            verdict = "passed"
        verdicts[nodeid] = verdict
    return verdicts


def _latest_junit(directory: Path, since: float) -> Path | None:
    candidates = [
        p
        for p in directory.glob("junit-*.xml")
        if p.stat().st_mtime >= since
    ]
    return max(candidates, key=lambda p: p.stat().st_mtime) if candidates else None


def _run_once(args: argparse.Namespace, run_idx: int, workdir: Path) -> dict:
    """Execute one leg and return {verdicts, junit, returncode, seed}."""
    junit_dir = workdir / f"run-{run_idx:03d}"
    junit_dir.mkdir(parents=True, exist_ok=True)
    junit_path = junit_dir / "junit.xml"

    if args.cmd:
        cmd = args.cmd.replace("{junit}", str(junit_path)).split()
    else:
        target = args.target or "tests/integration/test_smoke.py"
        marker = f"-m {args.marker}" if args.marker else ""
        cmd = (
            "docker exec soar_api python3 -m pytest "
            f"{target} {marker} -q --junitxml={junit_path}"
        ).split()

    started = datetime.now(UTC)
    proc = subprocess.run(
        cmd,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=args.timeout,
    )
    elapsed = (datetime.now(UTC) - started).total_seconds()

    # pytest-randomly prints 'Using --randomly-seed=N' on stderr/stdout.
    seed = None
    m = re.search(r"randomly-seed=(\d+)", (proc.stdout or "") + (proc.stderr or ""))
    if m:
        seed = int(m.group(1))

    verdicts = _parse_junit(junit_path) if junit_path.exists() else {}
    return {
        "run": run_idx,
        "returncode": proc.returncode,
        "elapsed_s": round(elapsed, 1),
        "junit": str(junit_path) if junit_path.exists() else None,
        "randomly_seed": seed,
        "verdicts": verdicts,
        "tail": (proc.stdout or "")[-2000:],
    }


def _analyze(runs: list[dict]) -> dict:
    all_tests = sorted({t for r in runs for t in r["verdicts"]})
    matrix: dict[str, list[str]] = {}
    flakes: list[dict] = []
    for test in all_tests:
        per_run = [r["verdicts"].get(test, "absent") for r in runs]
        matrix[test] = per_run
        distinct = {v for v in per_run if v != "absent"}
        if len(distinct) > 1 or "absent" in per_run and len(per_run) > 1:
            flakes.append(
                {
                    "test": test,
                    "verdicts": per_run,
                    "seeds": [r.get("randomly_seed") for r in runs],
                }
            )
    consistently_failed = [
        t for t, v in matrix.items() if all(x == "failed" for x in v)
    ]
    return {
        "tests_seen": len(all_tests),
        "runs": len(runs),
        "flakes": flakes,
        "consistently_failed": consistently_failed,
        "matrix": matrix,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs", type=int, default=5, help="campaign legs to execute")
    ap.add_argument("--target", default="", help="pytest target (container mode)")
    ap.add_argument("--marker", default="", help="pytest -m marker expression")
    ap.add_argument("--cmd", default="", help="raw command; {junit} is substituted")
    ap.add_argument("--timeout", type=int, default=7200, help="per-leg timeout (s)")
    ap.add_argument("--out", default="", help="JSON output path")
    ap.add_argument("--workdir", default="", help="junit work dir")
    args = ap.parse_args(argv)

    workdir = Path(args.workdir) if args.workdir else Path(
        tempfile.mkdtemp(prefix="flake_hunt_")
    )
    workdir.mkdir(parents=True, exist_ok=True)

    runs = []
    for i in range(args.runs):
        print(f"[flake-hunt] leg {i + 1}/{args.runs} ...", flush=True)
        try:
            leg = _run_once(args, i, workdir)
        except subprocess.TimeoutExpired:
            leg = {"run": i, "returncode": -1, "verdicts": {}, "timeout": True}
        runs.append(leg)
        n_pass = sum(1 for v in leg["verdicts"].values() if v == "passed")
        print(
            f"  rc={leg['returncode']} tests={len(leg['verdicts'])} "
            f"passed={n_pass} seed={leg.get('randomly_seed')}",
            flush=True,
        )

    analysis = _analyze(runs)
    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "tool": "scripts/perf/flake_hunt.py",
        "config": {
            "runs": args.runs,
            "target": args.target,
            "marker": args.marker,
            "cmd": bool(args.cmd),
        },
        "legs": [
            {k: v for k, v in r.items() if k != "verdicts"} for r in runs
        ],
        **analysis,
    }

    out_path = Path(args.out) if args.out else REPO_ROOT / "reports" / "perf" / "flake-hunt.json"
    if not out_path.is_absolute():
        out_path = REPO_ROOT / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print()
    print(f"tests seen: {analysis['tests_seen']} across {analysis['runs']} legs")
    print(f"flakes: {len(analysis['flakes'])}")
    for f in analysis["flakes"][:20]:
        print(f"  FLAKY {f['test']}: {f['verdicts']} seeds={f['seeds']}")
    if analysis["consistently_failed"]:
        print(f"consistently failed: {len(analysis['consistently_failed'])}")
    print(f"report: {out_path}")
    return 1 if analysis["flakes"] else 0


if __name__ == "__main__":
    sys.exit(main())
