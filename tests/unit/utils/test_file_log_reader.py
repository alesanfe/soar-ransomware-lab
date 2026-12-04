#!/usr/bin/env python3
"""Unit tests for file_log_reader.py."""

from pathlib import Path
from unittest.mock import Mock

import pytest

from soar_lab.infrastructure.file_log_reader import FileLogReader


class TestFileLogReader:
    """Test FileLogReader infrastructure adapter."""

    def test_initialization_success(self):
        """Test successful initialization with path_service."""
        mock_path_service = Mock()

        reader = FileLogReader(path_service=mock_path_service)

        assert reader._path_service == mock_path_service

    def test_requires_path_service(self):
        """Test that path_service is required."""
        with pytest.raises(ValueError, match="path_service is required"):
            FileLogReader(path_service=None)

    def test_read_log_file_success(self, tmp_path):
        """Test successful log file reading."""
        mock_path_service = Mock()
        reader = FileLogReader(path_service=mock_path_service)

        log_file = tmp_path / "test.log"
        log_file.write_text("log line 1\nlog line 2\nlog line 3", encoding="utf-8")

        content = reader.read_log_file(str(log_file))

        assert content == "log line 1\nlog line 2\nlog line 3"

    def test_read_log_file_not_exists(self):
        """Test reading a non-existent log file."""
        mock_path_service = Mock()
        reader = FileLogReader(path_service=mock_path_service)

        content = reader.read_log_file("/nonexistent/path.log")

        assert content == ""

    def test_read_log_file_exception(self, tmp_path):
        """Test reading log file raises exception."""
        mock_path_service = Mock()
        reader = FileLogReader(path_service=mock_path_service)

        # Create a directory instead of a file to trigger read error
        log_dir = tmp_path / "log_dir"
        log_dir.mkdir()

        content = reader.read_log_file(str(log_dir))

        assert content == ""

    def test_read_log_file_empty(self, tmp_path):
        """Test reading an empty log file."""
        mock_path_service = Mock()
        reader = FileLogReader(path_service=mock_path_service)

        log_file = tmp_path / "empty.log"
        log_file.write_text("", encoding="utf-8")

        content = reader.read_log_file(str(log_file))

        assert content == ""

    def test_get_default_log_path(self):
        """Test getting default log path."""
        mock_path_service = Mock()
        mock_path_service.notify_log_file = Path("/default/path/notify.log")

        reader = FileLogReader(path_service=mock_path_service)

        default_path = reader.get_default_log_path()

        # Handle Windows path separators
        assert "notify.log" in default_path
        assert "default" in default_path
        assert "path" in default_path


class TestStreamLogs:
    """stream_logs powers /ws/logs — regression for WEB-LOGS-001."""

    @staticmethod
    def _reader() -> FileLogReader:
        return FileLogReader(path_service=Mock())

    async def test_backlog_then_follow(self, tmp_path):
        log_file = tmp_path / "app.log"
        log_file.write_text("[2026-01-01 10:00:00] boot ok\nplain line\n", encoding="utf-8")

        reader = self._reader()
        gen = reader.stream_logs(str(log_file), poll_interval=0.01, backlog_lines=10)

        first = await gen.__anext__()
        assert first == {
            "timestamp": "2026-01-01 10:00:00",
            "level": "INFO",
            "message": "boot ok",
        }
        second = await gen.__anext__()
        assert second["message"] == "plain line"
        assert second["level"] == "INFO"

        # Append after backlog — the follower must emit it.
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write("ERROR happened here\n")
        third = await gen.__anext__()
        assert third["level"] == "ERROR"
        assert "ERROR happened" in third["message"]
        await gen.aclose()

    async def test_missing_file_yields_only_appends(self, tmp_path):
        log_file = tmp_path / "later.log"
        reader = self._reader()
        gen = reader.stream_logs(str(log_file), poll_interval=0.01)

        log_file.write_text("WARNING new file line\n", encoding="utf-8")
        entry = await gen.__anext__()
        assert entry["level"] == "WARNING"
        await gen.aclose()

    async def test_backlog_is_bounded(self, tmp_path):
        log_file = tmp_path / "big.log"
        log_file.write_text("\n".join(f"line {i}" for i in range(200)), encoding="utf-8")
        reader = self._reader()
        gen = reader.stream_logs(str(log_file), poll_interval=0.01, backlog_lines=5)
        entries = [await gen.__anext__() for _ in range(5)]
        assert entries[0]["message"] == "line 195"
        assert entries[-1]["message"] == "line 199"
        await gen.aclose()

    def test_entry_level_inference(self):
        assert FileLogReader._entry("x FAILED y")["level"] == "ERROR"
        assert FileLogReader._entry("x WARNING y")["level"] == "WARNING"
        assert FileLogReader._entry("all good")["level"] == "INFO"
