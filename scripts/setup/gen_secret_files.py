#!/usr/bin/env python3
"""SEC-FILE-001: materialize runtime/secrets/*.txt from .env for *_FILE vars.

Docker Compose has no Swarm-style secrets manager, so services that support
the upstream `*_FILE` convention (postgres, mariadb, grafana __FILE) read
their secret from a mounted file instead of `docker inspect`-able env vars.

This script renders the files from the env values so .env remains the
single source of truth. Run before `make up` (or via `make secrets-files`).
The target dir is gitignored; files are written mode 0600.

Services NOT supporting _FILE upstream (elasticsearch, thehive, shuffle,
redis requirepass) stay on env vars — documented in
docs/controls/SEC-INV-001-secret-inventory.md.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT / ".env"
OUT_DIR = ROOT / "runtime" / "secrets"

# env var name -> runtime/secrets/<file> consumed by the service
SECRETS = {
    "GRAFANA_DATABASE_PASSWORD": "grafana_db_password",
    "GRAFANA_ADMIN_PASSWORD": "grafana_admin_password",
    "MISP_DB_PASSWORD": "misp_db_password",
    "MISP_DB_ROOT_PASSWORD": "misp_db_root_password",
    "OIDC_CLIENT_SECRET": "oidc_client_secret",
}


def _load_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        env[key.strip()] = val.strip().strip('"').strip("'")
    return env


def main() -> int:
    env = _load_env(ENV_FILE)
    missing = [k for k in SECRETS if not env.get(k)]
    if missing:
        print(f"warn: unset in {ENV_FILE.name}: {', '.join(missing)}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    written = 0
    for var, name in SECRETS.items():
        val = env.get(var)
        if not val:
            continue
        target = OUT_DIR / name
        # No trailing newline: verbatim __FILE readers (Grafana) would bake
        # it into the secret; shell $(<file) readers strip it anyway.
        target.write_text(val, encoding="utf-8", newline="")
        os.chmod(target, 0o600)
        written += 1
    print(f"wrote {written} secret files -> {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
