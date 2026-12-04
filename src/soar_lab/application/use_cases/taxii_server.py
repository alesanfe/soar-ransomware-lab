"""TAXII-lite read-only server surface (INT-01).

Exposes the lab's STIX 2.1 bundle through a minimal TAXII 2.1-shaped
API so real TAXII clients (and MISP's TAXII pull) can discover and
fetch the lab's indicators:

- ``GET <root>/``                    — server discovery
- ``GET <root>/api/``               — API root information
- ``GET <root>/api/collections/``   — collection list
- ``GET <root>/api/collections/{id}/``         — collection metadata
- ``GET <root>/api/collections/{id}/objects/`` — STIX objects envelope
- ``GET <root>/api/collections/{id}/manifest/``— object manifest

This is deliberately **not** a full TAXII 2.x server: a single
read-only collection is backed by :class:`StixExportUseCase`, there is
no object-level version history, and pagination is envelope paging
with an opaque ``next`` cursor. T1.7 adds one *writable* collection
(``lab-intel``) backed by Redis with add-objects + status resources;
the read corpus stays read-only by design (ADR-0011).
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any

from soar_lab.domain.ports.infrastructure import TaxiiObjectStore

from .stix_export import STIX_NS, StixExportUseCase

__all__ = ["TaxiiLiteServer", "ALERTS_COLLECTION_ID", "WRITABLE_COLLECTION_ID"]

ALERTS_COLLECTION_ID = str(uuid.uuid5(STIX_NS, "taxii-collection:lab-alerts"))
WRITABLE_COLLECTION_ID = str(uuid.uuid5(STIX_NS, "taxii-collection:lab-intel"))

_TAXII_VERSION = "taxii-2.1"
_MEDIA_TYPE = "application/taxii+json;version=2.1"
_STIX_MEDIA_TYPE = "application/stix+json;version=2.1"


class TaxiiLiteServer:
    """Minimal TAXII 2.1-shaped surface over the STIX bundle.

    ``write_store`` is a ``TaxiiObjectStore`` port (Redis adapter in
    production — the key layout lives there). When absent the writable
    collection is simply not advertised — discovery stays honest about
    what the server can do.
    """

    STATUS_TTL_S = 86_400  # 24h retention for status resources (policy)

    def __init__(
        self,
        stix: StixExportUseCase,
        base_url: str = "/api/v1/taxii2",
        write_store: TaxiiObjectStore | None = None,
    ) -> None:
        if stix is None:
            raise ValueError("stix use case is required for TaxiiLiteServer")
        self._stix = stix
        self._base = base_url.rstrip("/")
        self._store = write_store

    # ------------------------------------------------------------------
    # Discovery / API root
    # ------------------------------------------------------------------

    def discovery(self) -> dict[str, Any]:
        """TAXII 2.1 ``GET /taxii2/`` discovery response."""
        return {
            "title": "SOAR Lab TAXII-lite",
            "description": (
                "Read-only TAXII-lite surface exposing the lab's STIX 2.1 "
                "IoC bundle. Not a full TAXII 2.x server — single static "
                "collection, no manifest/status resources."
            ),
            "default": f"{self._base}/api/",
            "api_roots": [f"{self._base}/api/"],
        }

    def api_root(self) -> dict[str, Any]:
        """TAXII 2.1 API root resource."""
        return {
            "title": "SOAR Lab IoCs",
            "description": "Lab alert IoCs (SHA-256, IPv4, domain) as STIX indicators.",
            "versions": [_TAXII_VERSION],
            "max_content_length": 10_485_760,
        }

    # ------------------------------------------------------------------
    # Collections
    # ------------------------------------------------------------------

    def collections(self) -> dict[str, Any]:
        cols = [self._collection_meta()]
        if self._store is not None:
            cols.append(self._writable_meta())
        return {"collections": cols}

    def collection(self, collection_id: str) -> dict[str, Any] | None:
        if collection_id == ALERTS_COLLECTION_ID:
            return self._collection_meta()
        if collection_id == WRITABLE_COLLECTION_ID and self._store is not None:
            return self._writable_meta()
        return None

    def objects(
        self,
        collection_id: str,
        *,
        limit: int = 1000,
        match_type: str | None = None,
        next_token: str | None = None,
        added_after: str | None = None,
    ) -> dict[str, Any] | None:
        """Return the STIX objects envelope for the collection.

        ``None`` when the collection does not exist. T1.4: real TAXII
        envelope pagination — ``next`` is an opaque cursor (offset
        encoding) honoured verbatim on the follow-up request, and
        ``added_after`` filters by STIX ``created`` timestamp per the
        2.1 spec's match[added_after] parameter.
        """
        bounded = max(1, min(limit, 10_000))
        offset = self._page_offset(next_token)
        objects = self._collection_objects(collection_id, bounded + offset + 1)
        if objects is None:
            return None
        objects = self._filter_objects(objects, match_type, added_after)
        page = objects[offset : offset + bounded]
        more = len(objects) > offset + len(page)
        envelope: dict[str, Any] = {"more": more, "objects": page}
        if more:
            envelope["next"] = str(offset + len(page))
        return envelope

    @staticmethod
    def _page_offset(next_token: str | None) -> int:
        if not next_token:
            return 0
        try:
            return max(0, int(next_token))
        except (TypeError, ValueError):
            return 0

    def _collection_objects(
        self, collection_id: str, fetch_size: int
    ) -> list[dict[str, Any]] | None:
        if collection_id == WRITABLE_COLLECTION_ID:
            return self._stored_objects() if self._store is not None else None
        if collection_id == ALERTS_COLLECTION_ID:
            # The bundle must cover offset+page plus one probe object —
            # without it ``more`` can never be true: a corpus truncated
            # exactly to the window is indistinguishable from the last
            # page (observed 2026-11-17: T1.4 paging was dead code).
            bundle = self._stix.build_bundle(limit=fetch_size)
            return list(bundle.get("objects") or [])
        return None

    @staticmethod
    def _filter_objects(
        objects: list[dict[str, Any]],
        match_type: str | None,
        added_after: str | None,
    ) -> list[dict[str, Any]]:
        if match_type:
            objects = [o for o in objects if o.get("type") == match_type]
        if added_after:
            objects = [
                o for o in objects
                if str(o.get("created") or o.get("date_added") or "") >= added_after
            ]
        return objects

    def manifest(
        self,
        collection_id: str,
        *,
        limit: int = 1000,
    ) -> dict[str, Any] | None:
        """TAXII 2.1 manifest resource — one entry per object.

        Each entry carries ``id``, ``date_added`` (mapped from the STIX
        ``created`` timestamp), ``version`` and ``media_type``, matching
        the manifest record shape the spec defines.
        """
        bounded = max(1, min(limit, 10_000))
        if collection_id == WRITABLE_COLLECTION_ID:
            if self._store is None:
                return None
            objects = self._stored_objects()[:bounded]
        elif collection_id == ALERTS_COLLECTION_ID:
            bundle = self._stix.build_bundle(limit=bounded)
            objects = list(bundle.get("objects") or [])
        else:
            return None
        entries = [
            {
                "id": o.get("id"),
                "date_added": o.get("created") or o.get("modified"),
                "version": o.get("modified") or o.get("created"),
                "media_type": _STIX_MEDIA_TYPE,
            }
            for o in objects
            if isinstance(o, dict) and o.get("id")
        ]
        return {"more": False, "objects": entries}

    # ------------------------------------------------------------------

    def _collection_meta(self) -> dict[str, Any]:
        return {
            "id": ALERTS_COLLECTION_ID,
            "title": "lab-alerts",
            "description": "Indicators and groupings derived from lab alerts.",
            "can_read": True,
            "can_write": False,
            "media_types": [_MEDIA_TYPE],
        }

    def _writable_meta(self) -> dict[str, Any]:
        return {
            "id": WRITABLE_COLLECTION_ID,
            "title": "lab-intel",
            "description": "Operator-submitted STIX objects (writable corpus).",
            "can_read": True,
            "can_write": True,
            "media_types": [_MEDIA_TYPE],
        }

    def _stored_objects(self) -> list[dict[str, Any]]:
        """All objects POSTed to the writable collection, in add order."""
        try:
            raw = self._store.list_objects(WRITABLE_COLLECTION_ID)
        except Exception:  # noqa: BLE001 — store outage must not 500 the read path
            return []
        out: list[dict[str, Any]] = []
        for item in raw:
            try:
                obj = json.loads(item)
            except (TypeError, ValueError):
                continue
            if isinstance(obj, dict):
                out.append(obj)
        return out

    # ------------------------------------------------------------------
    # T1.7 — write path (lab-intel collection)
    # ------------------------------------------------------------------

    def add_objects(self, collection_id: str, envelope: dict[str, Any]) -> dict[str, Any] | None:
        """Add STIX objects to the writable collection (TAXII 2.1 POST).

        Returns the ``status`` resource the spec defines (with
        ``status="complete"`` — this is a synchronous store), or ``None``
        when the collection is absent or not writable. Per the spec a
        POST to a read-only collection must be rejected, which the
        route translates to 403.
        """
        if collection_id == ALERTS_COLLECTION_ID:
            raise PermissionError("collection is read-only")
        if collection_id != WRITABLE_COLLECTION_ID or self._store is None:
            return None
        if not isinstance(envelope, dict) or not isinstance(envelope.get("objects"), list):
            raise ValueError("envelope must be an object with an 'objects' array")

        successes: list[str] = []
        failures: list[dict[str, Any]] = []
        for idx, obj in enumerate(envelope["objects"]):
            if (
                isinstance(obj, dict)
                and isinstance(obj.get("id"), str)
                and isinstance(obj.get("type"), str)
                and obj["id"].startswith(f"{obj['type']}--")
            ):
                self._store.append_object(
                    collection_id,
                    json.dumps(obj, separators=(",", ":"), sort_keys=True),
                )
                successes.append(obj["id"])
            else:
                failures.append(
                    {
                        "id": obj.get("id") if isinstance(obj, dict) else None,
                        "message": "not a valid STIX object (needs type + id '<type>--<uuid>')",
                        "object_index": idx,
                    }
                )

        status_id = str(uuid.uuid4())
        now_ms = int(time.time() * 1000)
        status = {
            "id": status_id,
            "status": "complete",
            "request_timestamp": time.strftime(
                "%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(now_ms / 1000)
            ),
            "total_count": len(successes) + len(failures),
            "success_count": len(successes),
            "failure_count": len(failures),
            "pending_count": 0,
            "successes": successes,
            "failures": failures,
        }
        self._store.set_status(
            status_id,
            json.dumps(status, separators=(",", ":")),
            self.STATUS_TTL_S,
        )
        return status

    def status(self, status_id: str) -> dict[str, Any] | None:
        """TAXII 2.1 status resource for a prior add-objects request."""
        if self._store is None:
            return None
        try:
            raw = self._store.get_status(status_id)
        except Exception:  # noqa: BLE001
            return None
        if raw is None:
            return None
        try:
            data = json.loads(raw)
        except (TypeError, ValueError):
            return None
        return data if isinstance(data, dict) else None
