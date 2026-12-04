# !/usr/bin/env python3
"""SOAR Ransomware Lab - Alert Sender CLI.

Generates and sends alert payloads to the SOAR webhook.

Usage:
python src/soar_lab/infrastructure/messaging/send_alert.py
python src/soar_lab/infrastructure/messaging/send_alert.py --type malicious --single
python src/soar_lab/infrastructure/messaging/send_alert.py --type benign \
--num-alerts 10 --delay 5
"""

import argparse
import json
import os
import sys
import time
from contextlib import suppress
from pathlib import Path

from soar_lab.common.constants import (
    SHUFFLE_WEBHOOK_DEFAULT,
    WEBHOOK_INFO_PATHS,
)
from soar_lab.config.logging import get_logger
from soar_lab.domain.alert_generator import AlertGenerator
from soar_lab.infrastructure.http_alert_sender import HTTPAlertSender
from soar_lab.security.tls_config import verify_tls as _verify_tls


def _default_webhook_url(base_dir: Path) -> str:
    """Return the host webhook URL from webhook_info.json if available."""
    env_url = os.environ.get("SHUFFLE_WEBHOOK_URL")
    if env_url:
        return env_url
    info_paths = [
        base_dir / "runtime" / "results" / "webhook_info.json",
        base_dir / "artifacts" / "results" / "webhook_info.json",  # legacy fallback
    ] + [Path(p) for p in WEBHOOK_INFO_PATHS]
    for p in info_paths:
        if p.exists():
            with suppress(Exception):
                info = json.loads(p.read_text())
                # Inside a container the internal URL (shuffle-backend)
                # is the reachable one; on the host use the published
                # localhost URL.
                if Path("/.dockerenv").exists():
                    keys = ("webhook_url", "webhook_url_host")  # pragma: no mutate
                else:
                    keys = ("webhook_url_host", "webhook_url")  # pragma: no mutate
                return info.get(keys[0], "") or info.get(keys[1], "")
    return SHUFFLE_WEBHOOK_DEFAULT


def main() -> None:
    # pragma: no mutate start — help text is cosmetic
    parser = argparse.ArgumentParser(description="Send SOAR alert payloads to webhook")
    # pragma: no mutate end
    parser.add_argument(
        "--type",
        choices=["malicious", "benign"],
        default="malicious",
        help="Alert type (malicious or benign)",  # pragma: no mutate
    )
    parser.add_argument(
        "--single",
        action="store_true",
        help="Send a single alert",  # pragma: no mutate
    )
    parser.add_argument(
        "--num-alerts",
        type=int,
        default=1,
        help="Number of alerts to send (default: 1)",  # pragma: no mutate
    )
    parser.add_argument(
        "--delay",
        type=int,
        default=3,
        help="Delay between alerts in seconds (default: 3)",  # pragma: no mutate
    )
    parser.add_argument(
        "--webhook-url",
        default=None,
        help="Webhook URL (default SHUFFLE_WEBHOOK_URL or webhook_info.json)",  # pragma: no mutate
    )
    parser.add_argument(
        "--api-token",
        default=os.environ.get("SIEM_WEBHOOK_TOKEN", os.environ.get("SHUFFLE_API_TOKEN", "")),
        help="API token (default SIEM_WEBHOOK_TOKEN then SHUFFLE_API_TOKEN)",  # pragma: no mutate
    )

    # Resolve BASE_DIR before parsing defaults that depend on it
    base_dir = Path(os.environ.get("BASE_DIR", Path(__file__).parent.parent.parent.parent.parent))

    if "--webhook-url" not in sys.argv:  # pragma: no mutate
        default_url = _default_webhook_url(base_dir)  # pragma: no mutate
    else:  # pragma: no mutate
        default_url = None  # pragma: no mutate
    parser.set_defaults(webhook_url=default_url)  # pragma: no mutate

    args = parser.parse_args()
    # pragma: no mutate start — unreachable: when "--webhook-url" is absent the
    # default is already resolved above; when present argparse stores a value.
    if args.webhook_url is None:
        args.webhook_url = _default_webhook_url(base_dir)
    # pragma: no mutate end

    # ------------------------------------------------------------------ #
    # Bootstrap dependencies                                              #
    # ------------------------------------------------------------------ #
    sys.path.insert(0, str(base_dir / "src"))  # pragma: no mutate
    os.environ.setdefault("BASE_DIR", str(base_dir))  # pragma: no mutate
    os.environ.setdefault("SOAR_SKIP_EAGER_INIT", "1")  # pragma: no mutate

    logger = get_logger(__name__)  # pragma: no mutate

    # ------------------------------------------------------------------ #
    # Initialize components                                               #
    # ------------------------------------------------------------------ #
    alert_generator = AlertGenerator()
    # TLS verification is on by default; ALERT_SENDER_VERIFY_TLS=0/false is an
    # explicit opt-out for local self-signed development endpoints only.
    # Resolution is centralized in security.tls_config (BL-SEC-003).

    verify_tls = _verify_tls("ALERT_SENDER")  # pragma: no mutate
    sender = HTTPAlertSender(
        webhook_url=args.webhook_url, api_token=args.api_token, verify_tls=verify_tls
    )

    # ------------------------------------------------------------------ #
    # Send alerts                                                        #
    # ------------------------------------------------------------------ #
    num_alerts = 1 if args.single else args.num_alerts
    alert_type = args.type

    # pragma: no mutate start — log text is cosmetic
    logger.info(f"Sending {num_alerts} {alert_type} alert(s) to {args.webhook_url}")
    # pragma: no mutate end

    for i in range(num_alerts):
        if alert_type == "malicious":
            alert = alert_generator.generate_malicious()
        else:
            alert = alert_generator.generate_benign()

        result = sender.send(alert)

        if result.get("success"):
            print(f"[{i + 1}/{num_alerts}] Alert sent successfully: {alert.get('alert_id')}")
        else:
            print(
                f"[{i + 1}/{num_alerts}] Failed to send alert: "
                f"{result.get('error', 'Unknown error')}"  # pragma: no mutate
            )
            sys.exit(1)

        if i < num_alerts - 1 and args.delay > 0:
            time.sleep(args.delay)

    # ------------------------------------------------------------------ #
    # Summary                                                            #
    # ------------------------------------------------------------------ #
    metrics = sender.get_metrics()
    print(f"\nSummary: {metrics['alerts_sent']} sent, {metrics['alerts_failed']} failed")


if __name__ == "__main__":
    main()
