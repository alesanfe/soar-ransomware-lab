"""Domain ports - Infrastructure interfaces.

These protocols define the contracts for infrastructure operations
like storage, backup, test running, and subprocess execution.
The domain depends only on these abstract interfaces, not on concrete
implementations like filesystem, Docker, or subprocess.
"""

from collections.abc import AsyncIterator
from datetime import datetime
from typing import Any, Protocol

__all__ = [
    "AdmissionStore",
    "StorageProvider",
    "BackupStorageProvider",
    "BackupDriver",
    "EventQueue",
    "TestRunner",
    "LogReader",
    "ConfigProvider",
    "SecretProvider",
    "SubprocessRunner",
    "LogParser",
    "KPIFormatter",
    "StatisticalCalculatorInterface",
    "SystemMetricsInterface",
    "TestResultParserInterface",
    "FileSystemInterface",
    "HealthCheckInterface",
    "HTTPClient",
    "SyncHTTPClient",
    "WebSocketManager",
    "TokenProviderInterface",
    "UserDirectoryStore",
    "SigningKeyProvider",
    "GrantStore",
    "PasswordVerifier",
    "KeyValueCache",
    "JobStore",
    "SpawnedProcess",
    "ProcessSpawner",
    "NodeTimingProcessor",
    "MetricsSearchClient",
    "TaxiiObjectStore",
    "MetricsDocumentsReader",
]


class StorageProvider(Protocol):
    """Filesystem + backup-directory facade (HEX-D1 segregated).

    The contract is exactly what its consumer (``backup_service``)
    requires; the byte-keyed KV operations (``write``/``read``/``exists``/
    ``list_keys``/``delete``) were removed from the port — they remain on
    the concrete adapters (``InMemoryStorage``, ``FileSystemStorage``)
    where tests exercise them directly. A port declares what consumers
    need, never the adapter's full surface.
    """

    def join_path(self, *parts: str) -> str:
        """Join path parts in an OS-agnostic way."""
        ...

    # Extended methods for backup service
    def ensure_directory_exists(self, path: str) -> None:
        """Ensure directory exists."""
        ...

    def get_file_size(self, path: str) -> int:
        """Get file size in bytes."""
        ...

    def directory_exists(self, path: str) -> bool:
        """Check if directory exists."""
        ...

    def file_exists(self, path: str) -> bool:
        """Check if file exists."""
        ...

    def list_files(self, directory: str, pattern: str = "*") -> list[str]:
        """List files in directory with pattern."""
        ...

    def get_file_info(self, path: str) -> dict[str, Any] | None:
        """Get file information, or ``None`` when the path does not exist."""
        ...

    def delete_file(self, path: str) -> bool:
        """Delete a file."""
        ...

    def get_backup_directory(self) -> str:
        """Get backup directory."""
        ...

    def get_base_directory(self) -> str:
        """Get base directory."""
        ...


class BackupStorageProvider(Protocol):
    """Extended storage provider with backup-specific capabilities.

    This protocol extends StorageProvider with methods specifically for
    backup operations, avoiding the use of hasattr() and making the
    contract explicit.
    """

    def store_backup_metadata(self, filename: str, metadata: dict[str, Any]) -> None:
        """Store backup metadata."""
        ...

    def log_restore_operation(self, backup_name: str, metadata: dict[str, Any]) -> None:
        """Log restore operation."""
        ...


class BackupDriver(Protocol):
    """Driver for backup operations.

    Encapsulates the knowledge of backup tools (tar, etc.) so the
    application layer remains OS-agnostic.
    """

    def create(self, source_dir: str, dest_path: str) -> None:
        """Create a backup archive."""
        ...

    def extract(self, archive_path: str, dest_dir: str) -> None:
        """Extract a backup archive."""
        ...

    def verify(self, archive_path: str) -> None:
        """Integrity-check a backup archive without extracting it.

        Implementations should validate container structure (``tar -tzf``)
        and the sidecar SHA-256 when present; raise on failure.
        """
        ...


class TestRunner(Protocol):
    """Runner for test suites.

    Encapsulates the knowledge of pytest execution, allowing the
    application to run tests without subprocess details.
    """

    __test__ = False

    def run_suite(self, suite: str, coverage: bool = True) -> dict[str, Any]:
        """Run a test suite and return results."""
        ...

    async def run_suite_async(self, suite: str, coverage: bool = True) -> dict[str, Any]:
        """Async preferred path — use cases await this when available."""
        ...

    def get_coverage(self) -> dict[str, float]:
        """Get current test coverage."""
        ...


class LogReader(Protocol):
    """Reader for log files.

    Encapsulates the knowledge of log file locations and parsing,
    allowing the application to read logs without knowing filesystem
    structure.
    """

    def read_log_file(self, log_path: str) -> str:
        """Read log file content."""
        ...

    def get_default_log_path(self) -> str:
        """Get default log file path."""
        ...

    def stream_logs(self) -> AsyncIterator[dict[str, Any]]:
        """Yield live ``{timestamp, level, message}`` entries for /ws/logs."""
        ...


class ConfigProvider(Protocol):
    """Provider for configuration values.

    Encapsulates the knowledge of configuration sources, allowing the
    application to access config without knowing about environment
    variables or files.
    """

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        ...

    def get_service_urls(self) -> dict[str, str]:
        """Get service URLs."""
        ...


class SecretProvider(Protocol):
    """Provider for secret material (S1.1).

    Fail-closed by contract: ``get_secret`` raises when the secret is
    unavailable rather than returning ``None``/empty — a missing API
    key must surface as an error, not silently disable a control.

    The port never exposes values in bulk: ``secret_names`` returns
    identifiers only so dashboards/audits can list *which* secrets are
    configured without leaking material.
    """

    def get_secret(self, name: str) -> str:
        """Return the secret value or raise ``KeyError`` — never empty."""
        ...

    def secret_names(self) -> list[str]:
        """Names of configured secrets — never their values."""
        ...

    @property
    def backend(self) -> str:
        """Honest backend identifier (e.g. ``local-env-file``, ``vault``)."""
        ...


class SubprocessRunner(Protocol):
    """Runner for subprocess commands.

    Encapsulates the knowledge of subprocess execution, allowing the
    application to run commands without subprocess details.
    """

    def run(self, cmd: list[str], timeout: int | None = None) -> dict[str, Any]:
        """Run command and return result."""
        ...


class LogParser(Protocol):
    """Parser for execution logs.

    Encapsulates the knowledge of log parsing, allowing the application
    to parse logs without knowing format details.
    """

    def parse(self, log_content: str) -> dict[str, list[datetime]]:
        """Parse log content and extract timestamps."""
        ...


class KPIFormatter(Protocol):
    """Formatter for KPI metrics.

    Encapsulates the knowledge of formatting metrics (CSV, JSON, etc.),
    allowing the application to format metrics without knowing format
    details.
    """

    def format_csv(self, metrics: dict[str, Any]) -> str:
        """Format metrics as CSV string."""
        ...


class StatisticalCalculatorInterface(Protocol):
    """Interface for statistical calculations.

    Encapsulates the knowledge of statistical computations, allowing the
    application to perform calculations without depending on concrete
    implementations.
    """

    def calculate_execution_times(
        self, alert_steps: dict[str, list[datetime]]
    ) -> dict[str, list[float]]:
        """Calculate execution times from alert step timestamps."""
        ...


class SystemMetricsInterface(Protocol):
    """Interface for system metrics operations."""

    def get_hardware_metrics(self) -> dict[str, Any]:
        """Get hardware metrics (CPU, memory, disk)."""
        ...

    def get_process_metrics(self) -> dict[str, Any]:
        """Get process metrics."""
        ...


class TestResultParserInterface(Protocol):
    """Interface for parsing test results from runner output."""

    def parse(self, output: str) -> dict:
        """Parse test results."""
        ...


class FileSystemInterface(Protocol):
    """Interface for file system operations."""

    def ensure_directory_exists(self, path: str) -> None:
        """Ensure directory exists."""
        ...

    def write_file(self, path: str, content: str) -> None:
        """Write file content."""
        ...

    def read_file(self, path: str) -> str:
        """Read file content."""
        ...

    def get_base_directory(self) -> str:
        """Get the storage base directory (for path→key relativization)."""
        ...


class HealthCheckInterface(Protocol):
    """Interface for health check operations."""

    async def check_service(self, service_name: str, url: str) -> bool:
        """Check if a service is running by checking HTTP endpoint."""
        ...


class HTTPClient(Protocol):
    """Interface for async HTTP client operations (for FastAPI/async.

    contexts)
    """

    async def get(self, url: str, timeout: int = 5, verify_ssl: bool = True) -> int:
        """Perform a GET request and return status code."""
        ...

    async def get_json(self, url: str, timeout: int = 5, verify_ssl: bool = True) -> dict[str, Any]:
        """Perform a GET request and return JSON response."""
        ...


class SyncHTTPClient(Protocol):
    """Interface for synchronous HTTP client operations (for integrations).

    Used by integration clients (TheHive, Cortex, MISP, Shuffle) that
    operate in synchronous contexts and need retry logic, session
    management, etc.
    """

    def get(self, path: str, **kwargs) -> dict[str, Any]:
        """Perform a GET request and return JSON response."""
        ...

    def post(self, path: str, data: dict | None = None, **kwargs) -> dict[str, Any]:
        """Perform a POST request and return JSON response."""
        ...

    def health_check(self) -> bool:
        """Check if the service is reachable."""
        ...


class WebSocketManager(Protocol):
    """Interface for WebSocket connection management."""

    async def connect(self, websocket: Any) -> None:
        """Connect a WebSocket client."""
        ...

    def disconnect(self, websocket: Any) -> None:
        """Disconnect a WebSocket client."""
        ...

    async def broadcast(self, message: dict[str, Any]) -> None:
        """Broadcast a message to all connected clients."""
        ...


class TokenProviderInterface(Protocol):
    """Interface for token operations (JWT, etc.).

    Encapsulates the knowledge of token creation and verification,
    allowing the application to use tokens without depending on specific
    libraries like PyJWT.
    """

    def create_token(
        self,
        username: str,
        secret: str,
        expiration_minutes: int,
        algorithm: str,
        extra_claims: dict[str, Any] | None = None,
        headers: dict[str, Any] | None = None,
    ) -> str:
        """Create a token for the given username."""
        ...

    def verify_token(self, token: str, secret: str, algorithm: str) -> dict[str, Any]:
        """Verify a token and return the payload."""
        ...


class EventQueue(Protocol):
    """Durable event queue for asynchronous admission (PERF-001).

    Producer semantics: ``enqueue`` persists the event before the caller
    returns, so an acknowledged admission survives a process crash.
    Consumer semantics: entries are delivered to a consumer group and must
    be explicitly ``ack``ed after successful processing; un-acked entries
    can be recovered via ``claim_stale`` after a restart, and poisoned
    entries are moved to a dead-letter queue via ``dead_letter``.
    """

    async def enqueue(self, event: dict[str, Any]) -> str:
        """Persist an event and return its queue entry id."""
        ...

    async def depth(self) -> int:
        """Current stream length — used for PERF-003 backpressure."""
        ...

    async def read(
        self, group: str, consumer: str, count: int, block_ms: int
    ) -> list[tuple[str, dict[str, Any]]]:
        """Read up to ``count`` new entries for ``consumer`` in ``group``.

        Returns ``(entry_id, event)`` pairs. Entries stay pending until
        ``ack``ed.
        """
        ...

    async def claim_stale(
        self, group: str, consumer: str, min_idle_ms: int
    ) -> list[tuple[str, dict[str, Any]]]:
        """Claim pending entries idle longer than ``min_idle_ms`` (recovery)."""
        ...

    async def ack(self, group: str, entry_id: str) -> None:
        """Acknowledge successful processing of ``entry_id``."""
        ...

    async def dead_letter(self, entry: dict[str, Any], reason: str) -> None:
        """Move a poisoned entry to the dead-letter queue with ``reason``."""
        ...

    async def ensure_group(self, group: str) -> None:
        """Create the consumer group if it does not exist."""
        ...


class AdmissionStore(Protocol):
    """Persistent record of each admitted alert and its lifecycle state."""

    async def create(self, record: dict[str, Any]) -> None:
        """Persist a new admission record (must contain ``admission_id``)."""
        ...

    async def update(self, admission_id: str, fields: dict[str, Any]) -> None:
        """Merge ``fields`` into the record for ``admission_id``."""
        ...

    async def get(self, admission_id: str) -> dict[str, Any] | None:
        """Return the admission record or ``None`` when unknown."""
        ...

    async def find_by_key(self, idempotency_key: str) -> str | None:
        """Return the admission_id bound to ``idempotency_key``, if any."""
        ...

    async def bind_key(self, idempotency_key: str, admission_id: str) -> None:
        """Bind ``idempotency_key`` to ``admission_id`` (create-once)."""
        ...

    async def try_bind_key(self, idempotency_key: str, admission_id: str) -> str | None:
        """Atomically bind ``idempotency_key`` → ``admission_id`` (IDEMP-001).

        Returns the ALREADY-BOUND admission_id when the key existed (the
        caller must treat that as an idempotent replay), or ``None`` when
        THIS call won the bind. Implemented as ``SET key val NX`` — a
        single atomic operation, no find-then-bind race.
        """
        ...

    async def unbind_key(self, idempotency_key: str, admission_id: str) -> None:
        """Release a key won by ``try_bind_key`` after a failed enqueue.

        Compensation: without this, the key would point to a phantom
        admission forever. Only unbinds if still bound to ``admission_id``.
        """
        ...


class UserDirectoryStore(Protocol):
    """Persistent user account store (A1.x auth directory).

    Business-named port hiding the Redis backing — the application layer
    asks for accounts/sessions/MFA state, never for Redis commands.
    """

    def get(self, username: str) -> dict[str, Any] | None:
        """Return the account record or ``None``."""
        ...

    def list_users(self) -> list[dict[str, Any]]:
        """Return all account records."""
        ...

    def verify(self, username: str, password: str) -> dict[str, Any] | None:
        """Verify credentials; returns the record on success."""
        ...

    def touch_login(self, username: str) -> None:
        """Record a successful login timestamp."""
        ...

    def session_track(
        self, username: str, jti: str, ttl_seconds: int, max_sessions: int = 5
    ) -> None:
        """Bind an issued token id to the account session (evict beyond cap)."""
        ...

    def session_revoke(self, username: str, jti: str, ttl_seconds: int) -> None:
        """Revoke a token id before natural expiry (logout)."""
        ...

    def is_revoked(self, jti: str) -> bool:
        """True when ``jti`` sits on the denylist."""
        ...

    def mfa_enroll(self, username: str) -> tuple[str, list[str]]:
        """Enroll TOTP; returns (secret, recovery codes)."""
        ...

    def mfa_verify(self, username: str, code: str) -> bool:
        """Verify a TOTP code or recovery code."""
        ...

    def mfa_disable(self, username: str) -> None:
        """Remove MFA enrollment."""
        ...


class SigningKeyProvider(Protocol):
    """Asymmetric JWT signing material (RS256 + JWKS)."""

    @property
    def key(self) -> Any:
        """The loaded private key object (None when unavailable)."""
        ...

    @property
    def kid(self) -> str:
        """Key id advertised in JWT headers / JWKS."""
        ...

    def signing_key_pem(self) -> bytes:
        """PEM private key for signing."""
        ...

    def verifying_key_pem(self) -> bytes:
        """PEM public key for verification."""
        ...

    def jwks(self) -> dict[str, Any]:
        """JWKS document for ``/.well-known/jwks.json``."""
        ...


class GrantStore(Protocol):
    """Live (non-expired) temporary permission grants (TEMP-PERSIST-001)."""

    def live(self, subject: str, environment: str | None = None) -> list[dict[str, Any]]:
        """Return live grant records for ``subject``."""
        ...


class PasswordVerifier(Protocol):
    """Password-hash verification primitive (PBKDF2)."""

    def verify(self, password: str, encoded_hash: str) -> bool:
        """Constant-time check of ``password`` against a stored hash."""
        ...


class KeyValueCache(Protocol):
    """Business-named ephemeral KV cache (IoC cache, rate buckets…)."""

    def set(self, key: str, value: str, ttl_seconds: int | None = None) -> bool:
        """Store ``value`` under ``key`` with optional TTL."""
        ...

    def set_if_absent(self, key: str, value: str, ttl_seconds: int) -> bool:
        """Atomic ``SET key value NX EX ttl`` — distributed-lock primitive.

        Returns True only when the key did NOT exist (lock acquired).
        """
        ...

    def delete_if_owner(self, key: str, value: str) -> bool:
        """Delete ``key`` only when its current value equals ``value``
        (compare-and-delete) — safe lock release that cannot drop a lock
        re-acquired by another owner after TTL expiry."""
        ...


class JobStore(Protocol):
    """Persistence for the async test-job engine (JOBS-001).

    The adapter owns the storage layout (Redis hash + order list + TTL);
    the use case only asks for job records back and forwards.
    """

    async def load_all(self) -> list[dict[str, Any]]:
        """Return every persisted job record as plain dicts."""
        ...

    async def save(self, job_id: str, payload: str) -> None:
        """Persist ``payload`` under ``job_id`` and record ordering."""
        ...


class SpawnedProcess(Protocol):
    """A running child process with piped stdout (async)."""

    stdout: Any
    returncode: int | None

    def kill(self) -> None:
        """Terminate the process (SIGKILL semantics)."""
        ...


class ProcessSpawner(Protocol):
    """Async subprocess spawner for the test-job engine.

    Distinct from the synchronous ``SubprocessRunner`` port: the job
    engine needs a live process handle to pump stdout incrementally,
    kill on cancel/timeout and read the exit code afterwards.
    """

    async def spawn(self, cmd: list[str], cwd: str) -> SpawnedProcess:
        """Start ``cmd`` in ``cwd`` with stdout/stderr merged to a pipe."""
        ...


class NodeTimingProcessor(Protocol):
    """Processes one workflow execution into a node-timing record.

    Fetch (OpenSearch) + extract (domain rules) + index (Elasticsearch)
    is owned by the adapter; the use case only sees the single
    orchestration entry point.
    """

    def process_execution(
        self, execution_id: str, alert_id: str = ""
    ) -> dict[str, Any] | None:
        """Return the extracted timings for ``execution_id``, or None."""
        ...


class MetricsSearchClient(Protocol):
    """Read-only search over the metrics store (soar-metrics index)."""

    def search(self, query: dict[str, Any], index: str, size: int) -> dict[str, Any]:
        """Run ``query`` against ``index`` and return the ES-style hits body."""
        ...


class TaxiiObjectStore(Protocol):
    """Sync store backing the TAXII-lite writable collection (INT-01).

    The adapter owns the key layout; the use case speaks in collection
    and status terms.
    """

    def list_objects(self, collection_id: str) -> list[str]:
        """All stored payloads for ``collection_id``, in add order."""
        ...

    def append_object(self, collection_id: str, payload: str) -> None:
        """Append ``payload`` to ``collection_id``."""
        ...

    def set_status(self, status_id: str, payload: str, ttl_seconds: int) -> None:
        """Persist a TAXII status resource with a TTL."""
        ...

    def get_status(self, status_id: str) -> str | None:
        """Return the stored status payload decoded to str, or None."""
        ...


class MetricsDocumentsReader(Protocol):
    """Read the most recent documents from a metrics store."""

    def get_latest_documents(
        self,
        size: int = 10,
        index: str | None = None,
        hours: float | None = None,
    ) -> list[dict[str, Any]]:
        """Return up to ``size`` newest documents from ``index``.

        Args:
            size: Maximum documents to return.
            index: Target index override.
            hours: When given, only documents with ``@timestamp`` inside
                the last ``hours`` hours are returned. ``None`` means no
                time filter (callers must not pretend a window exists).
        """
        ...
