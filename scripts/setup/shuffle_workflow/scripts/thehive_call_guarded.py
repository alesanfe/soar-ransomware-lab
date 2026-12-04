# Embedded script: thehive_call_guarded
# Guarded TheHive API call — replaces the native http POST/PATCH nodes
# (obs_hash, obs_ip, add_task, enrich_case) that fired
# `POST /api/v1/case//task`-style double-slash calls whenever the parent
# case_id resolved empty (rejected alert, create failure — TC-18 bursts
# logged 400/403/404 + Retry stack traces).
#
# Guards:
#   1. case_id empty or unresolved template -> skip (create failed upstream)
#   2. any body value still containing "$" -> upstream node failed and the
#      template never resolved -> skip instead of posting literal junk
#   3. observable data empty -> skip (same class as cortex_run_guarded)
#
# Prints the same {status, body} envelope the http app produced, so
# downstream `$node.message.body` consumers keep working through the
# {"success","message"} python-result wrapper.
"""Shuffle node: guarded TheHive call (skip on empty case_id/unresolved body)."""

import json
import logging
import re
import time
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)

# Build-time substitutions (workflow_actions.py):
NODE_LABEL = "__NODE_LABEL__"
THEHIVE = "__THEHIVE_INT__"
API_PATH = "__API_PATH__"  # contains {CID} where the case id goes
METHOD = "__METHOD__"

# D4: the TheHive key is resolved at runtime through /api/v1/secrets —
# the workflow JSON carries only the scoped bootstrap token.
_SECRETS_TOKEN = "__SECRETS_TOKEN__"
if _SECRETS_TOKEN.startswith("__"):
    _SECRETS_TOKEN = ""


def _headers():
    token = ""
    if _SECRETS_TOKEN:
        try:
            req = urllib.request.Request(
                "http://api:8000/api/v1/secrets/thehive_api_key",
                headers={"X-Service-Token": _SECRETS_TOKEN},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                token = json.loads(resp.read()).get("value", "")
        except Exception:
            token = ""
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }


def _skip(reason: str) -> None:
    print(
        json.dumps(
            {
                "status": "skipped",
                "body": {"skipped": reason, "node": NODE_LABEL},
            }
        )
    )


# Unresolved Shuffle refs always start with a workflow node name — a bare
# "$" is NOT enough (forensic summaries legitimately contain "$": $Recycle.
# Bin, $MFT). Match "$" followed by a known node/token prefix only.
_UNRES_RE = re.compile(
    r"\$(?:exec|normalize_inputs|thehive_\w+|calc_\w+|build_\w+|misp_\w+"
    r"|cortex_\w+|tenzir_\w+|network_\w+|loki_\w+|redis_\w+|containment"
    r"|enrich_case|dedup_\w+|service_\w+|webhook)\b"
)


def _unresolved(obj) -> bool:
    """True if any string leaf still carries an un-interpolated $template."""
    if isinstance(obj, str):
        return bool(_UNRES_RE.search(obj))
    if isinstance(obj, dict):
        return any(_unresolved(v) for v in obj.values())
    if isinstance(obj, list):
        return any(_unresolved(v) for v in obj)
    return False


case_id = r"""$thehive_create_case.message.body._id"""
if not isinstance(case_id, str):
    case_id = str(case_id or "")
case_id = case_id.strip()

if not case_id or case_id.startswith("$"):
    _skip("no case id - thehive_create_case failed or was skipped upstream")
else:
    # Body arrives as a JSON template with $refs already interpolated by
    # Shuffle; unresolved refs remain as literal "$..." values.
    try:
        body_obj = json.loads(r"""__BODY_JSON__""")
    except Exception as exc:
        body_obj = None
        _skip(f"body template did not resolve to JSON: {exc}")
    if body_obj is not None:
        if _unresolved(body_obj):
            _skip("body contains unresolved $refs - an upstream node failed")
        elif "data" in body_obj and not str(body_obj.get("data") or "").strip():
            _skip("empty observable data")
        elif "title" in body_obj and (
            not str(body_obj.get("title") or "").strip()
            or str(body_obj.get("title")).strip() == "SKIPPED_INPUT_REJECTED"
        ):
            _skip("empty or skipped task title")
        else:
            path = API_PATH.replace("{CID}", case_id)
            data = json.dumps(body_obj).encode()
            # TheHive's embedded graph (BerkeleyJE + ES index) can return a
            # transient 500 while a concurrent tag/case write is mid-commit
            # ("Tag:~N not found", lock timeouts). 5xx gets bounded retries —
            # a graph-level 500 means the transaction did not commit, so a
            # retry cannot duplicate the write; 4xx propagates immediately.
            for attempt in range(4):
                try:
                    req = urllib.request.Request(
                        THEHIVE + path,
                        data=data,
                        headers=_headers(),
                        method=METHOD,
                    )
                    with urllib.request.urlopen(req, timeout=120) as resp:
                        raw = resp.read().decode()
                        try:
                            out = json.loads(raw)
                        except Exception:
                            out = {"raw": raw[:4000]}
                        print(json.dumps({"status": resp.status, "body": out}))
                    break
                except urllib.error.HTTPError as exc:
                    if exc.code < 500 or attempt == 3:
                        detail = ""
                        try:
                            detail = exc.read().decode()[:2000]
                        except Exception:
                            pass
                        logger.warning("WARN: %s HTTP %s: %s", NODE_LABEL, exc.code, detail)
                        print(
                            json.dumps(
                                {
                                    "status": exc.code,
                                    "body": {"error": detail, "node": NODE_LABEL},
                                }
                            )
                        )
                        break
                    time.sleep(4 * (attempt + 1))
                except Exception as exc:
                    logger.warning("WARN: %s call failed: %s", NODE_LABEL, exc)
                    print(
                        json.dumps(
                            {"status": "error", "body": {"error": str(exc), "node": NODE_LABEL}}
                        )
                    )
                    break
