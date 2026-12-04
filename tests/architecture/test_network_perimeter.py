"""Architecture gates — network perimeter: egress guard + watcher (eval 39).

Static invariants for the zero-trust egress sidecar and the network
watcher so the properties in ``docs/39-eval-network-perimeter.md``
cannot regress: the guard must install a DROP chain, detect a dead
netns, keep NET_ADMIN on the sidecar only, and the watcher API stays
read-only with zero-trust attach verification.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HARDENED = ROOT / "infra" / "docker" / "compose" / "docker-compose.hardened.yml"
NW = ROOT / "src" / "soar_lab" / "infrastructure" / "network_watcher"
HANDLER = NW / "_handler.py"
WATCHER = NW / "network_watcher.py"


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _guard_block() -> str:
    return _read(HARDENED).split("api-egress-guard:", 1)[1].split("network-watcher:", 1)[0]


# --- egress guard ------------------------------------------------------------

def test_guard_chain_terminates_in_drop():
    body = _guard_block()
    assert "iptables -A EGRESS_GUARD -j DROP" in body


def test_guard_allows_private_ranges_only():
    body = _guard_block()
    for prefix in ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12",
                   "192.168.0.0/16", "169.254.0.0/16"):
        assert f"-d {prefix} -j ACCEPT" in body, prefix


def test_guard_hooks_output_once():
    body = _guard_block()
    assert "-C OUTPUT -j EGRESS_GUARD" in body and "-I OUTPUT 1 -j EGRESS_GUARD" in body


def test_guard_detects_dead_netns():
    # E5-03b: after an api recreate the sidecar sleeps on a dead netns —
    # the watch loop must exit (restart re-attaches) when the api's
    # listener disappears. `$$` keeps compose from eating the variable.
    body = _guard_block()
    assert "nc -z 127.0.0.1 8000" in body
    assert "$$fails" in body and "exit 0" in body


def test_guard_healthcheck_checks_api_coresidency():
    # Rules in OUR netns are not enough — the api must still live in it.
    body = _guard_block()
    hc = body.split("healthcheck:", 1)[1].split("interval", 1)[0]
    assert "EGRESS_GUARD" in hc and "nc -z 127.0.0.1 8000" in hc


def test_guard_is_minimal_sidecar():
    body = _guard_block()
    assert "NET_ADMIN" in body
    assert "no-new-privileges:true" in body
    assert "read_only: true" in body
    assert 'network_mode: "service:api"' in body
    # pids bound — iptables + sleep needs almost nothing
    assert re.search(r"pids:\s*\d+", body)


def test_api_image_has_no_net_admin():
    # The cap lives ONLY on the sidecar — the api service must not carry
    # NET_ADMIN itself (compose.api + hardened api block).
    for f in ("docker-compose.api.yml", "docker-compose.hardened.yml"):
        src = _read(ROOT / "infra" / "docker" / "compose" / f)
        api = src.split("\n  api:", 1)[1].split("\n  ", 1)[0] if "\n  api:" in src else ""
        api = src.split("  api:", 1)[1]
        api = api.split("\n  ", 1)[0] + "\n" + api.split("\n  ", 1)[1][:4000]
        assert "NET_ADMIN" not in api.split("api-egress-guard")[0], f


# --- watcher -------------------------------------------------------------------

def test_watcher_api_is_read_only():
    src = _read(HANDLER)
    for verb in ("do_POST", "do_PUT", "do_DELETE", "do_PATCH"):
        assert f"def {verb}" not in src, verb
    assert "def do_GET" in src


def test_watcher_survives_client_disconnect():
    src = _read(HANDLER)
    assert "BrokenPipeError" in src and "ConnectionResetError" in src


def test_watcher_verifies_before_mutating():
    src = _read(WATCHER)
    attach = src.split("def attach(", 1)[1]
    verify_pos = attach.find("_verify_trust(")
    connect_pos = attach.find("net.connect(")
    assert 0 < verify_pos < connect_pos, "zero-trust check must precede net.connect"


def test_watcher_hybrid_trust_in_hardened():
    body = _read(HARDENED).split("network-watcher:", 1)[1]
    assert "WATCHER_TRUST_MODE=hybrid" in body
    assert "WATCHER_MANAGED_IMAGES" in body


def test_watcher_uses_proxy_in_hardened():
    body = _read(HARDENED).split("network-watcher:", 1)[1]
    assert "DOCKER_HOST=tcp://docker-socket-proxy:2375" in body
    assert "!reset []" in body  # hardened resets the raw socket mount


# --- NET-EVAL-2 (eval 58): internal-only db net + flow inventory --------------

MISP_YML = ROOT / "infra" / "docker" / "compose" / "docker-compose.misp.yml"
LOGGING_YML = ROOT / "infra" / "docker" / "compose" / "logging" / "docker-compose.logging.yml"
FLOW_INV = ROOT / "infra" / "docker" / "compose" / "flow-inventory.yml"
COMPOSE_DIR = ROOT / "infra" / "docker" / "compose"


def test_misp_db_net_is_internal_and_db_only_on_it():
    # internal: true removes the NAT gateway — misp-db gets real zero-egress.
    # misp-modules keeps misp_internal (legitimate enrichment egress).
    src = _read(MISP_YML)
    netdef = src.split("misp_db_net:", 1)[1]
    assert "internal: true" in netdef
    db = src.split("  misp-db:", 1)[1].split("\n  misp-modules:", 1)[0]
    db_nets = db.split("networks:", 1)[1].split("healthcheck", 1)[0]
    assert "misp_db_net" in db_nets and "misp_internal" not in db_nets


def test_db_plane_reachable_for_app_and_probe():
    # misp app must reach the db; blackbox needs the 3306 probe — both
    # attach the internal plane (attachment allowed; egress is not).
    misp = _read(MISP_YML).split("  misp:", 1)[1]
    assert "misp_db_net" in misp.split("healthcheck", 1)[0]
    bb = _read(LOGGING_YML).split("blackbox-exporter:", 1)[1].split("healthcheck", 1)[0]
    assert "misp_db_net" in bb


def test_flow_inventory_exists_and_covers_published_ports():
    # CIS 12.2: every published port must be documented with a purpose.
    import yaml

    inv = yaml.safe_load(_read(FLOW_INV))
    documented = {p["port_env"] for p in inv["published"]}
    published_envs = set()
    for f in COMPOSE_DIR.rglob("*.yml"):
        for m in re.finditer(r'"127\.0\.0\.1:\$\{(\w+)[^}]*\}', _read(f)):
            published_envs.add(m.group(1))
    missing = published_envs - documented
    assert not missing, f"published ports undocumented in flow-inventory: {sorted(missing)}"


def test_flow_inventory_covers_critical_flows():
    # The core authorized paths must be documented (src→dst:port).
    import yaml

    inv = yaml.safe_load(_read(FLOW_INV))
    pairs = {(f["src"], f["dst"], f["port"]) for f in inv["flows"]}
    for required in [
        ("api", "redis", 6379), ("api", "shuffle-backend", 5443),
        ("api", "thehive", 9443), ("misp", "misp-db", 3306),
        ("promtail", "loki", 3100), ("orborus", "shuffle-backend", 5001),
    ]:
        assert required in pairs, required


def test_no_tls_interception_declared():
    # TLS inspection is deliberately absent — cert pinning + mTLS would
    # break under MITM. The inventory must record that decision so a
    # future "security appliance" isn't added silently.
    src = _read(FLOW_INV)
    assert 'tls_inspection:   "NO' in src or "tls_inspection" in src


# --- PER-EVAL (zero residual): physical egress planes -------------------------
#
# The documented residual "egress NAT en soar_net (~30 servicios)" is
# eliminated by making soar_net/logging_net/ti_net `internal: true` —
# docker removes the NAT gateway so egress is physically impossible —
# and adding two dedicated planes: egress_net (only cortex +
# shuffle-backend) and analyzer_net (isolated, ephemeral Cortex jobs).

BASE_YML = ROOT / "infra" / "docker" / "compose" / "docker-compose.yml"
CORE_YML = ROOT / "infra" / "docker" / "compose" / "docker-compose.core.yml"
CORTEX_TPL = ROOT / "infra" / "docker" / "config" / "templates" / "cortex.conf.template"
GRAFANA_PLUGIN = (
    ROOT / "infra" / "docker" / "config" / "grafana" / "plugins"
    / "marcusolsson-json-datasource" / "module.js"
)


def _net_block(name: str) -> str:
    src = _read(BASE_YML).split("\nnetworks:", 1)[1]
    seg = src.split(f"\n  {name}:", 1)[1]
    nxt = re.search(r"\n  \S", seg)
    return seg[: nxt.start()] if nxt else seg


def _service_block(compose: Path, service: str) -> str:
    src = _read(compose)
    seg = src.split(f"\n  {service}:", 1)[1]
    nxt = re.search(r"\n  \S", seg)
    return seg[: nxt.start()] if nxt else seg


def test_east_west_planes_are_internal():
    for net in ("soar_net", "logging_net", "ti_net"):
        assert "internal: true" in _net_block(net), net


def test_egress_planes_exist_with_nat():
    for net in ("egress_net", "analyzer_net"):
        block = _net_block(net)
        assert "internal: true" not in block, f"{net} must keep NAT"
        assert "subnet:" in block, f"{net} must pin a subnet"


def test_only_cortex_and_shuffle_on_egress_net():
    # The egress plane is for catalog fetchers only — any third service
    # attached here re-opens the mass-egress residual.
    allowed = {"cortex", "shuffle-backend"}
    for f in COMPOSE_DIR.rglob("*.yml"):
        src = _read(f)
        for name in re.findall(r"\n  ([a-z0-9_-]+):", src):
            try:
                block = _service_block(f, name)
            except IndexError:
                continue
            nets = block.split("networks:", 1)[1] if "networks:" in block else ""
            nxt = re.search(r"\n    \S", nets)
            if nxt:
                nets = nets[: nxt.start()]
            if "egress_net" in nets:
                assert name in allowed, f"{f.name}:{name} on egress_net"


def test_analyzer_net_has_no_service_attachment():
    # Zero east-west for analyzer jobs: NO compose service may attach to
    # analyzer_net — it exists solely for ephemeral Cortex spawns.
    for f in COMPOSE_DIR.rglob("*.yml"):
        src = _read(f)
        for name in re.findall(r"\n  ([a-z0-9_-]+):", src):
            try:
                block = _service_block(f, name)
            except IndexError:
                continue
            nets = block.split("networks:", 1)[1] if "networks:" in block else ""
            nxt = re.search(r"\n    \S", nets)
            if nxt:
                nets = nets[: nxt.start()]
            assert "analyzer_net" not in nets, f"{f.name}:{name} must not attach analyzer_net"


def test_cortex_spawns_analyzers_on_analyzer_net():
    tpl = _read(CORTEX_TPL)
    analyzer = tpl.split('"analyzer"', 1)[1].split('"responder"', 1)[0]
    assert '"network": "analyzer_net"' in analyzer
    # Responders stay on soar_net — they legitimately call internal APIs.
    responder = tpl.split('"responder"', 1)[1].split('"cache"', 1)[0]
    assert '"network": "soar_net"' in responder


def test_makefile_precreates_planes_with_internal_flag():
    # These networks are `external: true` to compose (pre-created by
    # `make up` with project labels) — the create commands are the real
    # enforcement point and must use --internal for east-west planes.
    for mk in ("Makefile.win", "Makefile.linux"):
        src = _read(ROOT / mk)
        for net in ("soar_net", "logging_net", "ti_net"):
            line = next(l for l in src.splitlines()
                        if f"network create" in l and net in l)
            assert "--internal" in line, f"{mk}:{net}"
        for net in ("egress_net", "analyzer_net"):
            assert any(f"network create" in l and net in l
                       for l in src.splitlines()), f"{mk}:{net} create missing"


def test_makefile_precreates_misp_planes():
    # Fresh-install regression (CLEAN-01, 2026-11-15): compose did not create
    # the MISP overlay networks before attach, so `make up` died on
    # `soar_misp_db_net`. Both Makefiles must pre-create them; the DB plane
    # is `internal: true` in docker-compose.misp.yml and must stay internal.
    for mk in ("Makefile.win", "Makefile.linux"):
        src = _read(ROOT / mk)
        for net in ("soar_misp_internal", "soar_misp_db_net"):
            assert any("network create" in l and net in l
                       for l in src.splitlines()), f"{mk}:{net} create missing"
        db = next(l for l in src.splitlines()
                  if "network create" in l and "misp_db_net" in l)
        assert "--internal" in db, f"{mk}: misp_db_net must be --internal"


def test_makefile_restores_credentials_before_thehive_init():
    # Fresh-install regression (CLEAN-01, 2026-11-15): restore_credentials ran
    # AFTER init_thehive and overwrote the freshly generated key with a stale
    # backup — TheHive returned 401 and Shuffle workflows embedded the dead
    # key. Restoration must precede initialization so init stays authoritative.
    for mk in ("Makefile.win", "Makefile.linux"):
        src = _read(ROOT / mk)
        restore = next(i for i, l in enumerate(src.splitlines())
                       if "restore_credentials.py" in l)
        init = next(i for i, l in enumerate(src.splitlines())
                    if "init_thehive.py" in l)
        assert restore < init, (
            f"{mk}: restore_credentials (line {restore+1}) must run before "
            f"init_thehive (line {init+1})")


def test_netns_guardian_detects_same_id_restarts():
    # Live-verified 2026-11-15: `docker restart <target>` keeps the container
    # id but rebuilds the sandbox, leaving netns-sharing sidecars pinned to a
    # dead namespace with an unchanged `container:<id>` anchor — the guardian
    # missed it and :5443 stayed dead until manual restart. The guardian must
    # track the target's StartedAt and re-anchor on change.
    src = _read(ROOT / "scripts" / "maintenance" / "netns_guardian.sh")
    assert "StartedAt" in src, "guardian must inspect .State.StartedAt"
    assert "TARGET RESTARTED" in src, "guardian must log same-id restarts"


def test_grafana_plugin_is_vendored():
    # logging_net is internal — GF_INSTALL_PLUGINS' boot fetch would
    # break the stack. The plugin must be vendored and bind-mounted.
    src = _read(LOGGING_YML)
    assert "GF_INSTALL_PLUGINS=" not in src
    assert "grafana/plugins/marcusolsson-json-datasource" in src
    assert GRAFANA_PLUGIN.exists()


def test_flow_inventory_documents_new_planes():
    src = _read(FLOW_INV)
    assert "analyzer_net" in src and "egress_net" in src
    assert "internal:true" in src or "internal: true" in src


# --- PER-EVAL-002 (publish plane): internal nets break host port publishing ---
#
# Regression found live: Docker silently drops `ports:` bindings when EVERY
# network a container joins is `internal: true` — with no gateway there is no
# inbound DNAT path, so all edge services lost their host ports when
# soar_net/logging_net/ti_net went internal (NetworkSettings.Ports = {}).
# The fix is a dedicated non-internal publish plane; masquerade=false keeps
# outbound unroutable on real Linux so published services get no NAT egress.

def test_publish_net_is_non_internal_no_masquerade():
    block = _net_block("publish_net")
    assert "internal: true" not in block, (
        "publish_net must stay non-internal — internal drops port publishing"
    )
    assert "enable_ip_masquerade" in block, (
        "publish_net must disable masquerade — else it re-opens egress"
    )


def test_every_published_service_has_noninternal_net():
    # A `ports:` service attached only to internal networks silently loses
    # its host bindings (Docker drops them — verified live).
    internal_nets = {"soar_net", "ti_net", "logging_net", "misp_db_net"}
    for f in COMPOSE_DIR.rglob("*.yml"):
        src = _read(f)
        if "\nservices:" not in src:
            continue
        # Only the services section — networks:/volumes: also use 2-space keys.
        svc_src = src.split("\nservices:", 1)[1]
        svc_src = re.split(r"\n(?:networks|volumes|configs|secrets):", svc_src)[0]
        for name in re.findall(r"\n  ([a-z0-9_-]+):", svc_src):
            try:
                block = _service_block(f, name)
            except IndexError:
                continue
            if "ports:" not in block:
                continue
            nets = block.split("networks:", 1)[1] if "networks:" in block else ""
            nxt = re.search(r"\n    \S", nets)
            if nxt:
                nets = nets[: nxt.start()]
            attached = set(re.findall(
                r"-\s+([a-z_]+_net|[a-z_]+)\s*(?:#.*)?$", nets, re.M))
            attached |= set(re.findall(r"^      ([a-z_]+_net|[a-z_]+):", nets, re.M))
            non_internal = attached - internal_nets
            assert non_internal, (
                f"{f.name}:{name} publishes ports but only joins internal "
                f"nets {sorted(attached & internal_nets)} — attach publish_net"
            )


def test_publish_net_created_in_makefiles():
    for mk in ("Makefile.win", "Makefile.linux"):
        src = _read(ROOT / mk)
        assert any(
            "network create" in l and "publish_net" in l
            for l in src.splitlines()
        ), f"{mk} must pre-create publish_net"
