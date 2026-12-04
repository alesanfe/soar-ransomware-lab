#!/usr/bin/env python3
"""
fetch_gminst4ll_samples.py - Stage the GMinst4ll forensic samples locally.

TC-33-01 verifies the SHA256 of every real malware sample listed in
tests/e2e/fixtures/gminst4ll_iocs.json.  The lab stack is air-gapped by
design (publish_net has IP masquerade disabled), so the samples cannot be
downloaded from inside the containers.  This script runs on the HOST
(which has internet access) and mirrors the samples into
runtime/test-fixtures/gminst4ll/malware_samples/, bind-mounted read-only
into soar_api.  The test then serves that directory over loopback HTTP and
performs the exact same download -> stream -> sha256 -> delete flow.

Idempotent: files whose sha256 already matches are kept; mismatches and
missing files are (re)downloaded to a .part file and atomically renamed
after hash verification.  Exits non-zero if any sample cannot be fetched
or fails verification — never leaves a corrupt file in place.

Usage:
  python scripts/setup/fetch_gminst4ll_samples.py            # stage/verify
  python scripts/setup/fetch_gminst4ll_samples.py --check    # verify only
  python scripts/setup/fetch_gminst4ll_samples.py --dest /dst --fixture /src/tests/e2e/fixtures/gminst4ll_iocs.json

The samples are REAL malware — on Windows hosts with Defender real-time
protection they are quarantined on sight.  ``make fetch-gminst4ll-samples``
therefore runs this script inside a throwaway container on the ``bridge``
network (which has egress) writing into the ``soar_gminst4ll_samples``
named volume — invisible to host AV and free of 9p bind-mount staleness.
"""

import argparse
import hashlib
import json
import logging
import sys
import urllib.parse
from pathlib import Path

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("fetch_gminst4ll")

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_FIXTURE = REPO_ROOT / "tests" / "e2e" / "fixtures" / "gminst4ll_iocs.json"
DEFAULT_MIRROR = REPO_ROOT / "runtime" / "test-fixtures" / "gminst4ll" / "malware_samples"
CHUNK = 1024 * 1024
MAX_ATTEMPTS = 3


def _sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            h.update(chunk)
    return h.hexdigest()


def _download(url: str, dest: Path, expected_sha256: str) -> None:
    """Stream url -> dest.part, verify sha256, then rename to dest."""
    part = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            h = hashlib.sha256()
            total = 0
            with requests.get(url, stream=True, timeout=(15, 300)) as r:
                r.raise_for_status()
                with part.open("wb") as f:
                    for chunk in r.iter_content(chunk_size=CHUNK):
                        if chunk:
                            f.write(chunk)
                            h.update(chunk)
                            total += len(chunk)
            actual = h.hexdigest()
            if actual != expected_sha256:
                raise ValueError(
                    f"sha256 mismatch for {dest.name}: got {actual}, expected {expected_sha256}"
                )
            part.replace(dest)
            log.info("  OK %s (%d bytes, sha256 verified)", dest.name, total)
            return
        except Exception as exc:  # noqa: BLE001 - retry then report
            part.unlink(missing_ok=True)
            log.warning("  attempt %d/%d failed for %s: %s", attempt, MAX_ATTEMPTS, url, exc)
            if attempt == MAX_ATTEMPTS:
                raise


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="verify staged files only, no downloads")
    ap.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE, help="manifest path")
    ap.add_argument("--dest", type=Path, default=DEFAULT_MIRROR, help="mirror root to populate")
    args = ap.parse_args()

    fixture = args.fixture
    mirror_root = args.dest
    if not fixture.exists():
        log.error("fixture manifest missing: %s", fixture)
        return 1
    manifest = json.loads(fixture.read_text(encoding="utf-8"))
    samples = manifest.get("downloadable_samples", [])
    base_url = manifest.get("_meta", {}).get("download_base_url", "").rstrip("/")
    if not samples or not base_url:
        log.error("manifest lacks downloadable_samples or download_base_url")
        return 1

    mirror_root.mkdir(parents=True, exist_ok=True)
    failures = 0
    for sample in samples:
        name = sample["name"]
        expected = sample["sha256"].lower()
        subfolder = sample["subfolder"]
        url_name = sample.get("url_encoded", urllib.parse.quote(name))
        dest = mirror_root / subfolder / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        url = f"{base_url}/{subfolder}/{url_name}"

        if dest.exists() and _sha256_of(dest) == expected:
            log.info("cached %s/%s", subfolder, name)
            continue
        if args.check:
            log.error("missing or corrupt: %s/%s", subfolder, name)
            failures += 1
            continue
        log.info("fetching %s", url)
        try:
            _download(url, dest, expected)
        except Exception as exc:  # noqa: BLE001 - collect all failures
            log.error("FAILED %s/%s: %s", subfolder, name, exc)
            failures += 1

    if failures:
        log.error("%d sample(s) could not be staged", failures)
        return 1
    log.info("all %d samples staged under %s", len(samples), mirror_root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
