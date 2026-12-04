"""Authentication Service for SOAR Lab.

This service contains authentication and authorization logic as a use
case, separated from the FastAPI adapter layer.
"""

import hashlib
import hmac
import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from soar_lab.auth.models import Permission, Role
from soar_lab.common.constants import JWT_ALGORITHM_DEFAULT
from soar_lab.common.exceptions import AuthError
from soar_lab.config.logging import get_logger

# HEX-F1: PermissionGrant is a domain entity now (domain/grants.py) —
# re-exported here for callers/tests importing it from the use case.
from soar_lab.domain.grants import PermissionGrant, live_grants  # noqa: F401
from soar_lab.domain.ports import (
    ConfigProvider,
    GrantStore,
    PasswordVerifier,
    SigningKeyProvider,
    TokenProviderInterface,
    UserDirectoryStore,
)

logger = get_logger(__name__)


@dataclass
class _AuthAudit:
    """In-memory auth audit trail (SEC-006-lite) — bounded, per-service.

    S6: every record is chained to the previous one —
    ``hash = sha256(prev_hash + canonical(event))`` — so editing or
    deleting a past event breaks every subsequent hash. ``verify()``
    recomputes the chain; ``chain_tip`` is the external attestation
    value a SIEM can snapshot periodically.
    """

    events: list[dict] = field(default_factory=list)
    _max: int = 1000
    _tip: str = "0" * 64

    def record(self, action: str, **kv: Any) -> None:
        body = {"ts": time.time(), "action": action} | kv
        digest = hashlib.sha256(
            self._tip.encode() + json.dumps(body, sort_keys=True, default=str).encode()
        ).hexdigest()
        event = body | {"prev_hash": self._tip, "hash": digest}
        self._tip = digest
        self.events.append(event)
        if len(self.events) > self._max:
            # Trimming keeps the chain verifiable from its new head:
            # the first retained event's prev_hash anchors the rest.
            del self.events[: len(self.events) - self._max]

    @property
    def chain_tip(self) -> str:
        """Current chain head — snapshot this externally to attest the trail."""
        return self._tip

    def verify(self) -> bool:
        """Recompute the chain over retained events; False on tamper."""
        expected_prev = self.events[0]["prev_hash"] if self.events else "0" * 64
        for event in self.events:
            body = {k: v for k, v in event.items() if k not in ("prev_hash", "hash")}
            if event.get("prev_hash") != expected_prev:
                return False
            recomputed = hashlib.sha256(
                expected_prev.encode() + json.dumps(body, sort_keys=True, default=str).encode()
            ).hexdigest()
            if event.get("hash") != recomputed:
                return False
            expected_prev = recomputed
        return True


# Factory callables injected by the composition root.  Using callables
# (instead of direct imports) keeps the application layer free of
# infrastructure dependencies — the factories themselves live in
# ``soar_lab.infrastructure.auth_defaults`` and are wired up by the
# composition root at startup.
_default_config_factory: Callable[[], Any] | None = None
_default_token_factory: Callable[[], TokenProviderInterface] | None = None


def set_default_factories(
    config_factory: Callable[[], Any] | None = None,
    token_factory: Callable[[], TokenProviderInterface] | None = None,
) -> None:
    """Register default provider factories.

    Called by the composition root (infrastructure layer) to inject
    concrete factories without the application layer importing
    infrastructure directly.
    """
    global _default_config_factory, _default_token_factory
    if config_factory is not None:
        _default_config_factory = config_factory
    if token_factory is not None:
        _default_token_factory = token_factory


class AuthService:
    """Service for authentication and authorization operations."""

    def __init__(
        self,
        config_provider: ConfigProvider | None = ...,
        token_provider: TokenProviderInterface | None = ...,
        user_directory: UserDirectoryStore | None = None,
        signing_keys: SigningKeyProvider | None = None,
        grant_store: GrantStore | None = None,
        password_verifier: PasswordVerifier | None = None,
    ) -> None:
        """Initialize the authentication service.

        Args:
            config_provider: Configuration provider for auth settings.
            token_provider: Token provider for JWT operations.
            user_directory: ``UserDirectoryStore`` adapter (None → account
                features degrade gracefully, login falls back to env).
            signing_keys: ``SigningKeyProvider`` adapter (None → RS256
                paths report unavailable; HS256 keeps working).
            grant_store: ``GrantStore`` adapter (None → live grants
                inert, role gate still applies).
            password_verifier: ``PasswordVerifier`` adapter for the
                hashed-env login path.

        HEX-A1: every optional dependency is injected, never lazily
        constructed inside the service — the application layer must not
        know Redis, the filesystem, or the key manager.
        """
        if config_provider is None:
            raise ValueError("config_provider is required")
        if token_provider is None:
            raise ValueError("token_provider is required")
        if config_provider is ...:
            if _default_config_factory is None:
                raise ValueError(
                    "No default config factory registered. "
                    "Call set_default_factories() from the composition root."
                )
            config_provider = _default_config_factory()
        if token_provider is ...:
            if _default_token_factory is None:
                raise ValueError(
                    "No default token factory registered. "
                    "Call set_default_factories() from the composition root."
                )
            token_provider = _default_token_factory()
        self.config_provider = config_provider
        self.token_provider = token_provider
        self.audit = _AuthAudit()
        self.user_directory = user_directory
        self.signing_keys = signing_keys
        self._grant_store = grant_store
        self._password_verifier = password_verifier

    # ------------------------------------------------------------------
    # A1.x: user directory, asymmetric keys, revocation — all injected.
    # ``_user_directory()`` is kept as a thin alias for the legacy
    # callers in main.py; new code should read ``service.user_directory``.
    # ------------------------------------------------------------------

    def _user_directory(self):
        """Injected user directory adapter; None when Redis is down."""
        return self.user_directory

    def _rsa_key_manager(self):
        """Injected signing-key provider; None unless RS256 is configured
        AND the composition root supplied the adapter."""
        if self.signing_keys is not None:
            return self.signing_keys
        return None

    def user_record(self, username: str) -> dict[str, Any] | None:
        """Directory record for the login flow (role/mfa/last_login)."""
        directory = self._user_directory()
        return directory.get(username) if directory else None

    def mfa_required_for(self, username: str, role: str) -> bool:
        """A1.3: MFA gate — env flag plus privileged-role default."""
        required = str(self.config_provider.get("WEB_UI_MFA_REQUIRED", "")).lower()
        if required in ("1", "true", "on", "yes"):
            return True
        if required in ("privileged", "roles"):
            return role in (Role.ADMIN.value, Role.OPERATOR.value)
        return False

    def _get_auth_secret(self) -> str:
        """Get authentication secret from ConfigProvider."""
        return (
            self.config_provider.get("jwt_secret_key")
            or self.config_provider.get("api_auth_secret")
            or ""
        )

    def _validate_secret_length(self, secret: str) -> None:
        """Enforce minimum length on the EFFECTIVE secret (SEC-001).

        Previous code skipped the check whenever ``api_auth_secret`` was
        set — a 5-char legacy secret silently bypassed validation. The
        effective secret (jwt_secret_key or api_auth_secret fallback) must
        always be >= 32 chars, whoever provided it.
        """
        if len(secret) < 32:
            raise AuthError("Authentication system not properly configured", 500)

    # ------------------------------------------------------------------
    # RBAC helpers
    # ------------------------------------------------------------------
    def _is_admin(self, user: Any) -> bool:
        """Check whether the user has the ADMIN role.

        Args:
            user: User object with a ``role`` attribute.

        Returns:
            True if the user's role is ADMIN.
        """
        return getattr(user, "role", None) == Role.ADMIN

    def has_permission(
        self, user: Any, permission: Any, environment: str | None = None
    ) -> bool:
        """Return True if the user has the requested permission.

        Considers permanent permissions plus non-expired temporary grants
        (SEC-002). Expired or environment-mismatched grants never
        authorize (RBAC-ENV-001).
        """
        if self._is_admin(user):
            return True
        user_perms = set(getattr(user, "permissions", []))
        if Permission.ALL in user_perms or permission in user_perms:
            return True
        # Temporary grants (SEC-002) — environment-scoped (RBAC-ENV-001).
        # HEX-F1: expiry pruning and env scoping are domain rules on
        # PermissionGrant — the use case only applies them.
        now = time.time()
        grants = getattr(user, "temp_permissions", []) or []
        live = live_grants(grants, now)
        if len(live) != len(grants):  # prune expired
            user.temp_permissions = live
        return any(
            g.permission in (permission, Permission.ALL)
            and g.covers_environment(environment)
            for g in live
        )

    def check_permission(self, user: Any, permission: Any) -> None:
        """Raise PermissionError if the user does not have the permission."""
        if not self.has_permission(user, permission):
            raise PermissionError(f"User lacks permission {permission}")

    def grant_permission(self, user: Any, permission: Any, admin_user: Any = None) -> None:
        """Grant a permission to a user (requires an admin granter)."""
        if not self._is_admin(admin_user):
            raise PermissionError("Only admins can grant permissions")
        user_perms = list(getattr(user, "permissions", []))
        if permission not in user_perms:
            user_perms.append(permission)
            user.permissions = user_perms

    def revoke_permission(self, user: Any, permission: Any) -> None:
        """Revoke a permission from a user (audited, SEC-006)."""
        user_perms = list(getattr(user, "permissions", []))
        if permission in user_perms:
            user_perms.remove(permission)
            user.permissions = user_perms
            self.audit.record(
                "revoke", user=getattr(user, "username", "?"), permission=str(permission)
            )

    def grant_temporary_permission(
        self,
        user: Any,
        permission: Any,
        admin_user: Any = None,
        duration_seconds: int = 60,
    ) -> Any:
        """Grant a REAL temporary permission (SEC-002/003).

        Previously this was a permanent, self-granted write to
        ``user.permissions`` with the duration ignored — a privilege-
        escalation primitive. Now:

        - requires an admin granter (SEC-003: no self-grants)
        - expires after ``duration_seconds``
        - recorded as a ``PermissionGrant`` on ``user.temp_permissions``
        - audited via structured log (SEC-006-lite)
        """
        if not self._is_admin(admin_user):
            raise PermissionError("Only admins can grant temporary permissions")
        grant = PermissionGrant(
            permission=permission,
            granted_at=time.time(),
            expires_at=time.time() + duration_seconds,
            granted_by=str(getattr(admin_user, "username", "admin")),
        )
        grants = list(getattr(user, "temp_permissions", []) or [])
        grants.append(grant)
        user.temp_permissions = grants
        self.audit.record(
            "grant",
            user=getattr(user, "username", "?"),
            permission=str(permission),
            ttl=duration_seconds,
            by=grant.granted_by,
        )
        logger.info(
            "perm_grant user=%s permission=%s ttl=%ss by=%s",
            getattr(user, "username", "?"),
            permission,
            duration_seconds,
            grant.granted_by,
        )
        return grant

    def get_role_permissions(self, role: Any) -> list[Any]:
        """Return the default permissions associated with a role."""
        if role == Role.ADMIN:
            return list(Permission)
        if role == Role.OPERATOR:
            return [
                Permission.READ_ALERTS,
                Permission.READ_CASES,
                Permission.CREATE_CASES,
                Permission.UPDATE_CASES,
            ]
        if role == Role.ANALYST:
            return [
                Permission.READ_ALERTS,
                Permission.READ_CASES,
                Permission.CREATE_CASES,
            ]
        if role in (Role.VIEWER, Role.READONLY):
            return [Permission.READ_ALERTS, Permission.READ_CASES]
        return []

    # AUTH-003: real API-surface role map. Privilege order
    # ADMIN > OPERATOR > ANALYST > VIEWER/READONLY:
    #   viewer   → read-only (GET outside admin paths)
    #   analyst  → + alert submission and IoC caching
    #   operator → + containment actions and queue/DLQ management
    #   admin    → + backups, test runner, audit trail, /api/admin*
    _ADMIN_PREFIXES = (
        "/backup",
        "/tests/run",
        "/api/v1/audit",
        "/api/v1/config",
        "/api/admin",
        "/api/v1/auth/grants",
        # P1.1/P1.3: schema docs and telemetry exposition are admin-only for
        # JWT callers; service tokens keep their narrow scopes (metrics).
        "/docs",
        "/redoc",
        "/openapi.json",
        "/metrics",
    )
    # JOBS-RBAC-001: enqueue/cancel/retry are admin (same bar as
    # /tests/run) but job list/status/output/trends are read-only
    # observability — those follow the normal GET rule, not the admin bar.
    _OPERATOR_PREFIXES = ("/api/v1/contain", "/api/v1/queue")
    _ANALYST_POST_PREFIXES = ("/api/v1/alerts", "/api/v1/cache/ioc")
    # Frontend telemetry is observability for the caller's own browser —
    # any authenticated role may POST it (viewer included), or the UX
    # signal silently dies for the least-privileged users.
    _ANY_AUTH_PREFIXES = ("/frontend/telemetry",)

    def _grant_store_or_none(self) -> Any:
        """Injected grant store (TEMP-PERSIST-001); None keeps grants inert
        while the role gate still applies."""
        return self._grant_store

    def _environment(self) -> str:
        return str(self.config_provider.get("DEPLOY_ENV") or "lab")

    def _hydrate_grants(self, user: Any) -> None:
        """Load persisted live grants onto the request-scoped user so
        has_permission/can_access_endpoint honour them."""
        store = self._grant_store
        if store is None:
            return
        try:
            env = self._environment()
            recs = store.live(getattr(user, "id", "") or getattr(user, "username", ""))
            grants = [
                PermissionGrant(
                    permission=(Permission.ALL if r["permission"] == "all"
                                else r["permission"]),
                    granted_at=r["granted_at"], expires_at=r["expires_at"],
                    granted_by=r.get("granted_by", ""),
                    environment=r.get("environment"),
                )
                for r in recs
                if r.get("environment") in (None, env)
            ]
            if grants:
                user.temp_permissions = list(
                    getattr(user, "temp_permissions", []) or []
                ) + grants
        except Exception:
            logger.debug("grant hydration failed", exc_info=True)

    def can_access_endpoint(self, user: Any, path: str, method: str) -> bool:
        """Return True if the user may access the given endpoint/method."""
        method = method.upper()
        role = getattr(user, "role", None)
        self._hydrate_grants(user)

        if role == Role.ADMIN or self._has_elevating_grant(user):
            return True

        if path.startswith(self._ADMIN_PREFIXES):
            return False

        if method != "GET" and path.startswith(
            ("/api/v1/tests/jobs", "/api/v1/tests/trends", "/api/v1/services")
        ):
            return False

        if path.startswith(("/auth/", "/api/v1/auth/")):
            # Session bootstrap (ws-ticket, verify) — any authenticated role.
            return True

        if path.startswith(self._ANY_AUTH_PREFIXES):
            return True

        if path.startswith(self._OPERATOR_PREFIXES):
            return role == Role.OPERATOR

        if method == "GET":
            return role in (
                Role.VIEWER,
                Role.READONLY,
                Role.ANALYST,
                Role.OPERATOR,
            ) or self.has_permission(user, Permission.READ_ALERTS)

        if role in (Role.ANALYST, Role.OPERATOR):
            if path.startswith(self._ANALYST_POST_PREFIXES):
                return True

        return method == "POST" and self.has_permission(user, Permission.CREATE_CASES)

    def _has_elevating_grant(self, user: Any) -> bool:
        """TEMP-PERSIST-001: a live permission=all grant elevates for its TTL."""
        env = self._environment()
        return any(
            g.permission == Permission.ALL
            and (g.environment is None or g.environment == env)
            for g in getattr(user, "temp_permissions", []) or []
            if g.expires_at > time.time()
        )

    def verify_credentials(self, username: str, password: str) -> bool:
        """Verify credentials — user directory first, env break-glass last.

        A1.1/A1.2: directory records hold PBKDF2-SHA256 hashes (NIST
        800-132). The plaintext env pair survives only as the documented
        break-glass path — when the directory is up and seeded, env
        credentials no longer authenticate (except the seeded account
        itself, which the directory now owns with a real hash).
        """
        username_l = (username or "").strip().lower()
        directory = self._user_directory()

        if directory is not None:
            rec = directory.verify(username_l, password)
            if rec is not None:
                logger.info("Successful directory login for user: %s", username_l)
                return True

        env_username = str(self.config_provider.get("web_ui_user") or "")
        env_password = str(self.config_provider.get("web_ui_password") or "")

        if not env_username or not env_password:
            logger.error("WEB_UI_USER or WEB_UI_PASSWORD not configured")
            return False

        # A1.2: honour a PBKDF2 hash in WEB_UI_PASSWORD_HASH when the
        # operator has migrated the env account away from plaintext.
        if self._verify_hashed_env(username_l, password, env_username):
            return True

        is_valid = hmac.compare_digest(
            username_l.encode("utf-8"), env_username.lower().encode("utf-8")
        ) and hmac.compare_digest(password.encode("utf-8"), env_password.encode("utf-8"))

        is_valid = self._break_glass_check(username_l, is_valid, directory)

        if is_valid:
            logger.info(f"Successful login for user: {username_l}")
        else:
            logger.warning(f"Failed login attempt for user: {username_l}")

        return is_valid

    def _verify_hashed_env(self, username_l: str, password: str, env_username: str) -> bool:
        env_hash = str(self.config_provider.get("web_ui_password_hash") or "")
        verifier = self._password_verifier
        if (
            env_hash
            and verifier is not None
            and hmac.compare_digest(username_l.encode(), env_username.lower().encode())
            and verifier.verify(password, env_hash)
        ):
            logger.info("Successful hashed-env login for user: %s", username_l)
            return True
        return False

    def _break_glass_check(self, username_l: str, is_valid: bool, directory: Any) -> bool:
        """Break-glass gate: once the directory is seeded, env plaintext
        only authenticates when the directory is unavailable or the
        account doesn't exist there (documented emergency path, audited)."""
        if not is_valid or directory is None:
            return is_valid
        try:
            seeded = directory.list_users()
        except Exception:
            seeded = []
        if seeded and directory.get(username_l) is not None:
            # Known directory user with wrong password → not break-glass.
            return False
        self.audit.record("break_glass_login", principal=username_l)
        logger.warning("BREAK-GLASS env login for user: %s", username_l)
        return True

    def create_jwt_token(self, username: str) -> str:
        """Create a JWT token for the given username.

        A1.4/A1.5: carries a ``jti`` (revocation + session tracking) and,
        when ``JWT_ALGORITHM=RS256``, is signed with the RSA private key
        and tagged with the ``kid`` published via JWKS. The user's role
        comes from the directory record when present, else the env role.
        """
        import secrets as _secrets

        expiration_minutes = int(
            self.config_provider.get("JWT_EXPIRATION_MINUTES", 60) or 60
        )
        algorithm = str(
            self.config_provider.get("JWT_ALGORITHM", JWT_ALGORITHM_DEFAULT)
            or JWT_ALGORITHM_DEFAULT
        )

        rec = self.user_record(username)
        role = (rec or {}).get("role") or str(
            self.config_provider.get("WEB_UI_ROLE", "admin") or "admin"
        )
        jti = _secrets.token_hex(16)

        if algorithm == "RS256":
            keys = self._rsa_key_manager()
            if keys is None:
                raise AuthError("RS256 signing keys unavailable", 500)
            token = self.token_provider.create_token(
                username,
                keys.signing_key_pem(),
                expiration_minutes,
                algorithm,
                extra_claims={"role": role, "jti": jti},
                headers={"kid": keys.kid},
            )
        else:
            secret_key = self._get_auth_secret()
            if not secret_key:
                raise AuthError("Authentication system not properly configured", 500)
            self._validate_secret_length(secret_key)
            token = self.token_provider.create_token(
                username,
                secret_key,
                expiration_minutes,
                algorithm,
                extra_claims={"role": role, "jti": jti},
            )

        # A1.6: track the session; evict oldest beyond the concurrent cap.
        directory = self._user_directory()
        if directory is not None:
            try:
                directory.session_track(
                    username,
                    jti,
                    expiration_minutes * 60,
                    max_sessions=int(self.config_provider.get("JWT_MAX_SESSIONS", 5)),
                )
                directory.touch_login(username)
            except Exception:
                logger.debug("session tracking failed", exc_info=True)
        return token

    def verify_jwt_token(self, token: str) -> dict[str, Any]:
        """Verify a JWT token and return the payload.

        A1.4: the token header selects the verifier — RS256 tokens check
        the ``kid`` against the RSA key manager; legacy HS256 tokens keep
        verifying against the shared secret (rotation grace). A1.5: a
        revoked ``jti`` (logout / session eviction) fails closed.
        """
        import jwt as _jwt

        try:
            header = _jwt.get_unverified_header(token)
        except Exception as e:
            raise AuthError("Invalid authentication credentials", 401) from e

        algorithm = str(header.get("alg") or "")
        if algorithm == "RS256":
            keys = self._rsa_key_manager()
            if keys is None:
                raise AuthError("RS256 verification unavailable", 500)
            key, alg = keys.verifying_key_pem(), "RS256"
        elif algorithm == "HS256":
            key = self._get_auth_secret()
            if not key:
                raise AuthError("Authentication system not properly configured", 500)
            self._validate_secret_length(key)
            alg = "HS256"
        else:
            raise AuthError("Invalid authentication credentials", 401)

        payload = self.token_provider.verify_token(token, key, alg)

        # A1.5: denylist check — revoked jti (logout/eviction) is rejected
        # even while the signature and exp are still valid.
        directory = self._user_directory()
        if directory is not None and directory.is_revoked(payload.get("jti")):
            self.audit.record("revoked_token_used", principal=payload.get("user"))
            raise AuthError("Token has been revoked", 401)
        return payload

    def revoke_token(self, token: str, *, by: str = "") -> bool:
        """A1.5: revoke a live token by jti until its natural exp."""
        import jwt as _jwt

        try:
            claims = _jwt.decode(token, options={"verify_signature": False})
        except Exception:
            return False
        jti, exp = claims.get("jti"), claims.get("exp")
        if not jti:
            return False
        ttl = max(1, int((exp or time.time()) - time.time()))
        directory = self._user_directory()
        if directory is None:
            return False
        directory.session_revoke(str(claims.get("sub") or ""), jti, ttl)
        self.audit.record("token_revoked", principal=claims.get("sub"), by=by, jti=jti)
        return True
