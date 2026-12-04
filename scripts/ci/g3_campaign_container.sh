#!/bin/sh
# g3_campaign_container.sh - runs INSIDE soar_api (detached via docker exec -d).
# 3 consecutive full e2e-suite runs; JUnit + outcome per test per run ->
# reports/e2e/g3/ (host-mounted via /app/reports). Survives host shell death.
set -u
OUT=/app/reports/e2e/g3
mkdir -p "$OUT"
cd /app || exit 1
echo "[g3] start $(date -Is)" > "$OUT/campaign.log"

for i in 1 2 3; do
  echo "[g3] === run $i/3 started $(date -Is) ===" >> "$OUT/campaign.log"
  mkdir -p "$OUT/run-$i"
  # Pre-run cleanup (same as make test-e2e prelude)
  python /app/scripts/maintenance/clean_shuffle_executions.py >> "$OUT/run-$i/clean.log" 2>&1 || true
  # pytest-randomly left ENABLED - random order per run is the G2
  # independence evidence; --timeout bounds a hung test.
  python -m pytest tests/e2e --timeout 1800       --junitxml="$OUT/run-$i/junit.xml"       -q > "$OUT/run-$i/pytest.log" 2>&1
  RC=$?
  echo "$RC" > "$OUT/run-$i/exit_code"
  echo "[g3] === run $i finished rc=$RC $(date -Is) ===" >> "$OUT/campaign.log"
done

python /tmp/g3_summarize.py "$OUT" >> "$OUT/campaign.log" 2>&1 || true
echo "[g3] campaign done $(date -Is)" >> "$OUT/campaign.log"
