"""KeyValueCache adapter — Redis-backed ephemeral KV (HEX-A3).

Wraps the raw ``redis-py`` client behind the business-named
``KeyValueCache`` port so interface routes never issue ``client.set()``
directly — the presentation layer only sees ``set(key, value, ttl)``.
"""

from __future__ import annotations

from typing import Any

_RELEASE_LUA = (
    "if redis.call('get', KEYS[1]) == ARGV[1] "
    "then return redis.call('del', KEYS[1]) else return 0 end"
)


class RedisKeyValueCache:
    """``KeyValueCache`` adapter over a sync ``redis-py`` client."""

    def __init__(self, client: Any) -> None:
        self._r = client

    def set(self, key: str, value: str, ttl_seconds: int | None = None) -> bool:
        return bool(self._r.set(key, value, ex=ttl_seconds))

    def set_if_absent(self, key: str, value: str, ttl_seconds: int) -> bool:
        return bool(self._r.set(key, value, nx=True, ex=ttl_seconds))

    def delete_if_owner(self, key: str, value: str) -> bool:
        # Lua compare-and-del — atomic, so an expired-then-reacquired lock
        # is never released by a stale owner.
        return bool(self._r.eval(_RELEASE_LUA, 1, key, value))
