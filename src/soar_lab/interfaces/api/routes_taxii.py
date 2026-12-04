"""INT-01/T1.7: TAXII-lite routes over the STIX 2.1 export.

Mounted under ``/api/v1/taxii2`` so the nginx ``/api/v1/`` passthrough
reaches them unmodified. All endpoints require API auth (TAXII servers
are authenticated services); the TAXII media type is reported on the
objects envelope so clients can negotiate it.

Scope boundary — TAXII-*lite*, not a full server: one static read-only
collection (``lab-alerts``) plus one writable collection (``lab-intel``,
T1.7) with add-objects + status resources backed by Redis. No object
versioning. See ``docs/adr/0011-taxii-lite-scope.md``.
"""

from __future__ import annotations

from typing import Any

from fastapi import Body, Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse

from soar_lab.application.use_cases.stix_export import StixExportUseCase
from soar_lab.application.use_cases.taxii_server import TaxiiLiteServer
from soar_lab.config.logging import get_logger

from .auth import require_api_auth

__all__ = ["register_taxii_routes"]

logger = get_logger(__name__)

_AUTH = Depends(require_api_auth)
_BASE = "/api/v1/taxii2"
_TAXII_MEDIA = "application/taxii+json;version=2.1"


def _server(app_instance: FastAPI) -> TaxiiLiteServer:
    repository = getattr(app_instance.state, "alert_repository", None)
    if repository is None or not hasattr(repository, "get_alerts"):
        raise HTTPException(status_code=503, detail="Alert repository unavailable")
    return TaxiiLiteServer(
        StixExportUseCase(alerts_provider=repository.get_alerts),
        write_store=getattr(app_instance.state, "taxii_object_store", None),
    )


def register_taxii_routes(app_instance: FastAPI) -> None:
    """Register the TAXII-lite surface (INT-01)."""

    @app_instance.get(
        _BASE + "/",
        dependencies=[_AUTH],
        tags=["taxii"],
        summary="TAXII-lite discovery",
    )
    async def taxii_discovery() -> dict[str, Any]:
        return _server(app_instance).discovery()

    @app_instance.get(
        _BASE + "/api/",
        dependencies=[_AUTH],
        tags=["taxii"],
        summary="TAXII-lite API root",
    )
    async def taxii_api_root() -> dict[str, Any]:
        return _server(app_instance).api_root()

    @app_instance.get(
        _BASE + "/api/collections/",
        dependencies=[_AUTH],
        tags=["taxii"],
        summary="List TAXII collections",
    )
    async def taxii_collections() -> dict[str, Any]:
        return _server(app_instance).collections()

    @app_instance.get(
        _BASE + "/api/collections/{collection_id}/",
        dependencies=[_AUTH],
        tags=["taxii"],
        summary="Collection metadata",
    )
    async def taxii_collection(collection_id: str) -> dict[str, Any]:
        meta = _server(app_instance).collection(collection_id)
        if meta is None:
            raise HTTPException(status_code=404, detail="Collection not found")
        return meta

    @app_instance.get(
        _BASE + "/api/collections/{collection_id}/objects/",
        dependencies=[_AUTH],
        tags=["taxii"],
        summary="STIX objects envelope (TAXII media type)",
    )
    async def taxii_objects(
        collection_id: str,
        limit: int = 1000,
        match_type: str | None = None,
        next: str | None = None,
        added_after: str | None = None,
    ) -> Any:
        # T1.4: spec pagination params — ``next`` is the opaque cursor
        # returned by the previous envelope, ``added_after`` the
        # match[added_after] timestamp filter.
        try:
            envelope = _server(app_instance).objects(
                collection_id,
                limit=limit,
                match_type=match_type,
                next_token=next,
                added_after=added_after,
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.exception("Error building TAXII objects envelope")
            raise HTTPException(status_code=500, detail="Failed to build objects") from e
        if envelope is None:
            raise HTTPException(status_code=404, detail="Collection not found")
        return JSONResponse(envelope, media_type=_TAXII_MEDIA)

    @app_instance.get(
        _BASE + "/api/collections/{collection_id}/manifest/",
        dependencies=[_AUTH],
        tags=["taxii"],
        summary="Object manifest (TAXII media type)",
    )
    async def taxii_manifest(collection_id: str, limit: int = 1000) -> Any:
        envelope = _server(app_instance).manifest(collection_id, limit=limit)
        if envelope is None:
            raise HTTPException(status_code=404, detail="Collection not found")
        return JSONResponse(envelope, media_type=_TAXII_MEDIA)

    # ------------------------------------------------------------------
    # T1.7 — write path + status resource (lab-intel collection)
    # ------------------------------------------------------------------

    @app_instance.post(
        _BASE + "/api/collections/{collection_id}/objects/",
        dependencies=[_AUTH],
        tags=["taxii"],
        summary="Add STIX objects (T1.7)",
    )
    async def taxii_add_objects(
        collection_id: str,
        envelope: dict[str, Any] = Body(...),
    ) -> Any:
        try:
            status = _server(app_instance).add_objects(collection_id, envelope)
        except PermissionError as e:
            # Spec: POST to a read-only collection → 403.
            raise HTTPException(status_code=403, detail="Collection is read-only") from e
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        if status is None:
            raise HTTPException(status_code=404, detail="Collection not found or not writable")
        logger.info(
            "TAXII add-objects",
            extra={
                "collection_id": collection_id,
                "status_id": status.get("id"),
                "success_count": status.get("success_count"),
                "failure_count": status.get("failure_count"),
            },
        )
        return JSONResponse(status, media_type=_TAXII_MEDIA)

    @app_instance.get(
        _BASE + "/api/status/{status_id}/",
        dependencies=[_AUTH],
        tags=["taxii"],
        summary="Add-objects status resource (T1.7)",
    )
    async def taxii_status(status_id: str) -> Any:
        status = _server(app_instance).status(status_id)
        if status is None:
            raise HTTPException(status_code=404, detail="Status not found")
        return JSONResponse(status, media_type=_TAXII_MEDIA)
