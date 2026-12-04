# Embedded script: verify_redis
# Verifies the Redis cache response (non-critical).
"""Shuffle node: confirm the IoC cached in Redis."""

import json
import logging

logger = logging.getLogger(__name__)
raw = r"""$redis_cache"""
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
        if body.get("success"):
            print("OK: Redis cache updated")
        else:
            logger.warning(f"WARN: Redis cache issue: {body.get('message', body)}")
except Exception as e:
    logger.warning(f"WARN: Redis cache failed (non-critical): {e}")
