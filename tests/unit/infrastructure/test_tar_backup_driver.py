#!/usr/bin/env python3
"""Unit tests for tar_backup_driver module.

Consolidated from tests/integration/test_tar_backup_driver.py (which was a
duplicate — mock-based tests belong in unit/, not integration/).
"""

import tarfile
from pathlib import Path
from unittest.mock import Mock, patch

import sys

import pytest

from soar_lab.common.exceptions import BackupError
from soar_lab.infrastructure.tar_backup_driver import (
    TarBackupDriver,
    _mount_points,
)


def _make_archive(path: Path, files: dict[str, str]) -> Path:
    """Create a real tar.gz at ``path`` containing ``files`` (rel->bytes)."""
    import io

    with tarfile.open(path, "w:gz") as tf:
        for rel, content in files.items():
            data = content.encode()
            info = tarfile.TarInfo(name=rel)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return path


class TestTarBackupDriver:
    """Tests for TarBackupDriver class."""

    def test_initialization(self):
        """Test initialization with default timeout."""
        driver = TarBackupDriver()

        assert driver._runner is not None
        assert driver._runner.default_timeout == 600

    def test_initialization_custom_timeout(self):
        """Test initialization with custom timeout."""
        driver = TarBackupDriver(timeout=300)

        assert driver._runner is not None
        assert driver._runner.default_timeout == 300

    @patch("soar_lab.infrastructure.tar_backup_driver.SubprocessRunner")
    def test_create_success(self, mock_runner_class):
        """Test successful backup creation."""
        mock_runner = Mock()
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stderr = ""
        mock_result.stdout = "-rw-r--r-- app/app 5 2026-11-17 10:40 ./f.txt\n"
        mock_runner.run.return_value = mock_result
        mock_runner_class.return_value = mock_runner

        driver = TarBackupDriver()
        driver.create("/source/dir", "/dest/backup.tar.gz")

        call_args = mock_runner.run.call_args_list[0]
        assert call_args[1]["cwd"] == "/source/dir"
        assert call_args[1]["raise_on_error"] is False
        assert "tar" in call_args[0][0]
        assert "-czf" in call_args[0][0]
        assert "/dest/backup.tar.gz" in call_args[0][0]

    @patch("soar_lab.infrastructure.tar_backup_driver.SubprocessRunner")
    def test_create_failure(self, mock_runner_class):
        """Test backup creation failure."""
        mock_runner = Mock()
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stderr = "tar: error"
        mock_runner.run.return_value = mock_result
        mock_runner_class.return_value = mock_runner

        driver = TarBackupDriver()

        with pytest.raises(BackupError, match="tar create failed"):
            driver.create("/source/dir", "/dest/backup.tar.gz")

    def test_extract_success(self, tmp_path):
        """Real extract: payloads land under dest with contents intact."""
        archive = _make_archive(
            tmp_path / "b.tar.gz", {"data/f.txt": "payload", "a/b/c.txt": "nested"}
        )
        dest = tmp_path / "dest"

        TarBackupDriver().extract(str(archive), str(dest))

        assert (dest / "data" / "f.txt").read_text() == "payload"
        assert (dest / "a" / "b" / "c.txt").read_text() == "nested"

    def test_extract_failure(self, tmp_path):
        """A corrupt archive fails at verify() before touching dest."""
        bad = tmp_path / "bad.tar.gz"
        bad.write_bytes(b"this is not a gzip stream")

        with pytest.raises(BackupError, match="verification"):
            TarBackupDriver().extract(str(bad), str(tmp_path / "dest"))

    def test_extract_must_overwrite_existing_files(self, tmp_path):
        """Bug: --skip-old-files made restore a no-op for files that
        already exist — a restore must overwrite."""
        archive = _make_archive(tmp_path / "b.tar.gz", {"f.txt": "NEW"})
        dest = tmp_path / "dest"
        dest.mkdir()
        (dest / "f.txt").write_text("OLD")

        TarBackupDriver().extract(str(archive), str(dest))

        assert (dest / "f.txt").read_text() == "NEW"

    def test_mount_points_detected(self, tmp_path, monkeypatch):
        """Bind mounts under dest are reported as normalized paths —
        restore never unlinks or writes the mountpoint itself."""
        mounts = (
            "tmpfs /app tmpfs rw 0 0\n"
            "drvfs /app/infra drvfs ro,noatime 0 0\n"
            "drvfs /app/docs drvfs rw,noatime 0 0\n"
            "drvfs /other drvfs ro 0 0\n"
        )
        monkeypatch.setattr("builtins.open", lambda *a, **k: __import__("io").StringIO(mounts))
        monkeypatch.setattr("os.path.realpath", lambda p: p)
        result = _mount_points("/app")
        assert result == {"/app/infra", "/app/docs"}

    @pytest.mark.skipif(
        sys.platform == "win32",
        reason="simulates a read-only bind mount with chmod(0o555) — Windows "
        "does not enforce unix mode bits on directory content creation, so "
        "the skip-on-OSError path cannot trigger there",
    )
    def test_extract_skips_mountpoint_entries(self, tmp_path, monkeypatch):
        """Members landing inside a read-only bind mount are skipped —
        the mounted view already mirrors the archive; writes would fail
        anyway. Ordinary members still extract."""
        archive = _make_archive(
            tmp_path / "b.tar.gz", {"mnt/f.txt": "x", "plain/f.txt": "y"}
        )
        dest = tmp_path / "dest"
        mounted = dest / "mnt"
        mounted.mkdir(parents=True)
        sentinel = mounted / "sentinel.bin"
        sentinel.write_bytes(b"keep")
        mounted.chmod(0o555)  # read-only — the way a bind mount presents
        monkeypatch.setattr(
            "soar_lab.infrastructure.tar_backup_driver._mount_points",
            lambda d: {str(mounted)},
        )

        try:
            TarBackupDriver().extract(str(archive), str(dest))
        finally:
            mounted.chmod(0o755)

        # contents under the mount are skipped, existing files untouched
        assert sentinel.read_bytes() == b"keep"
        assert not (mounted / "f.txt").exists()
        # ordinary members still extract
        assert (dest / "plain" / "f.txt").read_text() == "y"

    @patch("soar_lab.infrastructure.tar_backup_driver.SubprocessRunner")
    def test_verify_rejects_symlink_member(self, mock_runner_class, tmp_path):
        """A symlink member is the write-through vector: a following
        same-named file member would be written THROUGH the link to an
        arbitrary path. verify() must reject before any extraction."""
        archive = _make_archive(tmp_path / "b.tar.gz", {"f.txt": "x"})
        mock_runner = Mock()
        mock_runner.run.return_value = Mock(
            returncode=0,
            stderr="",
            stdout="lrwxrwxrwx root/root 0 2026-11-17 10:40 ./evil -> /etc/passwd\n",
        )
        mock_runner_class.return_value = mock_runner

        with pytest.raises(BackupError, match="non-file member"):
            TarBackupDriver().extract(str(archive), str(tmp_path / "dest"))

    @patch("soar_lab.infrastructure.tar_backup_driver.SubprocessRunner")
    def test_verify_rejects_path_traversal_member(self, mock_runner_class, tmp_path):
        """Members escaping dest_dir (../ or absolute) are tar-slip — reject."""
        archive = _make_archive(tmp_path / "b.tar.gz", {"f.txt": "x"})
        for bad in ("../escape.txt", "/abs/path.txt", "./dir/../../escape.txt"):
            mock_runner = Mock()
            mock_runner.run.return_value = Mock(
                returncode=0,
                stderr="",
                stdout=f"-rw-r--r-- app/app 1 2026-11-17 10:40 {bad}\n",
            )
            mock_runner_class.return_value = mock_runner
            with pytest.raises(BackupError, match="escapes dest_dir"):
                TarBackupDriver().extract(str(archive), str(tmp_path / "dest"))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
