#!/usr/bin/env python3
"""SUPPLY-P1: refresh tag@sha256 pins across compose files and env files.

Resolves the running/pulled digest for every `<repo>:<tag>` reference found
in compose `${VAR:-default}` image defaults and `_IMAGE=` env vars, then
rewrites the reference to `repo:tag@sha256:<digest>`.

Usage:
    python scripts/ci/pin_image_digests.py            # apply in place
    python scripts/ci/pin_image_digests.py --check    # CI gate: fail on drift

Locally-built images (soar-*, ${COMPOSE_PROJECT_NAME}-*) are skipped — a
local build has no registry digest to pin.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGETS = [
    *sorted((ROOT / "infra/docker/compose").rglob("*.yml")),
    ROOT / ".env",
    ROOT / ".env.full",
    ROOT / ".env.example",
]
REF = re.compile(
    r"([a-z0-9.][a-z0-9./_-]*/[a-z0-9._-]+:[a-zA-Z0-9._-]+)(@sha256:[0-9a-f]{64})?"
)
LOCAL = re.compile(r"^(soar-|\$\{COMPOSE_PROJECT_NAME)")


def _digests() -> dict[str, str]:
    out = subprocess.run(
        ["docker", "image", "ls", "--digests", "--format", "{{json .}}"],
        capture_output=True, text=True, check=True,
    )
    digs: dict[str, str] = {}
    for line in out.stdout.splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        repo, tag, dig = row.get("Repository"), row.get("Tag"), row.get("Digest")
        if repo and tag and tag != "<none>" and dig and dig != "<none>":
            digs[f"{repo}:{tag}"] = dig
    return digs


def _local_image_ids() -> set[str]:
    """Images present locally WITHOUT a registry digest — built on this
    host (e.g. shuffle-orborus:2.2.1-patched, soar-*). Not pinnable."""
    out = subprocess.run(
        ["docker", "image", "ls", "--digests", "--format", "{{json .}}"],
        capture_output=True, text=True, check=True,
    )
    local: set[str] = set()
    for line in out.stdout.splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        repo, tag, dig = row.get("Repository"), row.get("Tag"), row.get("Digest")
        if repo and tag and tag != "<none>" and dig == "<none>":
            local.add(f"{repo}:{tag}")
    return local


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true",
                    help="exit 1 if any reference is unpinned/stale (no writes)")
    args = ap.parse_args()
    digs = _digests()
    local_ids = _local_image_ids()
    drift: list[str] = []

    for f in TARGETS:
        if not f.exists():
            continue
        text = original = f.read_text(encoding="utf-8")

        def _pin(m: re.Match) -> str:
            ref, existing = m.group(1), m.group(2)
            if LOCAL.search(ref) or ref in local_ids:
                return m.group(0)
            want = digs.get(ref)
            if not want:
                drift.append(f"{f.name}: cannot resolve {ref} (not pulled)")
                return m.group(0)
            pinned = f"{ref}@{want}"
            if existing != f"@{want}":
                drift.append(f"{f.name}: {ref} digest drift -> {want[:19]}…")
            return pinned

        # Only touch lines that actually declare an image: `image:` keys,
        # `_IMAGE=` env assignments and ${*_IMAGE:-...} interpolations —
        # volume mounts like `src:/path:ro` mimic repo:tag otherwise.
        out_lines = []
        for line in text.splitlines(keepends=True):
            if ("image:" in line) or ("_IMAGE" in line):
                line = REF.sub(_pin, line)
            out_lines.append(line)
        text = "".join(out_lines)
        if text != original and not args.check:
            f.write_text(text, encoding="utf-8")

    if drift:
        print("\n".join(sorted(set(drift))))
        return 1
    print("all external image references pinned to current digests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
