"""D4: runtime secret delivery to workflow nodes.

Today every secret the Shuffle workflow needs is baked into the workflow
JSON stored in OpenSearch — anyone who can read the index (or exports the
workflow) walks away with TheHive/MISP/ES/HMAC credentials. This use case
moves secrets behind a narrow endpoint: the workflow carries only a
``secrets``-scoped bootstrap token and resolves each credential at
execution time via ``GET /api/v1/secrets/{name}``.

Only logical names in ``_ALLOWED`` resolve — the map, not the caller,
picks the backing environment key, and unknown names answer 404 exactly
like unset ones (no existence oracle).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from soar_lab.domain.ports.infrastructure import ConfigProvider

logger = logging.getLogger(__name__)

# logical name -> environment/config key the provider reads.
_ALLOWED: dict[str, str] = {
    "thehive_api_key": "THEHIVE_API_KEY",
    "misp_api_key": "MISP_API_KEY",
    "elasticsearch_user": "ELASTIC_USERNAME",
    "elasticsearch_password": "ELASTIC_PASSWORD",
    "cortex_admin_user": "CORTEX_ADMIN_USER",
    "cortex_admin_password": "CORTEX_ADMIN_PASSWORD",
    "cortex_api_key": "CORTEX_API_KEY",
    "tenzir_token": "TENZIR_TOKEN",
    "cache_service_token": "CACHE_SERVICE_TOKEN",
    "containment_service_token": "CONTAINMENT_SERVICE_TOKEN",
    "callback_service_token": "CALLBACK_SERVICE_TOKEN",
    "callback_hmac_key": "CALLBACK_HMAC_KEY",
    "callback_hmac_key_id": "CALLBACK_HMAC_KEY_ID",
    "alert_signing_key": "ALERT_SIGNING_KEY",
    "alert_signing_key_id": "ALERT_SIGNING_KEY_ID",
}

MAX_NAME_LEN = 64

# logical name -> (user env key, password env key): derived Basic-auth
# blobs so workers never concatenate raw credentials themselves.
_COMPUTED_BASIC: dict[str, tuple[str, str]] = {
    "elasticsearch_basic": ("ELASTIC_USERNAME", "ELASTIC_PASSWORD"),
    "cortex_basic": ("CORTEX_ADMIN_USER", "CORTEX_ADMIN_PASSWORD"),
}


class GetSecretUseCase:
    """Resolve an allowlisted logical secret name through the provider.

    ``file_overrides`` maps a logical name to a canonical key file
    (e.g. the TheHive key that ``init_thehive.py`` rotates into
    ``runtime/results/``) — env files can hold stale values after a
    rotation, so the file wins when present and non-empty.
    """

    def __init__(
        self,
        provider: ConfigProvider | None,
        file_overrides: dict[str, str] | None = None,
    ) -> None:
        self._provider = provider
        self._file_overrides = file_overrides or {}

    @property
    def available(self) -> bool:
        return self._provider is not None

    def names(self) -> list[str]:
        """Allowlisted names — safe to expose (they are keys, not values)."""
        return sorted(list(_ALLOWED) + list(_COMPUTED_BASIC))

    def get(self, name: str) -> str | None:
        """Return the secret value or None (unknown name or unset).

        Callers log *that* a fetch happened; the value itself must never
        reach logs — it flows straight into the HTTP response body.
        """
        if self._provider is None or not name or len(name) > MAX_NAME_LEN:
            return None
        env_key = _ALLOWED.get(name)
        try:
            file_path = self._file_overrides.get(name)
            if file_path:
                try:
                    value = open(file_path).read().strip()
                    if value:
                        logger.info("secret delivered name=%s (file)", name)
                        return value
                except OSError:
                    pass  # fall through to env
            if env_key is None and name in _COMPUTED_BASIC:
                import base64

                user_k, pass_k = _COMPUTED_BASIC[name]
                user = self._provider.get(user_k)
                password = self._provider.get(pass_k)
                if not user or not password:
                    return None
                value = base64.b64encode(f"{user}:{password}".encode()).decode()
                logger.info("secret delivered name=%s (derived basic)", name)
                return value
            if env_key is None:
                logger.info("secret fetch denied name=%s (not allowlisted)", name)
                return None
            value = self._provider.get(env_key)
        except Exception as exc:  # pragma: no cover - provider is env-backed
            logger.warning("secret provider failed for %s: %s", name, exc)
            return None
        if not value:
            return None
        logger.info("secret delivered name=%s", name)
        return value
