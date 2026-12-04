# Embedded script: containment
# Simulated containment action (malicious branch).
"""Shuffle node: simulated containment via Lab API POST /api/v1/contain."""

import json
import logging
import os
import urllib.request

logger = logging.getLogger(__name__)
decision_raw = r"""$calc_decision.message""".strip()
try:
    decision = json.loads(decision_raw).get("decision", "observe")
except Exception:
    decision = "observe"
if decision != "contain":
    print(
        json.dumps(
            {
                "success": True,
                "skipped": True,
                "reason": f"decision={decision}, containment not required",
            }
        )
    )
else:
    hostname = r"""$exec.hostname"""
    alert_id = r"""$exec.alert_id"""
    # Defensive: when create_case upstream failed, body={} and
    # `.body._id` would be a shuffle_variable_error BEFORE this script
    # runs. Resolve the whole result and degrade cleanly instead.
    try:
        _cc = json.loads(r"""$thehive_create_case.message""")
        case_id = ((_cc.get("body") or {}).get("_id") or "")
    except Exception:
        case_id = ""
    if not case_id:
        print(
            json.dumps(
                {
                    "success": True,
                    "skipped": True,
                    "reason": "no case_id — upstream create_case failed",
                }
            )
        )
        raise SystemExit(0)
    body = json.dumps(
        {"hostname": hostname, "alert_id": alert_id, "case_id": case_id, "mode": "simulated"}
    ).encode()
    headers = {"Content-Type": "application/json"}
    # D4: containment token resolved at runtime via /api/v1/secrets.
    service_token = os.environ.get("CONTAINMENT_SERVICE_TOKEN") or os.environ.get(
        "SOAR_SERVICE_TOKEN"
    )
    if not service_token:
        _sec_tok = "__SECRETS_TOKEN__"
        if not _sec_tok.startswith("__"):
            try:
                sreq = urllib.request.Request(
                    "http://api:8000/api/v1/secrets/containment_service_token",
                    headers={"X-Service-Token": _sec_tok},
                )
                with urllib.request.urlopen(sreq, timeout=10) as sresp:
                    service_token = json.loads(sresp.read()).get("value", "")
            except Exception:
                service_token = ""
    if service_token:
        headers["X-Service-Token"] = service_token
    req = urllib.request.Request(
        "http://api:8000/api/v1/contain",
        data=body,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            print(
                json.dumps({"success": True, "status": resp.status, "body": resp.read().decode()})
            )
    except Exception as e:
        logger.error(json.dumps({"success": False, "exception": str(e)}))
