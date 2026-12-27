"""Isolated tests for backup creation, restoration and retention."""

import hashlib
import io
import json
import tarfile
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest

from linux_monitor import backup


@pytest.fixture
def workspace(tmp_path):
    """Create isolated source and backup directories."""
    source = tmp_path / "source"
    destination = tmp_path / "backups"

    source.mkdir()
    destination.mkdir()

    (source / "config").mkdir()
    (source / "empty-directory").mkdir()

    (source / "example.txt").write_text(
        "Linux Infrastructure Automation\n",
        encoding="utf-8",
    )

    (source / "config" / "example.yaml").write_text(
        "environment: test\n",
        encoding="utf-8",
    )

    (source / "empty.txt").touch()
    (source / "binary.dat").write_bytes(bytes(range(256)))

    return source, destination


@pytest.fixture
def archive(workspace):
    """Create a valid temporary backup."""
    source, destination = workspace
    report = backup.create_backup(source, destination)

    return destination / report["archive"]


def write_checksum(path):
    """Create a checksum for a synthetic test archive."""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()

    path.with_name(path.name + ".sha256").write_text(
        f"{digest}  {path.name}\n",
        encoding="utf-8",
    )


def create_series(source, destination, count):
    """Generate deterministic backup timestamps."""
    start = datetime(2026, 12, 1, tzinfo=UTC)
    paths = []

    with patch.object(backup, "datetime") as clock:
        for index in range(count):
            clock.now.return_value = start + timedelta(days=index)

            report = backup.create_backup(source, destination)
            paths.append(destination / report["archive"])

    return paths


def test_create_backup(workspace):
    """Create a compressed archive with an associated checksum."""
    source, destination = workspace

    report = backup.create_backup(source, destination)
    path = destination / report["archive"]

    assert path.is_file()
    assert path.name.endswith(".tar.gz")
    assert backup.ARCHIVE_PATTERN.fullmatch(path.name)
    assert backup._checksum_path(path).is_file()
    assert report["files_count"] == 4
    assert report["size_bytes"] == path.stat().st_size
    assert report["integrity_verified"] is True
    assert report["status"] == "SUCCESS"
    assert len(report["sha256"]) == 64
    assert json.loads(json.dumps(report)) == report


def test_backup_timestamp(workspace):
    """Generate a timezone-aware UTC timestamp."""
    report = backup.create_backup(*workspace)

    timestamp = datetime.fromisoformat(report["timestamp"])

    assert timestamp.utcoffset() == timedelta(0)


def test_archive_structure(archive):
    """Preserve nested files and empty directories."""
    with tarfile.open(archive, "r:gz") as stream:
        names = set(stream.getnames())

    assert "source" in names
    assert "source/config/example.yaml" in names
    assert "source/empty-directory" in names
    assert "source/empty.txt" in names
    assert "source/binary.dat" in names


def test_empty_source(tmp_path):
    """Support an empty source directory."""
    source = tmp_path / "empty"
    destination = tmp_path / "destination"

    source.mkdir()
    destination.mkdir()

    report = backup.create_backup(source, destination)

    assert report["files_count"] == 0
    assert backup.verify_backup(destination / report["archive"])


def test_string_paths(workspace):
    """Accept string paths."""
    source, destination = workspace

    report = backup.create_backup(str(source), str(destination))

    assert backup.verify_backup(str(destination / report["archive"]))


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"hello",
        b"Linux backup",
        bytes(range(256)),
        b"x" * 10000,
    ],
)
def test_checksum(tmp_path, content):
    """Compute the expected SHA-256 checksum."""
    path = tmp_path / "file"

    path.write_bytes(content)

    assert backup.calculate_checksum(path) == hashlib.sha256(content).hexdigest()


def test_valid_backup(archive):
    """Verify an unchanged backup."""
    assert backup.verify_backup(archive) is True


def test_corrupted_backup(archive):
    """Detect modified archive content."""
    archive.write_bytes(archive.read_bytes() + b"corruption")

    assert backup.verify_backup(archive) is False


@pytest.mark.parametrize(
    "content",
    [
        "",
        "invalid",
        "1234",
        "a" * 64,
        "z" * 64 + "  archive.tar.gz",
        "a" * 64 + "  wrong-name.tar.gz",
    ],
)
def test_invalid_checksum_file(archive, content):
    """Reject invalid checksum metadata."""
    backup._checksum_path(archive).write_text(content, encoding="utf-8")

    with pytest.raises(ValueError):
        backup.verify_backup(archive)


def test_missing_checksum(archive):
    """Reject a missing checksum file."""
    backup._checksum_path(archive).unlink()

    with pytest.raises(ValueError):
        backup.verify_backup(archive)


def test_missing_archive(tmp_path):
    """Reject an archive that does not exist."""
    with pytest.raises(ValueError):
        backup.verify_backup(tmp_path / "missing.tar.gz")


def test_checksum_rejects_directory(tmp_path):
    """Reject directory inputs."""
    with pytest.raises(ValueError):
        backup.calculate_checksum(tmp_path)


def test_checksum_rejects_symlink(archive, tmp_path):
    """Reject symbolic links to files."""
    link = tmp_path / "link"
    link.symlink_to(archive)

    with pytest.raises(ValueError):
        backup.calculate_checksum(link)


def test_missing_source(workspace):
    """Reject missing source directories."""
    source, destination = workspace

    with pytest.raises(ValueError):
        backup.create_backup(source / "missing", destination)


def test_missing_destination(workspace):
    """Reject missing backup directories."""
    source, destination = workspace

    with pytest.raises(ValueError):
        backup.create_backup(source, destination / "missing")


def test_file_as_source(workspace):
    """Require a source directory."""
    source, destination = workspace

    with pytest.raises(ValueError):
        backup.create_backup(source / "example.txt", destination)


def test_symlink_directory(workspace, tmp_path):
    """Reject a symbolic link as the source directory."""
    source, destination = workspace
    link = tmp_path / "source-link"
    link.symlink_to(source, target_is_directory=True)

    with pytest.raises(ValueError):
        backup.create_backup(link, destination)


def test_same_source_and_destination(workspace):
    """Prevent a backup from including itself."""
    source, _ = workspace

    with pytest.raises(ValueError, match="inside"):
        backup.create_backup(source, source)


def test_nested_destination(workspace):
    """Prevent recursive backup creation."""
    source, _ = workspace
    nested = source / "backups"
    nested.mkdir()

    with pytest.raises(ValueError, match="inside"):
        backup.create_backup(source, nested)


def test_archive_collision(workspace):
    """Preserve an existing archive when timestamps collide."""
    source, destination = workspace

    with patch.object(backup, "datetime") as clock:
        clock.now.return_value = datetime(2026, 12, 1, tzinfo=UTC)

        first = backup.create_backup(source, destination)
        path = destination / first["archive"]

        original = path.read_bytes()

        with pytest.raises(FileExistsError):
            backup.create_backup(source, destination)

    assert path.read_bytes() == original
    assert backup.verify_backup(path)


def test_checksum_collision(workspace):
    """Preserve an existing checksum file."""
    source, destination = workspace
    checksum = destination / "backup-20261201T000000000000Z.tar.gz.sha256"
    checksum.write_text("existing", encoding="utf-8")

    with patch.object(backup, "datetime") as clock:
        clock.now.return_value = datetime(2026, 12, 1, tzinfo=UTC)

        with pytest.raises(FileExistsError):
            backup.create_backup(source, destination)

    assert checksum.read_text(encoding="utf-8") == "existing"
    assert list(destination.iterdir()) == [checksum]


def test_source_symlink_rejected(workspace):
    """Reject symbolic links inside the source."""
    source, destination = workspace

    (source / "link").symlink_to(source / "example.txt")

    with pytest.raises(ValueError, match="Unsupported"):
        backup.create_backup(source, destination)

    assert not list(destination.iterdir())


def test_failed_backup_cleanup(workspace):
    """Remove partial archives after collection failures."""
    with (
        patch.object(
            tarfile.TarFile,
            "add",
            side_effect=PermissionError("Access denied"),
        ),
        pytest.raises(PermissionError),
    ):
        backup.create_backup(*workspace)

    assert not list(workspace[1].iterdir())


def test_failed_verification_cleanup(workspace):
    """Remove new artifacts when verification fails."""
    with (
        patch.object(backup, "verify_backup", return_value=False),
        pytest.raises(ValueError, match="integrity"),
    ):
        backup.create_backup(*workspace)

    assert not list(workspace[1].iterdir())


def test_restore_backup(archive, workspace, tmp_path):
    """Restore and compare original file contents."""
    source, _ = workspace
    target = tmp_path / "restored"

    report = backup.restore_backup(archive, target)

    assert report["status"] == "SUCCESS"
    assert report["files_count"] == 4
    assert report["integrity_verified"] is True
    assert json.loads(json.dumps(report)) == report

    for original in source.rglob("*"):
        restored = target / "source" / original.relative_to(source)

        if original.is_file():
            assert restored.read_bytes() == original.read_bytes()
        else:
            assert restored.is_dir()


def test_restore_existing_directory(archive, tmp_path):
    """Reject an existing restore destination."""
    target = tmp_path / "existing"
    target.mkdir()

    with pytest.raises(FileExistsError):
        backup.restore_backup(archive, target)


def test_restore_existing_file(archive, tmp_path):
    """Preserve existing destination files."""
    target = tmp_path / "existing.txt"
    target.write_text("preserve", encoding="utf-8")

    with pytest.raises(FileExistsError):
        backup.restore_backup(archive, target)

    assert target.read_text(encoding="utf-8") == "preserve"


def test_restore_broken_symlink(archive, tmp_path):
    """Reject a broken symbolic link as a restore destination."""
    target = tmp_path / "broken"
    target.symlink_to(tmp_path / "missing")

    with pytest.raises(FileExistsError):
        backup.restore_backup(archive, target)


def test_restore_corrupted_archive(archive, tmp_path):
    """Reject corrupted data before creating a restore destination."""
    target = tmp_path / "restore"
    archive.write_bytes(b"corrupted")

    with pytest.raises(ValueError, match="integrity"):
        backup.restore_backup(archive, target)

    assert not target.exists()


def test_invalid_archive_format(tmp_path):
    """Reject invalid archive formats even with a matching checksum."""
    path = tmp_path / "invalid.tar.gz"
    path.write_bytes(b"invalid archive")
    write_checksum(path)

    with pytest.raises(tarfile.ReadError):
        backup.restore_backup(path, tmp_path / "restore")


@pytest.mark.parametrize(
    "name",
    [
        "/absolute",
        "../outside",
        "source/../../outside",
        "other/file",
        "source/../file",
        "source\\file",
        ".",
    ],
)
def test_unsafe_member_paths(name):
    """Reject unsafe or unexpected archive paths."""
    member = tarfile.TarInfo(name)

    with pytest.raises(ValueError, match="Unsafe"):
        backup._validate_member(member)


@pytest.mark.parametrize(
    "member_type",
    [
        tarfile.SYMTYPE,
        tarfile.LNKTYPE,
        tarfile.FIFOTYPE,
        tarfile.CHRTYPE,
        tarfile.BLKTYPE,
    ],
)
def test_unsupported_member_types(member_type):
    """Reject links and special filesystem objects."""
    member = tarfile.TarInfo("source/item")
    member.type = member_type

    with pytest.raises(ValueError, match="Unsupported"):
        backup._validate_member(member)


def test_invalid_archive_root():
    """Require the archive root to be a directory."""
    member = tarfile.TarInfo("source")

    with pytest.raises(ValueError, match="root"):
        backup._validate_member(member)


def test_empty_archive(tmp_path):
    """Reject archives without members."""
    archive = tmp_path / "empty.tar.gz"

    with tarfile.open(archive, "w:gz"):
        pass

    write_checksum(archive)

    with pytest.raises(ValueError, match="Empty"):
        backup.restore_backup(archive, tmp_path / "restore")


def test_missing_archive_root(tmp_path):
    """Reject archives without an explicit source root."""
    archive = tmp_path / "missing-root.tar.gz"

    with tarfile.open(archive, "w:gz") as stream:
        member = tarfile.TarInfo("source/file")
        member.size = 1
        stream.addfile(member, io.BytesIO(b"x"))

    write_checksum(archive)

    with pytest.raises(ValueError, match="Missing archive root"):
        backup.restore_backup(archive, tmp_path / "restore")


def test_duplicate_archive_members(tmp_path):
    """Reject duplicate archive entries."""
    archive = tmp_path / "duplicate.tar.gz"

    with tarfile.open(archive, "w:gz") as stream:
        member = tarfile.TarInfo("source")
        member.type = tarfile.DIRTYPE

        stream.addfile(member)
        stream.addfile(member)

    write_checksum(archive)

    with pytest.raises(ValueError, match="Duplicate"):
        backup.restore_backup(archive, tmp_path / "restore")


def test_restore_failure_cleanup(archive, tmp_path):
    """Remove incomplete restore directories after extraction errors."""
    target = tmp_path / "restore"

    with (
        patch.object(
            tarfile.TarFile,
            "extractall",
            side_effect=OSError("Extraction failed"),
        ),
        pytest.raises(OSError),
    ):
        backup.restore_backup(archive, target)

    assert not target.exists()


@pytest.mark.parametrize("keep_last", [0, -1, -100])
def test_invalid_retention_limit(tmp_path, keep_last):
    """Reject non-positive retention limits."""
    with pytest.raises(ValueError):
        backup.apply_retention(tmp_path, keep_last)


@pytest.mark.parametrize("keep_last", [True, False, None, 1.5, "3", []])
def test_invalid_retention_type(tmp_path, keep_last):
    """Require an integer retention limit."""
    with pytest.raises(TypeError):
        backup.apply_retention(tmp_path, keep_last)


@pytest.mark.parametrize("dry_run", [None, 0, 1, "false"])
def test_invalid_dry_run_type(tmp_path, dry_run):
    """Require an explicit boolean dry-run flag."""
    with pytest.raises(TypeError):
        backup.apply_retention(tmp_path, 3, dry_run=dry_run)


def test_retention_empty_directory(tmp_path):
    """Support an empty backup directory."""
    report = backup.apply_retention(tmp_path, 3)

    assert report["retained"] == []
    assert report["eligible_for_removal"] == []
    assert report["removed"] == []


def test_retention_default_dry_run(workspace):
    """Preserve all backups during the default dry run."""
    source, destination = workspace
    paths = create_series(source, destination, 5)

    report = backup.apply_retention(destination, 2)

    assert report["dry_run"] is True
    assert report["retained"] == [paths[4].name, paths[3].name]
    assert len(report["eligible_for_removal"]) == 3
    assert report["removed"] == []

    for path in paths:
        assert path.exists()
        assert backup.verify_backup(path)


def test_retention_execution(workspace):
    """Remove only expired managed backups and checksums."""
    source, destination = workspace
    paths = create_series(source, destination, 5)

    report = backup.apply_retention(destination, 2, dry_run=False)

    assert len(report["retained"]) == 2
    assert len(report["removed"]) == 3

    for path in paths[:3]:
        assert not path.exists()
        assert not backup._checksum_path(path).exists()

    for path in paths[3:]:
        assert path.exists()
        assert backup.verify_backup(path)


def test_retention_preserves_unrelated_files(workspace):
    """Preserve files unrelated to managed backups."""
    source, destination = workspace
    create_series(source, destination, 3)

    unrelated = destination / "important.txt"
    unrelated.write_text("preserve", encoding="utf-8")

    archive = destination / "other.tar.gz"
    archive.write_bytes(b"preserve")

    backup.apply_retention(destination, 1, dry_run=False)

    assert unrelated.read_text(encoding="utf-8") == "preserve"
    assert archive.read_bytes() == b"preserve"


def test_retention_preserves_orphan_archive(workspace):
    """Skip archives without associated checksums."""
    source, destination = workspace
    paths = create_series(source, destination, 3)

    backup._checksum_path(paths[0]).unlink()

    backup.apply_retention(destination, 1, dry_run=False)

    assert paths[0].exists()


def test_retention_skips_symlink(workspace):
    """Skip symbolic links matching the archive naming convention."""
    source, destination = workspace
    paths = create_series(source, destination, 2)

    link = destination / "backup-20250101T000000000000Z.tar.gz"
    link.symlink_to(paths[0])

    backup.apply_retention(destination, 1, dry_run=False)

    assert link.is_symlink()


def test_retention_skips_checksum_symlink(workspace):
    """Skip backups with symbolic checksum files."""
    source, destination = workspace
    paths = create_series(source, destination, 2)

    checksum = backup._checksum_path(paths[0])
    checksum.unlink()
    checksum.symlink_to(backup._checksum_path(paths[1]))

    backup.apply_retention(destination, 1, dry_run=False)

    assert paths[0].exists()
    assert checksum.is_symlink()


def test_retention_stops_on_corruption(workspace):
    """Stop destructive retention when a managed backup is corrupted."""
    source, destination = workspace
    paths = create_series(source, destination, 3)

    paths[1].write_bytes(b"corrupted")

    with pytest.raises(ValueError, match="integrity"):
        backup.apply_retention(destination, 1, dry_run=False)

    assert all(path.exists() for path in paths)


def test_retention_limit_larger_than_count(workspace):
    """Preserve all backups when the retention limit exceeds the count."""
    source, destination = workspace
    paths = create_series(source, destination, 2)

    report = backup.apply_retention(destination, 10, dry_run=False)

    assert len(report["retained"]) == 2
    assert report["removed"] == []
    assert all(path.exists() for path in paths)
