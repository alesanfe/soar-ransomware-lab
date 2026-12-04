"""IDS-EVAL gates — the lab must generate its own network detections.

A Suricata sidecar (victim-ids) shares the victim netns so every packet
the victim emits crosses the engine; EVE events ride stdout -> promtail
-> loki -> the detection pipeline. These gates make the IDS plane a
permanent invariant instead of an optional extra.
"""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
VICTIM_COMPOSE = ROOT / "infra/docker/compose/docker-compose.victim.yml"
SURICATA_YAML = ROOT / "infra/docker/config/suricata/suricata.yaml"
LAB_RULES = ROOT / "infra/docker/config/suricata/rules/lab.rules"
RUN_ATOMIC = ROOT / "scripts/maintenance/run_atomic.py"
LOGGING_COMPOSE = ROOT / "infra/docker/compose/logging/docker-compose.logging.yml"
PROMTAIL_TEMPLATE = ROOT / "infra/docker/config/templates/promtail-config.yml.template"


def _victim_ids():
    services = yaml.safe_load(VICTIM_COMPOSE.read_text(encoding="utf-8"))["services"]
    return services["victim-ids"]


def test_suricata_sidecar_shares_victim_netns():
    """IDS-EVAL-001: the only reliable tap in a bridge world is the
    target's own netns — the sidecar must ride service:victim-sim."""
    assert _victim_ids()["network_mode"] == "service:victim-sim"


def test_suricata_minimal_caps():
    """Capture needs NET_ADMIN (promiscuous) + NET_RAW (AF_PACKET) +
    DAC_OVERRIDE (root-without-it cannot write the suricata-owned EVE
    volume) on top of cap_drop ALL — nothing else."""
    ids = _victim_ids()
    assert set(ids["cap_drop"]) == {"ALL"}
    assert set(ids["cap_add"]) == {"NET_ADMIN", "NET_RAW", "DAC_OVERRIDE"}
    assert ids["read_only"] is True
    assert "no-new-privileges:true" in ids["security_opt"]


def test_suricata_config_mounted_readonly():
    mounts = [str(v) for v in _victim_ids()["volumes"]]
    assert any("suricata.yaml" in m and m.endswith(":ro") for m in mounts)
    assert any("lab.rules" in m and m.endswith(":ro") for m in mounts)


def test_suricata_image_pinned():
    image = str(_victim_ids()["image"])
    assert ":latest" not in image and re.search(r"\d+\.\d+\.\d+", image), (
        "suricata image must carry an explicit version pin"
    )


def test_eve_events_to_stdout():
    """IDS-EVAL-003: docker_sd can never discover a container sharing
    another's netns — EVE must land on the shared suricata_eve volume
    for the static promtail job, with a stdout copy for live drills."""
    cfg = yaml.safe_load(SURICATA_YAML.read_text(encoding="utf-8"))
    eves = [o["eve-log"] for o in cfg["outputs"] if "eve-log" in o]
    vol = next((e for e in eves if e.get("filename") == "/var/log/suricata/eve.json"), None)
    assert vol and vol["enabled"] is True and "alert" in vol["types"]
    assert any(e.get("filename") == "/dev/stdout" for e in eves)


def test_suricata_eve_volume_shared_and_named():
    """Both projects must resolve the same volume — explicit name on
    both declarations, rw for the producer, ro for promtail."""
    victim = yaml.safe_load(VICTIM_COMPOSE.read_text(encoding="utf-8"))
    vol = victim["volumes"]["suricata_eve"]
    assert vol.get("name") == "suricata_eve"
    mounts = [str(v) for v in _victim_ids()["volumes"]]
    assert any(m.startswith("suricata_eve:") for m in mounts)

    logging_doc = yaml.safe_load(LOGGING_COMPOSE.read_text(encoding="utf-8"))
    lvol = logging_doc["volumes"]["suricata_eve"]
    assert lvol.get("name") == "suricata_eve"
    promtail = logging_doc["services"]["promtail"]
    assert any("suricata_eve" in str(v) and str(v).endswith(":ro") for v in promtail["volumes"])


def test_promtail_static_suricata_job():
    tpl = PROMTAIL_TEMPLATE.read_text(encoding="utf-8")
    cfg = yaml.safe_load(tpl.replace("${LOKI_URL:-https://loki:3100}", "https://loki:3100"))
    jobs = {s["job_name"]: s for s in cfg["scrape_configs"]}
    job = jobs["suricata-eve"]
    path = job["static_configs"][0]["labels"]["__path__"]
    assert path == "/var/log/suricata/eve.json"
    assert job["static_configs"][0]["labels"]["job"] == "suricata"


def test_af_packet_on_victim_interface():
    cfg = yaml.safe_load(SURICATA_YAML.read_text(encoding="utf-8"))
    ifaces = [p["interface"] for p in cfg["af-packet"]]
    assert "eth0" in ifaces


def test_lab_rules_are_unique_and_namespaced():
    text = LAB_RULES.read_text(encoding="utf-8")
    sids = re.findall(r"sid:(\d+)", text)
    assert len(sids) >= 3, "lab ruleset shrank"
    assert len(sids) == len(set(sids)), "duplicate sid"
    assert all(9_000_000 <= int(s) < 10_000_000 for s in sids), (
        "lab sids must stay in the 9xxxxxx local namespace"
    )


def test_t1071_emits_real_network_traffic():
    """IDS-EVAL-002: the C2 technique must put real packets on the wire —
    a socket connect + a real DNS query — or the IDS has nothing to see."""
    src = RUN_ATOMIC.read_text(encoding="utf-8")
    block = src[src.index('"T1071"'):src.index('"T1490"')]
    assert "socket" in block and "connect" in block
    assert "gethostbyname" in block, "beacon must resolve a lab service"
    assert "settimeout" in block, "unbounded connect would hang the drill"


def test_ids_resources_bounded():
    ids = _victim_ids()
    limits = ids["deploy"]["resources"]["limits"]
    assert limits["memory"] and limits["cpus"] and limits["pids"]
    logging_opts = ids["logging"]["options"]
    assert logging_opts["max-size"] and logging_opts["max-file"]
