"""Domain ports - pure interfaces for hexagonal architecture.

These protocols define the contracts between the domain logic and infrastructure
adapters. The domain depends only on these abstract interfaces, not on concrete
implementations like SQLite, filesystem, or Docker.

This module re-exports all ports from submodules for backward compatibility.
"""

# Re-export infrastructure ports
from .infrastructure import (
    AdmissionStore,
    BackupDriver,
    BackupStorageProvider,
    ConfigProvider,
    EventQueue,
    FileSystemInterface,
    GrantStore,
    HealthCheckInterface,
    HTTPClient,
    JobStore,
    KeyValueCache,
    KPIFormatter,
    LogParser,
    LogReader,
    MetricsDocumentsReader,
    MetricsSearchClient,
    NodeTimingProcessor,
    PasswordVerifier,
    ProcessSpawner,
    SecretProvider,
    SigningKeyProvider,
    SpawnedProcess,
    StatisticalCalculatorInterface,
    StorageProvider,
    SubprocessRunner,
    SyncHTTPClient,
    SystemMetricsInterface,
    TaxiiObjectStore,
    TestResultParserInterface,
    TestRunner,
    TokenProviderInterface,
    UserDirectoryStore,
    WebSocketManager,
)

# Re-export integration ports
from .integrations import (
    AlertTransporter,
    IOCGenerator,
)

# Re-export repository ports
from .repositories import (
    AlertRepository,
)

__all__ = [
    # Repositories
    "AlertRepository",
    # Infrastructure
    "StorageProvider",
    "BackupStorageProvider",
    "BackupDriver",
    "EventQueue",
    "AdmissionStore",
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
    # Auth (HEX-A1)
    "UserDirectoryStore",
    "SigningKeyProvider",
    "GrantStore",
    "PasswordVerifier",
    "KeyValueCache",
    # Async test-job engine (JOBS-001)
    "JobStore",
    "SpawnedProcess",
    "ProcessSpawner",
    # Node-timings (HEX-D1)
    "NodeTimingProcessor",
    "MetricsSearchClient",
    "TaxiiObjectStore",
    "MetricsDocumentsReader",
    # Integrations
    "IOCGenerator",
    "AlertTransporter",
]
