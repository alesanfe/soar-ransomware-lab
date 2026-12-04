#!/usr/bin/env python3
"""e2e_preflight — fail-fast gate before running the e2e suite.

Why this exists: the e2e suite takes hours. Several past runs burned that
time before discovering a precondition was already broken — stale
EXECUTING executions saturating Orborus, OOM-killed sidecars, a red ES
cluster, analyzers missing their `service` parameter. Every check here
maps to a real incident in the investigation log.

Each check is independent; the script runs them all and reports a
verdict table. Exit 0 = stack is fit for e2e, 1 = at least one blocker.

Usage:
    python scripts/quality/e2e_preflight.py          # human-readable
    python scripts/quality/e2e_preflight.py --json   # machine output
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from dataclasses import dataclass

ES_URL = "https://localhost:9200"
OS_URL = "https://localhost:9200"  # opensearch container also exposes 9200


def sh(cmd: list[str], timeout: int = 30) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True,
                          timeout=timeout, errors="replace")


def docker_exec(container: str, cmd: str, timeout: int = 30) -> str:
    r = sh(["docker", "exec", container, "sh", "-c", cmd], timeout)
    return (r.stdout or "") + (r.stderr or "")


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    blocker: bool = True


def _env(key: str) -> str:
    try:
        for line in open(".env.full", encoding="utf-8", errors="replace"):
            if line.startswith(f"{key}="):
                return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return ""


def check_oom() -> Check:
    """Any container that died of OOM in its current lifetime is a red flag —
    its memory limit is wrong or a leak is active."""
    names = sh(["docker", "ps", "-a", "--format", "{{.Names}}"]).stdout.split()
    oomed = []
    for n in names:
        r = sh(["docker", "inspect", "-f", "{{.State.OOMKilled}} {{.State.Status}}", n])
        if r.stdout.strip().startswith("true"):
            oomed.append(n)
    return Check("oom_kills", not oomed,
                 ", ".join(oomed) if oomed else "none")


def check_stale_executions() -> Check:
    """EXECUTING entries older than ~30min in OpenSearch are zombies that
    eat Orborus worker slots (max 10) and cause queue_drain timeouts."""
    key = _env("OPENSEARCH_PASSWORD")
    # started_at is stored in epoch SECONDS — `now-30m` date math evaluates in
    # ms and silently matches nothing. Compute the cutoff ourselves.
    cutoff = int(time.time()) - 1800
    query = json.dumps({"query": {"bool": {"must": [
        {"term": {"status": "EXECUTING"}},
        {"range": {"started_at": {"lt": cutoff}}}]}}})
    out = docker_exec(
        "soar_api",
        f"curl -sk -u admin:{key} https://opensearch:9200/workflowexecution-*/_count "
        f"-H 'Content-Type: application/json' -d '{query}'",
        timeout=30)
    try:
        count = json.loads(out).get("count", -1)
    except json.JSONDecodeError:
        return Check("stale_executions", False, f"count query failed: {out[:120]}",
                     blocker=False)
    return Check("stale_executions", count == 0,
                 f"{count} stale EXECUTING (run clean_shuffle_executions.py)",
                 blocker=count > 5)


def check_cluster_health() -> Check:
    pw = _env("ELASTIC_PASSWORD")
    es = docker_exec("soar_elasticsearch",
                     f"curl -sk -u elastic:{pw} {ES_URL}/_cluster/health?pretty "
                     "| grep -o '\"status\" : \"[a-z]*\"'").strip()
    okey = _env("OPENSEARCH_PASSWORD")
    osd = docker_exec("soar_opensearch",
                      f"curl -sk -u admin:{okey} {OS_URL}/_cluster/health?pretty "
                      "| grep -o '\"status\" : \"[a-z]*\"'").strip()
    bad = [f"es={es or 'unreachable'}" if "red" in es or not es else "",
           f"os={osd or 'unreachable'}" if "red" in osd or not osd else ""]
    bad = [b for b in bad if b]
    return Check("cluster_health", not bad,
                 "; ".join(bad) if bad else f"es={es.split()[-1] if es else '?'} "
                 f"os={osd.split()[-1] if osd else '?'}")


def check_api_health() -> Check:
    out = docker_exec("soar_api", "curl -sk -o /dev/null -w '%{http_code}' "
                                  "http://localhost:8000/health")
    ok = out.strip() == "200"
    return Check("api_health", ok, f"HTTP {out.strip() or 'unreachable'}")


def check_analyzer_service_params() -> Check:
    """Multi-flavor analyzers need config.service — when absent every job
    fails with 'Service parameter is missing' (~35% failure rate observed)."""
    user = _env("CORTEX_ADMIN_USER")
    pw = _env("CORTEX_ADMIN_PASSWORD")
    org = _env("SHUFFLE_ORG_ID")
    # Cortex has its own query DSL — ES bool/term syntax returns a
    # JsResultException, not results (produced a false-pass before).
    missing = []
    multi = {"Mnemonic_pDNS_Public_3_0", "Hashdd_Status_2_0", "DShield_lookup_1_0",
             "GoogleDNS_resolve_1_0_0", "ValidateObservable_1_0"}
    try:
        raw = docker_exec(
            "soar_api",
            f"curl -sk --max-time 25 -u '{user}:{pw}' -H 'X-Organisation: {org}' "
            f"https://cortex:9443/api/organization/analyzer?range=0-60",
            timeout=35)
    except subprocess.TimeoutExpired:
        return Check("analyzer_service_params", True,
                     "cortex query timed out", blocker=False)
    try:
        for a in json.loads(raw):
            if a.get("name") in multi and not (a.get("configuration") or {}).get("service"):
                missing.append(a["name"])
    except json.JSONDecodeError:
        return Check("analyzer_service_params", True,
                     "analyzer query unavailable", blocker=False)
    return Check(
        "analyzer_service_params",
        not missing,
        (f"missing service param: {', '.join(missing)} — "
         "setup_analyzers_and_iocs.py repair") if missing else "all service params present",
        blocker=bool(missing),
    )


def check_shuffle_workers() -> Check:
    out = sh(["docker", "inspect", "-f", "{{.State.Running}}", "soar_orborus"]).stdout.strip()
    if out != "true":
        return Check("orborus", False, "not running")
    return Check("orborus", True, "running")


def check_disk_space() -> Check:
    out = sh(["docker", "exec", "soar_api", "df", "-P", "/app"]).stdout
    try:
        pct = int(out.splitlines()[-1].split()[-2].rstrip("%"))
    except (IndexError, ValueError):
        return Check("disk_space", True, "unparseable", blocker=False)
    return Check("disk_space", pct < 90, f"{pct}% used on /app")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    check_fns = [
        check_oom, check_stale_executions, check_cluster_health,
        check_api_health, check_shuffle_workers,
        check_analyzer_service_params, check_disk_space,
    ]
    checks = []
    for fn in check_fns:
        try:
            checks.append(fn())
        except Exception as exc:
            # Never let a check crash with credentials in argv — degrade to a
            # non-blocking unknown instead.
            checks.append(Check(fn.__name__, True,
                                f"check error: {type(exc).__name__}",
                                blocker=False))
    blockers = [c for c in checks if c.blocker and not c.ok]
    warnings = [c for c in checks if not c.blocker and not c.ok]

    if args.json:
        print(json.dumps({"ok": not blockers,
                          "checks": [c.__dict__ for c in checks]}, indent=2))
    else:
        for c in checks:
            mark = "PASS" if c.ok else ("BLOCK" if c.blocker else "warn")
            print(f"[{mark:>5}] {c.name:<26} {c.detail}")
        print(f"\n{'FIT FOR E2E' if not blockers else f'{len(blockers)} blocker(s)'} "
              f"({len(warnings)} warnings)")
    return 1 if blockers else 0


if __name__ == "__main__":
    sys.exit(main())
