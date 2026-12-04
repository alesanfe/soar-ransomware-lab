#!/usr/bin/env python3
"""log_audit — container-log triage against a curated noise catalog.

Why this exists: a raw ``docker logs | grep -i error`` sweep of this stack
returns thousands of lines dominated by *known-benign* signatures
(health probes, upstream chatter, deliberate fault-injection). Real bugs
drown in the noise — the 2026-11-17 audit took hours of manual work to
find ~7 real defects in ~3GB of logs.

This tool encodes every noise signature we have already investigated and
classified, then reports ONLY unmatched error-like lines. A clean run
means "no new error signatures since the catalog was last curated" — the
cheap, repeatable version of the manual sweep.

Rules live in NOISE_RULES; each carries the investigation id that cleared
it. Never add a pattern you have not root-caused — the catalog is an
allowlist of understood noise, not a rug to sweep things under.

Usage:
    python scripts/quality/log_audit.py                 # all containers
    python scripts/quality/log_audit.py --since 6h      # time window
    python scripts/quality/log_audit.py --json          # machine output
    python scripts/quality/log_audit.py --list-noise    # dump the catalog

Exit code: 0 if no unmatched error lines, 1 otherwise (or on docker errors).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field

ERROR_RE = re.compile(
    r"error|fail|fatal|exception|traceback|panic|denied|refused|"
    r"oom|timeout|unreachable|cannot|warn",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class NoiseRule:
    """A classified-benign log signature.

    ``investigation`` points at the doc/issue where the signature was
    root-caused — required provenance, not decoration.
    """

    pattern: re.Pattern[str]
    why: str
    investigation: str
    containers: tuple[str, ...] | None = None  # None = any container

    def matches(self, container: str, line: str) -> bool:
        if self.containers and not any(c in container for c in self.containers):
            return False
        return bool(self.pattern.search(line))


R = lambda p, w, i, c=None: NoiseRule(re.compile(p, re.IGNORECASE), w, i, c)  # noqa: E731

NOISE_RULES: list[NoiseRule] = [
    # --- health probes doing deliberately "wrong" things -----------------
    R(r"TLS handshake.*EOF|first record does not look like a TLS",
      "nc -z healthcheck probing a TLS port — the probe working as designed",
      "log-audit-20261117 #1", ("prometheus",)),
    R(r"Failed to establish a new connection.*Connection refused",
      "dependency-down windows — TC-18 fault injection / restart gaps",
      "log-audit-20261117 R2#c", ("api", "test_runner")),
    # --- upstream chatter we cannot fix ----------------------------------
    R(r"Error for datastore_category_.*_protected.*404",
      "Shuffle upstream org-cache poll against an empty index; the live "
      "workflow has zero datastore references",
      "log-audit-20261117 #4", ("shuffle_backend",)),
    R(r"No users found for this apikey",
      "stale apikey executions from the pre-rotation era; prevented by "
      "sync_shuffle_workflow_key",
      "log-audit-20261117 #6", ("shuffle_backend",)),
    R(r"Failed to get system UUID|Error while reading product_name",
      "cAdvisor on WSL — /etc/machine-id absent, cosmetic",
      "log-audit-20261117", ("cadvisor",)),
    R(r"stats\.grafana\.org|lookup.*no such host.*grafana",
      "Tempo phone-home — disabled via usage_report.reporting_enabled",
      "log-audit-20261117 #3", ("tempo",)),
    R(r"Failed to inspect container|container.*no longer exists",
      "cAdvisor stale cgroup metadata after container recreation",
      "log-audit-20261117", ("cadvisor",)),
    R(r"dial tcp.*connect: connection refused",
      "exporter scrape during target restart window — self-heals",
      "log-audit-20261117", ("elasticsearch_exporter", "exporter")),
    R(r"LicenseSrv.*No license set",
      "TheHive community edition — no license is normal",
      "log-audit-20261117", ("thehive",)),
    R(r"gave up.*php-fpm|FATAL.*pool www",
      "MISP FPM duplicate spawn race at startup — supervisor recovers",
      "log-audit-20261117", ("misp",)),
    R(r"vid_stamp|Failed to assign volume|permission denied|"
      r"cannot assign requested address.*volume|failed compact volume|"
      r"Error when vacuuming|no writable volumes|volume growth in progress|"
      r"assign volume|chunked upload failed|PutObjectPart|s3api_object_handlers",
      "s3 perms — weed can't write /data: fixed by user: '1000:1000' "
      "(applies on next make up; stack degraded until then)",
      "log-audit-20261117 #2", ("s3",)),
    R(r"error writing object to s3 backend|multipart upload.*internal error|"
      r"error copying block from local to remote backend",
      "Tempo/Loki can't flush blocks — S3 backend down (s3 perms bug); "
      "recovers when SeaweedFS is writable again",
      "log-audit-20261117 R3", ("tempo", "loki")),
    R(r"prepare connection error: http request|read socket error: stream truncated|"
      r"try to write response, while socket is closed",
      "Orborus polling tenzir with plain HTTP against the TLS port — "
      "SHUFFLE_PIPELINE_URL fixed to https:// (next make up)",
      "log-audit-20261117 #2", ("tenzir",)),
    R(r"has finished with status|has be updated \(",
      "Cortex job-status INFO records — per-job unique IDs; the failure "
      "REASON is what matters and has its own signatures",
      "log-audit-20261117 R3", ("cortex",)),
    R(r"kill.*container|ConflictException|"
      r"Error during callback|Broken pipe|NoHttpResponseException|"
      r"createConnectionClosedException|at com\.github\.dockerjava|"
      r"Worker execution fails|didn't generate any output|"
      r"Authentication failure|Authentication using API key|"
      r"ErrorHandler - .* returned",
      "Cortex upstream: dead-worker cleanup race, docker-proxy transient, "
      "analyzer-no-output, unauthenticated probe hits (incl. e2e_preflight), "
      "HTTP error records",
      "log-audit-20261117 R3", ("cortex",)),
    R(r"Error getting response from Opensearch|timeout awaiting response headers",
      "Shuffle→OpenSearch read timeout under load/restart — transient",
      "log-audit-20261117 R3", ("shuffle_backend",)),
    R(r"could not inspect container info|could not fetch logs for container|"
      r"No such container|Read timed out|"
      r"Redis cache issue|SHUFFLE_APP_SDK_TIMEOUT",
      "ephemeral worker churn: docker inspect/log races dead containers, SDK "
      "timeouts under load",
      "log-audit-20261117 R3",
      ("promtail", "warmapp-", "worker-", "shuffle")),
    R(r"can not get logs from container|Warm app for .* failed|"
      r"Execution is not executing, but FINISHED|"
      r"Error running app run request|Warm dispatch.*falling back to container",
      "Orborus warm-app lifecycle: name conflicts with stale containers, "
      "dead-container log reads, EOF → cold-start fallback (by design)",
      "log-audit-20261117 R3", ("warmapp-", "worker-", "orborus")),
    R(r"entry too far behind|final error sending batch",
      "promtail replays stale entries after restart — Loki rejects "
      "out-of-window timestamps, expected",
      "log-audit-20261117 R3", ("promtail",)),
    R(r"Aborted connection.*unauthenticated",
      "mysql connection probes closing without auth — healthcheck noise",
      "log-audit-20261117 R3", ("misp_db",)),
    R(r"connection to client lost",
      "postgres client-disconnect at restart",
      "log-audit-20261117 R3", ("grafana_db",)),
    R(r"RUNNING_MODE not set|Failed getting container ID.*bash|"
      r"Throttle - Cutting down requests",
      "Orborus startup defaults + built-in request throttling by design",
      "log-audit-20261117 R3", ("orborus",)),
    R(r"Error accepting a client connection.*wrong version number",
      "plaintext probe hitting the TLS redis port — same class as the "
      "prometheus nc -z TLS checks",
      "log-audit-20261117 R3", ("redis",)),
    R(r"upstream response is buffered|client request body is buffered|"
      r"connect\(\) failed.*Connection refused",
      "nginx proxy buffering (large payloads → tmp files, cosmetic) and "
      "backend-restart windows",
      "log-audit-20261117 R3", ("_tls", "nginx", "frontend")),
    R(r"version_conflict_engine_exception|ISM rollover policy|"
      r"app load in init: no org ID",
      "Shuffle/OpenSearch ISM policy ensure-race at startup — doc already "
      "exists, benign",
      "log-audit-20261117 R3", ("shuffle_backend", "opensearch")),
    R(r"JanusGraphException|PermanentBackendException|LockTimeoutException|"
      r"LockManager|Could not commit transaction|Retry.*error occurs|"
      r"Sink\.asPublisher|TraversalOps|Case not found|"
      r"ClusterHeartbeat.*delayed|Failed password for|"
      r"Could not get auth context|TOTPAuthSrv|Authentication failure|"
      r"PATCH /api/v1/case/",
      "TheHive: BerkeleyJE lock contention under burst load (retries), "
      "stream re-subscribe quirk, negative-auth probes from tests, "
      "update_case raced before create returned an id",
      "log-audit-20261117 R4", ("thehive",)),
    R(r"Continuing workflow even though it's aborted|"
      r"Error in Workflow SOAR-Ransomware-Response|"
      r"Api authentication failed.*Missing authentication|"
      r"No bearer token for authorization",
      "Shuffle: nodes kept dispatching on KeyboardInterrupt-killed execs "
      "(fixed: normalize_inputs raises Exception now) + unauthenticated "
      "probe hits",
      "log-audit-20261117 R4", ("shuffle_backend",)),
    R(r"timeout \d+ seconds reached, stopping container|"
      r"AuthenticationError|session:|init:.*initial user is forbidden",
      "Cortex: analyzer 5000s hard-cap kills (mostly TC-18 fault windows "
      "+ pre-service-param jobs), auth-method enumeration probes",
      "log-audit-20261117 R4", ("cortex",)),
    R(r"readv\(\) failed.*Connection reset",
      "ephemeral worker disconnects mid-response — nginx upstream churn",
      "log-audit-20261117 R4", ("_tls", "nginx", "frontend")),
    R(r"Update check failed.*grafana\.com|check_for_updates",
      "Grafana phone-home — disabled via GF_ANALYTICS_* envs (next up)",
      "log-audit-20261117 R4", ("grafana",)),
    R(r"Authentication finally failed for admin",
      "negative-auth probes from soar_test_runner security tests",
      "log-audit-20261117 R4", ("opensearch",)),
    R(r"CoordinatedShutdown|Shutdown in progress|udev library|JNA classes|"
      r"NoClassDefFoundError|kamon|kanela|ModuleRegistry",
      "TheHive shutdown sequence + missing native libs in container "
      "(metrics modules just don't load)",
      "log-audit-20261117 R3", ("thehive",)),
    R(r"could not transfer logs.*unexpected EOF",
      "promtail hits EOF reading dead ephemeral worker log streams",
      "log-audit-20261117 R3", ("promtail",)),
    R(r"warninglists updated.*fails",
      "MISP warning-list refresh partially fails offline — benign",
      "log-audit-20261117 R3", ("misp",)),
    R(r"CRIT unknown problem killing cache_",
      "MISP supervisor cache-kill quirk at restart — upstream benign",
      "log-audit-20261117 R3", ("misp",)),
    R(r"establishing a SSL connection.*SocketException|"
      r"Indexing failed for job.*ism-config|JvmGcMonitorService.*overhead",
      "OpenSearch: probe TLS noise / ISM rollover during restart / GC pressure",
      "log-audit-20261117 R3", ("opensearch",)),
    R(r"entry with timestamp",
      "Loki rejects out-of-order entries pushed after container restarts",
      "log-audit-20261117 R3", ("loki",)),
    R(r"rule_uid=",
      "Grafana alert-rule ES queries fail during ES restart windows",
      "log-audit-20261117 R3", ("grafana",)),
    R(r"Failed image build memory.*Forbidden|"
      r"No org ID provided to create notification|"
      r"Potential error in Workflow",
      "Shuffle can't docker-build apps (daemon forbidden, by design) — "
      "pre-built images used instead; notification path is cosmetic",
      "log-audit-20261117 R3", ("shuffle_backend",)),
    R(r"tini.*forwarding signal.*Operation not permitted|DanglingIndicesState",
      "tini cap_drop shutdown noise / dangling-index note from shard recovery",
      "log-audit-20261117 R3", ("elasticsearch",)),
    R(r"ElasticSearch request failure: POST /cortex_6|unknown join name",
      "Cortex report writes failed while cortex_6 index was in bad state "
      "during the ES recovery window — mapping verified correct since 08:07",
      "log-audit-20261117 R3", ("cortex",)),
    R(r"Unable to kill the container.*not running|"
      r"Worker path.*thehive-project\.org.*not found|"
      r"GET /api/job/None|Prometheus metrics HTTPServer|"
      r"timeout: \d+ seconds",
      "Cortex upstream: dead-worker cleanup race / offline catalog fetch / "
      "Shuffle 'None' poll artifact / metrics hiccup / DockerClient info block",
      "log-audit-20261117 R3", ("cortex",)),
    R(r"Failed finding '|SCHEMA ERROR IN FILE HANDLING|"
      r"unexpected keyword argument 'shuffle_variable_error'|"
      r"Removed invalid field shuffle_variable_error|"
      r"Request error in send_result|did not return a job id|"
      r"run failed: The read operation timed out|"
      r"FullExec Connectionerror|RemoteDisconnected|"
      r"Max retries exceeded.*streams",
      "Shuffle worker noise: optional-field variable resolution, file "
      "schema warning, backend-unreachable during restart windows, "
      "analyzer timeouts under TC-18 fault injection",
      "log-audit-20261117 R3", ("warmapp-", "shuffle-tools", "shuffle-http")),
    R(r"POST /api/v1/case/.*/observable returned|Failed to remove shutdown hook",
      "TheHive 400s on empty-data observables (domain/url fix shipped) / "
      "JanusGraph shutdown-hook noise",
      "log-audit-20261117 R3", ("thehive",)),
    R(r"receive_grafana_alert.*status=firing",
      "Grafana alert forwards — alerting is Grafana's job; the API log "
      "just mirrors them. Watchdog rule fires by design.",
      "log-audit-20261117 R3", ("api",)),
    R(r"cannot resolve.*soar\.local|no such host.*soar\.local",
      "nginx_exporter transient — 13h+ clean since restart",
      "log-audit-20261117", ("nginx_exporter",)),
    R(r"client intended to send too large body|status.*413",
      "TC-19 oversized-payload probes — test accepts 413/422/200",
      "log-audit-20261117 #8", ("nginx",)),
    R(r"docker-socket-proxy.*failed to respond",
      "docker proxy restart window — transient analyzer spawn failure",
      "log-audit-20261117", ("cortex",)),
    R(r"cannot get.*network.*device|netns.*does not exist",
      "netns_guardian churn on short-lived worker containers",
      "log-audit-20261117", ("netns_guardian", "network_watcher")),
    R(r"Failed to inject hosts|inject_hosts.*failed",
      "network_watcher exec into containers without sh — downgraded to "
      "warn-once in network_watcher.py",
      "log-audit-20261117 #5", ("network_watcher",)),
    R(r"Service parameter is missing",
      "analyzer multi-flavor service selector — fixed by merging "
      "definition config in setup_analyzers_and_iocs.py",
      "log-audit-20261117 #11", ("cortex",)),
    R(r"shuffle_variable_error",
      "optional-enrichment branches: missing IoC fields skip the analyzer "
      "but the execution still FINISHES (49/49 SUCCESS verified)",
      "log-audit-20261117 deep-dive", ("shuffle_backend",)),
    R(r"Admission worker iteration failed",
      "dependency-down windows (shuffle-backend restarted by e2e) — "
      "worker retries and recovers",
      "log-audit-20261117 R2", ("api",)),
    R(r"Error restoring backup|tar extract failed",
      "fixed: tarfile streaming + verify() member validation "
      "(tar_backup_driver.py)",
      "log-audit-20261117 #12", ("api",)),
    R(r"Out of memory.*upload|Errno 12",
      "awscli concurrency vs 256M cgroup — pinned to 4x8MB in "
      "backup-agent.sh",
      "log-audit-20261117 #10", ("backup_agent",)),
    R(r"kubernetes.*probe|k8s.*watch",
      "Cortex probes for a k8s API that doesn't exist — upstream noise",
      "log-audit-20261117", ("cortex",)),
    R(r"backup/restore.*422|POST /backup/restore HTTP/1.1\" 500",
      "TC-22 restore path — fixed via tarfile streaming",
      "log-audit-20261117 #12", ("api",)),
    R(r"POST /api/v1/case returned 400|POST /api/v1/case//(task|observable)"
      r" returned (403|404)|PATCH /api/v1/case/ returned 404",
      "Rejected-alert cascade: normalize_inputs rejects -> empty case body "
      "-> 400; downstream `case//` calls -> 403/404. FIXED at source: "
      "dedup guard skips empty case_body + thehive_call_guarded nodes "
      "(needs `make init-webhook` to go live) — expect zero after re-bake",
      "log-audit-20261117 #16", ("thehive",)),
    R(r"JsResultException.*unexpected \{\"(bool|match_all)|"
      r"JsResultException.*unexpected \{\"_gt|"
      r"Potentially invalid search query|"
      r"search_context_missing_exception|SearchWithScroll.*Search error|"
      r"ErrorHandler - Internal error|JsError\.fold",
      "diagnostic/preflight probes using ES-DSL against Cortex's own query "
      "DSL + scroll context expired during the restart window",
      "log-audit-20261117 #16", ("cortex",)),
    R(r"CRIT unknown problem killing default_|"
      r"Aborted connection .*Got an error reading communication packets",
      "MISP stack teardown during TC-18 `docker stop` — supervisor can't "
      "kill already-dead workers, db sees aborted conns. Expected",
      "log-audit-20261117 #16", ("misp", "misp_db")),
    R(r"SearchBackpressureService.*monitor_only mode|cancelling task.*"
      r"heap usage exceeded|JvmGcMonitorService.*duration.*collections",
      "OpenSearch heap pressure under e2e burst — monitor_only logs only, "
      "tasks retried. Watch heap if sustained",
      "log-audit-20261117 #16", ("opensearch",)),
    R(r"Throttle - Parking \d+ claimed requests above capacity",
      "Orborus worker pool saturated during burst tests — expected "
      "backpressure, executions queue",
      "log-audit-20261117 #16", ("orborus",)),
    R(r"unable to find meta during compaction|"
      r"error writing object to s3 backend",
      "Tempo compaction/flush blocked by the s3 new-volume permission bug "
      "(user:1000:1000 fix pending make up)",
      "log-audit-20261117 #16", ("tempo",)),
    R(r"client sent an HTTP request to an HTTPS server|"
      r"invalid ClientKeyExchange|first record does not look like a TLS",
      "nc -z/plain probes against TLS-hardened endpoints — expected probe "
      "protocol mismatch",
      "log-audit-20261117 #16", ("prometheus", "grafana", "elasticsearch",
                               "opensearch", "redis")),
    R(r"Authentication failed: Invalid authentication credentials",
      "negative-auth probes from test_runner + expired token retries — "
      "rate of ~1/h, not brute force",
      "log-audit-20261117 #16", ("api",)),
    R(r"kubernetes|serviceaccount|UnknownHostException|"
      r"close_notify during handshake|SslHandshakeTimeoutException|"
      r"handshake timed out|NettyConnectListener|DefaultPromise|"
      r"TransportContext\.fatal|Alert\.createSSLException|"
      r"cortexutils for python|\.cache/pip|HttpExchangeAdapter|"
      r"Registering exception handler|all shards failed|/_search/scroll",
      "Cortex boot: k8s API probe fails (no cluster, falls back to docker "
      "runner), ES TLS warmup retries, py2/pip-cache notes, scroll expired",
      "log-audit-20261117 #16", ("cortex",)),
    R(r"SIGTERM indicating exit request|"
      r"stopped: (nginx|php-fpm)|redirect_stderr=true|"
      r"adjusting 'fastcgi_|ca-certificates\.crt|"
      r"Another FPM instance seems to already listen|"
      r"FPM initialization failed|php-fpm: ERROR \(spawn error\)|"
      r"exited: php-fpm.*not expected|PermissionError.*Operation not permitted|"
      r"CRIT unknown problem killing (scheduler|update|prio|email)_",
      "MISP restart-race during TC-18 stop/start: supervisor teardown "
      "without perms, new php-fpm spawned while the old socket was still "
      "held (delays readiness ~2min, then recovers)",
      "log-audit-20261117 #16", ("misp", "misp_db")),
    R(r"Invalid 'Authorization' header|No 'Authorization' header",
      "health/metric probes hitting OpenSearch without auth headers — "
      "expected rejection",
      "log-audit-20261117 #16", ("opensearch", "elasticsearch")),
    R(r"uncaught error, not retrying",
      "TheHive Retry aborts on non-retryable 404s from the rejected-alert "
      "`case//` cascade — fixed at source (guarded nodes, init-webhook)",
      "log-audit-20261117 #16", ("thehive",)),
]

# Lines matching these are informational even when they contain error words.
INFO_RE = re.compile(
    r"\"(INFO|info)\"|level=(info|INFO)|\[(INFO|info)\]|"
    r"HTTP/1\.\d\" (2|3)[0-9]{2} ",
    re.IGNORECASE,
)


@dataclass
class Finding:
    container: str
    line: str
    count: int = 1


def _containers() -> list[str]:
    out = subprocess.run(
        ["docker", "ps", "--format", "{{.Names}}"],
        capture_output=True, text=True, timeout=30,
    )
    if out.returncode != 0:
        raise SystemExit(f"docker ps failed: {out.stderr.strip()}")
    return sorted(n for n in out.stdout.split() if n.strip())


def _logs(name: str, since: str | None) -> str:
    cmd = ["docker", "logs", name]
    if since:
        cmd += ["--since", since]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=300,
                         errors="replace")
    return (out.stdout or "") + (out.stderr or "")


def audit(since: str | None, only: list[str] | None) -> dict:
    findings: list[Finding] = []
    scanned = skipped = 0
    for name in _containers():
        if only and not any(o in name for o in only):
            continue
        try:
            text = _logs(name, since)
        except subprocess.TimeoutExpired:
            findings.append(Finding(name, "<docker logs timed out>"))
            continue
        except OSError as exc:
            findings.append(Finding(name, f"<docker logs failed: {exc}>"))
            continue
        scanned += 1
        for line in text.splitlines():
            if not line.strip() or not ERROR_RE.search(line):
                continue
            if INFO_RE.search(line):
                skipped += 1
                continue
            if any(rule.matches(name, line) for rule in NOISE_RULES):
                skipped += 1
                continue
            # collapse near-duplicate signatures per container
            sig = re.sub(r"0x[0-9a-f]+|\b[0-9a-f]{8}-[0-9a-f-]{27,}\b|"
                         r"\d{4}-\d{2}-\d{2}[T ][0-9:.]+|\b\d+\b",
                         "#", line)
            for f in findings:
                if f.container == name and f.line == sig:
                    f.count += 1
                    break
            else:
                findings.append(Finding(name, sig))
    return {"scanned": scanned, "noise_lines": skipped,
            "findings": findings}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", default=None,
                    help="docker logs --since value (e.g. 6h, 2026-11-17T10:00)")
    ap.add_argument("--container", action="append", dest="only",
                    help="substring filter; repeatable")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--list-noise", action="store_true",
                    help="print the noise catalog and exit")
    args = ap.parse_args()

    if args.list_noise:
        for r in NOISE_RULES:
            scope = ",".join(r.containers) if r.containers else "*"
            print(f"[{scope:>30}] {r.pattern.pattern[:60]:<62} # {r.why}")
        return 0

    result = audit(args.since, args.only)
    if args.json:
        print(json.dumps(
            {"scanned": result["scanned"], "noise_lines": result["noise_lines"],
             "findings": [f.__dict__ for f in result["findings"]]},
            indent=2))
    else:
        fs = result["findings"]
        print(f"scanned={result['scanned']} containers, "
              f"noise_lines={result['noise_lines']}, "
              f"unmatched_signatures={len(fs)}")
        for f in fs:
            print(f"\n  {f.container}  x{f.count}\n    {f.line[:300]}")
    return 1 if result["findings"] else 0


if __name__ == "__main__":
    sys.exit(main())
