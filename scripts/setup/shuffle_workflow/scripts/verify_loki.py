# Embedded script: verify_loki
# Verifies the Loki search response (non-critical).
"""Shuffle node: process relevant Loki log lines."""

import json
import logging

logger = logging.getLogger(__name__)
raw = r"""$loki_search"""
try:
    obj = json.loads(raw)
    # execute_python wraps stdout in {"success","message"} — unwrap one level.
    if isinstance(obj.get("message"), dict):
        obj = obj["message"]
    elif isinstance(obj.get("message"), str) and "success" in obj:
        try:
            obj = json.loads(obj["message"])
        except Exception:
            pass
    if isinstance(obj, dict) and obj.get("status") == "skipped":
        print(f"SKIPPED: {obj.get('body', {}).get('skipped', 'no reason')}")
    else:
        body = obj.get("body", obj)
        data = body.get("data", {}) if isinstance(body, dict) else {}
        if isinstance(data, dict):
            result = data.get("result", [])
        else:
            result = []
        print(f"OK: Loki found {len(result)} log entries")
except Exception as e:
    logger.warning(f"WARN: Loki search failed (non-critical): {e}")
