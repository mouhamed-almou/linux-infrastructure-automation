"""Local directory backup, integrity verification and controlled restore."""

import hashlib
import re
import shutil
import tarfile
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

ARCHIVE_PATTERN = re.compile(r"backup-[0-9]{8}T[0-9]{12}Z\.tar\.gz")


def _require_directory(path: str | Path) -> Path:
    """Return an existing directory without accepting a final symlink."""
    directory = Path(path)

    if directory.is_symlink() or not directory.is_dir():
        raise ValueError(f"Invalid directory: {directory}")

    return directory.resolve()


def _require_file(path: str | Path) -> Path:
    """Return an existing regular file without following a final symlink."""
    file = Path(path)

    if file.is_symlink() or not file.is_file():
        raise ValueError(f"Invalid regular file: {file}")

    return file


def _checksum_path(archive: Path) -> Path:
    """Return the checksum path associated with an archive."""
    return archive.with_name(f"{archive.name}.sha256")


def calculate_checksum(path: str | Path) -> str:
    """Calculate the SHA-256 digest of a regular file."""
    file = _require_file(path)

    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_backup(archive: str | Path) -> bool:
    """Verify an archive against its associated checksum file."""
    path = _require_file(archive)
    checksum = _require_file(_checksum_path(path))

    content = checksum.read_text(encoding="utf-8").removesuffix("\n")

    match = re.fullmatch(r"([0-9a-f]{64})  (.+)", content)

    if match is None or match.group(2) != path.name:
        raise ValueError("Invalid checksum file")

    return calculate_checksum(path) == match.group(1)


def _validate_member(member: tarfile.TarInfo) -> tarfile.TarInfo:
    """Allow only regular files and directories under the source root."""
    path = PurePosixPath(member.name)

    if (
        path.is_absolute()
        or ".." in path.parts
        or not path.parts
        or path.parts[0] != "source"
        or "\\" in member.name
    ):
        raise ValueError("Unsafe archive member path")

    if not (member.isfile() or member.isdir()):
        raise ValueError("Unsupported archive member type")

    if path == PurePosixPath("source") and not member.isdir():
        raise ValueError("Invalid archive root")

    return member


def create_backup(
    source: str | Path,
    destination: str | Path,
) -> dict[str, Any]:
    """Create an exclusive timestamped archive and SHA-256 checksum."""
    source_dir = _require_directory(source)
    backup_dir = _require_directory(destination)

    if backup_dir.is_relative_to(source_dir):
        raise ValueError("Backup destination cannot be inside the source")

    timestamp = datetime.now(UTC)
    identifier = timestamp.strftime("%Y%m%dT%H%M%S%fZ")

    archive = backup_dir / f"backup-{identifier}.tar.gz"
    checksum = _checksum_path(archive)

    archive_created = False
    checksum_created = False

    try:
        with archive.open("xb") as stream:
            archive_created = True

            with tarfile.open(
                fileobj=stream,
                mode="w:gz",
                dereference=False,
            ) as backup:
                backup.add(
                    source_dir,
                    arcname="source",
                    filter=_validate_member,
                )

                files_count = sum(member.isfile() for member in backup.getmembers())

        digest = calculate_checksum(archive)

        with checksum.open("x", encoding="utf-8") as stream:
            checksum_created = True
            stream.write(f"{digest}  {archive.name}\n")

        if not verify_backup(archive):
            raise ValueError("Backup integrity verification failed")

        return {
            "timestamp": timestamp.isoformat(),
            "archive": archive.name,
            "size_bytes": archive.stat().st_size,
            "files_count": files_count,
            "sha256": digest,
            "integrity_verified": True,
            "status": "SUCCESS",
        }

    except Exception:
        if checksum_created:
            checksum.unlink(missing_ok=True)

        if archive_created:
            archive.unlink(missing_ok=True)

        raise


def restore_backup(
    archive: str | Path,
    destination: str | Path,
) -> dict[str, Any]:
    """Restore a verified archive into a new directory."""
    path = _require_file(archive)
    target = Path(destination)

    if target.exists() or target.is_symlink():
        raise FileExistsError("Restore destination already exists")

    if not verify_backup(path):
        raise ValueError("Backup integrity verification failed")

    with tarfile.open(path, mode="r:gz") as backup:
        members = backup.getmembers()

        if not members:
            raise ValueError("Empty backup archive")

        names: set[PurePosixPath] = set()

        for member in members:
            _validate_member(member)
            name = PurePosixPath(member.name)

            if name in names:
                raise ValueError("Duplicate archive member")

            names.add(name)

        if PurePosixPath("source") not in names:
            raise ValueError("Missing archive root")

        target.mkdir(mode=0o700)

        try:
            backup.extractall(
                path=target,
                members=members,
                filter="data",
            )
        except Exception:
            shutil.rmtree(target)
            raise

    return {
        "archive": path.name,
        "destination": str(target),
        "files_count": sum(member.isfile() for member in members),
        "integrity_verified": True,
        "status": "SUCCESS",
    }


def apply_retention(
    directory: str | Path,
    keep_last: int,
    *,
    dry_run: bool = True,
) -> dict[str, Any]:
    """Retain the newest managed backups and their checksum files."""
    backup_dir = _require_directory(directory)

    if isinstance(keep_last, bool) or not isinstance(keep_last, int):
        raise TypeError("Retention limit must be an integer")

    if keep_last < 1:
        raise ValueError("Retention limit must be at least one")

    if not isinstance(dry_run, bool):
        raise TypeError("dry_run must be a boolean")

    archives = []

    for file in backup_dir.iterdir():
        if ARCHIVE_PATTERN.fullmatch(file.name) is None:
            continue

        if file.is_symlink() or not file.is_file():
            continue

        checksum = _checksum_path(file)

        if checksum.is_symlink() or not checksum.is_file():
            continue

        if not verify_backup(file):
            raise ValueError("Retention stopped due to invalid backup integrity")

        archives.append(file)

    archives.sort(key=lambda file: file.name, reverse=True)

    retained = archives[:keep_last]
    expired = archives[keep_last:]

    removed = []

    if not dry_run:
        for archive in expired:
            archive.unlink()
            _checksum_path(archive).unlink()
            removed.append(archive.name)

    return {
        "dry_run": dry_run,
        "keep_last": keep_last,
        "retained": [file.name for file in retained],
        "eligible_for_removal": [file.name for file in expired],
        "removed": removed,
    }
