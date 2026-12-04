#!/usr/bin/env python3
"""TC-42: IDS pipeline — real victim traffic -> Suricata -> Loki (E2E).

The victim-ids sidecar shares victim-sim's netns (af-packet on eth0) and
writes EVE to the shared ``suricata_eve`` volume, which promtail tails
via the static ``suricata-eve`` job. This test proves the full chain
physically: it injects the T1071 beacon drill into the victim and waits
for the matching EVE alert to land in Loki.

Optional-overlay aware: the victim stack is launched explicitly
(``docker compose -f docker-compose.victim.yml up -d``), so every test
skips cleanly when the profile is down.
"""

import json
import subprocess
import time
import urllib.parse
import urllib.request
import ssl

import pytest

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.integration,
    pytest.mark.slow,
]

LOKI = "https://loki:3100"
CA = "/app/certs/ca.crt"


def _docker(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, timeout=30
    )


def _container_running(name: str) -> bool:
    proc = _docker(
        "inspect", name, "--format", "{{.State.Running}}"
    )
    return proc.returncode == 0 and proc.stdout.strip() == "true"


pytestmark_skip = pytest.mark.skipif(
    not (
        _container_running("victim_sim") and _container_running("victim_ids")
    ),
    reason="victim overlay not running (docker-compose.victim.yml)",
)


def _loki_alerts(signature_sub: str, since_ns: int) -> list[dict]:
    ctx = ssl.create_default_context(cafile=CA)
    end = int(time.time() * 1e9)
    q = '{job="suricata"}'
    url = (
        f"{LOKI}/loki/api/v1/query_range?query={urllib.parse.quote(q)}"
        f"&start={since_ns}&end={end}&limit=50"
    )
    data = json.load(urllib.request.urlopen(url, context=ctx, timeout=15))
    out = []
    for stream in data["data"]["result"]:
        for _ts, line in stream["values"]:
            if '"event_type":"alert"' in line:
                evt = json.loads(line)
                if signature_sub in evt["alert"]["signature"]:
                    out.append(evt)
    return out


@pytestmark_skip
class TestIDSEvePipeline:
    def test_victim_ids_engine_healthy(self):
        """The sidecar must be running suricata on the victim netns."""
        proc = _docker("logs", "victim_ids", "--tail", "50")
        assert "Engine started" in proc.stdout + proc.stderr

    def test_t1071_beacon_fires_eve_alert_in_loki(self):
        """T1071 emits real SYNs; the alert must surface in Loki within
        the promtail scrape window — scoped to post-drill timestamps so
        stale alerts cannot satisfy the assertion."""
        start_ns = int(time.time() * 1e9)
        proc = subprocess.run(
            ["python", "/app/scripts/maintenance/run_atomic.py", "-t", "T1071"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0, proc.stderr[-400:]

        deadline = time.time() + 90
        hits: list[dict] = []
        while time.time() < deadline and not hits:
            hits = _loki_alerts("SOAR-LAB victim", start_ns)
            if not hits:
                time.sleep(5)
        assert hits, "no SOAR-LAB EVE alert reached Loki within 90s"
        assert any(
            h.get("src_ip") and h.get("dest_ip") for h in hits
        ), "alert missing flow endpoints"
