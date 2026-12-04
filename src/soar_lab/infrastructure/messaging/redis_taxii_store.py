"""Redis-backed ``TaxiiObjectStore`` adapter (INT-01).

Owns the storage layout the use case should never know about:

- ``taxii:w:{cid}:objects`` — list of STIX object payloads, add order
- ``taxii:w:status:{sid}`` — status resource with a TTL
"""

from __future__ import annotations

from typing import Any

__all__ = ["RedisTaxiiObjectStore"]

# "utf-8" is bytes.decode()'s default and codec spellings are aliases —
# mutating the literal is equivalent; keep it off the decode call so
# errors-handler mutants stay observable.
_CODEC = "utf-8"  # pragma: no mutate


class RedisTaxiiObjectStore:
    """``TaxiiObjectStore`` port implementation over a sync Redis client."""

    _OBJS_KEY = "taxii:w:{cid}:objects"
    _STATUS_KEY = "taxii:w:status:{sid}"

    def __init__(self, redis_client: Any) -> None:
        self._redis = redis_client

    def list_objects(self, collection_id: str) -> list[str]:
        """All stored payloads for ``collection_id``, in add order."""
        raw = self._redis.lrange(self._OBJS_KEY.format(cid=collection_id), 0, -1) or []
        return [i.decode(_CODEC, "replace") if isinstance(i, bytes) else i for i in raw]

    def append_object(self, collection_id: str, payload: str) -> None:
        """Append ``payload`` to ``collection_id``."""
        self._redis.rpush(self._OBJS_KEY.format(cid=collection_id), payload)

    def set_status(self, status_id: str, payload: str, ttl_seconds: int) -> None:
        """Persist a TAXII status resource with a TTL."""
        key = self._STATUS_KEY.format(sid=status_id)
        self._redis.set(key, payload)
        self._redis.expire(key, ttl_seconds)

    def get_status(self, status_id: str) -> str | None:
        """Return the stored status payload decoded to str, or None."""
        raw = self._redis.get(self._STATUS_KEY.format(sid=status_id))
        if raw is None:
            return None
        if isinstance(raw, bytes):
            return raw.decode(_CODEC, "replace")
        return raw
