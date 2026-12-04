# Embedded script: update_inprogress
# Move case New -> InProgress on the malicious (contain) branch.
# TheHive 5 case statuses are configurable vertices: New / InProgress
# (open stages) and TruePositive / FalsePositive / Indeterminate /
# Duplicated / Other (Closed stage). "Open"/"Resolved" are NOT valid
# values in this deployment — PATCHing them returns 400.
"""Shuffle node: transition the case to InProgress (malicious branch)."""

import json
import logging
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
                "reason": f"decision={decision}, no case state change required",
            }
        )
    )
else:
    # Defensive resolution — see containment.py: body={} on upstream
    # failure makes `.body._id` a shuffle_variable_error.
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
    # D4: TheHive key resolved at runtime — workflow carries no raw key.
    th_key = ""
    _sec_tok = "__SECRETS_TOKEN__"
    if not _sec_tok.startswith("__"):
        try:
            sreq = urllib.request.Request(
                "http://api:8000/api/v1/secrets/thehive_api_key",
                headers={"X-Service-Token": _sec_tok},
            )
            with urllib.request.urlopen(sreq, timeout=10) as sresp:
                th_key = json.loads(sresp.read()).get("value", "")
        except Exception:
            th_key = ""
    url = "__THEHIVE_INT__/api/v1/case/" + case_id
    body = json.dumps({"status": "InProgress"}).encode()
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {th_key}"},
        method="PATCH",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            print(
                json.dumps(
                    {
                        "success": True,
                        "status": "InProgress",
                        "case_id": case_id,
                        "http_status": resp.status,
                    }
                )
            )
    except Exception as e:
        logger.error(json.dumps({"success": False, "exception": str(e)}))
