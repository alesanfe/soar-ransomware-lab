# Embedded script: verify_es
# Verifies that Elasticsearch indexed the alert document.
"""Shuffle node: confirm the alert document indexed in Elasticsearch."""

import json
import logging

logger = logging.getLogger(__name__)
raw = r"""$es_index"""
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
    # Guarded service nodes emit {"status": "skipped"} when the alert was
    # rejected upstream — legitimate skip, not an indexing failure.
    if isinstance(obj, dict) and obj.get("status") == "skipped":
        print(f"SKIPPED: {obj.get('body', {}).get('skipped', 'no reason')}")
    else:
        status = obj.get("status", 200)
        if not isinstance(status, int) or status < 200 or status >= 300:
            raise Exception(f"ES indexing failed - HTTP {status}: {str(obj)[:300]}")
        body = obj.get("body", obj)
        result = body.get("result", "")
        doc_id = body.get("_id", "")
        if result not in ("created", "updated"):
            raise Exception(f"ES indexing failed - result={result}")
        print(f"OK: ES indexed document_id={doc_id}")
except Exception as e:
    raise Exception(f"ERROR: ES indexing verification failed: {e}") from e
