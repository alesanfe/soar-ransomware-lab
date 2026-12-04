#!/usr/bin/env python3
"""Container-side pip-audit runner for the egress-guarded lab.

The API/test container cannot reach OSV/PyPI (air-gap by design), so the
in-container ``pip-audit`` subprocess in ``tests/quality/test_dependency_security.py``
can never return data there. This script runs the *same* audit inside a
throwaway ``soar-api`` container attached to the DEFAULT bridge network —
outside the lab's ``soar_net``/``EGRESS_GUARD`` iptables chain, so it has
normal egress — and writes timestamped JSON artifacts that the test suite
consumes via the ``reports/security`` bind mount.

Auditing inside the production image (Linux, pinned Python) also means
``requirements.lock`` resolves against real manylinux wheels — a native
Windows host cannot build ``uvloop`` and would fail resolution.

Artifacts:
  reports/security/pip-audit-lock.json  — audit of requirements.lock (the
      pinned production dependency set shipped in images; this is the gated
      signal for ``max_dependency_vulnerabilities``).
  reports/security/pip-audit-env.json   — audit of the image's installed
      environment (informational grouping/counts only).

Freshness: the test treats artifacts older than MAX_AGE_HOURS as absent and
falls back to a live subprocess audit, so stale data can never silently pass.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "reports" / "security"
LOCK_FILE = REPO_ROOT / "requirements.lock"
IMAGE = "soar-api:latest"
MAX_AGE_HOURS = 24


def _audit(requirements: str | None) -> dict:
    """Run pip-audit inside a throwaway soar-api container (default bridge
    network => unrestricted egress, outside the lab air-gap)."""
    cmd = [
        "docker", "run", "--rm",
        # Default bridge only — never attach to soar_net/ti_net/etc.
        "-v", f"{REPO_ROOT.as_posix()}:/src:ro",
        "-w", "/src",
        IMAGE,
        "python", "-m", "pip_audit", "--format", "json",
        "--progress-spinner", "off",
    ]
    if requirements is not None:
        cmd += ["--requirement", requirements]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if result.returncode not in (0, 1):  # 1 = vulnerabilities found (still valid JSON)
        raise SystemExit(
            f"pip-audit container failed (rc={result.returncode}): "
            f"{(result.stderr or result.stdout).strip()[:400]}"
        )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise SystemExit(
            f"pip-audit produced non-JSON output: {exc}\n{result.stdout[:300]}"
        )


def _write(name: str, payload: dict) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Atomic publish: temp file in the same dir, then rename.
    fd, tmp = tempfile.mkstemp(dir=OUT_DIR, prefix=f".{name}.", suffix=".tmp")
    try:
        with open(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)
        Path(tmp).replace(OUT_DIR / name)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return OUT_DIR / name


def main() -> int:
    if not LOCK_FILE.exists():
        print(f"FATAL: {LOCK_FILE} not found", file=sys.stderr)
        return 1

    artifacts = {
        "pip-audit-lock.json": _audit("requirements.lock"),
        "pip-audit-env.json": _audit(None),
    }
    now = time.time()
    for name, data in artifacts.items():
        deps = data.get("dependencies", [])
        vulns = sum(len(d.get("vulns", [])) for d in deps)
        path = _write(name, {"generated_at": now, "audit": data})
        print(f"{path}: {len(deps)} deps, {vulns} vulns")
    print(f"Artifacts fresh for {MAX_AGE_HOURS}h — mount reports/security into soar_api.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
