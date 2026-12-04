"""Host-side URL resolution for TC-28 UI tests.

The stack publishes each UI/API on a localhost port defined by ``.env``
(``API_PORT``, ``GRAFANA_PORT``, …). Hardcoding ports drifts every time the
port map changes — resolve from the env vars (loaded by conftest's
``load_dotenv``) with the current defaults as fallback.

``E2E_UI_<SERVICE>_URL`` still wins per-service (explicit override).
"""

from __future__ import annotations

import os

# service -> (scheme, env var holding the published port, default port,
#             canonical UI entry path)
_HOST_ENDPOINTS = {
    "nginx": ("http", "HTTP_PORT", 80, "/"),
    # API docs endpoints require auth (401 anonymous); the root portal is
    # the public entry — API_DOCS_ENABLED=spec disables Swagger/ReDoc UI.
    "api_swagger": ("http", "API_PORT", 8074, "/"),
    "api_portal": ("http", "API_PORT", 8074, "/"),
    "shuffle_frontend": ("http", "SHUFFLE_UI_PORT", 8079, "/login"),
    "misp": ("https", "MISP_HOST_PORT", 18083, "/"),
    # Grafana serves TLS on :3000 (GF_SERVER_PROTOCOL=https).
    "grafana": ("https", "GRAFANA_PORT", 18084, "/login"),
    "web_management": ("http", "WEB_UI_PORT", 8069, "/"),
    "docs_site": ("http", "DOCS_PORT", 18086, "/soar-ransomware-lab/"),
    "thehive": ("https", "THEHIVE_HOST_PORT", 18100, "/"),
    "cortex": ("https", "CORTEX_HOST_PORT", 18101, "/"),
    "opensearch_dashboards": ("http", "OPENSEARCH_DASHBOARDS_PORT", 19202, "/"),
    # shuffle-backend terminates TLS itself (5443) — the published port
    # speaks HTTPS, plain HTTP gets a 400.
    "shuffle_backend": ("https", "SHUFFLE_API_PORT", 5001, "/"),
    "elasticsearch": ("https", "ELASTICSEARCH_PORT", 19200, "/"),
    "opensearch": ("https", "OPENSEARCH_PORT", 19201, "/"),
    "network_watcher": ("http", "NETWORK_WATCHER_PORT", 15130, "/"),
    "tenzir_node": ("https", "TENZIR_API_PORT", 15160, "/"),
}


def _endpoint(service: str) -> tuple[str, str, str]:
    scheme, port_var, default_port, path = _HOST_ENDPOINTS[service]
    port = os.environ.get(port_var) or default_port
    # 127.0.0.1 literal, not "localhost": Docker publishes on IPv4 loopback
    # only, and Windows resolves localhost to ::1 first — Chromium's
    # Happy-Eyeballs fallback intermittently surfaces ERR_CONNECTION_REFUSED.
    return scheme, f"{scheme}://127.0.0.1:{port}", path


def host_base(service: str) -> str:
    """``scheme://127.0.0.1:<published-port>`` — no path."""
    _scheme, base, _path = _endpoint(service)
    return base


def host_url(service: str) -> str:
    """Base URL plus the service's canonical UI entry path."""
    _scheme, base, path = _endpoint(service)
    return base + path


def ui_url(service: str) -> str:
    """Full entry URL for screenshot/navigation targets.

    ``E2E_UI_<SERVICE>_URL`` wins verbatim; otherwise the env-resolved
    base+entry-path URL."""
    return os.environ.get(f"E2E_UI_{service.upper()}_URL", host_url(service))


def base_url(service: str) -> str:
    """Base URL (no path) for tests that append their own routes.

    ``E2E_UI_<SERVICE>_URL`` wins verbatim; otherwise env-resolved base."""
    return os.environ.get(f"E2E_UI_{service.upper()}_URL", host_base(service))


def client_env_overrides() -> dict[str, str]:
    """``*_URL`` env overrides so E2EBaseTest service clients reach the
    published localhost ports instead of the container hostnames carried
    by ``.env.full`` (which do not resolve on a host-side run and burn
    ~30 s per client in DNS retries)."""
    return {
        "SHUFFLE_URL": host_base("shuffle_backend"),
        "THEHIVE_URL": host_base("thehive"),
        "CORTEX_URL": host_base("cortex"),
        "MISP_URL": host_base("misp"),
        "ES_URL": host_base("elasticsearch"),
        "OPENSEARCH_URL": host_base("opensearch"),
        "GRAFANA_URL": host_base("grafana"),
        "API_URL": host_base("api_swagger"),
        # Loki publishes no host port — in-network only; a dead loopback
        # entry fails fast instead of DNS-retrying the container name.
        "LOKI_URL": "http://127.0.0.1:3100",
        "NGINX_URL": host_base("nginx"),
        "WEB_MANAGEMENT_URL": host_base("web_management"),
        "DOCS_URL": host_base("docs_site"),
    }
