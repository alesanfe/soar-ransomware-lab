"""STIX 2.1 bundle construction — domain rules for CTI export (F6).

Pure domain logic (HEX-F1): knows which alert fields carry IoCs
(hashes, IP addresses, domains, URLs, file paths), how to map them to
STIX patterns, and how to assemble a spec-2.1 bundle with deterministic
uuid5 identifiers. Knows nothing about repositories or HTTP — the
application use case provides the alert corpus and the timestamp.

IoC extraction validates values strictly: hashes are typed by hex
length (SHA-256/SHA-1/MD5), addresses by ``ipaddress`` (so ``999.x`` or
``01.2.3.4`` never leak into a pattern), and every emitted pattern is
checked against the official OASIS ``stix2patterns`` grammar validator —
a malformed pattern is skipped and logged instead of poisoning the
bundle.

IDs are deterministic (uuid5 on alert_id + ioc) so re-exporting the
same corpus yields a diff-stable bundle — same convention as
``scripts/quality/export_attack_stix.py``.
"""

from __future__ import annotations

import ipaddress
import logging
import re
import uuid
from collections.abc import Iterable
from functools import lru_cache
from typing import Any

from stix2patterns.validator import validate as _stix_validate

__all__ = [
    "STIX_NS",
    "STIX_SPEC_VERSION",
    "build_bundle",
    "iter_iocs",
]

logger = logging.getLogger(__name__)

STIX_NS = uuid.UUID("00abedb4-aa42-466c-9c01-23307a531342")
STIX_SPEC_VERSION = "2.1"

_HEX_RE = re.compile(r"^[0-9a-fA-F]+$")
_DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-zA-Z0-9-]{1,63}\.)+[a-zA-Z]{2,63}$")

# Hex-length → STIX file hash property name.
_HASH_BY_LEN = {64: "SHA-256", 40: "SHA-1", 32: "MD5"}

_IDENTITY_NAME = "SOAR Ransomware Lab"

# TLP:CLEAR marking-definition — the canonical marking id from the
# STIX 2.1 spec; the lab feed is shareable without restrictions.
_TLP_CLEAR_ID = "marking-definition--613f2e26-407d-48c7-9eca-b8e91df99dc9"


def _sid(stix_type: str, key: str) -> str:
    return f"{stix_type}--{uuid.uuid5(STIX_NS, f'{stix_type}:{key}')}"


def _esc(value: str) -> str:
    """Escape a string for interpolation inside a STIX pattern literal."""
    return value.replace("\\", "\\\\").replace("'", "\\'")


@lru_cache(maxsize=4096)
def _pattern_is_valid(pattern: str) -> bool:
    """Grammar-check a STIX pattern via the official OASIS validator."""
    try:
        return bool(_stix_validate(pattern))
    except Exception:  # noqa: BLE001 — validator internals raise broad types
        return False


def _emit(pattern: str, label: str) -> Iterable[tuple[str, str]]:
    """Yield ``(pattern, label)`` only when the pattern is spec-valid."""
    if _pattern_is_valid(pattern):
        yield pattern, label
    else:
        logger.warning("dropping invalid STIX pattern: %r", pattern)


def _iter_ip(value: str) -> Iterable[tuple[str, str]]:
    """Map one IP literal to its typed STIX pattern (v4 and v6)."""
    try:
        addr = ipaddress.ip_address(value.strip())
    except ValueError:
        return
    sco = "ipv4-addr" if addr.version == 4 else "ipv6-addr"
    yield from _emit(f"[{sco}:value = '{addr}']", f"{sco.split('-')[0]}:{addr}")


def _iter_hashes(src: dict[str, Any]) -> Iterable[tuple[str, str]]:
    for field in ("hash", "sha256", "file_hash", "md5", "sha1"):
        value = src.get(field)
        if not (isinstance(value, str) and _HEX_RE.match(value)):
            continue
        algo = _HASH_BY_LEN.get(len(value))
        if algo:
            yield from _emit(
                f"[file:hashes.'{algo}' = '{value.lower()}']",
                f"{algo.lower()}:{value[:12]}",
            )


def _iter_ips(src: dict[str, Any]) -> Iterable[tuple[str, str]]:
    for field in ("source_ip", "src_ip", "ip", "dest_ip", "c2_ip", "ipv6"):
        value = src.get(field)
        if isinstance(value, str):
            yield from _iter_ip(value)
    for field in ("c2_ips", "ips"):
        value = src.get(field)
        if isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    yield from _iter_ip(item)


def _iter_domains(src: dict[str, Any]) -> Iterable[tuple[str, str]]:
    for field in ("domain", "c2_domain", "hostname_domain"):
        value = src.get(field)
        if isinstance(value, str) and _DOMAIN_RE.match(value):
            yield from _emit(
                f"[domain-name:value = '{value.lower()}']", f"domain:{value}"
            )


def _iter_urls(src: dict[str, Any]) -> Iterable[tuple[str, str]]:
    for field in ("url", "c2_url"):
        value = src.get(field)
        if isinstance(value, str) and "://" in value:
            yield from _emit(f"[url:value = '{_esc(value)}']", f"url:{value[:40]}")


def _iter_paths(src: dict[str, Any]) -> Iterable[tuple[str, str]]:
    for field in ("file_path", "dropped_path"):
        value = src.get(field)
        if not isinstance(value, str) or not value.strip():
            continue
        parts = re.split(r"[\\/]", value.strip())
        name = parts[-1]
        if not name:
            continue
        yield from _emit(f"[file:name = '{_esc(name)}']", f"file:{name}")
        directory = value.strip()[: -len(name)].rstrip("\\/")
        if directory:
            yield from _emit(
                f"[directory:path = '{_esc(directory)}']", f"dir:{directory[:40]}"
            )


def iter_iocs(alert: dict[str, Any]) -> Iterable[tuple[str, str]]:
    """Yield ``(pattern_value, display_value)`` IoC pairs from an alert.

    Searches the alert root and its nested ``data`` payload for the
    IoC field names the simulator and ingested alerts use. Values are
    validated before a pattern is emitted — a malformed literal never
    reaches the bundle.
    """
    sources = [alert]
    data = alert.get("data")
    if isinstance(data, dict):
        sources.append(data)

    for src in sources:
        yield from _iter_hashes(src)
        yield from _iter_ips(src)
        yield from _iter_domains(src)
        yield from _iter_urls(src)
        yield from _iter_paths(src)

def _identity(created: str) -> dict[str, Any]:
    return {
        "type": "identity",
        "spec_version": STIX_SPEC_VERSION,
        "id": _sid("identity", _IDENTITY_NAME),
        "created": created,
        "modified": created,
        "name": _IDENTITY_NAME,
        "identity_class": "system",
    }


def build_bundle(alerts: Iterable[dict[str, Any]], created: str) -> dict[str, Any]:
    """Assemble the STIX 2.1 bundle for an alert corpus.

    One ``indicator`` per IoC found in each alert, one ``grouping`` per
    alert referencing its indicators, plus the lab ``identity`` and the
    TLP:CLEAR ``marking-definition``.

    Args:
        alerts: Already-bounded alert corpus (the caller applies the
            export limit).
        created: RFC 3339 timestamp used for every object's
            ``created``/``modified`` so the bundle is internally
            consistent.
    """
    objects: list[dict[str, Any]] = [
        _identity(created),
        {
            "type": "marking-definition",
            "spec_version": STIX_SPEC_VERSION,
            "id": _TLP_CLEAR_ID,
            "created": created,
            "definition_type": "tlp",
            "name": "TLP:CLEAR",
            "definition": {"tlp": "clear"},
        },
    ]
    marking_ref = objects[1]["id"]
    seen_ids: set[str] = set()

    for alert in alerts:
        if not isinstance(alert, dict):
            continue
        alert_id = str(alert.get("alert_id") or f"alert-{len(objects)}")
        indicator_refs: list[str] = []
        for pattern, label in iter_iocs(alert):
            iid = _sid("indicator", f"{alert_id}:{pattern}")
            if iid not in seen_ids:
                seen_ids.add(iid)
                objects.append(
                    {
                        "type": "indicator",
                        "spec_version": STIX_SPEC_VERSION,
                        "id": iid,
                        "created": created,
                        "modified": created,
                        "name": f"{label} ({alert_id})",
                        "description": f"IoC observed in lab alert {alert_id}",
                        "pattern": pattern,
                        "pattern_type": "stix",
                        "valid_from": created,
                        "created_by_ref": objects[0]["id"],
                        # Confidence 80: lab-verified IoC (generated or
                        # ingested), not a third-party asserted sighting.
                        "confidence": 80,
                        "object_marking_refs": [marking_ref],
                    }
                )
            indicator_refs.append(iid)
        if not indicator_refs:
            continue
        objects.append(
            {
                "type": "grouping",
                "spec_version": STIX_SPEC_VERSION,
                "id": _sid("grouping", alert_id),
                "created": created,
                "modified": created,
                "name": f"Lab incident {alert_id}",
                "context": "suspicious-activity",
                "object_refs": indicator_refs,
                "created_by_ref": objects[0]["id"],
                "object_marking_refs": [marking_ref],
            }
        )

    return {
        "type": "bundle",
        "id": _sid("bundle", f"ioc-export:{len(objects)}"),
        "objects": objects,
    }
