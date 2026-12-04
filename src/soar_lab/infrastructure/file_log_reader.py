"""File Log Reader - Infrastructure implementation of LogReader port.

This adapter encapsulates filesystem access for log file reading,
allowing the application layer to remain infrastructure-agnostic.
"""

import asyncio
import re
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from soar_lab.config.logging import get_logger

__all__ = ["FileLogReader"]

logger = get_logger(__name__)

_TS_PREFIX = re.compile(r"^\[(?P<ts>[^\]]+)\]\s*(?P<rest>.*)$")
_ERROR_WORDS = re.compile(r"\b(ERROR|FATAL|FAILED|CRITICAL|TRACEBACK)\b")
_WARN_WORDS = re.compile(r"\b(WARN|WARNING)\b")


class FileLogReader:
    """Infrastructure implementation of LogReader port for file-based logs."""

    def __init__(self, path_service: object) -> None:
        """Initialize the file log reader.

        Args:
            path_service: PathService instance for log file paths (required).
        """
        if not path_service:
            raise ValueError("path_service is required for FileLogReader")
        self._path_service = path_service

    def read_log_file(self, log_path: str, max_bytes: int = 512 * 1024) -> str:
        """Read log file content, bounded to the last ``max_bytes``.

        Unbounded reads turn ``/ws/logs`` into a memory-exhaustion vector —
        a multi-GB log would be loaded whole per request.

        Args:
            log_path: Path to the log file
            max_bytes: Maximum bytes to return (tail of the file). The first
                partial line after the cut point is discarded.

        Returns:
            Log file content as string (tailed when oversized)
        """
        try:

            path = Path(log_path)
            if not path.exists():
                logger.warning(f"Log file not found: {log_path}")
                return ""
            size = path.stat().st_size
            if size <= max_bytes:
                return path.read_text(encoding="utf-8")
            with path.open("rb") as fh:
                fh.seek(-max_bytes, 2)
                tail = fh.read().decode("utf-8", errors="replace")
            first_newline = tail.find("\n")
            return tail[first_newline + 1 :] if first_newline != -1 else tail
        except Exception:
            logger.exception(f"Error reading log file {log_path}")
            return ""

    def get_default_log_path(self) -> str:
        """Get default log file path.

        Returns:
            Default log file path as string
        """
        return str(self._path_service.notify_log_file)

    async def stream_logs(
        self,
        log_path: str | None = None,
        poll_interval: float = 1.0,
        backlog_lines: int = 50,
    ) -> AsyncIterator[dict[str, Any]]:
        """Tail ``log_path`` and yield ``{timestamp, level, message}`` entries.

        Consumed by ``/ws/logs``: the endpoint awaits this generator and
        forwards each entry as JSON — without it the socket crashed on
        connect (WEB-LOGS-001).

        Emits the last ``backlog_lines`` of existing content first so a
        freshly attached client sees recent context, then follows new
        appended data. Missing file and truncation/rotation are handled
        by waiting/re-seeking instead of raising.
        """
        path = Path(log_path) if log_path else Path(self.get_default_log_path())

        # Anchor AFTER reading the backlog but BEFORE yielding — generators
        # are lazy, so a stat taken after the yields would silently absorb
        # appends that raced the backlog drain (live-logs regression,
        # WEB-LOGS-001).
        backlog = self.read_log_file(str(path)) if path.exists() else ""
        offset = path.stat().st_size if path.exists() else 0
        lines = [ln for ln in backlog.splitlines() if ln.strip()]
        for line in lines[-backlog_lines:]:
            yield self._entry(line)

        while True:
            try:
                size = path.stat().st_size
            except OSError:
                size = 0
            if size > offset:
                # Bound the catch-up read — a pathological burst must not
                # buffer unbounded memory before yielding.
                offset = max(offset, size - 1024 * 1024)
                try:
                    with path.open("r", encoding="utf-8", errors="replace") as fh:
                        fh.seek(offset)
                        chunk = fh.read()
                    offset = size
                except OSError:
                    # File vanished between stat and open — retry next poll.
                    await asyncio.sleep(poll_interval)
                    continue
                for line in chunk.splitlines():
                    if line.strip():
                        yield self._entry(line)
            elif size < offset:
                # Truncated/rotated — re-anchor to the end, don't replay.
                offset = size
            await asyncio.sleep(poll_interval)

    @staticmethod
    def _entry(line: str) -> dict[str, Any]:
        """Shape one raw log line into the WS payload the UI renders."""
        ts_match = _TS_PREFIX.match(line)
        text = ts_match.group("rest") if ts_match else line
        upper = text.upper()
        level = (
            "ERROR" if _ERROR_WORDS.search(upper)
            else "WARNING" if _WARN_WORDS.search(upper)
            else "INFO"
        )
        return {
            "timestamp": ts_match.group("ts") if ts_match else "",
            "level": level,
            "message": text,
        }
