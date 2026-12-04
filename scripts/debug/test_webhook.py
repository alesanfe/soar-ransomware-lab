"""Debug: post a probe alert to the Shuffle webhook.

Resolves the live hook URL from webhook_info.json (the hardcoded URL
used to rot on every init-webhook) and signs the probe with the
CONTRACT-003/HMAC-002 envelope — since D16 the workflow rejects unsigned
bodies before reading any field.
"""

import json
import logging
import os
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

import requests
import urllib3

urllib3.disable_warnings()

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(message)s")

_INFO_CANDIDATES = (
    Path("/app/reports/validation/results/webhook_info.json"),
    Path(__file__).resolve().parents[2]
    / "reports"
    / "validation"
    / "results"
    / "webhook_info.json",
)


def _env_value(key: str) -> str:
    value = os.environ.get(key)
    if value:
        return value
    repo = Path(__file__).resolve().parents[2]
    for p in (
        Path("/app/.env.container"),
        repo / ".env.full",
        repo / ".env.container",
        repo / ".env",
    ):
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, _, v = line.partition("=")
                    if k.strip() == key:
                        return v.strip()
    return ""


def _webhook_url() -> str:
    for p in _INFO_CANDIDATES:
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            url = data.get("webhook_url_host") or data.get("webhook_url")
            if url:
                return url
    raise RuntimeError("webhook_info.json not found — run init_shuffle_webhook first")


def _signed(alert: dict) -> dict:
    key = _env_value("ALERT_SIGNING_KEY")
    if not key:
        return alert
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
    sys.path.insert(0, "/app/src")
    from soar_lab.security.webhook_signing import sign_envelope

    envelope = {
        "schema_version": "1.0",
        "event_id": str(alert.get("alert_id") or ""),
        "delivery_id": uuid.uuid4().hex,
        "attempt": 1,
        "idempotency_key": alert.get("idempotency_key") or alert.get("alert_id"),
    }
    envelope.update(alert)
    return sign_envelope(
        envelope, key, key_id=_env_value("ALERT_SIGNING_KEY_ID") or "api-forward-1"
    )


alert_data = {
    "alert_id": f"DEBUG-PROBE-{uuid.uuid4().hex[:8]}",
    "alert_type": "ransomware",
    "event_type": "ransomware_detection",
    "hostname": "debug-host",
    "src_ip": "10.0.0.5",
    "hash": "b" * 64,
    "domain": "debug-c2.example.com",
    "severity": 2,
    "description": "Test webhook verification",
    "detection_time": datetime.now(UTC).isoformat(),
}

webhook_url = _webhook_url()
logger.info(f"Testing webhook: {webhook_url}")
logger.info(f"Payload: {json.dumps(alert_data, indent=2)}")

try:
    response = requests.post(webhook_url, json=_signed(alert_data), timeout=30, verify=False)
    logger.info(f"Status Code: {response.status_code}")
    logger.info(f"Response: {response.text[:500]}")

    if response.status_code == 200:
        logger.info("PASS: Webhook test PASSED - HTTP 200 received")
    else:
        logger.error(f"FAIL: Webhook test FAILED - Expected 200, got {response.status_code}")
except Exception as e:
    logger.error(f"Webhook test ERROR: {e}")
