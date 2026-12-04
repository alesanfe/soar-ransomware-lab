"""Pydantic request and response models for the SOAR management API."""

import json
from datetime import datetime
from typing import Any, Literal

from fastapi import Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from soar_lab.common.constants import AUTH_BEARER_PREFIX, CONTENT_TYPE_JSON

__all__ = [
    "LoginRequest",
    "LoginResponse",
    "VerifyAuthResponse",
    "RunRequest",
    "BackupRequest",
    "BackupCreateRequest",
    "ServiceStatus",
    "Metrics",
    "RunResults",
    "CoverageData",
    "BackupInfo",
    "BackupListResponse",
    "CreateBackupResponse",
    "RestoreBackupResponse",
    "ErrorResponse",
    "HealthResponse",
    "ContainmentRequest",
    "ContainmentResponse",
    "CacheLockRequest",
    "CacheLockResponse",
    "SecretResponse",
    "IocCacheRequest",
    "IocCacheResponse",
]

_ALLOWED_CATEGORIES = frozenset(
    {"unit", "integration", "e2e", "atomic", "performance", "security", "smoke", "all"}
)

_OptionalStr = str | None
_OptionalStatusField = Field(default=None, description="Operation status")
_MessageField = Field(..., description="Response message")


class LoginRequest(BaseModel):
    """Login request model.

    Contains username and password fields for authentication.
    """

    username: str = Field(..., description="Username")
    password: str = Field(..., description="Password")
    # A1.3: second factor — TOTP code or single-use recovery code.
    totp: str | None = Field(default=None, description="TOTP / recovery code")


class LoginResponse(BaseModel):
    """Login response model.

    Contains the JWT token and related metadata.
    """

    # A1.3: empty token + mfa_required=true means "second factor needed" —
    # the caller re-posts login with the totp field filled.
    token: str = Field(default="", description="Authentication token")
    message: str = _MessageField
    token_type: str = Field(default=AUTH_BEARER_PREFIX, description="Token type")
    mfa_required: bool = Field(default=False, description="Second factor required")


class VerifyAuthResponse(BaseModel):
    """Verify authentication response model.

    Indicates whether a token is valid and includes user info.
    """

    valid: bool = Field(..., description="Whether the token is valid")
    user: dict[str, Any] = Field(..., description="User information")


class RunRequest(BaseModel):
    """Test execution request model.

    Specifies the test category to run.
    """

    category: str = Field(..., description="Test category (e.g., 'unit', 'integration', 'all')")

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        """Validate that the category is one of the allowed values."""
        if v not in _ALLOWED_CATEGORIES:
            raise ValueError(f"Category must be one of: {', '.join(sorted(_ALLOWED_CATEGORIES))}")
        return v


class BackupCreateRequest(BaseModel):
    """Backup creation request.

    The filename is optional — the service auto-generates
    ``soar_backup_<timestamp>.tar.gz`` when omitted (WEB-BACKUP-001: the
    UI's create button posted an empty body and got a 422).
    """

    backup_name: _OptionalStr = Field(
        default=None, description="Optional backup filename override"
    )

    @field_validator("backup_name")
    @classmethod
    def validate_backup_name(cls, v: _OptionalStr) -> _OptionalStr:
        """Apply the same traversal/extension rules when a name is given."""
        if v is None:
            return v
        return BackupRequest.validate_backup_name(v)


class BackupRequest(BaseModel):
    """Backup request model.

    Specifies the backup file name for create or restore operations.
    """

    backup_name: str = Field(..., description="Name of the backup file to restore")

    @field_validator("backup_name")
    @classmethod
    def validate_backup_name(cls, v: str) -> str:
        """Validate the backup name against path traversal and extension rules."""
        if ".." in v or "/" in v or "\\" in v:
            raise ValueError("Invalid backup name: path traversal not allowed")
        if not v.endswith(".tar.gz"):
            raise ValueError("Backup name must end with .tar.gz")
        return v


class ServiceStatus(BaseModel):
    """Service status model.

    Represents the running state of a service.
    """

    service: str = Field(..., description="Service name")
    status: bool = Field(..., description="Whether the service is running")
    url: str = Field(..., description="Service health check URL")


class Metrics(BaseModel):
    """System metrics model.

    Contains CPU, memory, and disk usage percentages.
    """

    cpu: float = Field(..., description="CPU usage percentage")
    memory: float = Field(..., description="Memory usage percentage")
    disk: float = Field(..., description="Disk usage percentage")
    timestamp: datetime = Field(..., description="Timestamp of metrics collection")


class RunResults(BaseModel):
    """Test results model.

    Contains pass/fail/skip counts and coverage info.
    """

    category: str = Field(..., description="Test category")
    passed: int = Field(..., description="Number of passed tests")
    failed: int = Field(..., description="Number of failed tests")
    skipped: int = Field(..., description="Number of skipped tests")
    coverage: float = Field(..., description="Test coverage percentage")
    output: str = Field(..., description="Test output")
    duration: float = Field(..., description="Test execution duration in seconds")


class CoverageData(BaseModel):
    """Coverage data model.

    Contains coverage percentages for different test types.
    """

    unit: float = Field(default=0.0, description="Unit test coverage")
    integration: float = Field(default=0.0, description="Integration test coverage")
    overall: float = Field(default=0.0, description="Overall coverage")


class BackupInfo(BaseModel):
    """Backup information model.

    Contains metadata about a backup file.
    """

    name: str = Field(..., description="Backup file name")
    size: str = Field(..., description="Backup file size")
    date: str = Field(..., description="Backup creation date")


class BackupListResponse(BaseModel):
    """Backup list response model.

    Contains a list of available backups.
    """

    backups: list[BackupInfo] = Field(default_factory=list, description="List of available backups")


class CreateBackupResponse(BaseModel):
    """Create backup response model.

    Contains the result of a backup creation operation.
    """

    backup_name: str = Field(..., description="Created backup name")
    status: _OptionalStr = _OptionalStatusField
    message: str = _MessageField


class RestoreBackupResponse(BaseModel):
    """Restore backup response model.

    Contains the result of a backup restore operation.
    """

    backup_name: _OptionalStr = Field(default=None, description="Restored backup name")
    status: _OptionalStr = _OptionalStatusField
    message: str = _MessageField


class ErrorResponse(BaseModel):
    """Standard error response model.

    Contains error details with code and message.
    """

    error: dict[str, str] = Field(..., description="Error details")

    @classmethod
    def create(cls, code: str, message: str, status_code: int = 500) -> JSONResponse:
        """Create a JSON error response with the given code and message.

        Args:
            code: Error code string.
            message: Human-readable error message.
            status_code: HTTP status code for the response.

        Returns:
            A FastAPI Response with JSON error content.
        """
        return Response(
            status_code=status_code,
            content=json.dumps({"error": {"code": code, "message": message}}),
            media_type=CONTENT_TYPE_JSON,
        )


class HealthResponse(BaseModel):
    """Health check response model.

    Contains service health status and version info.
    """

    status: str = Field(..., description="Health status")
    timestamp: str = Field(..., description="ISO format timestamp")
    version: str = Field(..., description="API version")


class ContainmentRequest(BaseModel):
    """Request model for the simulated containment endpoint."""

    alert_id: str = Field(..., description="Alert identifier")
    case_id: str = Field(..., description="TheHive case identifier")
    hostname: str = Field(..., description="Target hostname to contain")
    mode: Literal["simulated", "enforce"] = Field(
        default="simulated",
        description=(
            "Containment mode. CFG-016/017: Literal, not free str — a typo "
            "like 'enforc' used to silently downgrade to 'simulated', so an "
            "operator believed containment ran when nothing happened. "
            "Invalid values now fail validation with 422."
        ),
    )
    target_container: str | None = Field(
        default=None,
        description=(
            "Container name to contain when mode='enforce'. Only used in "
            "enforce mode; the container must be allowlisted (label "
            "'soar.victim=true' or SOAR_CONTAIN_ALLOW_PREFIX name prefix)."
        ),
    )
    approval_id: str | None = Field(
        default=None,
        description=(
            "F4 analyst-in-the-loop: when SOAR_CONTAIN_REQUIRE_APPROVAL=1 "
            "the endpoint parks the request and the workflow retries with "
            "the issued approval_id once an analyst approves it."
        ),
    )


class ContainmentResponse(BaseModel):
    """Response model for the simulated containment endpoint."""

    status: str = Field(..., description="Containment status")
    alert_id: str = Field(..., description="Alert identifier")
    case_id: str = Field(..., description="TheHive case identifier")
    hostname: str = Field(..., description="Target hostname")
    actions: list[str] = Field(default_factory=list, description="Actions performed")
    timestamp: str = Field(..., description="ISO format timestamp")
    evidence: dict | None = Field(
        default=None,
        description="Before/after docker state when mode='enforce' executed.",
    )
    approval_id: str | None = Field(
        default=None,
        description="Approval ticket id when status='pending_approval'.",
    )


class IocCacheRequest(BaseModel):
    """Request model for the IoC cache endpoint."""

    key: str = Field(..., description="Cache key")
    value: str = Field(..., description="Cache value")
    ttl_seconds: int | None = Field(None, description="Optional TTL in seconds")


class IocCacheResponse(BaseModel):
    """Response model for the IoC cache endpoint."""

    success: bool = Field(..., description="Whether the cache operation succeeded")
    key: str = Field(..., description="Cache key")
    message: str = Field(default="", description="Status message")


class SecretResponse(BaseModel):
    """Response model for the secrets endpoint (D4)."""

    name: str = Field(..., description="Logical secret name")
    value: str = Field(..., description="Secret value")


class CacheLockRequest(BaseModel):
    """Request model for the distributed-lock endpoint (D28)."""

    key: str = Field(..., max_length=256, description="Lock key (must start with soar:lock:)")
    token: str = Field(
        ..., max_length=256, description="Owner nonce for compare-and-delete release"
    )
    ttl_seconds: int = Field(
        default=30, ge=1, le=600, description="Lock TTL — bounds a dead owner's hold"
    )


class CacheLockResponse(BaseModel):
    """Response model for lock acquire/release."""

    acquired: bool = Field(..., description="Whether the lock is held by the caller after the call")
    key: str = Field(..., description="Lock key")
    message: str = Field(default="", description="Status message")
