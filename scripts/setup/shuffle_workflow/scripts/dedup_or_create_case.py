# Embedded script: dedup_or_create_case
# Replaces the plain thehive_create_case HTTP node — same node name so
# downstream `$thehive_create_case.message.body._id` references keep resolving.
"""Shuffle node: create the TheHive case, deduplicated by alert_id.

A retried webhook send (client timeout while the server already queued the
execution) produces a second workflow execution for the same alert. Without
dedup each execution mints its own case — observed as duplicate TheHive cases
under storm/retry conditions. Before POSTing, this node scans recent cases
for the alert_id (``alert_id:{id}`` tag or description match) and returns the
existing case instead of creating a duplicate. The check-then-create window
is not atomic, so a hit is opportunistic — it covers the retry gap where the
first case is already indexed.
"""

import json
import secrets
import time
import urllib.error
import urllib.request

THEHIVE = "__THEHIVE_INT__"

# D28: distributed lock for the check-then-create window. Two concurrent
# executions for the same alert_id both miss the dedup scan and both POST
# a case — observed duplicate cases under retry storms (TC-26 residual).
# The lock lives in Redis via the Lab API (workers cannot speak RESP).
# D4: all credentials resolve at runtime via /api/v1/secrets — the
# workflow JSON carries only the scoped bootstrap token.
API_BASE = "http://api:8000"
SECRETS_TOKEN = "__SECRETS_TOKEN__"
if SECRETS_TOKEN.startswith("__"):
    SECRETS_TOKEN = ""

alert_id = r"""$exec.alert_id""".strip()

_SEC_CACHE = {}


def _secret(name):
    if name not in _SEC_CACHE:
        val = ""
        if SECRETS_TOKEN:
            try:
                req = urllib.request.Request(
                    API_BASE + "/api/v1/secrets/" + name,
                    headers={"X-Service-Token": SECRETS_TOKEN},
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    val = json.loads(resp.read()).get("value", "")
            except Exception:
                val = ""
        _SEC_CACHE[name] = val
    return _SEC_CACHE[name]


def _headers():
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {_secret('thehive_api_key')}",
    }


def _cache_token():
    return _secret("cache_service_token")


def _api_post(path, body, timeout=15):
    """POST to the Lab API cache-lock endpoints; None on any failure —
    the lock is opportunistic, never a hard dependency of case creation."""
    if not _cache_token():
        return None
    try:
        req = urllib.request.Request(
            API_BASE + path,
            data=json.dumps(body).encode(),
            headers={
                "Content-Type": "application/json",
                "X-Service-Token": _cache_token(),
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read() or b"{}")
    except Exception:
        return None


def _lock_key():
    return "soar:lock:case:" + alert_id if alert_id else ""


def _acquire_lock(token, tries=4, ttl=45):
    """Bounded acquire — a few short waits cover the holder's
    query+create (~seconds), not indefinite contention."""
    for i in range(tries):
        r = _api_post("/api/v1/cache/lock", {"key": _lock_key(), "token": token, "ttl_seconds": ttl})
        if r and r.get("acquired"):
            return True
        if r is None:
            return False  # lock infra down — fail open, no retry storm
        time.sleep(1.5 * (i + 1))
    return False


def _release_lock(token):
    if token:
        _api_post("/api/v1/cache/lock/release", {"key": _lock_key(), "token": token, "ttl_seconds": 1})


# Wall-clock budget for the whole node. The worker's app client times out at
# SHUFFLE_APP_SDK_TIMEOUT (300s) and returns nil WITHOUT recording a result —
# an over-running script orphans the execution (observed: 12-way burst left an
# execution stuck EXECUTING at 54/56 after this node's attempts=15 retry
# outran the cap). Clamp every request to the remaining budget so this node
# always prints its result envelope before the cap.
_START = time.time()
_BUDGET_S = 265


def _remaining_s():
    return _START + _BUDGET_S - time.time()


def _req(method, path, body=None, timeout=60, attempts=3):
    """1 try + retries with exponential backoff on network/5xx faults (D7).

    4xx answers propagate immediately — deterministic, retrying them just
    multiplies log spam. ``attempts`` is caller-tunable: the dedup query is
    a safe read (3), the case POST retried only once (a 5xx could land
    after the server committed — a second try risks a duplicate case).
    """
    data = json.dumps(body).encode() if body is not None else None
    last_exc = None
    last_was_5xx = False
    for attempt in range(attempts):
        rem = _remaining_s()
        if rem <= 2:
            break
        try:
            req = urllib.request.Request(
                THEHIVE + path, data=data, headers=_headers(), method=method
            )
            with urllib.request.urlopen(req, timeout=min(timeout, max(5, int(rem)))) as resp:
                raw = resp.read().decode()
            return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            if exc.code < 500:
                raise
            last_exc = exc
            last_was_5xx = True
        except Exception as exc:
            last_exc = exc
            last_was_5xx = False
        if attempt < attempts - 1 and _remaining_s() > 3:
            # 5xx retries back off harder than the generic 2s/4s — TheHive's
            # embedded graph (BerkeleyJE+ES index) can 500 a case POST while
            # a concurrent tag vertex is mid-commit ("Tag:~N not found");
            # the dangling name→id ref clears once the winning transaction
            # lands, typically within a few tens of seconds.
            time.sleep(min((4 * (attempt + 1)) if last_was_5xx else 2 * (attempt + 1), max(0.5, _remaining_s() - 2)))
    raise last_exc


def _find_case(needle):
    """Return (existing_case, error). error is surfaced for diagnosis."""
    if not needle:
        return None, "empty alert_id"
    try:
        rows = _req(
            "POST",
            "/api/v1/query",
            {
                "query": [
                    {"_name": "listCase"},
                    # Newest first — an unsorted page returns the oldest
                    # cases and misses the one a retried send just created.
                    {"_name": "sort", "_fields": [{"number": "desc"}]},
                    {"_name": "page", "from": 0, "to": 100},
                ]
            },
            timeout=30,
        )
    except Exception as exc:
        return None, f"query failed: {exc}"
    if not isinstance(rows, list):
        return None, f"unexpected response type {type(rows).__name__}"
    tag = f"alert_id:{needle}"
    for case in rows:
        if not isinstance(case, dict):
            continue
        if tag in (case.get("tags") or []):
            return case, None
        if needle in (case.get("description") or ""):
            return case, None
    return None, f"scanned {len(rows)} cases, no match"


try:
    case_body = json.loads(r"""$normalize_inputs.message.case""")
except Exception:
    case_body = {}

# Guard: when normalize_inputs failed/rejected upstream (invalid alert), its
# `.message.case` never resolves and case_body is {} — POSTing an empty body
# earns a deterministic 400 and every downstream `case//task|observable`
# call spams 403/404 (observed during TC-18 bursts on schema_version
# mismatches). Skip the POST entirely; downstream nodes receive _id="" and
# their guarded callers skip too.
if not isinstance(case_body, dict) or not case_body.get("title"):
    print(
        json.dumps(
            {
                "success": False,
                "deduped": False,
                "skipped": "no case payload - normalize_inputs failed or rejected the alert",
                "body": {"_id": ""},
            }
        )
    )
else:
    lock_token = secrets.token_hex(16) if (alert_id and _cache_token()) else ""
    locked = bool(lock_token) and _acquire_lock(lock_token)
    if lock_token and not locked:
        # Another execution holds the lock and is creating the case right
        # now — give it a beat; the re-scan below finds it (dedup win) or
        # we proceed fail-open (holder failed before creating — same risk
        # window as the pre-lock baseline).
        time.sleep(2)
    try:
        existing, dedup_err = _find_case(alert_id)
        if existing:
            print(json.dumps({"success": True, "deduped": True, "body": existing}))
        else:
            try:
                # attempts=15: TheHive 500s on tag-resolution races
                # ("Tag:~N not found") while concurrent case create/delete
                # commits race in JanusGraph — under load (TC-04/05 bursts)
                # the dangling name→id ref can persist for minutes, well past
                # the old ~40s window. The 5xx backoff sums to ~7min here,
                # enough to ride out the observed window. Dedup scan above
                # keeps a committed-then-500'd create from duplicating.
                created = _req("POST", "/api/v1/case", case_body, timeout=120, attempts=15)
                print(
                    json.dumps(
                        {
                            "success": True,
                            "deduped": False,
                            "dedup_note": dedup_err,
                            "body": created,
                        }
                    )
                )
            except urllib.error.HTTPError as exc:
                detail = exc.read()[:200].decode(errors="replace")
                print(
                    json.dumps(
                        {
                            "success": False,
                            "deduped": False,
                            # body._id must always exist — downstream nodes resolve
                            # `$thehive_create_case.message.body._id`; a missing key
                            # raises shuffle_variable_error BEFORE their code runs.
                            "body": {"_id": ""},
                            "error": f"HTTP {exc.code}: {detail}",
                        }
                    )
                )
            except Exception as exc:
                print(
                    json.dumps(
                        {
                            "success": False,
                            "deduped": False,
                            "body": {"_id": ""},
                            "error": str(exc),
                        }
                    )
                )
    finally:
        if locked:
            _release_lock(lock_token)
