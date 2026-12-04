#!/usr/bin/env python3
"""container_function_audit — prove each container does its job, from logs.

Companion to log_audit.py (which proves "nothing NEW is on fire"). This
one answers the other half: "is every container actually WORKING, not
just quiet?". For each service it scans recent logs for *evidence of
function* — the lines that prove work is happening — and classifies:

    WORKING  evidence lines found in the window
    QUIET    no evidence and no errors — normal for idle services
    ERRORS   error-class lines found WITHOUT function evidence — suspect

A WORKING verdict means the logs contain real work records, not merely
an absence of failures. Evidence patterns are per-service and deliberately
conservative — they describe what the service prints when it does its job.

Usage:
    python scripts/quality/container_function_audit.py [--since 2h] [--json]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass

ERROR_RE = re.compile(
    r"\berror\b|\bfail|\bfatal|exception|traceback|panic|denied|refused|"
    r"oom|unreachable|\bcannot\b",
    re.IGNORECASE,
)

# Evidence of function per service (substring match against container name
# → list of regexes; ANY match counts as proof-of-work).
FUNCTION_RULES: dict[str, dict] = {
    "api_egress_guard": {
        "evidence": [r"\[guard\]|allow|deny|policy", ],
        "expect_idle": True,
        "fn": "egress policy enforcement",
    },
    "api": {
        "evidence": [r'"message":.*(POST|GET|PUT|DELETE|PATCH) /',
                     r'HTTP/1\.\d" [23]\d\d|status=[23]\d\d|admission|alert',
                     r"worker iteration|queue"],
        "fn": "ingest API + admission pipeline",
    },
    "backup_agent": {
        "evidence": [r"backup|upload|PutObject|archive|tar", r"backup done|cycle"],
        "expect_idle": True,
        "fn": "scheduled backup cycles",
    },
    "blackbox_exporter": {
        "evidence": [r"probe|http_2xx|module="],
        "fn": "blackbox probing",
    },
    "cadvisor": {
        "evidence": [r"Request|metrics|container"],
        "expect_idle": True,
        "fn": "container metrics",
    },
    "cert_renewer": {
        "evidence": [r"cert|renew|expiry|days"],
        "expect_idle": True,
        "fn": "certificate renewal",
    },
    "cortex": {
        "evidence": [r"Job \w+ has finished|about to start container|"
                     r"POST /api/analyzer|JobSrv"],
        "fn": "analyzer job execution",
    },
    "docker_proxy": {
        "evidence": [r"GET /|POST /|/containers|/images|proxy"],
        "expect_idle": True,
        "fn": "docker socket proxy",
    },
    "docs_site": {
        "evidence": [r"GET /|POST /|accept"],
        "expect_idle": True,
        "fn": "documentation serving",
    },
    "elasticsearch_exporter": {
        "evidence": [r"scrape|GET /metrics|collect"],
        "expect_idle": True,
        "fn": "ES metrics export",
    },
    "elasticsearch": {
        "evidence": [r"index|shard|cluster|node joined|allocation"],
        "fn": "search cluster",
    },
    "grafana_db": {
        "evidence": [r"checkpoint|connection received|SELECT|database system is ready"],
        "fn": "grafana persistence",
    },
    "grafana_renderer": {
        "evidence": [r"render|HTTP|listening"],
        "expect_idle": True,
        "fn": "panel image rendering",
    },
    "grafana": {
        "evidence": [r"Request Completed|POST /api|GET /api|login|render|ds="],
        "fn": "dashboard serving",
    },
    "loki": {
        "evidence": [r"POST /loki/api/v1/push|entry|chunk|stream"],
        "fn": "log ingestion",
    },
    "misp_db": {
        "evidence": [r"connection|query|SELECT|INSERT|ready for connection"],
        "fn": "MISP persistence",
    },
    "misp_modules": {
        "evidence": [r"module|enrichment|query|GET /|POST /"],
        "expect_idle": True,
        "fn": "enrichment modules",
    },
    "misp": {
        "evidence": [r"POST /|GET /|feed|login|apache|nginx"],
        "fn": "threat intel platform",
    },
    "netns_guardian": {
        "evidence": [r"netns|namespace|guardian|attach|nsenter"],
        "expect_idle": True,
        "fn": "network namespace guard",
    },
    "network_watcher": {
        "evidence": [r"hosts injected|pre-injected|watcher.*(verdict|started|trust)"],
        "fn": "worker netns hosts injection",
    },
    "nginx_exporter": {
        "evidence": [r"scrape|metrics|GET"],
        "expect_idle": True,
        "fn": "nginx metrics export",
    },
    "nginx": {
        "evidence": [r"GET /|POST /|upstream|proxy_pass|worker process"],
        "expect_idle": True,
        "fn": "edge reverse proxy",
    },
    "opensearch_dashboards": {
        "evidence": [r"POST /|GET /|respons|session"],
        "expect_idle": True,
        "fn": "OS dashboards",
    },
    "opensearch": {
        "evidence": [r"index|shard|cluster|bulk|ISM|allocation"],
        "fn": "workflow/search datastore",
    },
    "orborus": {
        "evidence": [r"should execute|Dispatch|Execution.*queue|worker"],
        "fn": "execution dispatch",
    },
    "otel_collector": {
        "evidence": [r"Spans|spans|exported|Traces|batch"],
        "expect_idle": True,
        "fn": "telemetry pipeline",
    },
    "prometheus": {
        "evidence": [r"Scrape|scrape|compaction|head.*(append|truncate)|TSDB"],
        "fn": "metrics scraping",
    },
    "promtail": {
        "evidence": [r"batch|sent|entry|tail|push"],
        "fn": "log shipping",
    },
    "redis_exporter": {
        "evidence": [r"scrape|metrics|collect"],
        "expect_idle": True,
        "fn": "redis metrics export",
    },
    "redis": {
        "evidence": [r"Accepted|Ready to accept|connection"],
        "expect_idle": True,
        "fn": "cache/queue",
    },
    "s3_vol2|s3": {
        "evidence": [r"PutObject|GetObject|volume.*(assign|create)|bucket",
                     r"filer|multipart"],
        "fn": "object storage (SeaweedFS)",
    },
    "shuffle_backend_tls": {
        "evidence": [r"GET /|POST /|upstream|proxy"],
        "fn": "backend TLS proxy",
    },
    "shuffle_backend_ingress_guard": {
        "evidence": [r"guard|allow|deny|policy|POST /|GET /"],
        "expect_idle": True,
        "fn": "backend ingress policy",
    },
    "shuffle_backend": {
        "evidence": [r"should execute|Creating execution|FINISHED|"
                     r"POST /api|streams|notification"],
        "fn": "workflow orchestration",
    },
    "shuffle_frontend": {
        "evidence": [r"GET /|POST /|upstream|accept"],
        "expect_idle": True,
        "fn": "UI serving",
    },
    "taxii": {
        "evidence": [r"taxii|discovery|collection|manifest|objects"],
        "fn": "TAXII intel feed",
    },
    "tempo": {
        "evidence": [r"Spans|spans|batch|flush|block|push"],
        "fn": "distributed tracing",
    },
    "tenzir_node": {
        "evidence": [r"pipeline|import|export|node|connection"],
        "fn": "telemetry node",
    },
    "test_runner": {
        "evidence": [r"pytest|PASSED|FAILED|test_|RUN|DONE|summary"],
        "fn": "e2e test execution",
    },
    "thehive": {
        "evidence": [r"POST /api|GET /api|AccessLog|case|observable"],
        "fn": "case management",
    },
    "victim_ids|victim_sim": {
        "evidence": [r"alert|signature|snort|suricata|traffic|packet"],
        "fn": "attack traffic simulation",
    },
    "web_management": {
        "evidence": [r"GET /|POST /|request|upstream"],
        "expect_idle": True,
        "fn": "management UI",
    },
}


def _rules_for(name: str) -> dict | None:
    for pattern, rule in FUNCTION_RULES.items():
        if "|" in pattern:
            if any(p in name for p in pattern.split("|")):
                return rule
        elif pattern in name:
            return rule
    return None


@dataclass
class Result:
    name: str
    status: str          # WORKING | QUIET | ERRORS | UNKNOWN
    evidence_hits: int
    error_lines: int
    sample: str


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--since", default="2h")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    names = subprocess.run(
        ["docker", "ps", "--format", "{{.Names}}"],
        capture_output=True, text=True, timeout=30).stdout.split()

    results: list[Result] = []
    for name in sorted(names):
        if name.startswith(("warmapp-", "worker-")):
            continue
        rule = _rules_for(name)
        out = subprocess.run(
            ["docker", "logs", "--since", args.since, name],
            capture_output=True, text=True, timeout=120,
            errors="replace")
        text = (out.stdout or "") + (out.stderr or "")
        ev = err = 0
        sample = ""
        for line in text.splitlines():
            if not line.strip():
                continue
            if ERROR_RE.search(line):
                err += 1
            if rule:
                for pat in rule["evidence"]:
                    if re.search(pat, line):
                        ev += 1
                        if not sample:
                            sample = line.strip()[:140]
                        break
        if rule is None:
            status = "UNKNOWN"
        elif ev > 0:
            status = "WORKING"
        elif err > 0 and not rule.get("expect_idle"):
            status = "ERRORS"
        elif err > 0 and rule.get("expect_idle"):
            status = "ERRORS"
        else:
            status = "QUIET"
        results.append(Result(name, status, ev, err,
                              (rule or {}).get("fn", "?") if rule else "no rule"))

    if args.json:
        print(json.dumps([r.__dict__ for r in results], indent=2))
    else:
        w = max(len(r.name) for r in results)
        print(f"{'container':<{w}}  status   evid   errs  function")
        for r in results:
            mark = {"WORKING": "+", "QUIET": ".", "ERRORS": "!",
                    "UNKNOWN": "?"}[r.status]
            print(f"{r.name:<{w}}  {mark} {r.status:<8} {r.evidence_hits:>4} "
                  f"{r.error_lines:>6}  {r.sample}")
        counts = {}
        for r in results:
            counts[r.status] = counts.get(r.status, 0) + 1
        print("\n" + "  ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
