# Embedded script: verify_cortex_hash
# Verifies the Cortex hash job response (non-critical).
"""Shuffle node: extract taxonomies from the Cortex hash job."""

import ast
import json
import logging

logger = logging.getLogger(__name__)
raw = r"""$cortex_hash"""
try:
    raw = raw.strip()
    try:
        obj = json.loads(raw)
    except Exception:
        obj = ast.literal_eval(raw)
    if not isinstance(obj, dict):
        raise Exception("Cortex hash response is not a dict")
    # execute_python wraps stdout in {"success","message"} (dict or JSON str)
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
        job_id = body.get("id") or body.get("_id") or body.get("jobId")
        status = body.get("status") or obj.get("status", "unknown")
        if not job_id:
            logger.warning(f"WARN: Cortex hash job did not return a job id (status={status})")
        else:
            print(f"OK: cortex_hash_job_id={job_id}")
except Exception as e:
    logger.warning(f"WARN: Cortex hash verification failed (non-critical): {e}")
