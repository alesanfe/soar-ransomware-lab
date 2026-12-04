# Embedded script: service_call_guarded
# Generic guarded service call — replaces native http nodes for MISP/ES so
# rejected alerts short-circuit CLEANLY instead of either erroring on
# unresolved $refs or — worse — succeeding with exec-level fields while the
# alert was rejected upstream (observed: BURST-* schema_version rejections
# still indexed docs and would have created MISP events).
#
# Gates (all produce {"status":"skipped"} — a SUCCESS node, no error noise):
#   1. $normalize_inputs.message.ok != "true"  → alert rejected/failed norm
#   2. body template still carrying "$" refs    → an upstream node failed
#   3. MISP attributes with empty values are dropped; if none remain → skip
#
# Prints the same {status, body} envelope the http app produced, so
# downstream `$node.message.body` consumers keep working through the
# {"success","message"} python-result wrapper.
"""Shuffle node: guarded service call (ok-gate + retry + empty-value prune)."""

import json
import logging
import re
import time
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)

# Build-time substitutions (workflow_actions.py):
NODE_LABEL = "__NODE_LABEL__"
SERVICE_URL = "__SERVICE_URL__"  # may contain {AID} -> alert_id
METHOD = "__METHOD__"

_HEADERS = json.loads(r"""__HEADERS_JSON__""")

# D4: header values may reference runtime secrets as ``secret:<name>`` —
# resolved via GET /api/v1/secrets with the scoped bootstrap token, so
# the workflow JSON carries no raw credentials (rotation needs no regen).
_SECRETS_TOKEN = "__SECRETS_TOKEN__"
if _SECRETS_TOKEN.startswith("__"):
    _SECRETS_TOKEN = ""
_SECRET_API = "http://api:8000/api/v1/secrets/"
_SECRET_RE = re.compile(r"secret:([a-z_]+)")


def _fetch_secret(name):
    if not _SECRETS_TOKEN:
        return ""
    last_exc = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                _SECRET_API + name, headers={"X-Service-Token": _SECRETS_TOKEN}
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read()).get("value", "")
        except Exception as exc:
            last_exc = exc
            if attempt < 2:
                time.sleep(1 * (attempt + 1))
    logger.warning("WARN: secret %s fetch failed after retries: %s", name, last_exc)
    return ""


def _resolve_headers(headers):
    out = {}
    unresolved = []
    for k, v in headers.items():
        if isinstance(v, str) and "secret:" in v:
            def _sub(m):
                val = _fetch_secret(m.group(1))
                if not val:
                    unresolved.append(m.group(1))
                return val

            out[k] = _SECRET_RE.sub(_sub, v)
        else:
            out[k] = v
    return out, unresolved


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
# "$" is NOT enough (forensic values legitimately contain "$": $Recycle.Bin,
# $MFT, "$env:PATH"). Match "$" followed by a known node/token prefix only.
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


def _prune_empty(obj):
    """Drop empty-string leaves (and emptied items) recursively.

    Optional observables legitimately absent on a valid alert arrive as ""
    (normalize emits "" for missing fields) — a MISP event or ES doc with
    "value":"" attributes is junk data, so they are pruned before sending.
    """
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            pv = _prune_empty(v)
            if pv is not None:
                out[k] = pv
        return out
    if isinstance(obj, list):
        return [v for v in (_prune_empty(x) for x in obj) if v is not None]
    if obj == "" or obj is None:
        return None
    return obj


def _prune_attributes(body_obj):
    """Drop MISP attribute items that lost their ``value`` to pruning.

    An attribute is only meaningful with a value — an item reduced to
    {"type": "sha256", "to_ids": true} would either 4xx or persist junk.
    """
    if not isinstance(body_obj, dict):
        return
    for key in ("Attribute", "attribute", "attributes"):
        items = body_obj.get(key)
        if isinstance(items, list):
            body_obj[key] = [a for a in items if not isinstance(a, dict) or a.get("value")]


# Shuffle cannot persist node results above ~32KB (frikky/shuffle#171) —
# oversized bodies flip the node to success=false even though the call
# succeeded (observed: misp_create returning a 44KB event). Shrink keeps
# the JSON structure intact because downstream nodes read typed paths
# (body.report.summary.taxonomies, body.response.Attribute); only list
# lengths and string sizes are bounded.
_MAX_OUT_JSON = 24576
_SHRINK_LIST = 12
_SHRINK_STR = 1500


def _shrink(obj):
    if isinstance(obj, dict):
        return {k: _shrink(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_shrink(v) for v in obj[:_SHRINK_LIST]]
    if isinstance(obj, str) and len(obj) > _SHRINK_STR:
        return obj[:_SHRINK_STR] + "...[truncated]"
    return obj


def _bounded_out(out):
    """Return a JSON-serialisable body that fits Shuffle's result cap."""
    try:
        if len(json.dumps(out)) <= _MAX_OUT_JSON:
            return out
    except Exception:
        return {"_unserialisable": True}
    shrunk = _shrink(out)
    try:
        if len(json.dumps(shrunk)) <= _MAX_OUT_JSON:
            return shrunk
    except Exception:
        pass
    raw = json.dumps(out, default=str)
    # The preview is embedded as a JSON string — escaping inflates it well
    # beyond its char count (observed: 24KB preview -> 43KB stored result,
    # tripping Shuffle's ~32KB result cap). Shrink until the envelope fits.
    preview = raw[:_MAX_OUT_JSON]
    while preview:
        candidate = {
            "_truncated": True,
            "_original_bytes": len(raw),
            "preview": preview,
        }
        try:
            if len(json.dumps(candidate)) <= _MAX_OUT_JSON:
                return candidate
        except Exception:
            return {"_truncated": True, "_original_bytes": len(raw)}
        preview = preview[: max(1, len(preview) * 3 // 4)]
    return {"_truncated": True, "_original_bytes": len(raw)}


# Shuffle persists each node's output pretty-printed (observed indent=4)
# inside {"success","message"} and the ~32KB result cap (frikky/shuffle#171)
# applies to that stored form — which runs ~1.5x the compact escaped line for
# nested JSON (misp_create stored 42204 while the compact line "fit"
# _MAX_STORED). _MAX_STORED therefore bounds the ESCAPED length of the
# pretty-printed {"success","message"} envelope, the largest realistic
# representation of what Shuffle stores.
_MAX_STORED = 30000


def _result_line(status, out) -> str:
    """Serialise ``{"status","body"}`` bounded so Shuffle's stored copy fits.

    Prefers the structured ``_bounded_out``/``_shrink`` forms (typed paths for
    downstream nodes survive); falls back to a halved raw preview when even the
    escaped structured form would exceed the cap.
    """

    def _line(body):
        return json.dumps({"status": status, "body": body}, default=str)

    def _fits(body):
        obj = {"status": status, "body": body}
        try:
            pretty = json.dumps(
                {"success": True, "message": obj}, indent=4, default=str
            )
            stored = len(json.dumps(pretty))
        except Exception:
            return None
        return _line(body) if stored <= _MAX_STORED else None

    for cand in (_bounded_out(out), _shrink(out)):
        line = _fits(cand)
        if line is not None:
            return line

    raw = json.dumps(out, default=str)
    preview = raw
    while preview:
        cand = {"_truncated": True, "_original_bytes": len(raw), "preview": preview}
        line = _fits(cand)
        if line is not None:
            return line
        preview = preview[: max(1, len(preview) * 3 // 4)]
    return json.dumps(
        {
            "status": status,
            "body": {"_truncated": True, "_original_bytes": len(raw), "preview": ""},
        },
        default=str,
    )


def _req(method, url, body_obj, headers, timeout=120, attempts=3):
    """1 try + retries with exponential backoff on network/5xx faults (D7).

    4xx answers are returned immediately — they are deterministic and
    retrying them just multiplies log spam.
    """
    data = json.dumps(body_obj).encode() if body_obj is not None else None
    last_exc = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(
                url, data=data, headers=headers, method=method
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as exc:
            if exc.code < 500:
                try:
                    return exc.code, exc.read().decode()[:4000]
                except Exception:
                    return exc.code, ""
            last_exc = exc
        except Exception as exc:
            last_exc = exc
        if attempt < attempts - 1:
            time.sleep(2 * (attempt + 1))  # 2s, 4s — bounded, cheap
    raise last_exc


# ── Gate 1: normalize.ok short-circuit ──────────────────────────────────────
ok = r"""$normalize_inputs.message.ok"""
if not isinstance(ok, str):
    ok = str(ok or "")
# Shuffle interpolates a JSON bool as "True"/"False" — compare lowercase.
if ok.strip().lower() != "true":
    _skip("alert rejected or normalize failed - clean skip (SKIPPED_INPUT_REJECTED)")
else:
    # ── Gate 2: body resolution (GET/bodyless nodes leave the template
    # blank — an empty body is legitimate, not a resolution failure) ────────
    _body_tmpl = r"""__BODY_JSON__"""
    body_obj = None
    proceed = True
    if _body_tmpl.strip():
        try:
            body_obj = json.loads(_body_tmpl)
        except Exception as exc:
            proceed = False
            _skip(f"body template did not resolve to JSON: {exc}")
    if proceed and body_obj is not None:
        if _unresolved(body_obj):
            proceed = False
            _skip("body contains unresolved $refs - an upstream node failed")
        elif isinstance(body_obj, dict) and body_obj.get("status") == "skipped":
            # An upstream builder (build_es_json/build_metrics_json) emitted
            # a skip result — propagate it instead of indexing it as a doc.
            proceed = False
            _skip("upstream builder skipped")
        else:
            had_value_key = isinstance(body_obj, dict) and "value" in body_obj
            body_obj = _prune_empty(body_obj)
            _prune_attributes(body_obj)
            # A MISP event with zero remaining attributes, or a search with
            # no value, is meaningless — skip rather than post junk.
            attrs = body_obj.get("Attribute") if isinstance(body_obj, dict) else None
            if isinstance(attrs, list) and not attrs:
                proceed = False
                _skip("all observables empty after pruning")
            elif had_value_key and not (body_obj or {}).get("value"):
                proceed = False
                _skip("empty observable value")
    if proceed:
        url = SERVICE_URL
        if _unresolved(url):
            proceed = False
            _skip("url contains unresolved $refs - an upstream node failed")
        elif "{AID}" in url:
            alert_id = r"""$normalize_inputs.message.alert_id"""
            if not isinstance(alert_id, str):
                alert_id = str(alert_id or "")
            alert_id = alert_id.strip()
            if not alert_id or alert_id.startswith("$"):
                proceed = False
                _skip("no alert_id for document path")
            else:
                url = url.replace("{AID}", alert_id)
    if proceed:
        resolved_headers, missing_secrets = _resolve_headers(_HEADERS)
        if missing_secrets:
            logger.warning(
                "WARN: %s unresolved secrets %s — refusing unauthenticated call",
                NODE_LABEL,
                missing_secrets,
            )
            print(
                json.dumps(
                    {
                        "status": "error",
                        "body": {
                            "error": "secret_resolution_failed",
                            "secrets": missing_secrets,
                            "node": NODE_LABEL,
                        },
                    }
                )
            )
        else:
            try:
                status, raw = _req(METHOD, url, body_obj, resolved_headers)
                try:
                    out = json.loads(raw) if raw else {}
                except Exception:
                    out = {"raw": raw[:4000]}
                print(_result_line(status, out))
            except urllib.error.HTTPError as exc:
                detail = ""
                try:
                    detail = exc.read().decode()[:2000]
                except Exception:
                    pass
                logger.warning(
                    "WARN: %s HTTP %s: %s", NODE_LABEL, exc.code, detail
                )
                print(
                    json.dumps(
                        {
                            "status": exc.code,
                            "body": {"error": detail, "node": NODE_LABEL},
                        }
                    )
                )
            except Exception as exc:
                logger.warning("WARN: %s call failed: %s", NODE_LABEL, exc)
                print(
                    json.dumps(
                        {
                            "status": "error",
                            "body": {"error": str(exc), "node": NODE_LABEL},
                        }
                    )
                )
