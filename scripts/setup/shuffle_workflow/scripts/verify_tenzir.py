# Embedded script: verify_tenzir
# Verifies the Tenzir analysis response (non-critical).
"""Shuffle node: process Tenzir network events."""

import json
import logging

logger = logging.getLogger(__name__)
raw = r"""$tenzir_serve"""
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
        events = body.get("events", [])
        print(f"OK: Tenzir found {len(events)} network events")
except Exception as e:
    logger.warning(f"WARN: Tenzir analysis failed (non-critical): {e}")
