"""Fine-grained permission catalog and role matrix (RBAC-MATRIX-001).

The legacy ``auth.models.Permission`` enum has 7 entries — enough for a
login page, not for an auditable console. This module provides a
generated catalog of ``resource:action`` permissions (>100), the default
role→permission matrix, and environment-scoped temporary grants.

Pure data + pure functions: the AuthService consults the matrix here so
the catalog is unit-testable without a service instance.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

__all__ = [
    "FinePermission",
    "ROLE_MATRIX",
    "EnvironmentGrant",
    "effective_permissions",
    "permission_matrix_report",
]

# Resources mirroring the real API surface. Keep in sync with routes_*.
_RESOURCES = (
    "alerts", "cases", "decisions", "queue", "dlq", "jobs", "tests",
    "services", "backups", "audit", "telemetry", "config", "users",
    "grants", "iocs", "campaigns", "playbooks", "metrics", "logs",
    "webhooks", "integrations", "reports", "search", "timeline",
    "aggregations", "export",
)
_ACTIONS = ("read", "list", "create", "update", "delete", "execute")


def _build_permissions() -> dict[str, str]:
    members: dict[str, str] = {}  # pragma: no mutate
    for res in _RESOURCES:
        for act in _ACTIONS:
            name = f"{res.upper()}_{act.upper()}"  # pragma: no mutate
            members[name] = f"{res}:{act}"
    return members


FinePermission = Enum(  # type: ignore[misc]
    "FinePermission", _build_permissions(), module=__name__
)

# Role→catalog matrix. Roles are hierarchical for writes but reads are
# explicitly granted — least privilege, not implied inheritance.
_READ_ALL = {p for p in FinePermission if p.value.endswith((":read", ":list"))}

_ROLE_WRITES: dict[str, set[FinePermission]] = {
    "operator": {
        FinePermission.ALERTS_CREATE,
        FinePermission.QUEUE_READ,
        FinePermission.QUEUE_EXECUTE,
        FinePermission.DLQ_READ,
        FinePermission.DLQ_EXECUTE,
        FinePermission.DLQ_UPDATE,
        FinePermission.JOBS_EXECUTE,
        FinePermission.SERVICES_READ,
        FinePermission.METRICS_READ,
        FinePermission.TELEMETRY_CREATE,
        FinePermission.SEARCH_EXECUTE,
        FinePermission.TIMELINE_READ,
        FinePermission.AGGREGATIONS_READ,
        FinePermission.EXPORT_EXECUTE,
    },
    "analyst": {
        FinePermission.ALERTS_READ,
        FinePermission.ALERTS_CREATE,
        FinePermission.CASES_READ,
        FinePermission.CASES_CREATE,
        FinePermission.CASES_UPDATE,
        FinePermission.DECISIONS_READ,
        FinePermission.IOCS_READ,
        FinePermission.IOCS_CREATE,
        FinePermission.SEARCH_EXECUTE,
        FinePermission.TELEMETRY_CREATE,
    },
    "viewer": _READ_ALL
    | {FinePermission.TELEMETRY_CREATE, FinePermission.SEARCH_EXECUTE},
    "readonly": _READ_ALL
    | {FinePermission.TELEMETRY_CREATE, FinePermission.SEARCH_EXECUTE},
}

ROLE_MATRIX: dict[str, frozenset[FinePermission]] = {
    "admin": frozenset(FinePermission),  # full catalog
    **{r: frozenset(v) for r, v in _ROLE_WRITES.items()},
}


@dataclass(frozen=True)
class EnvironmentGrant:
    """Temporary, environment-scoped permission grant (RBAC-ENV-001).

    A grant only authorizes when the *deployment environment* it was
    issued for matches the running one — a "prod-debug" grant minted for
    ``prod`` silently does nothing in ``staging``.
    """

    permission: FinePermission
    environment: str
    expires_at: float
    granted_by: str = ""

    def active(self, environment: str, now: float) -> bool:
        return self.environment == environment and self.expires_at > now


def effective_permissions(
    role: str,
    grants: list[EnvironmentGrant],
    environment: str,
    now: float,
) -> frozenset[FinePermission]:
    """Resolve the role matrix + live, environment-matching grants."""
    base = set(ROLE_MATRIX.get(role, frozenset()))
    for g in grants:
        if g.active(environment, now):
            base.add(g.permission)
    return frozenset(base)


def permission_matrix_report() -> dict[str, object]:
    """Serialize the catalog + matrix for the /permissions-matrix endpoint."""
    return {
        "catalog_size": len(FinePermission),
        "resources": sorted({p.value.split(":")[0] for p in FinePermission}),
        "roles": {
            role: sorted(p.value for p in sorted(perms, key=lambda p: p.value))
            for role, perms in ROLE_MATRIX.items()
        },
    }

