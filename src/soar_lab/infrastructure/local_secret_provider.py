"""Local fail-closed SecretProvider (S1.1 in-repo implementation).

This is **not** a Vault/AWS-SM replacement — it is the honest local
backend behind the ``SecretProvider`` port so use cases stop reading
``os.environ`` directly and a real secret manager can be dropped in
later without touching callers.

Resolution order for ``get_secret(name)``:

1. ``{NAME}_FILE`` env var → read the referenced file (Docker secrets
   convention, e.g. ``MISP_API_KEY_FILE=/run/secrets/misp_api_key``)
2. ``{secrets_dir}/{lower_name}`` file (default ``/run/secrets``)
3. ``{NAME}`` env var (last resort — least safe, still supported)

Fail-closed contract: a missing or empty secret raises ``KeyError``
(never returns ``None``/``""``), and error messages never echo secret
values — only the name that was looked up.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

__all__ = ["LocalSecretProvider"]

_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,127}$")


class LocalSecretProvider:
    """Env/file-backed :class:`SecretProvider` — the default local backend."""

    def __init__(self, secrets_dir: str | None = None) -> None:
        self._dir = Path(
            secrets_dir or os.environ.get("SECRETS_DIR", "/run/secrets")
        )

    @property
    def backend(self) -> str:
        return "local-env-file"

    def get_secret(self, name: str) -> str:
        """Resolve a secret fail-closed; raises KeyError when absent."""
        if not _NAME_RE.match(name):
            raise KeyError(f"invalid secret name: {name!r}")

        file_env = os.environ.get(f"{name}_FILE")
        if file_env:
            value = self._read_file(Path(file_env))
            if value:
                return value

        candidate = self._dir / name.lower()
        value = self._read_file(candidate)
        if value:
            return value

        value = os.environ.get(name)
        if value:
            return value

        raise KeyError(f"secret not available: {name}")

    def secret_names(self) -> list[str]:
        """Names of resolvable secrets — never values."""
        names = {
            key[:-5]
            for key in os.environ
            if key.endswith("_FILE") and _NAME_RE.match(key[:-5])
        }
        if self._dir.is_dir():
            try:
                names.update(
                    p.name.upper()
                    for p in self._dir.iterdir()
                    if p.is_file() and _NAME_RE.match(p.name.upper())
                )
            except OSError:
                pass
        return sorted(names)

    @staticmethod
    def _read_file(path: Path) -> str | None:
        try:
            if path.is_file():
                return path.read_text(encoding="utf-8").strip() or None
        except OSError:
            return None
        return None
