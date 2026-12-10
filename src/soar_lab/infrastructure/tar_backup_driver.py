"""TarBackupDriver - encapsulates tar command knowledge.

This adapter isolates the application layer from OS-specific backup commands.
The service layer only knows about BackupDriver.create/extract, not about tar flags.
"""

import hashlib
import os
import posixpath
import shutil
import tarfile
from pathlib import Path, PurePosixPath

from soar_lab.common.constants import DEFAULT_BACKUP_TIMEOUT
from soar_lab.common.exceptions import BackupError
from soar_lab.config.logging import get_logger
from soar_lab.infrastructure.subprocess_runner import SubprocessRunner

logger = get_logger(__name__)


def _archive_created(path: str) -> bool:
    """Check whether a tar archive was created and is non-empty."""
    return Path(path).exists() and Path(path).stat().st_size > 0


def _mount_points(dest_dir: str) -> set[str]:
    """Return real paths under dest_dir that are separate mount points.

    A mountpoint must never be unlinked or written: unlink fails EBUSY and
    its contents/metadata belong to the mount, not the archive. On DrvFs
    (Docker Desktop) every bind mount shows up here — including the
    "rw"-flagged ones whose files are still root-owned via 9p.
    """
    dest = os.path.realpath(dest_dir)
    points: set[str] = set()
    try:
        with open("/proc/mounts", encoding="utf-8") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) < 4:
                    continue
                mp = parts[1]
                if mp != dest and mp.startswith(dest + "/"):
                    # /proc/mounts paths are posix by nature — os.path.normpath would
                    # inject backslashes on a Windows host.
                    points.add(posixpath.normpath(mp))
    except OSError:
        return set()
    return points


# P0.3: secret material must NEVER enter a backup. The ``.env*`` glob
# covers .env.full / .env.testing / .env.container — previously only the
# bare ``.env`` was excluded, so real credentials leaked into archives.
# (.env.example is collateral; it documents no secrets and can be
# regenerated — secrecy beats convenience here.)
_EXCLUDES = [
    "--exclude=__pycache__",
    "--exclude=*.pyc",
    "--exclude=.git",
    "--exclude=node_modules",
    "--exclude=htmlcov",
    "--exclude=.pytest_cache",
    "--exclude=coverage.xml",
    "--exclude=.coverage",
    "--exclude=artifacts",
    "--exclude=runtime",
    "--exclude=reports",
    "--exclude=*.tar.gz",
    "--exclude=venv",
    "--exclude=env",
    "--exclude=.env",
    "--exclude=.env.*",
    "--exclude=*.pem",
    "--exclude=*.key",
    "--exclude=*.crt",
    "--exclude=*.pfx",
    "--exclude=*.p12",
    "--exclude=*.srl",
    "--exclude=*.csr",
    "--exclude=secrets",
    "--exclude=infra/docker/config/nginx/ssl",
    "--exclude=.mypy_cache",
    "--exclude=.tox",
    "--exclude=dist",
    "--exclude=build",
    "--exclude=.eggs",
    "--exclude=*.egg-info",
]


def _sha256_of(path: str) -> str:

    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()



_force_local_supported: bool | None = None


def _gnu_tar_flags() -> list[str]:
    """GNU-only flags (``--force-local``) — bsdtar neither needs nor accepts them."""
    global _force_local_supported
    if _force_local_supported is None:
        import subprocess

        try:
            out = subprocess.run(
                ["tar", "--version"], capture_output=True, text=True, timeout=10
            )
            _force_local_supported = "GNU tar" in (out.stdout + out.stderr)
        except Exception:
            _force_local_supported = False
    return ["--force-local"] if _force_local_supported else []


def _gnu_warning_flag() -> list[str]:
    """``--warning=no-file-changed`` — tambien GNU-only (bsdtar lo rechaza)."""
    _gnu_tar_flags()  # asegura probe resuelto
    return ["--warning=no-file-changed"] if _force_local_supported else []

class TarBackupDriver:
    """Adapter that encapsulates tar backup operations."""

    def __init__(self, timeout: int = DEFAULT_BACKUP_TIMEOUT) -> None:
        self._runner = SubprocessRunner(default_timeout=timeout)

    def create(self, source_dir: str, dest_path: str) -> None:
        """Create a tar.gz backup archive."""
        result = self._runner.run(
            ["tar", "-czf", dest_path] + _gnu_tar_flags() + _gnu_warning_flag()
            + _EXCLUDES
            + ["."],
            cwd=source_dir,
            raise_on_error=False,
        )
        # tar may exit 1 when files change while being read (e.g. live logs);
        # accept the archive if it was created successfully.
        if result.returncode != 0 and not _archive_created(dest_path):
            raise BackupError(f"tar create failed: {result.stderr}")
        # P0.3: sidecar SHA-256 so restores can detect corruption/tampering.
        if _archive_created(dest_path):
            checksum = _sha256_of(dest_path)
            with open(dest_path + ".sha256", "w", encoding="utf-8") as fh:
                fh.write(f"{checksum}  {os.path.basename(dest_path)}\n")
            # P0.3: self-verify the archive we just wrote (tar -tzf).
            self.verify(dest_path)
            logger.info(f"Backup created: {dest_path} sha256={checksum[:16]}…")
        else:
            logger.info(f"Backup created: {dest_path}")

    def verify(self, archive_path: str) -> None:
        """P0.3: integrity check — ``tar -tzvf`` plus SHA-256 vs sidecar.

        Raises ``BackupError`` on a corrupt archive or checksum mismatch.
        """
        result = self._runner.run(
            ["tar", "-tzvf", archive_path] + _gnu_tar_flags(),
            raise_on_error=False,
        )
        if result.returncode != 0:
            raise BackupError(f"backup archive failed verification (tar -tzf): {result.stderr}")
        # Member-level safety: reject anything that is not a regular file
        # or directory (symlinks, hardlinks, devices, fifos) and any path
        # that escapes dest_dir. A malicious symlink member followed by a
        # same-named file member is the classic write-through attack; our
        # own archives only ever contain files/dirs, so this is a hard
        # guarantee, not a heuristic.
        listing = result.stdout if isinstance(getattr(result, "stdout", ""), str) else ""
        for line in listing.splitlines():
            if not line.strip():
                continue
            kind = line[0]
            # tar -tzvf columns: mode owner size date time name — the name
            # field is everything after column 5 (may contain spaces); a
            # " -> target" suffix appears on link members.
            cols = line.split(None, 5)
            member = cols[5].split(" -> ")[0] if len(cols) > 5 else ""
            if kind not in ("-", "d"):
                raise BackupError(
                    f"backup archive contains non-file member ({kind}): {member} — "
                    "refusing to extract"
                )
            if member.startswith("/") or ".." in PurePosixPath(member).parts:
                raise BackupError(f"backup archive member escapes dest_dir: {member}")
        sidecar = archive_path + ".sha256"
        if Path(sidecar).exists():
            expected = Path(sidecar).read_text(encoding="utf-8").split()[0]
            actual = _sha256_of(archive_path)
            if expected != actual:
                raise BackupError(
                    f"backup checksum mismatch: expected {expected[:16]}…, got {actual[:16]}…"
                )

    def extract(self, archive_path: str, dest_dir: str) -> None:
        """Extract a tar.gz backup archive.

        P0.3: verifies integrity BEFORE overwriting live files — a corrupt
        or tampered archive must not partially clobber the working tree.

        Uses tarfile streaming rather than the tar binary: on DrvFs /
        Docker Desktop bind mounts GNU tar's unlink-before-overwrite fails
        with EBUSY (mountpoints) and EACCES (root-owned 9p entries), and its
        utime/chmod/chown restoration fails wholesale — there is no flag
        combination that extracts cleanly there. Writing member payloads
        in place needs only content-write permission.
        """
        self.verify(archive_path)
        dest = os.path.realpath(dest_dir)
        Path(dest).mkdir(parents=True, exist_ok=True)
        mountpoints = _mount_points(dest)
        if mountpoints:
            logger.info(f"Skipping bind-mounted entries during restore: {mountpoints}")
        extracted = skipped = 0
        try:
            with tarfile.open(archive_path, "r:gz") as tf:
                for member in tf:
                    rel = member.name.lstrip("./")
                    if not rel:
                        continue
                    target = os.path.join(dest, rel)
                    # Never touch the mountpoint itself (EBUSY on unlink and
                    # its metadata belongs to the mount, not the archive).
                    if os.path.normpath(target) in mountpoints:
                        skipped += 1
                        continue
                    if member.isdir():
                        try:
                            os.makedirs(target, exist_ok=True)
                        except OSError:
                            skipped += 1
                        continue
                    if not member.isreg():
                        continue  # verify() already rejects non-file/dir members
                    try:
                        self._write_member(tf, member, target)
                        extracted += 1
                    except OSError:
                        # Second chance: recreate if the stale inode blocks
                        # an in-place open (e.g. read-only existing file in
                        # a writable dir). Under mounts both attempts fail —
                        # the mounted view already mirrors the archive.
                        try:
                            os.unlink(target)
                            self._write_member(tf, member, target)
                            extracted += 1
                        except OSError:
                            skipped += 1
        except tarfile.TarError as exc:
            raise BackupError(f"tar extract failed: {exc}") from exc
        if skipped:
            logger.warning(
                "tar extract skipped %d unwritable/mounted entries", skipped
            )
        logger.info(f"Backup extracted: {archive_path} ({extracted} files)")

    @staticmethod
    def _write_member(tf: tarfile.TarFile, member: tarfile.TarInfo, target: str) -> None:
        """Write a regular-file member payload to disk (no metadata)."""
        os.makedirs(os.path.dirname(target), exist_ok=True)
        src = tf.extractfile(member)
        if src is None:
            return
        with src, open(target, "wb") as out:
            shutil.copyfileobj(src, out)
