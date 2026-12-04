# Embedded script: verify_network
# Verifies the Network Watcher response (non-critical).
"""Shuffle node: process Network Watcher connections."""

import json
import logging

logger = logging.getLogger(__name__)
raw = r"""$network_watch"""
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
        if isinstance(body, str):
            body = json.loads(body)
        connections = body.get("connections", obj.get("connections", []))
        print(f"OK: Network Watcher found {len(connections)} connections")
except Exception as e:
    logger.warning(f"WARN: Network monitoring failed (non-critical): {e}")
