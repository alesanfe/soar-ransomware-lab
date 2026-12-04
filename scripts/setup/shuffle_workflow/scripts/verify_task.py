# Embedded script: verify_task
# Verifies that TheHive task was created.
"""Shuffle node: confirm the investigation task was created."""

import json
import logging

logger = logging.getLogger(__name__)
raw = r"""$thehive_add_task"""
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
    # Guarded thehive nodes emit {"status": "skipped"} when there is no case
    # id (create failed/alert rejected upstream) — skip, not failure.
    if obj.get("status") == "skipped":
        print(f"SKIPPED: {obj.get('body', {}).get('skipped', 'no reason')}")
    else:
        body = obj.get("body", obj)
        # TheHive 5 returns _id (TheHive 3 used id)
        task_id = body.get("_id") or body.get("id", "")
        if not task_id:
            raise Exception("task creation failed - no task_id returned")
        print(f"OK: task_id={task_id}")
except Exception as e:
    raise Exception(f"ERROR: task verification failed: {e}") from e
