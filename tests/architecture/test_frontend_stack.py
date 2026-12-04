#!/usr/bin/env python3
"""Static validators for the frontend/serving surface (WEB-EVAL-*).

Pins the bugs found live during the frontend evaluation into permanent
gates:

- WEB-EVAL-001..004: web-management's nginx served ``/api/*`` as static
  files — ``POST /api/auth/login`` returned 405 on the direct port AND on
  the SSO path (oauth2-proxy upstreams the static server). The config must
  proxy ``/api/`` (REST) and ``/api/ws/`` (WebSocket Upgrade headers) to
  the API, and must answer ``/health`` itself for the healthcheck.
- WEB-EVAL-005: the healthcheck was ``pgrep nginx`` — passed with a broken
  config. It must hit the application-level ``/health`` endpoint.
- WEB-EVAL-006/008: web-management ran as root with NET_BIND_SERVICE on
  :80. It now listens on :8080 so it can run fully as the nginx uid with
  ZERO capabilities and a read-only rootfs — same posture as docs-site.
- WEB-EVAL-009: the edge nginx published :80/:443 on 0.0.0.0 — the only
  non-loopback bind in the project, exposing TheHive/Cortex/Shuffle/UI
  auth surfaces to the LAN.
- WEB-EVAL-010: every published port in docker-compose.api.yml must be
  loopback-bound (127.0.0.1:...).
- XSS surface: ``escapeHtml`` must escape quotes too — it is used inside
  double-quoted attributes (data-exec=, title=) as well as element text.
"""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
API_COMPOSE = ROOT / "infra/docker/compose/docker-compose.api.yml"
HARDENED = ROOT / "infra/docker/compose/docker-compose.hardened.yml"
SSO_COMPOSE = ROOT / "infra/docker/compose/docker-compose.sso.yml"
WEB_NGINX = ROOT / "apps/web-management/nginx.conf"
EDGE_NGINX = ROOT / "infra/docker/config/nginx/nginx.conf"
JS_DIR = ROOT / "apps/web-management/js"


class _ComposeLoader(yaml.SafeLoader):
    """Compose-spec tags used by the hardened overlay (`!override`/`!reset`)."""


_ComposeLoader.add_constructor(
    "!override",
    lambda loader, node: loader.construct_sequence(node)
    if isinstance(node, yaml.SequenceNode)
    else loader.construct_mapping(node),
)
_ComposeLoader.add_constructor("!reset", lambda loader, node: None)


def _load(path: Path) -> dict:
    return yaml.load(path.read_text(encoding="utf-8"), Loader=_ComposeLoader)


@pytest.fixture(scope="module")
def api_compose() -> dict:
    return _load(API_COMPOSE)


@pytest.fixture(scope="module")
def hardened() -> dict:
    return _load(HARDENED)


@pytest.fixture(scope="module")
def web_nginx() -> str:
    return WEB_NGINX.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# WEB-EVAL-001..004 — /api must be proxied, not served as static files
# ---------------------------------------------------------------------------


def test_web_nginx_proxies_api_routes(web_nginx):
    """`location /api/` must proxy_pass to the API upstream."""
    api_block = re.search(r"location\s+/api/\s*\{(?P<body>[^}]*)\}", web_nginx)
    assert api_block, "no `location /api/` block — /api falls through to statics (405)"
    assert "proxy_pass" in api_block.group("body")


def test_web_nginx_proxies_websocket(web_nginx):
    """`/api/ws/` must carry Upgrade/Connection headers or WS tickets 400."""
    ws_block = re.search(r"location\s+/api/ws/\s*\{(?P<body>[^}]*)\}", web_nginx)
    assert ws_block, "no `location /api/ws/` block — WebSocket upgrade fails"
    body = ws_block.group("body")
    assert "proxy_pass" in body
    assert "Upgrade" in body
    assert "Connection" in body


def test_web_nginx_has_health_endpoint(web_nginx):
    assert re.search(r"location\s+/health\s*\{", web_nginx)


def test_web_nginx_listens_unprivileged(web_nginx):
    """:8080 lets the whole process run as uid 101 with zero capabilities."""
    assert re.search(r"listen\s+8080\b", web_nginx)
    assert not re.search(r"listen\s+80\b(?!80)", web_nginx)


# ---------------------------------------------------------------------------
# WEB-EVAL-005 — application-level healthcheck, not pgrep
# ---------------------------------------------------------------------------


def test_web_management_healthcheck_hits_health_endpoint(api_compose):
    svc = api_compose["services"]["web-management"]
    test = svc.get("healthcheck", {}).get("test", [])
    joined = " ".join(str(t) for t in test)
    assert "/health" in joined, "healthcheck must hit the /health endpoint"
    assert "pgrep" not in joined, "pgrep passes with a broken config"
    assert "8080" in joined, "healthcheck must target the :8080 listener"


# ---------------------------------------------------------------------------
# WEB-EVAL-006/008 — capless, non-root, read-only postures
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("svc", ["web-management", "docs-site"])
def test_frontend_services_run_capless_nonroot(hardened, svc):
    cfg = hardened["services"][svc]
    assert cfg.get("user") == "101:101", f"{svc} must run as the nginx uid"
    assert "ALL" in cfg.get("cap_drop", []), f"{svc} must drop ALL capabilities"
    assert not cfg.get("cap_add"), f"{svc} must not re-add capabilities"
    assert cfg.get("read_only") is True, f"{svc} must have a read-only rootfs"
    opts = cfg.get("security_opt", [])
    assert "no-new-privileges:true" in opts
    assert cfg.get("tmpfs"), f"{svc} needs tmpfs scratch dirs under read_only"


def test_web_management_published_port_is_unprivileged(api_compose):
    ports = api_compose["services"]["web-management"]["ports"]
    for mapping in ports:
        target = str(mapping).split(":")[-1]
        assert int(target) == 8080, "web-management must publish the :8080 listener"


# ---------------------------------------------------------------------------
# WEB-EVAL-009/010 — every published port loopback-bound
# ---------------------------------------------------------------------------


def test_all_api_compose_ports_loopback_bound(api_compose):
    offenders = []
    for name, svc in api_compose["services"].items():
        for mapping in svc.get("ports") or []:
            # ${VAR:-d} interpolation contains ':' — match the literal
            # leftmost host-IP segment instead of naive splitting.
            if not str(mapping).startswith("127.0.0.1:"):
                offenders.append(f"{name}: {mapping}")
    assert not offenders, f"non-loopback publishes: {offenders}"


def test_edge_upstreams_target_web_management_8080():
    conf = EDGE_NGINX.read_text(encoding="utf-8")
    for var in ("$upstream_web", "$upstream_web_index"):
        matches = re.findall(re.escape(var) + r"\s+web-management:(\d+)", conf)
        assert matches, f"{var} not defined"
        assert all(p == "8080" for p in matches), f"{var} -> :{matches}"


def test_sso_upstream_targets_web_management_8080():
    sso = _load(SSO_COMPOSE)
    upstreams = str(sso["services"]["oauth2-proxy-web"]["environment"])
    assert "web-management:8080" in upstreams


# ---------------------------------------------------------------------------
# XSS surface — escapeHtml must be attribute-safe
# ---------------------------------------------------------------------------


def test_escapehtml_escapes_quotes():
    util = (JS_DIR / "util.js").read_text(encoding="utf-8")
    body = util.split("export function escapeHtml", 1)[1]
    for escaped in ("&amp;", "&lt;", "&gt;", "&quot;", "&#39;"):
        assert escaped in body, f"escapeHtml misses {escaped} — attribute-unsafe"


# ---------------------------------------------------------------------------
# EDGE-EVAL-001/002 — deprecated header + weak TLS protocols
# ---------------------------------------------------------------------------

SHUFFLE_TMPL = ROOT / "infra/docker/config/shuffle-frontend/nginx.conf.tmpl"
DOCS_NGINX = ROOT / "apps/docs-site/nginx.conf"
NGINX_CONFS = [EDGE_NGINX, WEB_NGINX, DOCS_NGINX, SHUFFLE_TMPL]


def _uncommented_lines(conf: str) -> list[str]:
    return [ln for ln in conf.splitlines() if ln.strip() and not ln.strip().startswith("#")]


@pytest.mark.parametrize("path", NGINX_CONFS, ids=lambda p: p.name + "@" + p.parent.name)
def test_no_x_xss_protection_header(path):
    """X-XSS-Protection is deprecated and can weaken modern browsers (CSP supersedes it)."""
    offenders = [ln for ln in _uncommented_lines(path.read_text(encoding="utf-8")) if "X-XSS-Protection" in ln]
    assert not offenders, f"{path.name} still sets X-XSS-Protection: {offenders}"


@pytest.mark.parametrize("path", NGINX_CONFS, ids=lambda p: p.name + "@" + p.parent.name)
def test_no_tls_below_1_2(path):
    """TLSv1/1.1 are deprecated (RFC 8996) — ssl_protocols must be >= 1.2."""
    for ln in _uncommented_lines(path.read_text(encoding="utf-8")):
        m = re.search(r"ssl_protocols\s+([^;]+);", ln)
        if m:
            for proto in m.group(1).split():
                assert proto in ("TLSv1.2", "TLSv1.3"), f"{path.name}: {proto} in ssl_protocols"


def test_edge_http_redirects_to_https():
    """The :80 server must only expose /nginx-health and 301 everything else."""
    conf = EDGE_NGINX.read_text(encoding="utf-8")
    http_block = re.search(r"server\s*\{[^}]*listen\s+80\b.*?\n    \}", conf, re.DOTALL)
    assert http_block, "edge :80 server block not found"
    block = http_block.group(0)
    assert re.search(r"return\s+301\s+https://", block), "edge :80 does not redirect to HTTPS"
    assert "nginx-health" in block


def test_edge_hsts_enabled():
    conf = EDGE_NGINX.read_text(encoding="utf-8")
    assert re.search(r'Strict-Transport-Security "max-age=\d+', conf)


def test_edge_verifies_upstream_tls():
    """Proxied HTTPS backends must have their certs verified against the lab CA."""
    conf = EDGE_NGINX.read_text(encoding="utf-8")
    assert "proxy_ssl_verify on" in conf
    assert "proxy_ssl_trusted_certificate" in conf
    assert "proxy_ssl_server_name on" in conf


def test_docs_site_healthcheck_hits_app_content(api_compose):
    """docs-site probe must exercise the real baseUrl, not a bare socket."""
    svc = api_compose["services"]["docs-site"]
    joined = " ".join(str(t) for t in svc.get("healthcheck", {}).get("test", []))
    assert "soar-ransomware-lab" in joined
    assert "8080" in joined


# ---------------------------------------------------------------------------
# WEB-MGMT-EVAL — bugs found live in the web-management deep audit
#
# - WEB-LOGS-001: /ws/logs crashed on connect — the handler awaits
#   ``log_reader.stream_logs()`` but FileLogReader never implemented it.
# - WEB-LOGS-003: no ``websockets``/``wsproto`` dependency was installed, so
#   uvicorn could not upgrade connections at all (handshake fell through to
#   HTTP routing → 404/401). TestClient-based tests never exercised a real
#   upgrade, hiding the gap.
# - WEB-BACKUP-001: the UI POSTed /backup/create with no body while the
#   request model required backup_name — the button always 422'd.
# - WEB-LIFECYCLE-001: metrics/services intervals were re-armed without
#   clearing — every startPeriodicUpdates() stacked duplicate pollers.
# - WEB-LINKS-001: index.html/exec.js hardcoded localhost:8081/8084/8083/
#   8086 links — all stale after port remaps. Links now come from
#   /config/service-links and are composed against the page hostname.
# - WEB-SESSION-001/002: polls ignored 401 (eternal stale data) and a
#   network blip on checkAuthStatus wiped a valid token.
# ---------------------------------------------------------------------------

WEB_DIR = ROOT / "apps/web-management"
INDEX_HTML = WEB_DIR / "index.html"
MAIN_PY = ROOT / "src/soar_lab/interfaces/api/main.py"
MODELS_PY = ROOT / "src/soar_lab/interfaces/api/models.py"
LOG_READER = ROOT / "src/soar_lab/infrastructure/file_log_reader.py"
PYPROJECT = ROOT / "pyproject.toml"
LOCK = ROOT / "requirements.lock"
ROUTES_SERVICES = ROOT / "src/soar_lab/interfaces/api/routes_services.py"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_log_reader_implements_stream_logs():
    """WEB-LOGS-001: the WS handler awaits log_reader.stream_logs()."""
    src = _read(LOG_READER)
    assert "def stream_logs" in src, "FileLogReader lacks stream_logs — /ws/logs crashes"
    assert "async for" in src or "yield" in src


def test_log_reader_protocol_declares_stream_logs():
    port = _read(ROOT / "src/soar_lab/domain/ports/infrastructure.py")
    assert "stream_logs" in port, "LogReader protocol must declare stream_logs"


def test_websockets_declared_for_uvicorn():
    """WEB-LOGS-003: uvicorn needs a WS backend to upgrade /ws/logs."""
    deps = _read(PYPROJECT)
    lock = _read(LOCK)
    assert "websockets" in deps or "wsproto" in deps, "no WS backend in dependencies"
    assert re.search(r"websockets==\d", lock) or re.search(r"wsproto==\d", lock), (
        "WS backend missing from requirements.lock"
    )


def test_backup_create_accepts_empty_body():
    """WEB-BACKUP-001: create must not require backup_name (auto-generated)."""
    models = _read(MODELS_PY)
    assert "class BackupCreateRequest" in models
    main = _read(MAIN_PY)
    create = re.search(
        r'post\(\s*"/backup/create".*?def create_backup\((?P<sig>[^)]*)\)',
        main,
        re.DOTALL,
    )
    assert create and "BackupCreateRequest" in create.group("sig")


def test_lifecycle_clears_every_interval():
    """WEB-LIFECYCLE-001: no setInterval assignment without a prior clear."""
    src = _read(JS_DIR / "lifecycle.js")
    assigns = re.findall(r"state\.(\w+Interval)\s*=\s*setInterval", src)
    for name in assigns:
        assert f"clearInterval(state.{name})" in src, (
            f"{name} re-armed without clearing — stacks pollers"
        )


def test_no_hardcoded_localhost_service_links():
    """WEB-LINKS-001: service URLs must come from /config/service-links."""
    index = _read(INDEX_HTML)
    exec_js = _read(JS_DIR / "exec.js")
    for text, name in ((index, "index.html"), (exec_js, "exec.js")):
        stale = re.findall(r"localhost:\d{4}", text)
        assert not stale, f"{name} hardcodes host ports: {stale}"
    assert "data-service-link" in index


def test_service_links_endpoint_and_env():
    """The links endpoint exists and api receives the port env vars."""
    routes = _read(ROUTES_SERVICES)
    assert "/config/service-links" in routes
    compose = _read(API_COMPOSE)
    for var in ("SHUFFLE_UI_PORT", "GRAFANA_TLS_PORT", "MISP_HOST_PORT", "DOCS_PORT"):
        assert var in compose, f"api missing {var} — links can't resolve"


def test_apifetch_handles_401_once():
    """WEB-SESSION-001: shared fetch fires soar:unauthorized on 401."""
    util = _read(JS_DIR / "util.js")
    assert "apiFetch" in util
    assert "soar:unauthorized" in util
    auth = _read(JS_DIR / "auth.js")
    assert "soar:unauthorized" in auth


def test_checkauth_keeps_token_on_network_error():
    """WEB-SESSION-002: only 401/403 may wipe the stored token."""
    auth = _read(JS_DIR / "auth.js")
    verify_block = auth.split("checkAuthStatus", 1)[1].split(".catch", 1)[0]
    assert "401" in verify_block or "403" in verify_block


def test_run_all_tests_has_category():
    """data-category='all' — a missing one serialized to {} and 422'd."""
    index = _read(INDEX_HTML)
    btn = re.search(r'<button[^>]*data-action="runTests"[^>]*>\s*🚀[^<]*Run All', index)
    assert btn and 'data-category="all"' in btn.group(0)


def test_logs_js_reconnects_and_guards_json():
    """WEB-LOGS-002: bounded reconnect + malformed-frame tolerance."""
    src = _read(JS_DIR / "panels/logs.js")
    assert "scheduleReconnect" in src and "MAX_RECONNECT" in src
    assert re.search(r"try\s*\{[^}]*JSON\.parse", src), "unguarded JSON.parse in onmessage"


def test_exec_modal_keyboard_and_focus():
    """WEB-A11Y-001: Escape closes, focus returns to the opener."""
    src = _read(JS_DIR / "exec.js")
    assert "Escape" in src and "focus" in src
    index = _read(INDEX_HTML)
    assert 'aria-labelledby="execModalTitle"' in index


def test_internal_service_cards_are_not_links():
    """Services with no UI must not be dead href='#' anchors."""
    index = _read(INDEX_HTML)
    dead = [
        tag for tag in re.findall(r"<a\b[^>]*>", index)
        if 'href="#"' in tag and "data-service-link" not in tag and "execShuffleLink" not in tag
    ]
    assert not dead, f"dead '#' anchors remain: {dead}"


def test_jwt_lives_in_sessionstorage_not_localstorage():
    """WEB-AUTH-001: the JWT must not outlive the tab — sessionStorage
    bounds replay to the current session; 'theme' may stay persistent."""
    for js in JS_DIR.rglob("*.js"):
        src = _read(js)
        bad = re.findall(r"localStorage\.(?:setItem|getItem|removeItem)\('auth_token'", src)
        assert not bad, f"{js.name}: auth_token in localStorage"


def test_simulate_alert_button_posts_to_real_endpoint():
    """The Simulate control must hit the real admission pipeline, not a stub."""
    index = _read(INDEX_HTML)
    assert 'data-action="simulateAlert"' in index
    assert 'data-alert-type="malicious"' in index and 'data-alert-type="benign"' in index
    src = _read(JS_DIR / "panels/pipeline.js")
    assert "/v1/alerts/simulate" in src and "alert_type" in src


def test_simulate_endpoint_exists_in_ingest_routes():
    """Backend half of Simulate: POST /api/v1/alerts/simulate goes through
    AlertIngestSchema + admit() — the same validation as real admissions."""
    src = _read(ROOT / "src/soar_lab/interfaces/api/routes_ingest.py")
    assert '"/api/v1/alerts/simulate"' in src
    assert "AlertIngestSchema" in src and "admit(" in src
    assert re.search(r'pattern="\^\(malicious\|benign\)\$"', src)


# ---------------------------------------------------------------------------
# Ops-console gates (JOBS-001, EPIC-B/C/D, OPS-TELEM-001)
# ---------------------------------------------------------------------------


def test_tests_panel_uses_async_job_engine():
    """JOBS-001: the synchronous /tests/run held the HTTP request for the
    whole pytest suite — the 60 s proxy timeout killed every long run.
    The UI must enqueue via /v1/tests/jobs and poll job state instead."""
    jobs_js = _read(JS_DIR / "panels/jobs.js")
    assert "/v1/tests/jobs" in jobs_js
    assert "cancel" in jobs_js
    # The old sync path must not survive in any frontend module.
    for js in JS_DIR.rglob("*.js"):
        assert "/tests/run" not in _read(js), f"{js.name} still calls sync /tests/run"


def test_job_engine_backend_exists():
    """Backend half: engine + routes registered, states formal."""
    eng = _read(ROOT / "src/soar_lab/application/use_cases/test_job_engine.py")
    # Job lifecycle states are domain rules (HEX-F1) — the engine re-exports
    # them from soar_lab.domain.test_jobs.
    dom = _read(ROOT / "src/soar_lab/domain/test_jobs.py")
    for state in ("QUEUED", "RUNNING", "COMPLETED", "FAILED", "CANCELLED", "TIMEOUT"):
        assert f'"{state}"' in dom or f"'{state}'" in dom
    assert "domain.test_jobs" in eng
    routes = _read(ROOT / "src/soar_lab/interfaces/api/routes_ops.py")
    assert "/api/v1/tests/jobs" in routes
    main = _read(ROOT / "src/soar_lab/interfaces/api/main.py")
    assert "register_ops_routes" in main


def test_dlq_panel_uses_real_endpoints():
    """EPIC-C: the DLQ UI drives the real redrive/purge primitives, not a
    stub — list, per-entry redrive and purge must all be wired."""
    dlq = _read(JS_DIR / "panels/dlq.js")
    assert "/v1/queue/dlq" in dlq
    assert "redrive" in dlq and "DELETE" in dlq
    index = _read(INDEX_HTML)
    assert 'data-action="redriveAll"' in index and 'data-action="purgeDlq"' in index


def test_alert_search_and_audit_panels_exist():
    """EPIC-B/F: ops center — alert search hits /v1/alerts/search, audit
    trail hits /v1/audit."""
    search = _read(JS_DIR / "panels/search.js")
    assert "/v1/alerts/search" in search
    assert "/v1/audit" in search
    # The literal route lives in routes_ingest BEFORE /alerts/{admission_id}
    # — FastAPI matches in order, so a param route registered first would
    # shadow /alerts/search forever ("search" → admission_id → 404).
    ingest = _read(ROOT / "src/soar_lab/interfaces/api/routes_ingest.py")
    assert '"/api/v1/alerts/search"' in ingest
    assert ingest.index('"/api/v1/alerts/search"') < ingest.index(
        '"/api/v1/alerts/{admission_id}"'
    )


def test_service_detail_endpoint_and_panel():
    """EPIC-D: per-container detail — uptime, restarts, health — served by
    /services/detail (docker proxy) and rendered client-side."""
    routes = _read(ROOT / "src/soar_lab/interfaces/api/routes_ops.py")
    assert "/services/detail" in routes
    panel = _read(JS_DIR / "panels/servicedetail.js")
    assert "/services/detail" in panel
    index = _read(INDEX_HTML)
    assert "serviceDetailGrid" in index


def test_frontend_telemetry_wired():
    """OPS-TELEM-001: browser-side errors/latency must reach the log
    pipeline — telemetry module posts to /frontend/telemetry."""
    tele = _read(JS_DIR / "telemetry.js")
    assert "/frontend/telemetry" in tele
    assert "securitypolicyviolation" in tele or "error" in tele
    routes = _read(ROOT / "src/soar_lab/interfaces/api/routes_ops.py")
    assert "/frontend/telemetry" in routes
    main_js = _read(JS_DIR / "main.js")
    assert "startTelemetry" in main_js


def test_no_duplicate_service_link_modules():
    """WEB-LINKS-002: js/links.js and js/panels/links.js were the same
    function duplicated with divergent label formats — one canonical
    implementation must remain."""
    assert not (JS_DIR / "links.js").exists(), "js/links.js resurrected"
    assert (JS_DIR / "panels/links.js").exists()


def test_toasts_are_screenreader_announced():
    """WEB-A11Y-002: showMessage() must set role=status/alert + aria-live
    so errors reach assistive tech (WCAG 4.1.3)."""
    util = _read(JS_DIR / "util.js")
    assert 'role' in util and 'aria-live' in util
    assert re.search(r"setAttribute\('role'", util)


def test_dockerfile_expose_matches_listen_port():
    """Dockerfile EXPOSE lied (80 vs nginx listening on 8080)."""
    df = _read(ROOT / "apps/web-management/Dockerfile")
    nginx = _read(WEB_NGINX)
    listen = re.search(r"listen\s+(\d+)", nginx).group(1)
    assert f"EXPOSE {listen}" in df


def test_job_retry_and_junit_endpoints():
    """JOBS-RETRY-001 / JOBS-ART-001: retry links jobs, junit serves the
    per-run artifact written by --junitxml."""
    routes = _read(ROOT / "src/soar_lab/interfaces/api/routes_ops.py")
    assert "/retry" in routes and "/junit" in routes
    eng = _read(ROOT / "src/soar_lab/application/use_cases/test_job_engine.py")
    assert "--junitxml=" in eng and "retried_from" in eng
    jobs_js = _read(JS_DIR / "panels/jobs.js")
    assert "retryJob" in jobs_js and "downloadJunit" in jobs_js


def test_service_restart_is_bounded_and_admin():
    """EPIC-D restart must only target soar_* containers and sit behind
    admin RBAC like every other mutating op."""
    routes = _read(ROOT / "src/soar_lab/interfaces/api/routes_ops.py")
    assert "/api/v1/services/{name}/restart" in routes
    assert "_ALLOWED_RESTART" in routes and "soar" in routes
    auth = _read(ROOT / "src/soar_lab/application/use_cases/auth_service.py")
    assert '"/api/v1/services"' in auth


def test_rbac_covers_job_writes_and_telemetry():
    """JOBS-RBAC-001: POST /api/v1/tests/jobs is admin-only; telemetry is
    open to every authenticated role (it's the caller's own UX signal)."""
    auth = _read(ROOT / "src/soar_lab/application/use_cases/auth_service.py")
    assert '"/api/v1/tests/jobs"' in auth
    assert '"/frontend/telemetry"' in auth


def test_ui_hiding_uses_data_min_role():
    """EPIC-G UX half: destructive controls carry data-min-role and
    rbac.js hides them for under-privileged sessions."""
    index = _read(INDEX_HTML)
    assert 'data-min-role="admin"' in index
    rbac = _read(JS_DIR / "rbac.js")
    assert "data-min-role" in rbac and "role" in rbac


def test_dlq_export_and_error_grouping():
    """C.13/C.19: purge auto-snapshots first; grouping surfaces the
    dominant failure reasons before mass redrive."""
    dlq = _read(JS_DIR / "panels/dlq.js")
    assert "exportDlq" in dlq and "groupDlq" in dlq
    # snapshot-before-purge ordering: exportDlq() runs before the DELETE call.
    purge = dlq[dlq.index("purgeDlq()"):]
    assert purge.index("exportDlq()") < purge.index("apiFetch('/v1/queue/dlq'")


def test_correlation_ids_on_api_calls():
    """OPS-TELEM-002: every apiFetch carries X-Request-ID so a UI action
    can be traced through API logs; slow calls are telemetered."""
    util = _read(JS_DIR / "util.js")
    assert "X-Request-ID" in util and "api_slow" in util


def test_wave3_dlq_forward_import_scheduled():
    """C.15/C.16/C.11: DLQ supports forward-to-stream, snapshot import and
    scheduled (delayed) mass redrive — backend endpoints + queue primitives."""
    ops = _read(ROOT / "src/soar_lab/interfaces/api/routes_ops.py")
    for route in ("dlq/forward", "dlq/import", "dlq/redrive-later"):
        assert route in ops
    queue = _read(ROOT / "src/soar_lab/infrastructure/messaging/redis_streams_queue.py")
    assert "def dlq_forward" in queue and "def dlq_import" in queue
    fwd = queue[queue.index("def dlq_forward"):]
    assert fwd.index("xadd(target_stream") < fwd.index("xdel(self.dlq_stream")


def test_wave3_rerun_failed_and_alert_timeline():
    """JOBS-RERUN-001 + EPIC-B.8: failed nodeids harvested from junit and a
    per-alert timeline endpoint exists."""
    engine = _read(ROOT / "src/soar_lab/application/use_cases/test_job_engine.py")
    assert "_failed_nodeids" in engine and "failed_nodeids" in engine
    ops = _read(ROOT / "src/soar_lab/interfaces/api/routes_ops.py")
    assert "rerun-failed" in ops
    ingest = _read(ROOT / "src/soar_lab/interfaces/api/routes_ingest.py")
    assert "/timeline" in ingest and "/aggregations" in ingest


def test_request_models_are_module_level():
    """`from __future__ import annotations` makes annotations lazy — a
    Pydantic model defined inside register_*() is unresolvable by
    get_type_hints and FastAPI silently turns it into a QUERY param.
    All request models must live at module level."""
    import re

    for f in ("routes_ops.py", "routes_ingest.py"):
        src = _read(ROOT / f"src/soar_lab/interfaces/api/{f}")
        nested = re.findall(r"^    class \w+\(BaseModel\)", src, re.M)
        assert not nested, f"{f} has function-scoped models: {nested}"


def test_wave4_console_capabilities():
    """Ola-4: job export, trend alerts, DLQ diagnose, service logs,
    decision compare and the >100-permission matrix all exist and are
    wired through the router."""
    ops = _read(ROOT / "src/soar_lab/interfaces/api/routes_ops.py")
    for ep in ("export", "tests/alerts", "dlq/diagnose",
               "services/{service_name}/logs", "decisions/compare",
               "permissions-matrix"):
        assert ep in ops, ep
    main = _read(ROOT / "src/soar_lab/interfaces/api/main.py")
    assert "_ops_extra_routes" in main


def test_rbac_fine_matrix_exceeds_100_permissions():
    """RBAC-MATRIX-001: auditable catalog — >100 fine permissions,
    environment-scoped grants, matrix exposed via endpoint."""
    from soar_lab.security.permissions import (
        ROLE_MATRIX, EnvironmentGrant, FinePermission, effective_permissions,
    )
    assert len(FinePermission) > 100
    assert ROLE_MATRIX["admin"] == frozenset(FinePermission)
    assert FinePermission.DLQ_EXECUTE in ROLE_MATRIX["operator"]
    import time

    g = EnvironmentGrant(FinePermission.DLQ_EXECUTE, "prod", time.time() + 60)
    assert g.active("prod", time.time()) and not g.active("staging", time.time())
    perms = effective_permissions("viewer", [g], "prod", time.time())
    assert FinePermission.DLQ_EXECUTE in perms


def test_typed_event_bus_and_js_tests():
    """EPIC-H: typed event bus exists, bridges DOM events, and a
    node:test suite covers the pure helpers."""
    bus = _read(JS_DIR / "events.js")
    assert "CHANNELS" in bus and "undeclared event channel" in bus
    assert (ROOT / "apps/web-management/tests/web.test.mjs").is_file()


def test_wave5_analytics_and_persistent_grants():
    """Ola-5: anomaly/saturation endpoints, persisted env grants CRUD,
    grant hydration in the sync gate."""
    ops = _read(ROOT / "src/soar_lab/interfaces/api/routes_ops.py")
    for ep in ("analytics/anomalies", "analytics/saturation",
               "auth/grants"):
        assert ep in ops, ep
    svc = _read(ROOT / "src/soar_lab/application/use_cases/auth_service.py")
    # HEX-A1: persisted grants are injected via the GrantStore —
    # auth_service no longer names the concrete adapter.
    assert "_hydrate_grants" in svc and "grant_store" in svc
    # HEX-D1: the adapter moved to infrastructure/ (permissions.py is pure).
    store = _read(ROOT / "src/soar_lab/infrastructure/grant_store.py")
    assert "class SyncGrantStore" in store


def test_js_quality_toolchain():
    """JS-COV/MUT/VIS: package.json declares coverage, mutation and
    visual-regression scripts; test files exist."""
    pkg = _read(WEB := ROOT / "apps/web-management/package.json")
    assert "experimental-test-coverage" in pkg and "test:mutation" in pkg
    tdir = ROOT / "apps/web-management/tests"
    assert (tdir / "events.test.mjs").is_file()
    assert (tdir / "mutation.mjs").is_file()
    assert (tdir / "visual.spec.mjs").is_file()


def test_jsdoc_headers_present():
    """EPIC-H: every frontend module documents its purpose in a header
    comment — the cheap half of 'JSDoc completo'."""
    import re

    for js in (ROOT / "apps/web-management/js").rglob("*.js"):
        head = js.read_text(encoding="utf-8")[:400]
        assert re.search(r"(/\*\*|//)\s*\S", head), f"{js.name} lacks header doc"


def test_js_css_are_not_immutable_cached():
    """WEB-CACHE-001: js/css ship under fixed names — an immutable 1y
    cache freezes the UI at first-seen version forever. They must be
    revalidated (no-cache + ETag); only true statics may be immutable."""
    conf = _read(ROOT / "apps/web-management/nginx.conf")
    jscss = conf[conf.index(r"\.(js|css)$"):]
    jscss = jscss[:jscss.index("location", 10)]
    assert '"no-cache"' in jscss and "immutable" not in jscss


def test_wave6_dedicated_login_and_auth_states():
    """P1-P4: dedicated login screen hides the console pre-auth, the form
    is relocated into the card, and auth state shows verify/error copy."""
    html = _read(ROOT / "apps/web-management/index.html")
    assert 'id="loginScreen"' in html and 'class="login-card"' in html
    auth = _read(ROOT / "apps/web-management/js/auth.js")
    assert "pre-auth" in auth and "Verifying credentials" in auth
    assert "Incorrect username or password" in auth
    css = _read(ROOT / "apps/web-management/styles.css")
    assert "body.pre-auth" in css and ".login-screen" in css


def test_wave6_freshness_and_presence():
    """P5-P9: per-card updated tags, LIVE/stale badge, heartbeat and WS
    status dot are wired through ux.js and the periodic lifecycle."""
    ux = _read(ROOT / "apps/web-management/js/ux.js")
    for sym in ("markUpdated", "freshBadge", "hbBadge", "wsDot",
                "startFreshnessClock", "heartbeat", "wsStatus"):
        assert sym in ux, sym
    lc = _read(ROOT / "apps/web-management/js/lifecycle.js")
    assert "markUpdated(" in lc and "heartbeat(" in lc
    logs = _read(ROOT / "apps/web-management/js/panels/logs.js")
    assert "wsStatus(" in logs


def test_wave6_overview_enterprise():
    """P12-P14: computed health/risk/SLA rings render into the KPI card."""
    metrics = _read(ROOT / "apps/web-management/js/panels/metrics.js")
    assert "healthRing" in metrics and "healthBadges" in metrics
    charts = _read(ROOT / "apps/web-management/js/charts.js")
    for sym in ("sparkline", "distBars", "scoreHistogram",
                "scoreBreakdown", "mitreHeatmap", "healthRing"):
        assert f"export function {sym}" in charts, sym


def test_wave6_pipeline_intelligence():
    """P15-P20: distribution + histogram + filters + pagination + export."""
    pipe = _read(ROOT / "apps/web-management/js/panels/pipeline.js")
    for sym in ("decisionAnalytics", "scoreHistogram", "distBars",
                "filterDecisions", "loadMoreDecisions", "exportDecision",
                "applyFilters"):
        assert sym in pipe, sym
    html = _read(ROOT / "apps/web-management/index.html")
    for el in ("decFilterVerdict", "decFilterAction", "decFilterQ"):
        assert el in html, el


def test_wave6_explainability():
    """P22-P26: score bars, evaluation timeline, confidence and why-not
    render inside the execution drawer."""
    ex = _read(ROOT / "apps/web-management/js/exec.js")
    for sym in ("scoreBreakdown", "evalTimeline", "confidence",
                "whyNot", "focusTrap"):
        assert sym in ex, sym


def test_wave6_analytics_professional():
    """P28-P33: time-range picker (backend hours param), comparative
    period, MITRE heatmap and burst detection."""
    route = _read(ROOT / "src/soar_lab/interfaces/api/routes_ingest.py")
    assert "hours: int = 24" in route and "fixed_interval" in route
    dlq = _read(ROOT / "apps/web-management/js/panels/dlq.js")
    for sym in ("aggRange", "mitreHeatmap", "burst", "previous period"):
        assert sym in dlq, sym
    html = _read(ROOT / "apps/web-management/index.html")
    assert 'id="aggRange"' in html


def test_wave6_loading_states():
    """P34-P37: skeletons, slow-load notes, retry buttons, worked empties."""
    css = _read(ROOT / "apps/web-management/styles.css")
    assert ".skeleton" in css and ".empty-state" in css
    util = _read(ROOT / "apps/web-management/js/util.js")
    assert "slowWatch" in util and "taking longer" in util
    pipe = _read(ROOT / "apps/web-management/js/panels/pipeline.js")
    assert "Retry</button>" in pipe and "empty-state" in pipe


def test_wave6_responsive_and_a11y():
    """P38-P47: mobile bottom nav, 48px touch targets, skip link, focus
    trap, reduced motion, high contrast, sr-only summary."""
    css = _read(ROOT / "apps/web-management/styles.css")
    for sym in ("prefers-reduced-motion", "prefers-contrast",
                "48px", ".skip-link", ".sr-only", "bottom: 0"):
        assert sym in css, sym
    html = _read(ROOT / "apps/web-management/index.html")
    assert 'class="skip-link"' in html and 'id="srSummary"' in html
    ux = _read(ROOT / "apps/web-management/js/ux.js")
    assert "focusTrap" in ux and "updateSrSummary" in ux


def test_wave6_wow_features():
    """P54-P65: cmdk palette, shortcuts, wallboard, changelog, reorder,
    favorites, share, tour, console-health widget."""
    ux = _read(ROOT / "apps/web-management/js/ux.js")
    for sym in ("initCmdk", "initShortcuts", "toggleWallboard",
                "openChangelog", "initReorder", "saveFavorite",
                "shareView", "initTour", "recordApiCall"):
        assert sym in ux, sym
    html = _read(ROOT / "apps/web-management/index.html")
    for el in ('id="cmdk"', 'id="tourOverlay"', 'id="changelogModal"',
               'id="uiHealth"', 'data-action="saveSearchFav"'):
        assert el in html, el
    util = _read(ROOT / "apps/web-management/js/util.js")
    assert "recordApiCall" in util


# ===== Wave 7 — enterprise polish gates (P1-P23) ============================

def test_wave7_pipeline_modes():
    """P1: Basic/Advanced toggle persisted, analytics hidden in basic."""
    html = _read(ROOT / "apps/web-management/index.html")
    assert 'data-action="pipeMode"' in html and 'data-mode="basic"' in html \
        and 'data-mode="advanced"' in html
    pipe = _read(ROOT / "apps/web-management/js/panels/pipeline.js")
    assert "setPipeMode" in pipe and "soar:pipe-mode" in pipe and "adv-mode" in pipe


def test_wave7_collapsible_analytics():
    """P2: details.coll with localStorage-persisted open state."""
    pipe = _read(ROOT / "apps/web-management/js/panels/pipeline.js")
    assert 'class="coll"' in pipe and "collDist" in pipe
    ux = _read(ROOT / "apps/web-management/js/ux.js")
    assert "initCollapsibles" in ux and "restoreCollapses" in ux and "soar:collapse:" in ux


def test_wave7_progressive_disclosure():
    """P3: queue secondary metrics hidden behind Details toggle."""
    html = _read(ROOT / "apps/web-management/index.html")
    assert 'class="q-detail" hidden' in html and 'data-action="queueDetails"' in html
    metrics = _read(ROOT / "apps/web-management/js/panels/metrics.js")
    assert "toggleQueueDetails" in metrics


def test_wave7_typography_and_density():
    """P4/P5: fixed type scale + compact/comfort density tokens."""
    css = _read(ROOT / "apps/web-management/styles.css")
    for tok in ("--fs-11", "--fs-13", "--fs-15", "--fs-18", "--fs-24", "--fs-32",
                "body.d-compact", "body.d-comfort", "--row-h"):
        assert tok in css, tok
    ux = _read(ROOT / "apps/web-management/js/ux.js")
    assert "initDensity" in ux and "soar:density" in ux
    assert 'id="densitySel"' in _read(ROOT / "apps/web-management/index.html")


def test_wave7_correlation_and_context_panel():
    """P8-P10: FILTER channel, MITRE click correlates, right ctx panel."""
    ev = _read(ROOT / "apps/web-management/js/events.js")
    assert "soar:filter" in ev and "soar:context" in ev
    dlq = _read(ROOT / "apps/web-management/js/panels/dlq.js")
    assert "data-mitre" in _read(ROOT / "apps/web-management/js/charts.js")
    assert "CHANNELS.FILTER" in dlq
    ux = _read(ROOT / "apps/web-management/js/ux.js")
    assert "openCtx" in ux and "closeCtx" in ux
    assert 'id="ctxPanel"' in _read(ROOT / "apps/web-management/index.html")
    assert ".ctx-panel" in _read(ROOT / "apps/web-management/styles.css")


def test_wave7_soc_workflow():
    """P11-P13: expanded palette, global shortcuts, service inspect action."""
    ux = _read(ROOT / "apps/web-management/js/ux.js")
    for cmd in ("Run smoke tests", "Backup now", "Search alerts",
                "Toggle theme", "Toggle wallboard", "Export decisions"):
        assert cmd in ux, cmd
    assert "e.key === '/'" in ux and "e.key === 'r'" in ux
    svc = _read(ROOT / "apps/web-management/js/panels/servicedetail.js")
    assert "inspectService" in svc and 'data-action="inspectService"' in svc


def test_wave7_accessibility_modes():
    """P15: real high-contrast toggle (class + persistence + button)."""
    ux = _read(ROOT / "apps/web-management/js/ux.js")
    assert "initContrast" in ux and "soar:high-contrast" in ux
    css = _read(ROOT / "apps/web-management/styles.css")
    assert "body.hc" in css
    assert 'id="hcToggle"' in _read(ROOT / "apps/web-management/index.html")


def test_wave7_mobile():
    """P17-P19: nav icons, full-screen mobile drawers, KPI priority."""
    html = _read(ROOT / "apps/web-management/index.html")
    assert html.count('class="nav-ico"') >= 7
    css = _read(ROOT / "apps/web-management/styles.css")
    assert "width:100vw;height:100vh" in css.replace(" ", "")
    assert "#kpiCard{order:-2}" in css.replace(" ", "")


def test_wave7_premium():
    """P20-P23: checklist, SOAR health, sys timeline, SOC Pro theme."""
    ux = _read(ROOT / "apps/web-management/js/ux.js")
    for sym in ("initChecklist", "recordSystemEvent", "renderSysTimeline",
                "initThemeMode", "soar:theme-mode", "soar:onboarding"):
        assert sym in ux, sym
    metrics = _read(ROOT / "apps/web-management/js/panels/metrics.js")
    assert "updateSoarHealth" in metrics
    html = _read(ROOT / "apps/web-management/index.html")
    for el in ('id="checklist"', 'id="soarHealth"', 'id="sysTimeline"',
               'id="themeSel"', 'value="socpro"'):
        assert el in html, el
    css = _read(ROOT / "apps/web-management/styles.css")
    assert "body.socpro" in css and ".checklist" in css and ".sys-event" in css


def test_wave7b_font_and_kpi_disclosure():
    """P4/P3: self-hosted Inter Variable + KPI progressive disclosure."""
    css = _read(ROOT / "apps/web-management/styles.css")
    assert "inter-var.woff2" in css and "font-variation-settings" in css
    assert (ROOT / "apps/web-management/fonts/inter-var.woff2").stat().st_size > 10000
    html = _read(ROOT / "apps/web-management/index.html")
    assert 'class="kpi-detail" hidden' in html and 'data-action="kpiDetails"' in html
    metrics = _read(ROOT / "apps/web-management/js/panels/metrics.js")
    assert "toggleKpiDetails" in metrics


def test_wave7c_containment_approvals():
    """Gap: /v1/contain approvals workflow must be operable from the UI."""
    html = _read(ROOT / "apps/web-management/index.html")
    assert 'id="approvalsCard"' in html and 'id="approvalsList"' in html \
        and 'data-action="loadApprovals"' in html
    mod = _read(ROOT / "apps/web-management/js/panels/approvals.js")
    for sym in ("loadApprovals", "approveContain", "rejectContain",
                "/v1/contain/approvals", "recordSystemEvent"):
        assert sym in mod, sym
    main = _read(ROOT / "apps/web-management/js/main.js")
    assert "approveContain" in main and "rejectContain" in main


def test_wave7d_admin_surfaces():
    """Gap: grants RBAC, IOC cache, SLO, ATT&CK coverage, sigma, incident."""
    html = _read(ROOT / "apps/web-management/index.html")
    for el in ('id="grantsCard"', 'id="grantSub"', 'id="iocKey"',
               'id="sloList"', 'id="attackCov"', 'id="sigmaList"',
               'id="incidentId"'):
        assert el in html, el
    mod = _read(ROOT / "apps/web-management/js/panels/admin.js")
    for sym in ("loadGrants", "createGrant", "revokeGrant", "cacheIoc",
                "loadSlo", "loadAttackCoverage", "loadSigma",
                "incidentReport", "openCtx"):
        assert sym in mod, sym
    main = _read(ROOT / "apps/web-management/js/main.js")
    assert "revokeGrant" in main and "createGrant" in main


def test_wave8_ops_maturity():
    """Wave-8 ops maturity: approval badge, refresh selector, perm catalog,
    triage keys, persisted timeline, toast history, SLO->health, node
    timings drill-down, formatted incident report."""
    html = _read(ROOT / "apps/web-management/index.html")
    for el in ('id="navOpsBadge"', 'id="refreshSel"', 'id="grantPerm"',
               'data-action="incidentReport"'):
        assert el in html, el
    ux = _read(ROOT / "apps/web-management/js/ux.js")
    for sym in ("updateApprovalBadge", "recordToast", "showActivityLog",
                "initRefreshSelector", "triageMove", "triageDecide",
                "localStorage.getItem(TL_KEY)"):
        assert sym in ux, sym
    lc = _read(ROOT / "apps/web-management/js/lifecycle.js")
    assert "setRefreshMs" in lc and "refreshOverride" in lc
    adm = _read(ROOT / "apps/web-management/js/panels/admin.js")
    for sym in ("sloStats", "loadPermCatalog", "loadNodeTimings",
                "renderIncident"):
        assert sym in adm, sym
    appr = _read(ROOT / "apps/web-management/js/panels/approvals.js")
    assert "updateApprovalBadge" in appr
    met = _read(ROOT / "apps/web-management/js/panels/metrics.js")
    assert "sloStats" in met
    ex = _read(ROOT / "apps/web-management/js/exec.js")
    assert "loadNodeTimings" in ex


def test_no_fabricated_metrics():
    """Badges/scores must render measured data or an honest dash — never a
    synthetic formula dressed up as a real metric (SLA = 100 - x*0.1 style)."""
    met = _read(ROOT / "apps/web-management/js/panels/metrics.js")
    # The old 'SLA proxy' (100 - malicious_share*0.1) and flat +40/+10 health
    # padding were fabricated numbers, not measurements.
    assert "* 0.1" not in met
    assert "+ 40" not in met and "score = 50" not in met
    # Health score must degrade to 'unavailable' when no input answered.
    assert "if (!weight)" in met
    integ = _read(ROOT / "apps/web-management/js/panels/integrations.js")
    # Cortex job categories: success counts are not errors — only
    # error/failure categories get the red treatment.
    assert "isFailCat" in integ


def test_wave8b_integrations():
    """Wave-8b: TheHive/MISP/Cortex/Shuffle/TAXII console surface."""
    html = _read(ROOT / "apps/web-management/index.html")
    for el in ('id="sec-int"', 'data-nav="sec-int"', 'id="intHealth"',
               'id="hiveList"', 'id="mispList"', 'id="cortexList"',
               'id="shuffleWfList"', 'id="taxiiList"'):
        assert el in html, el
    mod = _read(ROOT / "apps/web-management/js/panels/integrations.js")
    for sym in ("loadIntHealth", "loadHive", "hiveCase", "loadMisp",
                "mispEvent", "loadCortex", "loadShuffleWf", "shuffleWf",
                "loadTaxii", "stixBundle"):
        assert sym in mod, sym
    main = _read(ROOT / "apps/web-management/js/main.js")
    assert "hiveCase" in main and "stixBundle" in main
    lc = _read(ROOT / "apps/web-management/js/lifecycle.js")
    assert "intInterval" in lc and "loadIntHealth" in lc
    # Leftover-endpoint leverage: TAXII objects browser, shuffle exec drill,
    # stix preview, alert timeline in incident report, experiment A/B.
    for sym in ("taxiiObjects", "shuffleExec", "stixPreview"):
        assert sym in mod, sym
    adm = _read(ROOT / "apps/web-management/js/panels/admin.js")
    assert "runExperiment" in adm and "timeline" in adm
    assert 'id="expResult"' in html and 'data-action="taxiiObjects"' in mod


# ── EDGE-HARD: audited hardening controls (P-backlog) — regression gate ──


class TestEdgeHardeningBacklog:
    """Pins the audited nginx hardening items so they cannot silently regress."""

    conf = EDGE_NGINX.read_text(encoding="utf-8")
    tmpl = SHUFFLE_TMPL.read_text(encoding="utf-8")
    backend = (
        ROOT / "infra/docker/config/nginx/shuffle-backend-tls.conf"
    ).read_text(encoding="utf-8")

    def test_version_disclosure_off(self):
        assert "server_tokens off" in self.conf

    def test_conditional_upgrade_map(self):
        assert "map $http_upgrade $connection_upgrade" in self.conf
        assert 'proxy_set_header Connection $connection_upgrade' in self.conf
        # The unconditional form was the audited bug — it must not return.
        assert 'proxy_set_header Connection "upgrade"' not in self.conf

    def test_strict_csp_on_dashboard(self):
        assert "object-src 'none'" in self.conf
        assert "frame-ancestors 'none'" in self.conf
        assert "'unsafe-eval'" not in self.conf
        # CSP must not be a wildcard disguised as a policy.
        assert "default-src 'self' http: https:" not in self.conf

    def test_mozilla_intermediate_tls(self):
        assert "ssl_prefer_server_ciphers on" in self.conf
        assert "ssl_session_tickets off" in self.conf
        assert "ECDHE-RSA-AES128-GCM-SHA256" in self.conf
        assert "HIGH:!aNULL:!MD5" not in self.conf

    def test_anti_dos_shaping(self):
        for zone in ("edge_api", "edge_auth", "edge_hook"):
            assert f"zone={zone}" in self.conf
        assert "limit_conn" in self.conf
        assert "limit_req_status 429" in self.conf
        for t in ("client_header_timeout 10s", "client_body_timeout   10s",
                  "send_timeout          30s", "keepalive_timeout     15s",
                  "client_max_body_size  2m"):
            assert t in self.conf, t

    def test_multiworker_edge(self):
        assert "worker_processes auto" in self.conf
        assert "worker_connections 4096" in self.conf

    def test_request_id_and_latency_logging(self):
        assert "escape=json" in self.conf
        assert '"request_id":"$request_id"' in self.conf
        assert '"upstream_response_time":"$upstream_response_time"' in self.conf
        assert "proxy_set_header X-Request-ID $request_id" in self.conf

    def test_stub_status_is_network_scoped(self):
        assert "stub_status" in self.conf
        assert "deny all" in self.conf

    def test_subpath_responses_rewritten(self):
        # P17 option B — subpath proxy must fix absolute URLs in bodies,
        # not just Location headers.
        assert "sub_filter" in self.conf
        assert 'proxy_set_header Accept-Encoding ""' in self.conf

    def test_spa_index_never_cached(self):
        # P10 — the shell must not inherit the 1y asset expiry (stale SPA bug).
        assert "location = /index.html" in self.tmpl
        assert "no-cache, no-store, must-revalidate" in self.tmpl

    def test_backend_tls_access_log_on(self):
        assert "access_log /var/log/nginx/access.log json" in self.backend
        assert "access_log off" not in self.backend

    def test_header_inheritance_not_quietly_broken(self):
        # nginx semantics: ANY add_header in a location drops http-level
        # inheritance — locations serving the dashboard must repeat the
        # full header set, not assume inheritance.
        loc = re.search(
            r"location\s+/\s*\{(?P<body>[^}]*upstream_web[^}]*)\}", self.conf, re.S
        )
        assert loc and "X-Frame-Options" in loc.group("body")
        assert "Content-Security-Policy" in loc.group("body")

    def test_edge_emits_one_authoritative_header_set(self):
        # Where the edge adds headers, upstream copies of the same fields
        # must be hidden — otherwise responses carry duplicated
        # XFO/nosniff/Referrer/Permissions (observed: web-management
        # upstream emits its own set).
        loc = re.search(
            r"location\s+/\s*\{(?P<body>[^}]*upstream_web[^}]*)\}", self.conf, re.S
        )
        assert loc
        for h in ("X-Frame-Options", "X-Content-Type-Options",
                  "Referrer-Policy", "Permissions-Policy",
                  "Cross-Origin-Opener-Policy",
                  "Cross-Origin-Resource-Policy",
                  "Content-Security-Policy"):
            assert f"proxy_hide_header {h}" in loc.group("body"), h

    def test_proxied_ui_subpaths_emit_security_headers(self):
        # /thehive/ and /cortex/ previously emitted none.
        for name in ("thehive", "cortex"):
            loc = re.search(
                rf"location\s+/{name}/\s*\{{(?P<body>[^}}]*)\}}", self.conf, re.S
            )
            assert loc, name
            assert "X-Frame-Options" in loc.group("body"), name
            assert "X-Content-Type-Options" in loc.group("body"), name
