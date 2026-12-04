#!/usr/bin/env python3
"""Unified E2E cleanup — wipe run artifacts across every subsystem.

Closes the E2E-ISO-002 gap: ``clean_shuffle_executions.py`` and
``clean_thehive_cases.py`` already cover their own domains, but Cortex
jobs and Grafana artifacts created by tests were never cleaned, and
there was no single entry point scoped by ``--correlation-id``.

Scope per subsystem:

- **TheHive** — cases tagged ``alert_id:<id>`` (or all, with ``--all``);
  delegates to ``clean_thehive_cases.py`` for the unscoped purge.
- **Shuffle** — stale ``EXECUTING`` executions + worker containers;
  delegates to ``clean_shuffle_executions.py``.
- **Cortex** — jobs whose ``data``/``dataType`` match the correlation
  id or whose ``startDate`` is newer than ``--since`` minutes.
- **Grafana** — dashboards tagged ``e2e``/correlation and annotations
  newer than ``--since`` minutes.
- **Redis** — ``e2e:{correlation_id}:*`` keys (always scoped).

Usage (inside ``soar_api``)::

    python /app/scripts/maintenance/clean_run.py --all
    python /app/scripts/maintenance/clean_run.py --correlation-id e2e-test_x-abc123
    python /app/scripts/maintenance/clean_run.py --since 120 --dry-run

Exit codes: 0 ok / 1 unrecoverable infra error.
"""

from __future__ import annotations

import argparse
import logging
import os
import subprocess
import sys
import time
from typing import Any

import requests
import urllib3

logger = logging.getLogger("clean_run")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def _load_env() -> None:
    try:
        from dotenv import load_dotenv

        for candidate in ("/app/.env.full", ".env.full"):
            if os.path.isfile(candidate):
                load_dotenv(candidate, override=True)
                break
    except ImportError:
        pass


_load_env()

_HERE = os.path.dirname(os.path.abspath(__file__))


def _verify() -> Any:
    try:
        from soar_lab.security.tls_config import ca_verify

        return ca_verify()
    except Exception:
        return False


def _delegate(script: str, *extra: str) -> int:
    cmd = [sys.executable, os.path.join(_HERE, script), *extra]
    logger.info("delegate: %s", " ".join(cmd))
    return subprocess.call(cmd)


# ---------------------------------------------------------------------------
# Redis — always scoped to the correlation id
# ---------------------------------------------------------------------------


def clean_redis(correlation_id: str | None, dry: bool) -> int:
    # .env.full leaves REDIS_URL empty (compose builds the real rediss:// URL
    # from parts) — _load_env() would clobber the container env with "".
    url = (os.environ.get("REDIS_URL") or "").strip()
    if not url:
        pw = os.environ.get("REDIS_PASSWORD", "")
        url = (
            f"rediss://:{pw}@redis:6379/0?ssl_cert_reqs=required"
            f"&ssl_ca_certs=/app/certs/ca.crt"
            if pw
            else "redis://redis:6379/0"
        )
    try:
        import redis
    except ImportError:
        logger.warning("redis package unavailable — skipping")
        return 0
    r = redis.Redis.from_url(url, decode_responses=True)
    pattern = f"e2e:{correlation_id}:*" if correlation_id else "e2e:*"
    n = 0
    for key in r.scan_iter(pattern, count=500):
        n += 1
        if not dry:
            r.delete(key)
    logger.info("redis: %d keys matched %r (%s)", n, pattern, "dry" if dry else "deleted")
    return n


# ---------------------------------------------------------------------------
# Cortex — test-run jobs by correlation substring or age
# ---------------------------------------------------------------------------


def clean_cortex(correlation_id: str | None, since_min: int, dry: bool) -> int:
    base = os.environ.get("CORTEX_URL", "https://cortex:9443").rstrip("/")
    key = os.environ.get("CORTEX_API_KEY", "")
    if not key:
        logger.warning("CORTEX_API_KEY unset — skipping cortex")
        return 0
    headers = {"Authorization": f"Bearer {key}"}
    verify = _verify()
    try:
        jobs: list[dict] = []
        for start in range(0, 1000, 200):
            resp = requests.get(
                f"{base}/api/job",
                params={"range": f"{start}-{start + 200}"},
                headers=headers,
                timeout=30,
                verify=verify,
            )
            if not resp.ok:
                break  # out-of-range page = end of the job list
            page = resp.json()
            if not isinstance(page, list) or not page:
                break
            jobs.extend(page)
            if len(page) < 200:
                break
    except Exception as exc:
        logger.warning("cortex: job listing failed: %s", type(exc).__name__)
        return 0
    cutoff_ms = time.time() * 1000 - since_min * 60_000
    victims = []
    for job in jobs if isinstance(jobs, list) else []:
        jid = job.get("id") or job.get("_id")
        data = str(job.get("data", ""))
        started = float(job.get("startDate", 0) or 0)
        match = (correlation_id and correlation_id in data) or (
            not correlation_id and started >= cutoff_ms
        )
        if match and jid:
            victims.append(jid)
    for jid in victims:
        if not dry:
            try:
                requests.delete(
                    f"{base}/api/job/{jid}", headers=headers, timeout=15, verify=verify
                )
            except Exception:
                logger.warning("cortex: delete failed for job %s", jid)
    logger.info("cortex: %d jobs matched (%s)", len(victims), "dry" if dry else "deleted")
    return len(victims)


# ---------------------------------------------------------------------------
# Grafana — e2e-tagged dashboards + recent annotations
# ---------------------------------------------------------------------------


def clean_grafana(correlation_id: str | None, since_min: int, dry: bool) -> int:
    base = os.environ.get("GRAFANA_INTERNAL_URL", "https://grafana:3000").rstrip("/")
    user = os.environ.get("GRAFANA_ADMIN_USER", "admin")
    pwd = os.environ.get("GRAFANA_ADMIN_PASSWORD", "")
    if not pwd:
        logger.warning("GRAFANA_ADMIN_PASSWORD unset — skipping grafana")
        return 0
    auth = (user, pwd)
    verify = _verify()
    n = 0
    try:
        tags = ["e2e"] + ([correlation_id] if correlation_id else [])
        resp = requests.get(
            f"{base}/api/search",
            params={"type": "dash-db", "tag": tags[0]},
            auth=auth,
            timeout=15,
            verify=verify,
        )
        resp.raise_for_status()
        for dash in resp.json():
            uid = dash.get("uid")
            dash_tags = dash.get("tags", [])
            if correlation_id and correlation_id not in dash_tags:
                continue
            n += 1
            if not dry and uid:
                requests.delete(
                    f"{base}/api/dashboards/uid/{uid}",
                    auth=auth,
                    timeout=15,
                    verify=verify,
                )
    except Exception as exc:
        logger.warning("grafana: dashboard cleanup failed: %s", type(exc).__name__)
    logger.info("grafana: %d dashboards matched (%s)", n, "dry" if dry else "deleted")
    # Annotations are time-scoped only
    try:
        since_ms = int((time.time() - since_min * 60) * 1000)
        resp = requests.get(
            f"{base}/api/annotations",
            params={"from": since_ms, "limit": 500},
            auth=auth,
            timeout=15,
            verify=verify,
        )
        if resp.ok:
            ann = [a for a in resp.json() if a.get("time", 0) >= since_ms]
            if correlation_id:
                ann = [a for a in ann if correlation_id in str(a.get("text", ""))]
            for a in ann:
                if not dry:
                    requests.delete(
                        f"{base}/api/annotations/{a['id']}",
                        auth=auth,
                        timeout=15,
                        verify=verify,
                    )
            logger.info("grafana: %d annotations matched", len(ann))
    except Exception:
        pass
    return n


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    ap = argparse.ArgumentParser(description="Unified E2E cleanup across subsystems")
    ap.add_argument("--all", action="store_true", help="Full purge (delegates to per-domain scripts)")
    ap.add_argument("--correlation-id", help="Scope deletions to this e2e correlation id")
    ap.add_argument("--since", type=int, default=240, help="Age window (minutes) for Cortex/Grafana when no correlation id")
    ap.add_argument("--dry-run", action="store_true", help="Report only, delete nothing")
    args = ap.parse_args()

    cid = args.correlation_id
    total = 0

    if args.all:
        rc = _delegate("clean_thehive_cases.py")
        rc += _delegate("clean_shuffle_executions.py")
        if rc:
            logger.warning("a delegated cleanup reported rc!=0")
    else:
        total += clean_redis(cid, args.dry_run)
        total += clean_cortex(cid, args.since, args.dry_run)
        total += clean_grafana(cid, args.since, args.dry_run)
        if not cid:
            # Unscoped run still purges stale Shuffle executions (they
            # saturate Orborus regardless of correlation).
            rc = _delegate("clean_shuffle_executions.py")
            if rc:
                logger.warning("shuffle cleanup reported rc=%d", rc)

    logger.info("clean_run done: %d artifacts matched", total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
