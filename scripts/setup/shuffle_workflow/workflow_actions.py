"""Action Factory — define each individual Shuffle workflow action.

Each action is built independently and then assembled in
:mod:`workflow_definition`.  Embedded Python scripts are loaded as
text via :mod:`script_loader` so they live as real ``.py`` files in
``shuffle_workflow/scripts/``.
"""

from __future__ import annotations

import base64
import json
import logging
from dataclasses import dataclass, field
from typing import Any

from . import config, script_loader
from .utils import action, branch, execute_python_action, param, pos

logger = logging.getLogger(__name__)


# ── Action IDs (stable identifiers Shuffle depends on) ────────────────────────
ACT_NORMALIZE = "act_normalize_inputs"
ACT_THEHIVE = "act_thehive_create_case"
ACT_THEHIVE_TASK = "act_thehive_add_task"
ACT_VERIFY_TASK = "act_verify_task"
ACT_CALC_TASK_TITLE = "act_calc_task_title"
ACT_THEHIVE_OBS_HASH = "act_thehive_obs_hash"
ACT_VERIFY_OBS_HASH = "act_verify_obs_hash"
ACT_THEHIVE_OBS_IP = "act_thehive_obs_ip"
ACT_VERIFY_OBS_IP = "act_verify_obs_ip"
ACT_CORTEX_HASH = "act_cortex_hash"
ACT_VERIFY_CORTEX_HASH = "act_verify_cortex_hash"
ACT_CORTEX_IP = "act_cortex_ip"
ACT_VERIFY_CORTEX_IP = "act_verify_cortex_ip"
ACT_MISP_CREATE = "act_misp_create_event"
ACT_MISP = "act_misp_search"
ACT_VERIFY_MISP = "act_verify_misp"
ACT_BUILD_ES_JSON = "act_build_es_json"
ACT_ES = "act_es_index"
ACT_VERIFY_ES = "act_verify_es"
ACT_CALC_MTTR = "act_calc_mttr"
ACT_INDEX_METRICS = "act_index_metrics"
ACT_BUILD_METRICS_JSON = "act_build_metrics_json"
ACT_CORTEX_HASH_VIRUSSHARE = "act_cortex_hash_virusshare"
ACT_CORTEX_IP_DSHIELD = "act_cortex_ip_dshield"
ACT_CORTEX_IP_MNEMONIC_PDNS = "act_cortex_ip_mnemonic_pdns"
ACT_CORTEX_IP_GOOGLEDNS = "act_cortex_ip_googledns"
ACT_CORTEX_IP_IPAPI = "act_cortex_ip_ipapi"
ACT_TENZIR_ANALYZE = "act_tenzir_analyze"
ACT_TENZIR_SERVE = "act_tenzir_serve"
ACT_NETWORK_WATCH = "act_network_watch"
ACT_REDIS_CACHE = "act_redis_cache"
ACT_LOKI_SEARCH = "act_loki_search"
ACT_VERIFY_TENZIR = "act_verify_tenzir"
ACT_VERIFY_NETWORK = "act_verify_network"
ACT_VERIFY_REDIS = "act_verify_redis"
ACT_VERIFY_LOKI = "act_verify_loki"
ACT_CALC_DECISION = "act_calc_decision"
ACT_CONTAINMENT = "act_containment"
ACT_MARK_FP = "act_mark_false_positive"
ACT_UPDATE_INPROGRESS = "act_update_inprogress"
ACT_NOTIFY_CRITICAL = "act_notify_critical"
ACT_NOTIFY_INFO = "act_notify_info"
ACT_ENRICH_CASE = "act_enrich_case"

TRIGGER_NODE = "webhook_trigger"


@dataclass
class WorkflowContext:
    """Resolved keys, IDs and runtime values needed to build the workflow."""

    # API keys
    thehive_key: str
    cortex_key: str
    misp_key: str
    # App IDs (resolved from Shuffle)
    app_id_http: str
    app_id_shuffle_tools: str
    # Cortex basic auth (base64)
    cortex_basic: str
    # ES basic auth (base64)
    es_basic: str
    # Selected analyzer IDs
    hash_analyzer_id: str = "Hashdd_Status"
    ip_analyzer_id: str = "IP-API"
    hash_virusshare_id: str = "Virusshare_2_0"
    ip_dshield_id: str = "DShield_lookup"
    ip_mnemonic_pdns_id: str = "Mnemonic_pDNS_Public"
    ip_googledns_id: str = "GoogleDNS_resolve"
    ip_ipapi_id: str = "IP-API"
    # Availability flags for secondary analyzers
    has_hash_virusshare: bool = False
    has_ip_dshield: bool = False
    has_ip_mnemonic_pdns: bool = False
    has_ip_googledns: bool = False
    has_ip_ipapi: bool = False
    # Dynamic Cortex actions/branches (auto-wired from installed analyzers)
    dynamic_cortex_actions: list[dict[str, Any]] = field(default_factory=list)
    dynamic_cortex_branches: list[dict[str, Any]] = field(default_factory=list)
    # Loki query time range (nanoseconds)
    loki_start_ns: int = 0
    loki_end_ns: int = 0


def _es_basic_auth() -> str:
    """Build the ES Basic auth header value."""
    return base64.b64encode(f"{config.ES_USER}:{config.ES_PASS}".encode()).decode()


def _tenzir_headers() -> str:
    """Tenzir REST headers — X-Tenzir-Token required in upstream mode."""
    hdr = "Content-Type: application/json"
    if config.TENZIR_TOKEN:
        hdr += f"\nX-Tenzir-Token: {config.TENZIR_TOKEN}"
    return hdr


def _tenzir_headers_json() -> str:
    """Same headers as a JSON object for guarded service nodes.

    D4: the token is a ``secret:`` reference resolved at runtime — the
    workflow JSON no longer carries raw credentials.
    """
    hdrs = {"Content-Type": "application/json"}
    if config.TENZIR_TOKEN:
        hdrs["X-Tenzir-Token"] = "secret:tenzir_token"
    return json.dumps(hdrs)


def _redis_headers_json() -> str:
    """Cache API headers as JSON — service token only when provisioned."""
    hdrs = {"Content-Type": "application/json"}
    if config.CACHE_SERVICE_TOKEN:
        hdrs["X-Service-Token"] = "secret:cache_service_token"
    return json.dumps(hdrs)


def _cortex_basic_auth() -> str:
    """Build the Cortex Basic auth header value from the latest .env.full."""
    from .credentials import fetch_password_from_env

    cortex_pass = fetch_password_from_env("CORTEX_ADMIN_PASSWORD", config.CORTEX_ADMIN_PASS)
    cortex_user = fetch_password_from_env("CORTEX_ADMIN_USER", config.CORTEX_ADMIN_USER)
    return base64.b64encode(f"{cortex_user}:{cortex_pass}".encode()).decode()


def cortex_guarded_action(
    app_id_shuffle_tools: str,
    aid: str,
    label: str,
    analyzer_id: str,
    field_token: str,
    dtype: str,
    position: dict[str, Any],
) -> dict[str, Any]:
    """Build a guarded Cortex analyzer node (execute_python + cortex_run_guarded).

    Alerts can arrive with empty observables (edge cases, partial payloads);
    raw http nodes then fired analyzer jobs that deterministically failed
    (RDAP on domain="", hash="" on static nodes — DT-01 / TC-KPI-06).
    The guarded script skips the call on empty input and prints the same
    {status, body} envelope the http app produced, so $node consumers keep
    working (they unwrap the {"success","message"} python-result envelope).
    """
    code = (
        script_loader.load_script("cortex_run_guarded")
        .replace("__ANAME__", label)
        .replace(
            "__ANALYZER_URL__",
            f"{config.CORTEX_INT}/api/analyzer/{analyzer_id}/run",
        )
        .replace("__SECRETS_TOKEN__", config.SECRETS_SERVICE_TOKEN)
        .replace("__DTYPE__", dtype)
        .replace("__FIELD_TOKEN__", field_token)
    )
    return execute_python_action(aid, label, code, position, app_id_shuffle_tools)


def _cortex_guarded(
    ctx: WorkflowContext,
    aid: str,
    label: str,
    analyzer_id: str,
    field_token: str,
    dtype: str,
    position: dict[str, Any],
) -> dict[str, Any]:
    """Thin wrapper passing the WorkflowContext through to cortex_guarded_action."""
    return cortex_guarded_action(
        ctx.app_id_shuffle_tools,
        aid,
        label,
        analyzer_id,
        field_token,
        dtype,
        position,
    )


def _thehive_guarded(
    ctx: WorkflowContext,
    aid: str,
    label: str,
    method: str,
    api_path: str,
    body_json: str,
    position: dict[str, Any],
) -> dict[str, Any]:
    """Build a guarded TheHive node (execute_python + thehive_call_guarded).

    Native http nodes fire `//api/v1/case//task`-style calls whenever the
    parent ``$thehive_create_case.message.body._id`` resolves empty
    (rejected alert, failed create) — Shuffle 2.2.1 branch conditions can't
    gate them (they never evaluate true), so the guard lives inside the
    node script: empty case_id or unresolved ``$`` refs in the body skip
    the call entirely (TC-18 bursts produced 400/403/404 spam + Retry
    stack traces before this).
    """
    code = (
        script_loader.load_script("thehive_call_guarded")
        .replace("__NODE_LABEL__", label)
        .replace("__THEHIVE_INT__", config.THEHIVE_INT)
        .replace("__API_PATH__", api_path)
        .replace("__METHOD__", method)
        .replace("__SECRETS_TOKEN__", config.SECRETS_SERVICE_TOKEN)
        .replace("__BODY_JSON__", body_json)
    )
    return execute_python_action(aid, label, code, position, ctx.app_id_shuffle_tools)


def _service_guarded(
    ctx: WorkflowContext,
    aid: str,
    label: str,
    method: str,
    service_url: str,
    headers_json: str,
    body_json: str,
    position: dict[str, Any],
) -> dict[str, Any]:
    """Build a guarded external-service node (execute_python + service_call_guarded).

    D2 short-circuit: the embedded script first reads
    ``$normalize_inputs.message.ok`` — on a rejected alert that reference
    never resolves (normalize raised) so the node emits a clean
    ``{"status":"skipped"}`` SUCCESS result instead of either erroring on
    unresolved ``$`` refs or, worse, firing the call with exec-level fields
    that were never validated (BURST-* rejections still indexed docs).
    """
    code = (
        script_loader.load_script("service_call_guarded")
        .replace("__NODE_LABEL__", label)
        .replace("__SERVICE_URL__", service_url)
        .replace("__METHOD__", method)
        .replace("__HEADERS_JSON__", headers_json)
        .replace("__SECRETS_TOKEN__", config.SECRETS_SERVICE_TOKEN)
        .replace("__BODY_JSON__", body_json)
    )
    return execute_python_action(aid, label, code, position, ctx.app_id_shuffle_tools)


def build_actions(ctx: WorkflowContext) -> list[dict[str, Any]]:
    """Build the complete list of workflow action nodes."""
    load = script_loader.load_script

    actions_list: list[dict[str, Any]] = [
        # ── Node 0. normalize_inputs ─────────────────────────────────────────
        execute_python_action(
            ACT_NORMALIZE,
            "normalize_inputs",
            load("normalize_inputs")
            .replace("__ALERT_KEY_ID__", config.ALERT_SIGNING_KEY_ID)
            .replace("__CALLBACK_KEY_ID__", config.CALLBACK_HMAC_KEY_ID)
            .replace("__SECRETS_TOKEN__", config.SECRETS_SERVICE_TOKEN),
            pos(250, 0),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 1. TheHive: dedup-or-create case ────────────────────────────
        # Was a plain HTTP POST /api/v1/case; retried webhook sends minted a
        # second execution for the same alert_id and duplicated cases (TC-26).
        # Now a script node that returns an existing case carrying the same
        # alert_id instead of creating a duplicate. Node name unchanged so
        # `$thehive_create_case.message.body._id` downstream refs keep working.
        execute_python_action(
            ACT_THEHIVE,
            "thehive_create_case",
            load("dedup_or_create_case")
            .replace("__THEHIVE_INT__", config.THEHIVE_INT)
            .replace("__SECRETS_TOKEN__", config.SECRETS_SERVICE_TOKEN),
            pos(300, 0),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 2c. calc_task_title ─────────────────────────────────────────
        execute_python_action(
            ACT_CALC_TASK_TITLE,
            "calc_task_title",
            load("calc_task_title"),
            pos(300, -200),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 3. TheHive: add hash observable (guarded) ───────────────────
        # Was a native http POST — fired `/case//observable` (403) whenever
        # the parent case_id was empty. Guarded script skips instead.
        _thehive_guarded(
            ctx,
            ACT_THEHIVE_OBS_HASH,
            "thehive_obs_hash",
            "POST",
            "/api/v1/case/{CID}/observable",
            '{"dataType":"hash","data":"$exec.hash",'
            '"message":"Process hash from ransomware alert",'
            '"tlp":2,"ioc":true,"tags":["ransomware","hash"]}',
            pos(300, -150),
        ),
        # ── Node 4. TheHive: add IP observable (guarded) ─────────────────────
        _thehive_guarded(
            ctx,
            ACT_THEHIVE_OBS_IP,
            "thehive_obs_ip",
            "POST",
            "/api/v1/case/{CID}/observable",
            '{"dataType":"ip","data":"$exec.src_ip",'
            '"message":"Source IP from ransomware alert",'
            '"tlp":2,"ioc":true,"tags":["ransomware","ip"]}',
            pos(300, 150),
        ),
        # ── Node 2. TheHive: add investigation task (guarded) ────────────────
        _thehive_guarded(
            ctx,
            ACT_THEHIVE_TASK,
            "thehive_add_task",
            "POST",
            "/api/v1/case/{CID}/task",
            '{"title":"$calc_task_title.message",'
            '"description":"Analyze hash and IP with Cortex and MISP.'
            ' Contain and preserve evidence.",'
            '"status":"Waiting","order":0,"flag":false}',
            pos(300, -250),
        ),
        # ── Node 5. Cortex: hash job (guarded — skips on empty hash) ────────
        _cortex_guarded(
            ctx,
            ACT_CORTEX_HASH,
            "cortex_hash",
            ctx.hash_analyzer_id,
            "$exec.hash",
            "hash",
            pos(950, -200),
        ),
        # ── Node 12. Cortex: hash with Virusshare (guarded) ────────────────
        _cortex_guarded(
            ctx,
            ACT_CORTEX_HASH_VIRUSSHARE,
            "cortex_hash_virusshare",
            ctx.hash_virusshare_id,
            "$exec.hash",
            "hash",
            pos(950, -300),
        ),
        # ── Node 5b. verify_cortex_hash ──────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_CORTEX_HASH,
            "verify_cortex_hash",
            load("verify_cortex_hash"),
            pos(990, -200),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 6. Cortex: IP job (guarded — skips on empty src_ip) ────────
        _cortex_guarded(
            ctx,
            ACT_CORTEX_IP,
            "cortex_ip",
            ctx.ip_analyzer_id,
            "$exec.src_ip",
            "ip",
            pos(950, 0),
        ),
        # ── Node 14. Cortex: IP with DShield (guarded) ───────────────────────
        _cortex_guarded(
            ctx,
            ACT_CORTEX_IP_DSHIELD,
            "cortex_ip_dshield",
            ctx.ip_dshield_id,
            "$exec.src_ip",
            "ip",
            pos(950, 100),
        ),
        # ── Node 17. Cortex: IP with IP-API (guarded) ────────────────────────
        _cortex_guarded(
            ctx,
            ACT_CORTEX_IP_IPAPI,
            "cortex_ip_ipapi",
            ctx.ip_ipapi_id,
            "$exec.src_ip",
            "ip",
            pos(950, 200),
        ),
        # ── Node 15. Cortex: IP with Mnemonic pDNS Public (guarded) ─────────
        _cortex_guarded(
            ctx,
            ACT_CORTEX_IP_MNEMONIC_PDNS,
            "cortex_ip_mnemonic_pdns",
            ctx.ip_mnemonic_pdns_id,
            "$exec.src_ip",
            "ip",
            pos(950, 300),
        ),
        # ── Node 16. Cortex: IP with GoogleDNS (guarded) ────────────────────
        _cortex_guarded(
            ctx,
            ACT_CORTEX_IP_GOOGLEDNS,
            "cortex_ip_googledns",
            ctx.ip_googledns_id,
            "$exec.src_ip",
            "ip",
            pos(950, 400),
        ),
        # ── Node 6b. verify_cortex_ip ────────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_CORTEX_IP,
            "verify_cortex_ip",
            load("verify_cortex_ip"),
            pos(990, 0),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 7. MISP: create event (guarded) ─────────────────────────────
        # Was a native http POST with $exec fields — a rejected alert still
        # minted a MISP event. Now gated on normalize.ok; empty observables
        # are pruned out of the Attribute list before posting.
        _service_guarded(
            ctx,
            ACT_MISP_CREATE,
            "misp_create",
            "POST",
            f"{config.MISP_INT}/events",
            '{"Content-Type":"application/json","Accept":"application/json",'
            '"Authorization":"secret:misp_api_key"}',
            '{"info": "SOAR alert $normalize_inputs.message.alert_id",'
            ' "threat_level_id": 3, "analysis": 0, "distribution": 0, '
            '"Attribute": [{"type": "sha256", "value":'
            ' "$normalize_inputs.message.hash", "to_ids": true},'
            ' {"type": "ip-dst", "value":'
            ' "$normalize_inputs.message.src_ip", "to_ids": true}]}',
            pos(940, 200),
        ),
        # ── Node 7a. MISP: search hash (guarded) ─────────────────────────────
        _service_guarded(
            ctx,
            ACT_MISP,
            "misp_search",
            "POST",
            f"{config.MISP_INT}/attributes/restSearch",
            '{"Content-Type":"application/json",'
            '"Authorization":"secret:misp_api_key"}',
            '{"returnFormat": "json",'
            ' "value": "$normalize_inputs.message.hash",'
            ' "type": ["md5", "sha1", "sha256"], "limit": 10}',
            pos(950, 200),
        ),
        # ── Node 7b. verify_misp ─────────────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_MISP,
            "verify_misp",
            load("verify_misp"),
            pos(990, 200),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 7b. build_es_json ────────────────────────────────────────────
        execute_python_action(
            ACT_BUILD_ES_JSON,
            "build_es_json",
            load("build_es_json"),
            pos(1190, -100),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 8. ES: index alert (guarded) ────────────────────────────────
        # Was a native http POST with $exec.alert_id — rejected alerts still
        # indexed soar-alerts docs. Now gated on normalize.ok and doc id
        # comes from the validated normalized alert_id (idempotent).
        _service_guarded(
            ctx,
            ACT_ES,
            "es_index",
            "POST",
            f"{config.ES_INT}/soar-alerts/_doc/{{AID}}",
            '{"Content-Type":"application/json","Authorization":"Basic secret:elasticsearch_basic"}',
            "$build_es_json.message",
            pos(1200, -100),
        ),
        # ── Node 8b. verify_es ───────────────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_ES,
            "verify_es",
            load("verify_es"),
            pos(1240, -100),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 2b. verify_task ─────────────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_TASK,
            "verify_task",
            load("verify_task"),
            pos(700, -150),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 3b. verify_obs_hash ─────────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_OBS_HASH,
            "verify_obs_hash",
            load("verify_obs_hash"),
            pos(700, 0),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 4b. verify_obs_ip ───────────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_OBS_IP,
            "verify_obs_ip",
            load("verify_obs_ip"),
            pos(700, 150),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 10. calc_mttr ───────────────────────────────────────────────
        execute_python_action(
            ACT_CALC_MTTR,
            "calc_mttr",
            load("calc_mttr"),
            pos(1400, 0),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 31. TheHive: enrich case (guarded PATCH) ────────────────────
        # build_hive_summary is fused into calc_mttr (2026-11-07) — the node
        # emits {"mttr_seconds", "summary"}; summary arrives JSON-escaped so
        # it can be embedded inside this JSON body safely.
        _thehive_guarded(
            ctx,
            ACT_ENRICH_CASE,
            "enrich_case",
            "PATCH",
            "/api/v1/case/{CID}",
            '{"description": "$calc_mttr.message.summary",'
            ' "tags": ["ransomware", "soar-lab", "analyzed",'
            ' "tenzir", "network-watcher", "redis", "loki",'
            ' "mttr-calculated",'
            ' "alert_id:$normalize_inputs.message.alert_id",'
            ' "trace_id:$normalize_inputs.message.trace_id"]}',
            pos(1800, 0),
        ),
        # ── Node 11b. build_metrics_json ─────────────────────────────────────
        execute_python_action(
            ACT_BUILD_METRICS_JSON,
            "build_metrics_json",
            load("build_metrics_json"),
            pos(1650, 0),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 11. ES: index metrics (guarded) ─────────────────────────────
        # alert_id as document ID for idempotency (prevents duplicates on
        # retries). Guarded: rejected alerts must not pollute soar-metrics.
        _service_guarded(
            ctx,
            ACT_INDEX_METRICS,
            "es_index_metrics",
            "POST",
            f"{config.ES_INT}/soar-metrics/_doc/{{AID}}",
            '{"Content-Type":"application/json","Authorization":"Basic secret:elasticsearch_basic"}',
            "$build_metrics_json.message",
            pos(1600, 0),
        ),
        # ── Node 18. Tenzir: create pipeline (guarded) ───────────────────────
        # Was a native http POST — a rejected alert still created a pipeline
        # and left spawned app containers behind (Created orphans root cause).
        _service_guarded(
            ctx,
            ACT_TENZIR_ANALYZE,
            "tenzir_analyze",
            "POST",
            f"{config.TENZIR_URL}/api/v0/pipeline/create",
            _tenzir_headers_json(),
            '{"definition": "export | where hostname == '
            '\\"$normalize_inputs.message.hostname\\" or '
            'src_ip == \\"$normalize_inputs.message.src_ip\\" | head 100 | '
            'serve \\"$normalize_inputs.message.alert_id\\"", '
            '"name": "tenzir-$normalize_inputs.message.alert_id", '
            '"hidden": true, "ttl": "30s", "autostart": {"created": true}}',
            pos(1600, -200),
        ),
        # ── Node 18b. Tenzir: fetch served results (guarded) ──────────────────
        _service_guarded(
            ctx,
            ACT_TENZIR_SERVE,
            "tenzir_serve",
            "POST",
            f"{config.TENZIR_URL}/api/v0/serve",
            _tenzir_headers_json(),
            '{"serve_id": "$normalize_inputs.message.alert_id", '
            '"continuation_token": null, "timeout": "3s", "max_events": 100}',
            pos(1600, -150),
        ),
        # ── Node 19. Network Watcher (guarded) ───────────────────────────────
        _service_guarded(
            ctx,
            ACT_NETWORK_WATCH,
            "network_watch",
            "GET",
            "http://network-watcher:8080/api/connections"
            "?ip=$normalize_inputs.message.src_ip_enc&limit=50",
            '{"Content-Type": "application/json"}',
            "",
            pos(1600, -100),
        ),
        # ── Node 20. Redis: cache IoCs (guarded) ─────────────────────────────
        _service_guarded(
            ctx,
            ACT_REDIS_CACHE,
            "redis_cache",
            "POST",
            f"{config.API_URL}/api/v1/cache/ioc",
            _redis_headers_json(),
            '{"key": "ioc:$normalize_inputs.message.hash", '
            '"value": "$normalize_inputs.message.alert_id", "ttl_seconds": 3600}',
            pos(1600, 100),
        ),
        # ── Node 21. Loki: search logs (guarded) ─────────────────────────────
        _service_guarded(
            ctx,
            ACT_LOKI_SEARCH,
            "loki_search",
            "GET",
            f"{config.LOKI_URL}/loki/api/v1/query_range"
            "?query=%7Bjob%3D~%22.%2B%22%7D%20%7C~%20%22"
            "$normalize_inputs.message.hostname%7C"
            "$normalize_inputs.message.src_ip%22"
            "&limit=100"
            f"&start={ctx.loki_start_ns}&end={ctx.loki_end_ns}",
            '{"Content-Type": "application/json"}',
            "",
            pos(1600, 200),
        ),
        # ── Node 22. verify_tenzir ───────────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_TENZIR,
            "verify_tenzir",
            load("verify_tenzir"),
            pos(1640, -200),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 23. verify_network ──────────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_NETWORK,
            "verify_network",
            load("verify_network"),
            pos(1640, -100),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 24. verify_redis ────────────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_REDIS,
            "verify_redis",
            load("verify_redis"),
            pos(1640, 100),
            ctx.app_id_shuffle_tools,
        ),
        # ── Node 25. verify_loki ─────────────────────────────────────────────
        execute_python_action(
            ACT_VERIFY_LOKI,
            "verify_loki",
            load("verify_loki"),
            pos(1640, 200),
            ctx.app_id_shuffle_tools,
        ),
        # ── N6. calc_decision ────────────────────────────────────────────────
        execute_python_action(
            ACT_CALC_DECISION,
            "calc_decision",
            load("calc_decision"),
            pos(1450, 0),
            ctx.app_id_shuffle_tools,
        ),
        # ── N7. containment (malicious branch) ───────────────────────────────
        execute_python_action(
            ACT_CONTAINMENT,
            "containment",
            load("containment").replace("__SECRETS_TOKEN__", config.SECRETS_SERVICE_TOKEN),
            pos(1500, -200),
            ctx.app_id_shuffle_tools,
        ),
        # ── N8. update_inprogress (malicious branch) ─────────────────────────
        # PATCHes the case New -> InProgress; needs the same TheHive
        # placeholder substitution as mark_false_positive.
        execute_python_action(
            ACT_UPDATE_INPROGRESS,
            "update_inprogress",
            load("update_inprogress")
            .replace("__THEHIVE_INT__", config.THEHIVE_INT)
            .replace("__SECRETS_TOKEN__", config.SECRETS_SERVICE_TOKEN),
            pos(1550, -200),
            ctx.app_id_shuffle_tools,
        ),
        # ── N9. notify_critical (malicious branch) ───────────────────────────
        execute_python_action(
            ACT_NOTIFY_CRITICAL,
            "notify_critical",
            load("notify_critical"),
            pos(1600, -200),
            ctx.app_id_shuffle_tools,
        ),
        # ── N7b. mark_false_positive (benign branch) ─────────────────────────
        # The mark_false_positive script has __THEHIVE_INT__ and __THEHIVE_KEY__
        # placeholders that we substitute with the real values.
        execute_python_action(
            ACT_MARK_FP,
            "mark_false_positive",
            load("mark_false_positive")
            .replace("__THEHIVE_INT__", config.THEHIVE_INT)
            .replace("__SECRETS_TOKEN__", config.SECRETS_SERVICE_TOKEN),
            pos(1500, 200),
            ctx.app_id_shuffle_tools,
        ),
        # ── N9b. notify_info (benign branch) ─────────────────────────────────
        execute_python_action(
            ACT_NOTIFY_INFO,
            "notify_info",
            load("notify_info"),
            pos(1600, 200),
            ctx.app_id_shuffle_tools,
        ),
    ]

    # Drop secondary Cortex analyzer nodes that are not actually installed
    _unavailable = {
        aid
        for aid, available in (
            (ACT_CORTEX_HASH_VIRUSSHARE, ctx.has_hash_virusshare),
            (ACT_CORTEX_IP_DSHIELD, ctx.has_ip_dshield),
            (ACT_CORTEX_IP_MNEMONIC_PDNS, ctx.has_ip_mnemonic_pdns),
            (ACT_CORTEX_IP_GOOGLEDNS, ctx.has_ip_googledns),
            (ACT_CORTEX_IP_IPAPI, ctx.has_ip_ipapi),
        )
        if not available
    }
    if _unavailable:
        logger.info(
            "  [cortex] Skipping %d node(s) for unavailable analyzers: %s",
            len(_unavailable),
            sorted(_unavailable),
        )
    actions_list = [a for a in actions_list if a["id"] not in _unavailable]
    actions_list.extend(ctx.dynamic_cortex_actions)

    return actions_list


def build_branches(ctx: WorkflowContext) -> list[dict[str, Any]]:
    """Build the complete list of workflow branches (edges)."""
    _unavailable = {
        aid
        for aid, available in (
            (ACT_CORTEX_HASH_VIRUSSHARE, ctx.has_hash_virusshare),
            (ACT_CORTEX_IP_DSHIELD, ctx.has_ip_dshield),
            (ACT_CORTEX_IP_MNEMONIC_PDNS, ctx.has_ip_mnemonic_pdns),
            (ACT_CORTEX_IP_GOOGLEDNS, ctx.has_ip_googledns),
            (ACT_CORTEX_IP_IPAPI, ctx.has_ip_ipapi),
        )
        if not available
    }

    branches_list = [
        # Webhook → normalize inputs
        branch("br_wh_normalize", TRIGGER_NODE, ACT_NORMALIZE),
        # Normalize (case JSON fused inline) → create case
        branch("br_normalize_thehive", ACT_NORMALIZE, ACT_THEHIVE),
        # Case created → observables and task in PARALLEL
        branch("br_hive_obs_hash", ACT_THEHIVE, ACT_THEHIVE_OBS_HASH),
        branch("br_hive_obs_ip", ACT_THEHIVE, ACT_THEHIVE_OBS_IP),
        branch("br_hive_calc_title", ACT_THEHIVE, ACT_CALC_TASK_TITLE),
        branch("br_hive_task", ACT_CALC_TASK_TITLE, ACT_THEHIVE_TASK),
        branch("br_hive_cortex_hash", ACT_THEHIVE, ACT_CORTEX_HASH),
        branch("br_hive_cortex_hash_virusshare", ACT_THEHIVE, ACT_CORTEX_HASH_VIRUSSHARE),
        branch("br_hive_cortex_ip", ACT_THEHIVE, ACT_CORTEX_IP),
        branch("br_hive_cortex_ip_dshield", ACT_THEHIVE, ACT_CORTEX_IP_DSHIELD),
        branch("br_hive_cortex_ip_mnemonic_pdns", ACT_THEHIVE, ACT_CORTEX_IP_MNEMONIC_PDNS),
        branch("br_hive_cortex_ip_googledns", ACT_THEHIVE, ACT_CORTEX_IP_GOOGLEDNS),
        branch("br_hive_cortex_ip_ipapi", ACT_THEHIVE, ACT_CORTEX_IP_IPAPI),
        branch("br_hive_misp_create", ACT_THEHIVE, ACT_MISP_CREATE),
        # misp_search reads $exec.hash — NOT $misp_create — so it fans out
        # from thehive in parallel with event creation (verified 2026-11-07:
        # the create→search chain only added ~6s of ceremonial ordering).
        branch("br_hive_misp_search", ACT_THEHIVE, ACT_MISP),
        branch("br_hive_build_es", ACT_THEHIVE, ACT_BUILD_ES_JSON),
        # Case created → advanced analysis
        branch("br_hive_tenzir", ACT_THEHIVE, ACT_TENZIR_ANALYZE),
        branch("br_tenzir_create_serve", ACT_TENZIR_ANALYZE, ACT_TENZIR_SERVE),
        branch("br_hive_network", ACT_THEHIVE, ACT_NETWORK_WATCH),
        branch("br_hive_redis", ACT_THEHIVE, ACT_REDIS_CACHE),
        branch("br_hive_loki", ACT_THEHIVE, ACT_LOKI_SEARCH),
        # Cortex hash → verify job
        branch("br_cortex_hash_verify", ACT_CORTEX_HASH, ACT_VERIFY_CORTEX_HASH),
        # Cortex IP → verify job
        branch("br_cortex_ip_verify", ACT_CORTEX_IP, ACT_VERIFY_CORTEX_IP),
        # MISP → verify search
        branch("br_misp_verify", ACT_MISP, ACT_VERIFY_MISP),
        # build_es_json → ES
        branch("br_build_es", ACT_BUILD_ES_JSON, ACT_ES),
        # ES → verify indexing
        branch("br_es_verify", ACT_ES, ACT_VERIFY_ES),
        # New analysis → verification
        branch("br_tenzir_verify", ACT_TENZIR_SERVE, ACT_VERIFY_TENZIR),
        branch("br_network_verify", ACT_NETWORK_WATCH, ACT_VERIFY_NETWORK),
        branch("br_redis_verify", ACT_REDIS_CACHE, ACT_VERIFY_REDIS),
        branch("br_loki_verify", ACT_LOKI_SEARCH, ACT_VERIFY_LOKI),
        # Verification nodes stay live as leaf checks (their results land in
        # the execution doc for metrics/KPIs), but they no longer gate the
        # decision: calc_decision consumes RAW node outputs ($cortex_hash,
        # $cortex_ip, $cortex_ip_*, $misp_search, $tenzir_serve,
        # $network_watch, $loki_search) — verified 2026-11-07 — so the join
        # binds on the real data deps and drops ~13s of verify dispatch
        # latency from the critical path.
        branch("br_obs_hash_verify", ACT_THEHIVE_OBS_HASH, ACT_VERIFY_OBS_HASH),
        branch("br_obs_ip_verify", ACT_THEHIVE_OBS_IP, ACT_VERIFY_OBS_IP),
        branch("br_task_verify", ACT_THEHIVE_TASK, ACT_VERIFY_TASK),
        # Raw data deps → calculate decision (N6 join barrier)
        branch("br_hash_decision", ACT_CORTEX_HASH, ACT_CALC_DECISION),
        branch("br_ip_decision", ACT_CORTEX_IP, ACT_CALC_DECISION),
        branch("br_misp_decision", ACT_MISP, ACT_CALC_DECISION),
        branch("br_tenzir_decision", ACT_TENZIR_SERVE, ACT_CALC_DECISION),
        branch("br_network_decision", ACT_NETWORK_WATCH, ACT_CALC_DECISION),
        branch("br_loki_decision", ACT_LOKI_SEARCH, ACT_CALC_DECISION),
        # New Cortex analyzers → calculate decision (no individual verification)
        branch("br_cortex_hash_virusshare_decision", ACT_CORTEX_HASH_VIRUSSHARE, ACT_CALC_DECISION),
        branch("br_cortex_ip_dshield_decision", ACT_CORTEX_IP_DSHIELD, ACT_CALC_DECISION),
        branch(
            "br_cortex_ip_mnemonic_pdns_decision", ACT_CORTEX_IP_MNEMONIC_PDNS, ACT_CALC_DECISION
        ),
        branch("br_cortex_ip_googledns_decision", ACT_CORTEX_IP_GOOGLEDNS, ACT_CALC_DECISION),
        branch("br_cortex_ip_ipapi_decision", ACT_CORTEX_IP_IPAPI, ACT_CALC_DECISION),
        # ── N6 decision → N7/N7b branching ──
        # NOTE: Shuffle 2.2.1's native branch conditions never evaluate as true.
        # Both branches are unconditional; each downstream node performs its
        # own internal guard against $calc_decision.message.decision.
        branch("br_decision_contain", ACT_CALC_DECISION, ACT_CONTAINMENT),
        # Parallel tail (data-verified 2026-11-07): notify_critical reads
        # $calc_decision/$exec/$thehive_create_case — NOT $update_inprogress —
        # so it can fan out after containment alongside update_inprogress,
        # saving one ~3s dispatch hop on the malicious path.
        branch("br_contain_inprogress", ACT_CONTAINMENT, ACT_UPDATE_INPROGRESS),
        branch("br_contain_notify", ACT_CONTAINMENT, ACT_NOTIFY_CRITICAL),
        branch("br_notify_critical_mttr", ACT_NOTIFY_CRITICAL, ACT_CALC_MTTR),
        branch("br_decision_observe", ACT_CALC_DECISION, ACT_MARK_FP),
        branch("br_fp_notify_info", ACT_MARK_FP, ACT_NOTIFY_INFO),
        branch("br_notify_info_mttr", ACT_NOTIFY_INFO, ACT_CALC_MTTR),
        # Calculate MTTR → build summary → enrich case.
        # build_metrics_json reads $calc_mttr/$calc_decision/$exec/$thehive_*/
        # $cortex_*/$misp_search/$containment — NOT $enrich_case — so the
        # metrics path fans out from calc_mttr in parallel with the
        # summary→enrich branch, saving ~2 sequential dispatch hops.
        # calc_mttr (mttr+summary fused) → enrich case & metrics in parallel
        branch("br_mttr_enrich", ACT_CALC_MTTR, ACT_ENRICH_CASE),
        branch("br_mttr_metrics_json", ACT_CALC_MTTR, ACT_BUILD_METRICS_JSON),
        branch("br_metrics_json_index", ACT_BUILD_METRICS_JSON, ACT_INDEX_METRICS),
    ]

    branches_list = [
        b
        for b in branches_list
        if b["source_id"] not in _unavailable and b["destination_id"] not in _unavailable
    ]
    branches_list.extend(ctx.dynamic_cortex_branches)

    return branches_list
