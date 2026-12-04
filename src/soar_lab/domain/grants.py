"""Domain: temporary permission grants (SEC-002/RBAC-ENV-001).

``PermissionGrant`` was an anemic record in the auth use case — the
expiry pruning and environment scoping lived inline in
``has_permission``. HEX-F1: the rules belong to the entity — a grant
knows whether it is live and whether its environment scope covers a
deployment; use cases orchestrate, entities decide.

The domain deliberately does not own the ``Permission`` enum (it lives
in ``auth.models``, outside the domain ring) — permission matching
stays with the caller; expiry and environment scoping are the
domain rules captured here.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Iterable

__all__ = ["PermissionGrant", "live_grants"]


@dataclass
class PermissionGrant:
    """Time-boxed, optionally environment-scoped grant.

    ``environment=None`` authorizes in any deployment; a set value only
    authorizes where it was issued — a "prod" grant is inert in
    "staging".
    """

    permission: Any
    granted_at: float
    expires_at: float
    granted_by: str = ""
    environment: str | None = None

    def is_live(self, now: float | None = None) -> bool:
        """True while the grant has not expired."""
        return self.expires_at > (time.time() if now is None else now)

    def covers_environment(self, environment: str | None) -> bool:
        """True when the grant's scope covers ``environment`` —
        ``None`` grants are universal; scoped grants demand an exact
        match."""
        return self.environment is None or self.environment == environment


def live_grants(
    grants: Iterable[PermissionGrant], now: float | None = None
) -> list[PermissionGrant]:
    """Return only the non-expired grants — the pruning rule callers
    previously re-implemented inline."""
    n = time.time() if now is None else now
    return [g for g in grants if g.is_live(n)]
