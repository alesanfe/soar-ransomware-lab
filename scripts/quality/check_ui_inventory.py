#!/usr/bin/env python3
"""UI-GLOBAL-001: validate that every published host port has an entry in
docs/ui-inventory.json — and that no inventory entry points at a port that is
not actually published.

Published ports are resolved from the compose files (the declaration of
record), substituting ``${VAR:-default}`` with the value from ``.env.example``
when present — i.e. the canonical documented surface, independent of any local
``.env`` port remapping. ``docker ps`` is intentionally not used: it reflects
the live environment, which may legitimately remap ports.

Usage: python scripts/quality/check_ui_inventory.py [--compose-files f1 f2 ...]

Exit 0 on full coverage, 1 on drift.
"""

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "docs" / "ui-inventory.json"
ENV_EXAMPLE = ROOT / ".env.example"

# Same file set as Makefile COMPOSE_FILES (default `make up` stack).
COMPOSE_FILES = [
    "infra/docker/compose/docker-compose.yml",
    "infra/docker/compose/docker-compose.core.yml",
    "infra/docker/compose/docker-compose.misp.yml",
    "infra/docker/compose/docker-compose.opensearch.yml",
    "infra/docker/compose/docker-compose.api.yml",
    "infra/docker/compose/logging/docker-compose.logging.yml",
    "infra/docker/compose/docker-compose.taxii.yml",
    "infra/docker/compose/docker-compose.victim.yml",
    "infra/docker/compose/docker-compose.hardened.yml",
]

_VAR_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def _unknown_tag(loader: yaml.Loader, tag_suffix: str, node: yaml.Node) -> object:
    """Pass-through for compose extension tags (!override, !reset, ...)."""
    if isinstance(node, yaml.MappingNode):
        return loader.construct_mapping(node, deep=True)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node, deep=True)
    return loader.construct_scalar(node)


yaml.add_multi_constructor("!", _unknown_tag, Loader=yaml.SafeLoader)


def env_example() -> dict[str, str]:
    """KEY=VALUE pairs from .env.example (canonical documented env)."""
    env: dict[str, str] = {}
    if not ENV_EXAMPLE.exists():
        return env
    for line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def substitute(spec: str, env: dict[str, str]) -> str | None:
    """Resolve ``${VAR}``/``${VAR:-default}`` in a spec; None if unresolvable."""

    def sub(m: re.Match[str]) -> str:
        var, default = m.group(1), m.group(2)
        if var in env:
            return env[var]
        return default if default is not None else m.group(0)

    out = _VAR_RE.sub(sub, spec)
    return None if "${" in out else out


def host_port(spec: object, env: dict[str, str]) -> int | None:
    """Extract the published host port from a compose port entry.

    Short syntax ``"[IP:]HOST:CONTAINER[/PROTO]"`` or long-syntax dict with a
    ``published`` key. ``${VAR:-D}`` contains a literal ``:`` so substitution
    must happen before splitting. Returns None for expose-style or
    unresolvable entries.
    """
    if isinstance(spec, dict):
        spec = spec.get("published")
        if spec is None:
            return None
    if not isinstance(spec, str):
        return None
    spec = spec.strip().strip('"').strip("'").split("/")[0]
    resolved = substitute(spec, env)
    if resolved is None:
        return None
    parts = resolved.split(":")
    # [IP:]HOST:CONTAINER — host is the segment before the last colon; a bare
    # "CONTAINER" single segment has no explicit host port (ephemeral).
    if len(parts) < 2 or not parts[-2]:
        return None
    try:
        return int(parts[-2])
    except ValueError:
        return None


def published_ports(compose_files: list[str]) -> set[int]:
    """Host ports declared by the compose stack, canonically resolved."""
    env = env_example()
    ports: set[int] = set()
    for rel in compose_files:
        path = ROOT / rel
        if not path.exists():
            print(f"WARN: compose file not found, skipped: {rel}")
            continue
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for svc in (doc.get("services") or {}).values():
            if not isinstance(svc, dict):
                continue
            for spec in svc.get("ports") or []:
                p = host_port(spec, env)
                if p is not None:
                    ports.add(p)
    return ports


def inventory_ports() -> dict[int, str]:
    inv = json.loads(INVENTORY.read_text())
    found: dict[int, str] = {}
    for s in inv["surfaces"]:
        for p in str(s["port"]).split(","):
            p = p.strip()
            if p.isdigit():
                found[int(p)] = s["id"]
    return found


def main() -> int:
    args = sys.argv[1:]
    files = COMPOSE_FILES
    if "--compose-files" in args:
        i = args.index("--compose-files")
        files = args[i + 1 :] or COMPOSE_FILES
    published = published_ports(files)
    if not published:
        print("ERROR: no published ports found — check compose files")
        return 1
    inv = inventory_ports()
    missing = published - set(inv)
    stale = set(inv) - published
    for p in sorted(missing):
        print(f"MISSING  :{p} published but not in docs/ui-inventory.json")
    for p in sorted(stale):
        print(f"STALE    :{p} in inventory ({inv[p]}) but not published")
    if missing or stale:
        print(f"\ncoverage: {len(set(inv) & published)}/{len(published)} — FAIL")
        return 1
    print(f"coverage: {len(set(inv) & published)}/{len(published)} published ports inventoried — OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
