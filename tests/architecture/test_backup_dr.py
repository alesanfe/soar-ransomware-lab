#!/usr/bin/env python3
"""Static validators for the backup/DR system (DR-EVAL-*).

Pins the bugs found live during the backup/DR evaluation into permanent
gates:

- DR-EVAL-001: ``soar_es_data`` and ``soar_opensearch_data`` had ZERO
  backup coverage — the SIEM alert corpus and the Shuffle
  environments/executions indexes were unrecoverable.
- DR-EVAL-002: ``runtime/data/api/soar_data.db`` (SqliteAlertRepository)
  lives on a HOST bind mount — invisible to both volume backup scripts
  and excluded from the API codebase archive (``--exclude=runtime``).
- DR-EVAL-003: ``misp_logs`` was in the core MARKERS map but never in
  NAMED_VOLUMES — dead config hiding missing forensic-log coverage.
- DR-EVAL-004: no retention — runtime/backups grew unboundedly
  (814MB observed: core 464 + obs 209 + legacy 141).
- DR-EVAL-005: obs script was weaker than core — no SHA256SUMS, no
  MANIFEST, no archive-vs-restored file-count check; a silently corrupted
  archive could pass the drill.
- DR-EVAL-006: archives were PLAINTEXT tar.gz — grafana.db, MISP configs
  and TheHive volumes carry credential-adjacent data. Archives are now
  AES-256-CBC encrypted (PBKDF2 600k) requiring BACKUP_PASSPHRASE, and
  drills decrypt into a mktemp scratch dir — never back into the set.
- DR-EVAL-007: no periodic pipeline exercise — CI's backup-test only
  imported a class. BACKUP_VOLUMES now overrides the volume list so CI
  runs a real synthetic encrypt→drill cycle on every pipeline.
"""

import json
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE_DIR = ROOT / "infra/docker/compose"
CORE_SH = ROOT / "scripts/maintenance/backup_core_stack.sh"
OBS_SH = ROOT / "scripts/maintenance/backup_obs_stack.sh"
API_DRIVER = ROOT / "src/soar_lab/infrastructure/tar_backup_driver.py"

# Stateful volumes declared in compose files that are deliberately NOT
# archived, with justification (evaluated 2026-11-11):
EXEMPT = {
    "nginx_logs": "nginx access/error logs — already shipped to Loki "
    "(loki_data is backed up); backing them up twice adds no fidelity",
    "cert_renewer_state": "ephemeral health markers + regenerated ca.cnf "
    "only — the renewer rebuilds it every cycle; no state worth restoring",
    "suricata_eve": "transient EVE handoff buffer — events are ingested "
    "into Loki (loki_data is backed up); the file itself is redundant",
    "gminst4ll_samples": "read-only test-fixture mirror staged by "
    "'make fetch-gminst4ll-samples' — inputs are re-fetchable from the "
    "origin repository on any host with egress; not service state",
}

# Volumes covered by live container-mount resolution rather than a literal
# name in the backup scripts — backup_core_stack.sh tenzir_vols() inspects
# soar_tenzir_node and backs up whatever volume names /var/lib|/var/cache
# resolve to. The backup-agent still mounts them :ro (DR-ZERO-001).
DYNAMICALLY_RESOLVED = {
    "tenzir_data": "resolved live via tenzir_vols() (/var/lib/tenzir)",
    "tenzir_cache": "resolved live via tenzir_vols() (/var/cache/tenzir)",
}

# Volumes resolved live (anonymous): the cortex DinD anon volume and
# the s3-init one-shot volume carry only regenerable state.


@pytest.fixture(scope="module")
def core_script() -> str:
    return CORE_SH.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def obs_script() -> str:
    return OBS_SH.read_text(encoding="utf-8")


class _ComposeLoader(yaml.SafeLoader):
    """Compose-spec tags used by the hardened overlay (`!override`/`!reset`)."""


_ComposeLoader.add_constructor(
    "!override",
    lambda loader, node: loader.construct_sequence(node)
    if isinstance(node, yaml.SequenceNode)
    else loader.construct_mapping(node),
)
_ComposeLoader.add_constructor("!reset", lambda loader, node: None)


def _declared_volumes() -> set[str]:
    vols: set[str] = set()
    for f in COMPOSE_DIR.rglob("docker-compose*.yml"):
        data = yaml.load(f.read_text(encoding="utf-8"), Loader=_ComposeLoader) or {}
        vols.update((data.get("volumes") or {}).keys())
    return vols


def test_every_declared_volume_is_covered_or_exempt():
    """The backup scripts must name every stateful volume the composes
    declare — anything else is silently unrecoverable."""
    core = CORE_SH.read_text(encoding="utf-8")
    obs = OBS_SH.read_text(encoding="utf-8")
    uncovered = []
    for vol in sorted(_declared_volumes() - set(EXEMPT) - set(DYNAMICALLY_RESOLVED)):
        if vol not in core and vol not in obs:
            uncovered.append(vol)
    assert not uncovered, f"volumes with no backup coverage: {uncovered}"


def test_es_and_opensearch_data_covered(core_script):
    """DR-EVAL-001 regression pin."""
    named = re.search(r"NAMED_VOLUMES=\(([^)]*)\)", core_script).group(1)
    assert "es_data" in named
    assert "opensearch_data" in named


def test_api_sqlite_host_dir_covered(core_script):
    """DR-EVAL-002: soar_data.db lives on a host bind — must be an
    explicit HOST_DIRS entry."""
    assert "runtime/data/api" in core_script
    assert "HOST_DIRS" in core_script


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_script_writes_sha256sums(script, request):
    text = request.getfixturevalue(script)
    assert "SHA256SUMS" in text
    assert "sha256sum" in text


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_drill_verifies_sha256(script, request):
    assert "sha256sum -c" in request.getfixturevalue(script)


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_script_writes_manifest(script, request):
    assert "MANIFEST.txt" in request.getfixturevalue(script)


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_drill_checks_restored_file_counts(script, request):
    """Archive member count must equal restored file count — marker-only
    checks pass on truncated restores."""
    text = request.getfixturevalue(script)
    assert '"$total" -ne "$expected"' in text


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_script_enforces_retention(script, request):
    """DR-EVAL-004: backup sets must be pruned to BACKUP_KEEP newest."""
    text = request.getfixturevalue(script)
    assert "BACKUP_KEEP" in text
    assert "prune_old" in text


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_script_fails_closed(script, request):
    assert "set -euo pipefail" in request.getfixturevalue(script)


def test_api_driver_excludes_secret_material():
    """P0.3 posture pin: the codebase archive must never embed secrets."""
    text = API_DRIVER.read_text(encoding="utf-8")
    for pat in (".env", ".env.*", "*.pem", "*.key", "*.crt", "secrets"):
        assert pat in text, f"secret exclusion missing: {pat}"
    assert ".sha256" in text, "archives need an integrity sidecar"
    assert "self.verify" in text or "def verify" in text


# ---------------------------------------------------------------------------
# DR-EVAL-006 — encrypted at rest, fail-closed passphrase
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_archives_encrypted_aes256(script, request):
    text = request.getfixturevalue(script)
    assert "openssl enc -aes-256-cbc" in text
    assert "-pbkdf2" in text
    assert ".tar.gz.enc" in text


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_passphrase_required_fail_closed(script, request):
    """Without BACKUP_PASSPHRASE the script must exit — never silently
    write a plaintext backup."""
    text = request.getfixturevalue(script)
    assert "require_pass" in text
    assert "BACKUP_PASSPHRASE" in text
    assert "export BACKUP_PASSPHRASE" in text, "openssl -pass env: needs the export"


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_passphrase_loaded_from_env_files(script, request):
    text = request.getfixturevalue(script)
    assert ".env.full" in text and ".env" in text
    assert "grep -E '^BACKUP_PASSPHRASE='" in text


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_drill_decrypts_to_scratch_tmpdir(script, request):
    """Decrypted payloads must land in a mktemp dir — the backup set
    itself must stay ciphertext at rest."""
    text = request.getfixturevalue(script)
    assert "mktemp -d" in text
    assert "decrypt_one" in text
    assert 'trap ' in text


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_no_plaintext_archive_persisted(script, request):
    """After backup_one runs, only .tar.gz.enc may remain — the plaintext
    tarball must be removed."""
    text = request.getfixturevalue(script)
    assert 'rm -f "$1"' in text


# ---------------------------------------------------------------------------
# DR-EVAL-007 — periodic pipeline exercise (CI synthetic drill)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("script", ["core_script", "obs_script"])
def test_volume_list_overridable_for_ci(script, request):
    assert "BACKUP_VOLUMES" in request.getfixturevalue(script)


def test_ci_exercises_drill_pipeline():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "dr-drill" in ci
    assert "backup_obs_stack.sh backup" in ci
    assert "backup_obs_stack.sh drill" in ci
    assert "docker volume create" in ci


def test_env_example_documents_backup_passphrase():
    env_example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "BACKUP_PASSPHRASE" in env_example


# ---------------------------------------------------------------------------
# DR-ZERO — scheduled, quiesced, replicated backup-agent (zero-residual drive)
# ---------------------------------------------------------------------------

AGENT_SH = ROOT / "infra/docker/images/backup-agent/backup-agent.sh"
AGENT_DF = ROOT / "infra/docker/images/backup-agent/Dockerfile"
BASE_COMPOSE = COMPOSE_DIR / "docker-compose.yml"
MISP_COMPOSE = COMPOSE_DIR / "docker-compose.misp.yml"
IAM_JSON = ROOT / "infra/docker/config/seaweedfs/iam.config.json"
S3_ENTRY = ROOT / "infra/docker/config/seaweedfs/s3-entrypoint.sh"
S3_INIT = ROOT / "infra/docker/config/seaweedfs/s3-init.sh"


@pytest.fixture()
def agent_compose():
    data = yaml.load(BASE_COMPOSE.read_text(encoding="utf-8"), Loader=_ComposeLoader)
    return data["services"]["backup-agent"]


def test_agent_service_declared_with_all_stateful_volumes(agent_compose):
    """DR-ZERO-001: every stateful named volume must reach the agent :ro —
    a missing mount means silent unrecoverable data."""
    mounts = {v.split(":")[0] for v in agent_compose.get("volumes", [])}
    missing = _declared_volumes() - set(EXEMPT) - mounts
    assert not missing, f"volumes not mounted by backup-agent: {missing}"
    non_ro = [
        v for v in agent_compose["volumes"]
        if isinstance(v, str) and v.split(":")[0] in _declared_volumes()
        and ":ro" not in v and not v.endswith(":ro")
    ]
    assert not non_ro, f"backup-agent mounts not read-only: {non_ro}"


def test_agent_quiesces_before_snapshot():
    """DR-ZERO-002: crash-consistent was the documented residual — the
    agent must quiesce every writable store before tarring."""
    sh = AGENT_SH.read_text(encoding="utf-8")
    for needle in ("_flush", "CHECKPOINT", "SAVE", "FLUSH TABLES WITH READ LOCK", ".backup"):
        assert needle in sh, f"quiesce step missing: {needle}"


def test_agent_encryption_matches_drill_format():
    """DR-ZERO-003: agent output must be decryptable by the existing
    drill — same cipher, same KDF, same SHA256SUMS manifest."""
    sh = AGENT_SH.read_text(encoding="utf-8")
    assert "aes-256-cbc" in sh and "pbkdf2" in sh and "600000" in sh
    assert "SHA256SUMS" in sh and "manifest.json" in sh


def test_backup_s3_identity_scoped_to_bucket():
    """DR-ZERO-004: the replica identity must be bucket-scoped — an S3
    key that can touch loki/tempo/admin is a lateral-movement risk."""
    iam = json.loads(IAM_JSON.read_text(encoding="utf-8"))
    backup = next(i for i in iam["identities"] if i["name"] == "backup")
    assert backup["policyNames"] == ["backups-bucket-only"]
    pol = next(p for p in iam["policies"] if p["name"] == "backups-bucket-only")
    res = json.dumps(pol["document"])
    assert "backups" in res and "loki" not in res and "tempo" not in res


def test_s3_renders_backup_identity_and_init_creates_bucket():
    """DR-ZERO-005: env-rendered identity + bucket bootstrap or the
    replica silently 403s."""
    entry = S3_ENTRY.read_text(encoding="utf-8")
    assert "BACKUP_S3_ACCESS_KEY" in entry and "%%BACKUP_S3_SECRET_KEY%%" in entry
    init = S3_INIT.read_text(encoding="utf-8")
    assert "backups" in init


def test_s3_volume_headroom_declared():
    """DR-ZERO-006: the s3 node's default volume cap sat BELOW its real
    count → topology free=negative → new collections could not grow
    (PUTs to `backups` failed live). Keep -volume.max pinned."""
    assert "-volume.max=64" in S3_ENTRY.read_text(encoding="utf-8")


def test_misp_db_ftwrl_grant_documented():
    """DR-ZERO-002b: mariadb root is localhost-only — the agent uses the
    'misp' user, which needs RELOAD for FTWRL. The initdb grant keeps
    fresh deployments quiesced."""
    init = MISP_COMPOSE.read_text(encoding="utf-8")
    assert "docker-entrypoint-initdb.d" in init
    sql = (ROOT / "infra/docker/config/misp/initdb/99-backup-agent-reload.sql")
    assert "RELOAD" in sql.read_text(encoding="utf-8")


def test_agent_schedules_and_reports_health(agent_compose):
    """DR-ZERO-001b: the agent must loop on a configurable interval and
    expose cycle health — a silent dead scheduler is an RPO lie."""
    env = " ".join(agent_compose.get("environment", {}).keys())
    assert "BACKUP_AGENT_INTERVAL" in env and "BACKUP_KEEP" in env
    assert agent_compose.get("restart") == "unless-stopped"
    assert "healthcheck" in agent_compose
    sh = AGENT_SH.read_text(encoding="utf-8")
    assert ".agent-heartbeat" in sh and ".agent-state" in sh


def test_agent_prunes_local_and_remote():
    """DR-ZERO-004b: retention must bound BOTH copies — unbounded S3
    growth is cost debt; unbounded local growth is disk debt."""
    sh = AGENT_SH.read_text(encoding="utf-8")
    assert "prune_local" in sh and "prune_remote" in sh and "BACKUP_KEEP" in sh


def test_agent_uses_no_docker_socket(agent_compose):
    """DR-ZERO-007: the host scripts need docker; the agent must NOT —
    a scheduled job holding the socket is a standing privilege."""
    joined = " ".join(str(v) for v in agent_compose.get("volumes", []))
    assert "docker.sock" not in joined
    caps = agent_compose.get("cap_add") or []
    assert caps == ["DAC_READ_SEARCH"]
