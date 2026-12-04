#!/usr/bin/env bash
# g3_campaign.sh — Gate-3 repeatability campaign (docs/18 §19).
# Runs the full E2E suite N consecutive times (default 3), archives the
# JUnit evidence per run, then computes per-test flakiness across runs:
# a test that fails in ANY run (and passes in another) is flaky; a test
# failing in ALL runs is a hard failure.
#
#   bash scripts/ci/g3_campaign.sh [RUNS]
#
# Artifacts: reports/e2e/g3/run-<i>/junit/*.xml + reports/e2e/g3/summary.md
set -uo pipefail

RUNS="${1:-3}"
JUNIT_SRC="reports/validation/results/junit"
OUT="reports/e2e/g3"
LOG="$OUT/campaign.log"
mkdir -p "$OUT"

echo "[g3] campaign start: $RUNS runs — $(date -Is)" | tee -a "$LOG"
for i in $(seq 1 "$RUNS"); do
    echo "[g3] === run $i/$RUNS started $(date -Is) ===" | tee -a "$LOG"
    rm -rf "$JUNIT_SRC"; mkdir -p "$JUNIT_SRC"
    if make test-e2e >>"$OUT/run-$i.log" 2>&1; then
        echo "PASS" > "$OUT/run-$i.result"
    else
        echo "FAIL" > "$OUT/run-$i.result"
    fi
    mkdir -p "$OUT/run-$i"
    cp -r "$JUNIT_SRC" "$OUT/run-$i/" 2>/dev/null || true
    echo "[g3] === run $i finished: $(cat "$OUT/run-$i.result") $(date -Is) ===" | tee -a "$LOG"
done

python3 - "$OUT" <<'PY'
import glob, json, os, sys, xml.etree.ElementTree as ET

out = sys.argv[1]
runs = sorted(d for d in glob.glob(os.path.join(out, "run-*")) if os.path.isdir(d))
per_test = {}
for run in runs:
    rid = os.path.basename(run)
    for xf in glob.glob(os.path.join(run, "junit", "*.xml")):
        try:
            for tc in ET.parse(xf).getroot().iter("testcase"):
                key = f"{tc.get('classname')}::{tc.get('name')}"
                failed = tc.find("failure") is not None or tc.find("error") is not None
                skipped = tc.find("skipped") is not None
                per_test.setdefault(key, {})[rid] = "skipped" if skipped else ("FAIL" if failed else "pass")
        except ET.ParseError:
            continue

total = len(per_test)
flaky = {k: v for k, v in per_test.items() if len(set(v.values()) - {"skipped"}) > 1}
hard_fail = {k: v for k, v in per_test.items() if set(v.values()) - {"skipped"} == {"FAIL"}}
always_pass = total - len(flaky) - len(hard_fail)
pct = lambda n: f"{100*n/total:.1f}%" if total else "n/a"

summary = {
    "runs": [os.path.basename(r) for r in runs],
    "total_tests": total,
    "always_pass": always_pass,
    "flaky": len(flaky),
    "hard_fail": len(hard_fail),
    "flakiness_pct": pct(len(flaky)),
    "run_results": {r: open(os.path.join(out, f"{r}.result")).read().strip()
                    for r in (os.path.basename(r) for r in runs)
                    if os.path.exists(os.path.join(out, f"{r}.result"))},
}
with open(os.path.join(out, "summary.json"), "w") as f:
    json.dump(summary, f, indent=2)

with open(os.path.join(out, "summary.md"), "w") as f:
    f.write("# G3 repeatability campaign\n\n")
    f.write(f"- Runs: {len(runs)} — results: {summary['run_results']}\n")
    f.write(f"- Tests: {total} | always-pass: {always_pass} | flaky: {len(flaky)} ({pct(len(flaky))}) | hard-fail: {len(hard_fail)}\n")
    f.write(f"- Gate 3: flakiness crítica 0 % / global < 1 % → "
            f"{'PASS' if len(flaky) == 0 and not hard_fail else 'FAIL'}\n\n")
    if flaky:
        f.write("## Flaky tests\n\n")
        for k, v in sorted(flaky.items()):
            f.write(f"- `{k}` → {v}\n")
    if hard_fail:
        f.write("## Hard failures\n\n")
        for k, v in sorted(hard_fail.items()):
            f.write(f"- `{k}` → {v}\n")
print(json.dumps(summary, indent=2))
PY
echo "[g3] campaign done — $(date -Is)" | tee -a "$LOG"
