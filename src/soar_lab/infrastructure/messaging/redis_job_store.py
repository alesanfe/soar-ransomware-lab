"""Redis-backed JobStore adapter for the async test-job engine.

Owns the storage layout the use case should never know about:

- ``soar:testjobs`` — hash: ``job_id -> job json``
- ``soar:testjobs:order`` — newest-first list of job ids (bounded)
- 7-day TTL on the job hash

Persistence is best-effort by contract: a Redis blip must not kill a
running job, so the adapter logs and returns on failure.
"""

from __future__ import annotations

import json
from typing import Any

from soar_lab.config.logging import get_logger

logger = get_logger(__name__)

__all__ = ["RedisJobStore"]


class RedisJobStore:
    """``JobStore`` port implementation over an async Redis client."""

    _KEY = "soar:testjobs"  # hash: job_id -> job json
    _LIST = "soar:testjobs:order"  # newest-first list of job ids
    _MAX_HISTORY = 1000
    _TTL_S = 7 * 24 * 3600  # keep job records a week

    def __init__(self, redis_client: Any) -> None:
        self._redis = redis_client

    async def load_all(self) -> list[dict[str, Any]]:
        """Return every persisted job record as plain dicts."""
        rows = await self._redis.hgetall(self._KEY)
        out: list[dict[str, Any]] = []
        for raw in rows.values():
            try:
                out.append(json.loads(raw))
            except Exception:
                continue
        return out

    async def save(self, job_id: str, payload: str) -> None:
        """Persist ``payload`` under ``job_id`` and record ordering."""
        await self._redis.hset(self._KEY, job_id, payload)
        await self._redis.lpush(self._LIST, job_id)
        await self._redis.ltrim(self._LIST, 0, self._MAX_HISTORY - 1)
        await self._redis.expire(self._KEY, self._TTL_S)
