"""Domain ports - Repository interfaces.

These protocols define the contracts for data persistence.
The domain depends only on these abstract interfaces, not on concrete
implementations like SQLite or filesystem.

HEX-D1 audit (2026-11): speculative repository contracts with no
consumer and no adapter (IocRepository, MetricRepository,
CaseRepository, BackupRepository, TestResultRepository) were removed —
ports are declared when an adapter exists, never "just in case".
"""

from typing import Any, Protocol

__all__ = [
    "AlertRepository",
]


class AlertRepository(Protocol):
    """Repository for storing and retrieving alerts."""

    def store(self, alert: dict[str, Any]) -> str:
        """Store an alert and return its ID."""
        ...

    def find_by_id(self, alert_id: str) -> dict[str, Any] | None:
        """Find a single alert by ID."""
        ...

    def find_by_type(self, alert_type: str) -> list[dict[str, Any]]:
        """Find all alerts of a specific type."""
        ...

    def find_by_severity(self, severity: str) -> list[dict[str, Any]]:
        """Find all alerts with a specific severity."""
        ...

    def update_status(self, alert_id: str, status: str) -> bool:
        """Update the status of an alert."""
        ...
