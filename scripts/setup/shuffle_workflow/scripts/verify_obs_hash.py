# Embedded script: verify_obs_hash
# Verifies that TheHive hash observable was created.
"""Shuffle node: confirm the hash observable registered."""

import json
import logging

logger = logging.getLogger(__name__)
raw = r"""$thehive_obs_hash"""
try:
    obj = json.loads(raw)
    # execute_python wraps stdout in {"success","message"} (dict or JSON str)
    if isinstance(obj.get("message"), dict):
        obj = obj["message"]
    elif isinstance(obj.get("message"), str) and "success" in obj:
        try:
            obj = json.loads(obj["message"])
        except Exception:
            pass
    # Guarded thehive nodes emit {"status": "skipped"} when the alert has no
    # hash (or no case) — a legitimate skip, not a creation failure.
    if obj.get("status") == "skipped":
        print(f"SKIPPED: {obj.get('body', {}).get('skipped', 'no reason')}")
    else:
        body = obj.get("body", obj)
        # TH5 observable POST returns a list of created observables.
        if isinstance(body, list) and body:
            body = body[0]
        obs_id = body.get("_id") or body.get("id", "")
        if not obs_id:
            raise Exception("hash observable creation failed")
        print(f"OK: hash observable_id={obs_id}")
except Exception as e:
    raise Exception(f"ERROR: hash observable verification failed: {e}") from e
