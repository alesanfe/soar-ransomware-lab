"""IoC cache use case (HEX-A3).

Administrative endpoint ``POST /api/v1/ioc/cache`` lets analysts pin an
IoC key→value lookup for downstream enrichment. It is a *production*
capability (used by the enrichment flow to short-circuit lookups), not
debug surface — but it must not let the interface layer execute raw
Redis commands. The route calls this use case, which validates input,
delegates to the ``KeyValueCache`` port, and emits an audit log.
"""

from __future__ import annotations

from soar_lab.config.logging import get_logger
from soar_lab.domain.ports.infrastructure import KeyValueCache

logger = get_logger(__name__)

_MAX_KEY_LEN = 256
_MAX_VALUE_LEN = 64 * 1024
# Lock keys live in their own namespace — the endpoint cannot overwrite
# arbitrary cache entries through the lock primitive.
_LOCK_PREFIX = "soar:lock:"


class IocCacheUseCase:
    """Validate and write an IoC cache entry via the KV port."""

    def __init__(self, cache: KeyValueCache | None) -> None:
        self._cache = cache

    @property
    def available(self) -> bool:
        return self._cache is not None

    def store(self, key: str, value: str, ttl_seconds: int | None = None) -> tuple[bool, str]:
        """Store ``value`` under ``key``. Returns ``(success, message)``.

        Validation bounds key/value sizes (the endpoint accepts
        free-form keys — tightening the namespace would be a contract
        break for existing callers).
        """
        if self._cache is None:
            return False, "cache backend unavailable"
        if not key or len(key) > _MAX_KEY_LEN:
            return False, "key required and must be <= 256 chars"
        if value is None or len(value) > _MAX_VALUE_LEN:
            return False, "value required and must be <= 64 KiB"
        try:
            ok = self._cache.set(key, value, ttl_seconds)
        except Exception as exc:
            logger.warning("ioc cache store failed for %s: %s", key, exc)
            return False, str(exc)
        logger.info("ioc cache store key=%s ttl=%s ok=%s", key, ttl_seconds, ok)
        return (bool(ok), "cached" if ok else "store rejected")

    def acquire_lock(self, key: str, token: str, ttl_seconds: int) -> tuple[bool, str]:
        """Acquire a distributed lock (SET NX EX). ``token`` is the owner
        nonce required at release — it never authenticates the caller, it
        only proves lock ownership against stale releases."""
        if self._cache is None:
            return False, "cache backend unavailable"
        if not key or len(key) > _MAX_KEY_LEN:
            return False, "key required and must be <= 256 chars"
        if not token or len(token) > _MAX_KEY_LEN:
            return False, "token required and must be <= 256 chars"
        if not key.startswith(_LOCK_PREFIX):
            return False, f"lock keys must start with {_LOCK_PREFIX!r}"
        try:
            ok = self._cache.set_if_absent(key, token, ttl_seconds)
        except Exception as exc:
            logger.warning("lock acquire failed for %s: %s", key, exc)
            return False, str(exc)
        logger.info("lock acquire key=%s ttl=%s ok=%s", key, ttl_seconds, ok)
        return (bool(ok), "acquired" if ok else "held")

    def release_lock(self, key: str, token: str) -> tuple[bool, str]:
        """Release a lock only when ``token`` still owns it."""
        if self._cache is None:
            return False, "cache backend unavailable"
        if not key or not key.startswith(_LOCK_PREFIX):
            return False, f"lock keys must start with {_LOCK_PREFIX!r}"
        try:
            ok = self._cache.delete_if_owner(key, token)
        except Exception as exc:
            logger.warning("lock release failed for %s: %s", key, exc)
            return False, str(exc)
        logger.info("lock release key=%s ok=%s", key, ok)
        return (bool(ok), "released" if ok else "not owner or expired")
