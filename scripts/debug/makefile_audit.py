#!/usr/bin/env python3
"""Makefile.win target smoke-audit: run each target, record exit code + tail."""
import subprocess, sys, time, json, os
from pathlib import Path

REPO = Path(r"C:\Users\alex0\Documents\Projects\soar-ransomware-lab")
OUT = REPO / "reports" / "makefile-audit"
OUT.mkdir(parents=True, exist_ok=True)

# target -> timeout seconds (default 300)
TARGETS = {
    # instant / inspection
    "help": 60, "ps": 60, "health": 180, "doctor": 120, "preflight": 120,
    "preflight-checks": 60, "e2e-preflight": 180, "verify-digests": 120,
    "validate-credentials": 120, "check-disk": 120, "check-grafana": 120,
    "check-ui-inventory": 120, "check-doc-links": 180, "secrets-inventory": 120,
    "audit-deps": 300, "logs-audit": 120,
    # env / secrets / certs
    "generate-secrets": 180, "generate-iocs": 120, "certs": 180,
    "verify-certs": 120, "init-opensearch": 180, "init-tenzir-token": 120,
    "init-webhook": 600, "validate-workflows": 120,
    # builds
    "build-worker": 900, "build-orborus": 900, "build-apps": 900,
    "test-runner": 300,
    # simulate (mutates lab — that is their purpose)
    "simulate-malicious": 180, "simulate-benign": 180,
    "simulate-batch": 500, "simulate-clean": 800,
    # metrics / reports (fast ones)
    "metrics": 180, "perf-bottleneck": 180, "build-dataset": 180,
    "evidence-score": 120, "fetch-gminst4ll-samples": 600,
    # docs
    "docs-build": 300, "docs-serve": 120, "docs-site-build": 600,
    # maintenance scripts
    "backup-core": 600, "drill-core": 600, "grafana-reload": 300,
    # pytest gates (docker exec)
    "test-collect": 300, "test-contract": 600, "verify": 900,
    "test-integration": 600, "test-integration-external": 600,
    "test-atomic": 600, "test-smoke": 600, "test-security": 600,
    "test-performance": 600, "test-local": 900, "test-docker-runtime": 300,
    "test-unit": 1500, "e2e-lint": 300, "flake-hunt": 400,
    "sync-src": 30, "sync-tests": 30, "test-docker": 600,
}

def run_one(target, timeout, extra=()):
    cmd = ["make", "-f", "Makefile.win", target, *extra]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True,
                           timeout=timeout, errors="replace")
        rc, out = p.returncode, (p.stdout or "") + (p.stderr or "")
        status = "PASS" if rc == 0 else f"FAIL({rc})"
    except subprocess.TimeoutExpired as e:
        out = ((e.stdout or b"").decode("utf-8","replace") if isinstance(e.stdout,bytes) else (e.stdout or ""))
        out += "\n[TIMEOUT]"
        rc, status = -1, "TIMEOUT"
    dt = time.time() - t0
    tail = "\n".join(out.strip().splitlines()[-15:])
    return {"target": target, "status": status, "rc": rc,
            "secs": round(dt,1), "tail": tail}

def main():
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    results = []
    items = [(t, TARGETS[t]) for t in TARGETS if not only or t in only]
    if only:
        # allow extra args via TARGET=val syntax later; keep simple
        pass
    for i, (t, to) in enumerate(items, 1):
        extra = ("RUNS=1",) if t == "flake-hunt" else ()
        print(f"[{i}/{len(items)}] {t} (timeout {to}s)...", flush=True)
        r = run_one(t, to, extra)
        results.append(r)
        print(f"    -> {r['status']} in {r['secs']}s", flush=True)
        (OUT / f"{t}.log").write_text(r["tail"], encoding="utf-8")
        # checkpoint after each target
        (OUT / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    fails = [r for r in results if r["status"] != "PASS"]
    print(f"\n===== DONE: {len(results)-len(fails)}/{len(results)} PASS =====")
    for r in fails:
        print(f"  {r['status']:>10}  {r['target']}  ({r['secs']}s)")

if __name__ == "__main__":
    main()
