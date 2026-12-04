"""Grant store adapter — Redis-backed persistence for env-scoped
temporary permission grants (RBAC-ENV-001/TEMP-PERSIST-001).

Implements the domain ``GrantStore`` port. Moved out of
``security/permissions.py`` (HEX-D1): that module is documented as
pure data + pure functions — a Redis adapter does not belong there.
"""

from __future__ import annotations

__all__ = ["SyncGrantStore"]


class SyncGrantStore:
    """Redis-backed grant persistence (RBAC-ENV-001/TEMP-PERSIST-001).

    The async admission Redis client can't be awaited inside the sync
    ``can_access_endpoint`` gate, so this store owns a dedicated sync
    connection. Grants live in ``soar:rbac:grants:{sub}`` (hash of
    grant_id → JSON) and survive API restarts.
    """

    def __init__(self, client: object) -> None:
        self._r = client

    @staticmethod
    def _key(sub: str) -> str:
        return f"soar:rbac:grants:{sub}"

    def grant(
        self, sub: str, permission: str, environment: str | None,
        ttl_seconds: int, granted_by: str,
    ) -> dict:
        import json
        import time
        import uuid

        gid = uuid.uuid4().hex[:8]
        rec = {
            "id": gid, "permission": permission, "environment": environment,
            "granted_at": time.time(), "expires_at": time.time() + ttl_seconds,
            "granted_by": granted_by,
        }
        self._r.hset(self._key(sub), gid, json.dumps(rec))
        return rec

    def live(self, sub: str, environment: str | None = None) -> list[dict]:
        """All non-expired grants for a subject, pruned lazily."""
        import json
        import time

        raw = self._r.hgetall(self._key(sub)) or {}
        now = time.time()
        out, dead = [], []
        for fid, val in raw.items():
            fid = fid.decode() if isinstance(fid, bytes) else fid
            val = val.decode() if isinstance(val, bytes) else val
            try:
                rec = json.loads(val)
            except ValueError:
                dead.append(fid)
                continue
            if rec.get("expires_at", 0) <= now:
                dead.append(fid)
                continue
            if environment is not None and rec.get("environment") not in (None, environment):
                continue
            rec["id"] = fid
            out.append(rec)
        if dead:
            self._r.hdel(self._key(sub), *dead)
        return out

    def revoke(self, sub: str, grant_id: str) -> bool:
        return bool(self._r.hdel(self._key(sub), grant_id))
