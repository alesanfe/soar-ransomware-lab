"""STIX 2.1 bundle export use case (F6).

Converts the stored alert corpus into a STIX 2.1 bundle consumable by
any CTI tooling (MISP import, TAXII clients, threat-intel platforms):
one ``indicator`` per IoC found in the alert (SHA-256, IPv4, domain),
one ``grouping`` per alert referencing its indicators, plus the lab
``identity`` as producer.

IDs are deterministic (uuid5 on alert_id + ioc) so re-exporting the
same corpus yields a diff-stable bundle — same convention as
``scripts/quality/export_attack_stix.py``.

The bundle is exposed two ways: ``/api/v1/stix/bundle`` (raw export)
and the TAXII-lite read-only surface under ``/api/v1/taxii2/``
(discovery/collections/objects — see ``taxii_server.py`` and ADR-0011).
A full TAXII 2.x server (manifest, status, versioning, pagination)
remains out of lab scope by decision.

HEX-F1: IoC extraction and bundle assembly are domain rules — they live
in ``soar_lab.domain.services.stix_export``. This use case owns the
boundary: pulling the corpus from the injected provider, applying the
export limit and resolving the timestamp.
"""

from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from typing import Any

from soar_lab.domain.services.stix_export import (
    STIX_NS,
    STIX_SPEC_VERSION,
)
from soar_lab.domain.services.stix_export import (
    build_bundle as _build_bundle,
)

__all__ = ["STIX_NS", "STIX_SPEC_VERSION", "StixExportUseCase"]


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")


class StixExportUseCase:
    """Build a STIX 2.1 bundle from the stored alert corpus."""

    def __init__(self, alerts_provider: Callable[[], Iterable[dict[str, Any]]]) -> None:
        """Create the use case; ``alerts_provider`` returns alert dicts."""
        if alerts_provider is None:
            raise ValueError("alerts_provider is required for StixExportUseCase")
        self._alerts_provider = alerts_provider

    def build_bundle(self, limit: int = 1000) -> dict[str, Any]:
        """Export up to ``limit`` most recent alerts as a STIX bundle."""
        alerts = list(self._alerts_provider() or [])[: max(0, limit)]
        return _build_bundle(alerts, _now())
