# Backup and Restore Automation

## Overview

The backup module automates local directory backups, compressed
archive creation, SHA-256 integrity verification, controlled
restoration and configurable backup retention.

The implementation uses Python standard library modules and
requires no external Python dependencies.

## Implementation

- Source: `src/linux_monitor/backup.py`
- Tests: `tests/test_backup.py`

## Requirements

- Python 3.12 or newer.
- Read access to the source directory.
- Write access to the backup destination.
- Sufficient available storage.
- Controlled local directories.

## Architecture

```mermaid
flowchart TD
    A[Source Directory] --> B[Input Validation]
    B --> C[Compressed TAR Archive]
    C --> D[SHA-256 Checksum]
    D --> E[Integrity Verification]
    E --> F{Valid}
    F -->|Yes| G[Controlled Restore]
    F -->|No| H[Stop Operation]
    G --> I[Restored Files]
    C --> J[Retention Policy]
```

## Public Functions

| Function | Responsibility |
|---|---|
| `create_backup()` | Create an archive and checksum |
| `calculate_checksum()` | Calculate a SHA-256 digest |
| `verify_backup()` | Compare an archive against its checksum |
| `restore_backup()` | Extract a verified backup |
| `apply_retention()` | Manage backup retention |

## Quick Start

The following example performs a complete backup and restore
cycle using a temporary directory and synthetic data.

```bash
python - <<'PYTHON'
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from linux_monitor.backup import (
    create_backup,
    restore_backup,
    verify_backup,
)

with TemporaryDirectory() as directory:
    root = Path(directory)

    source = root / "data"
    backups = root / "backups"
    restored = root / "restored"

    source.mkdir()
    backups.mkdir()

    (source / "example.txt").write_text(
        "Backup example",
        encoding="utf-8",
    )

    report = create_backup(source, backups)
    archive = backups / report["archive"]

    if not verify_backup(archive):
        raise RuntimeError("Backup integrity verification failed")

    restore_backup(archive, restored)

    recovered = restored / "source" / "example.txt"

    if recovered.read_bytes() != (source / "example.txt").read_bytes():
        raise RuntimeError("Restored file content differs")

    print(json.dumps(report, indent=4))
PYTHON
```

## Backup Creation

```python
from pathlib import Path

from linux_monitor.backup import create_backup

source = Path("example-data")
destination = Path("example-backups")

report = create_backup(source, destination)
```

Both directories must already exist.

The destination must remain outside the source directory to
prevent recursive backup creation.

The archive uses the exclusive creation mode to prevent accidental
overwrites.

Source files are stored under a common `source` archive root.

## Archive Naming Convention

Archive names use UTC timestamps with microsecond precision.

```text
backup-20261227T141113005663Z.tar.gz
backup-20261227T141113005663Z.tar.gz.sha256
```

The timestamp format supports chronological sorting of archives
created by the module.

## Backup Report

Example output from a local temporary backup.

```json
{
    "timestamp": "2026-12-27T14:11:13.005663+00:00",
    "archive": "backup-20261227T141113005663Z.tar.gz",
    "size_bytes": 388,
    "files_count": 3,
    "sha256": "e871638a7ea68ab419966450e7f567c6a3de56bd93729ac15b1be75806fd7d52",
    "integrity_verified": true,
    "status": "SUCCESS"
}
```

## Integrity Verification

The module calculates SHA-256 checksums using hashlib.file_digest.

Each archive has an associated checksum file containing its digest
and filename.

```python
from linux_monitor.backup import verify_backup

valid = verify_backup("example-backups/backup-20261227T141113005663Z.tar.gz")

print(valid)
```

An unchanged archive returns True when its checksum matches.

An archive with modified contents returns False when compared
against its original checksum.

Missing or malformed checksum metadata raises an exception.

Checksum verification assumes that the reference checksum is trusted.
An attacker with write access to both files could replace both values.

## Controlled Restoration

```python
from linux_monitor.backup import restore_backup

report = restore_backup(
    "example-backups/backup-20261227T141113005663Z.tar.gz",
    "example-restored",
)
```

The restore destination must not already exist.

Its parent directory must exist and be writable.

Restoration performs the following operations:

1. Validate the archive path.
2. Verify the associated checksum.
3. Inspect archive members.
4. Reject unsupported paths and member types.
5. Create a new restore directory.
6. Extract approved members using the data filter.
7. Return a JSON-compatible restore report.

The module attempts to remove incomplete restoration directories
when extraction fails.

## Restore Report

```json
{
    "archive": "backup-20261227T141113005663Z.tar.gz",
    "destination": "example-restored",
    "files_count": 3,
    "integrity_verified": true,
    "status": "SUCCESS"
}
```

The integrity flag refers to archive checksum verification.

Restored file contents are compared with the originals during
automated testing and the temporary validation laboratory.

## Archive Extraction Controls

The module permits regular files and directories within the
expected source root.

It rejects:

- Absolute member paths.
- Parent directory traversal components.
- Unexpected archive roots.
- Duplicate member paths.
- Symbolic links.
- Hard links.
- Device files.
- Named pipes.
- Existing restore destinations.

Python's tarfile data extraction filter provides an additional
layer of extraction validation.

## Retention Policy

Retention preserves the newest matching backups according to the
configured retention limit.

Dry-run mode is enabled by default.

```python
from linux_monitor.backup import apply_retention

report = apply_retention(
    "example-backups",
    keep_last=3,
)

print(report)
```

### Retention Behavior

- Validate the retention limit.
- Identify matching archive names.
- Require associated checksum files.
- Skip symbolic links and unrelated files.
- Verify managed archive integrity.
- Sort matching archives by timestamp-based filename.
- Identify expired archives.
- Report eligible removals.

Actual removal requires an explicit `dry_run=False` argument.

Use a dedicated backup directory and inspect the dry-run report
before enabling removal.

### Dry-run Example

```json
{
    "dry_run": true,
    "keep_last": 2,
    "retained": [
        "backup-20261227T120000000000Z.tar.gz",
        "backup-20261226T120000000000Z.tar.gz"
    ],
    "eligible_for_removal": [
        "backup-20261225T120000000000Z.tar.gz"
    ],
    "removed": []
}
```

A checksum mismatch stops retention before deletion begins.

An incomplete archive and checksum pair is skipped.

## Error Handling

| Condition | Behavior |
|---|---|
| Invalid directory | ValueError |
| Invalid regular file | ValueError |
| Recursive backup destination | ValueError |
| Existing archive | FileExistsError |
| Invalid checksum metadata | ValueError |
| Checksum mismatch during verification | False |
| Checksum mismatch during restoration | ValueError |
| Existing restore destination | FileExistsError |
| Invalid archive format | tarfile.ReadError |
| Unsupported archive member | ValueError |
| Invalid retention type | TypeError |
| Invalid retention limit | ValueError |
| Filesystem access failure | Filesystem exception |

## Automated Testing

The module includes 78 automated tests.

Tests use pytest temporary directories, synthetic file contents,
parameterized inputs and mocked filesystem failures.

Test scenarios include:

- Compressed archive creation.
- Empty source directories.
- Nested directory preservation.
- Binary and empty files.
- SHA-256 checksum calculation.
- Corruption detection.
- Invalid checksum metadata.
- Archive naming collisions.
- Backup failure cleanup.
- Controlled file restoration.
- Unsafe archive member rejection.
- Retention dry runs.
- Retention execution within temporary directories.
- Preservation of unrelated files.
- JSON-compatible reports.

Run the backup tests.

```bash
python -m pytest tests/test_backup.py \
    -o addopts="--strict-markers --strict-config" \
    --cov=linux_monitor.backup \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=90
```

## Local Validation

| Metric | Result |
|---|---:|
| Backup tests | 78 passed |
| Module statements covered | 128/128 |
| Module branches covered | 52/52 |
| Module coverage | 100% |
| Complete regression suite | 1023 passed |
| Project statements covered | 642/642 |
| Project branches covered | 242/242 |

Validated locally on Ubuntu 26.04.1 LTS using Python 3.14.4.

## Operational Limitations

- Intended for controlled local directories.
- Source directories should remain stable during backup.
- Concurrent backup and retention operations are unsupported.
- Backup archives are compressed without encryption.
- Checksum files require trusted storage.
- Retention identifies managed files through naming and checksum conventions.
- Retention deletion is not transactional.
- Archive extraction has no configurable decompression size limit.
- Arbitrary untrusted archives are outside the intended scope.
- Database-specific consistency mechanisms are unsupported.
- Remote storage and automated scheduling are outside the current scope.

## Related Documentation

- [Systemd Service Monitoring](service-monitoring.md)
- [Security Configuration Checks](security-checks.md)
- [Unified JSON Report](unified-json-report.md)
