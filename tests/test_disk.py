"""Unit tests for Linux filesystem capacity monitoring."""

import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from linux_monitor.disk import (
    DEFAULT_CRITICAL,
    DEFAULT_WARNING,
    calculate_disk_usage,
    collect_disk_metrics,
    get_disk_report,
    get_disk_status,
)

GIB = 1024**3
STATVFS_TARGET = "linux_monitor.disk.os.statvfs"


@pytest.fixture
def disk_sample():
    """Provide simulated filesystem statistics."""

    return SimpleNamespace(
        f_blocks=1000,
        f_bfree=200,
        f_bavail=150,
        f_frsize=4096,
        f_flag=0,
    )


def test_default_disk_thresholds():
    """Verify default disk capacity thresholds."""

    assert DEFAULT_WARNING == 80.0
    assert DEFAULT_CRITICAL == 90.0


@pytest.mark.parametrize(
    ("used", "available", "expected"),
    [
        (0, 100, 0.0),
        (1, 99, 1.0),
        (25, 75, 25.0),
        (50, 50, 50.0),
        (75, 25, 75.0),
        (80, 20, 80.0),
        (90, 10, 90.0),
        (99, 1, 99.0),
        (100, 0, 100.0),
        (1, 2, 100 / 3),
        (2, 1, 200 / 3),
        (800, 150, 84.21052631578948),
        (512 * GIB, 512 * GIB, 50.0),
        (1024**5, 1024**5, 50.0),
    ],
)
def test_disk_usage(used, available, expected):
    """Verify user-accessible disk utilization calculations."""

    result = calculate_disk_usage(used, available)

    assert result == pytest.approx(expected, rel=1e-12)


def test_zero_usable_capacity():
    """Return no percentage when usable capacity is zero."""

    assert calculate_disk_usage(0, 0) is None


@pytest.mark.parametrize(
    ("used", "available", "error"),
    [
        (-1, 100, ValueError),
        (100, -1, ValueError),
        (-1, -1, ValueError),
        (True, 100, TypeError),
        (False, 100, TypeError),
        (100, True, TypeError),
        (100, False, TypeError),
        (1.5, 100, TypeError),
        (100, 1.5, TypeError),
        ("100", 100, TypeError),
        (100, "100", TypeError),
        (None, 100, TypeError),
        (100, None, TypeError),
        ([], 100, TypeError),
        (100, {}, TypeError),
    ],
)
def test_invalid_disk_usage(used, available, error):
    """Reject invalid disk capacity arguments."""

    with pytest.raises(error):
        calculate_disk_usage(used, available)


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (0, "OK"),
        (0.001, "OK"),
        (25, "OK"),
        (50, "OK"),
        (79.99, "OK"),
        (79.999999, "OK"),
        (80, "WARNING"),
        (80.000001, "WARNING"),
        (85, "WARNING"),
        (89.99, "WARNING"),
        (89.999999, "WARNING"),
        (90, "CRITICAL"),
        (90.000001, "CRITICAL"),
        (95, "CRITICAL"),
        (99.999999, "CRITICAL"),
        (100, "CRITICAL"),
        (None, "UNKNOWN"),
    ],
)
def test_disk_status(usage, expected):
    """Verify default disk threshold classification."""

    assert get_disk_status(usage) == expected


@pytest.mark.parametrize(
    ("usage", "warning", "critical", "expected"),
    [
        (49.99, 50, 75, "OK"),
        (50, 50, 75, "WARNING"),
        (74.99, 50, 75, "WARNING"),
        (75, 50, 75, "CRITICAL"),
        (0, 0, 100, "WARNING"),
        (99.99, 0, 100, "WARNING"),
        (100, 0, 100, "CRITICAL"),
        (80.49, 80.5, 90.5, "OK"),
        (80.5, 80.5, 90.5, "WARNING"),
        (90.5, 80.5, 90.5, "CRITICAL"),
        (None, 60, 85, "UNKNOWN"),
    ],
)
def test_custom_disk_thresholds(usage, warning, critical, expected):
    """Verify configurable disk thresholds."""

    assert get_disk_status(usage, warning, critical) == expected


@pytest.mark.parametrize(
    "usage",
    [None, 0, 25, 79.99, 80, 85, 90, 95, 100],
)
def test_read_only_disk_status(usage):
    """Avoid capacity alerts for read-only filesystems."""

    assert get_disk_status(usage, read_only=True) == "READ_ONLY"


@pytest.mark.parametrize(
    "read_only",
    [0, 1, -1, "true", "false", None, [], {}, 1.0],
)
def test_invalid_read_only_flag(read_only):
    """Require a genuine boolean read-only flag."""

    with pytest.raises(TypeError, match="Read-only flag"):
        get_disk_status(50, read_only=read_only)


@pytest.mark.parametrize(
    ("usage", "error"),
    [
        (-1, ValueError),
        (-0.001, ValueError),
        (100.001, ValueError),
        (101, ValueError),
        (float("nan"), ValueError),
        (float("inf"), ValueError),
        (float("-inf"), ValueError),
        (True, TypeError),
        (False, TypeError),
        ("80", TypeError),
        ([], TypeError),
        ({}, TypeError),
    ],
)
def test_invalid_disk_status(usage, error):
    """Reject invalid utilization percentages."""

    with pytest.raises(error):
        get_disk_status(usage)


@pytest.mark.parametrize(
    ("warning", "critical", "error"),
    [
        (-1, 90, ValueError),
        (80, 101, ValueError),
        (90, 80, ValueError),
        (80, 80, ValueError),
        (0, 0, ValueError),
        (100, 100, ValueError),
        (float("nan"), 90, ValueError),
        (80, float("inf"), ValueError),
        (True, 90, TypeError),
        (80, False, TypeError),
        ("80", 90, TypeError),
        (80, "90", TypeError),
        (None, 90, TypeError),
        (80, None, TypeError),
    ],
)
def test_invalid_disk_thresholds(warning, critical, error):
    """Reject invalid disk threshold configurations."""

    with pytest.raises(error):
        get_disk_status(50, warning, critical)


@pytest.mark.parametrize(
    ("usage", "read_only"),
    [
        (None, False),
        (None, True),
        (100, True),
    ],
)
def test_threshold_validation_for_special_states(usage, read_only):
    """Validate thresholds even for special filesystem states."""

    with pytest.raises(ValueError):
        get_disk_status(usage, 90, 80, read_only=read_only)


def test_read_only_rejects_invalid_usage():
    """Validate utilization before returning read-only status."""

    with pytest.raises(ValueError):
        get_disk_status(101, read_only=True)


def test_disk_metrics(disk_sample):
    """Verify all filesystem metrics from a single snapshot."""

    with patch(STATVFS_TARGET, return_value=disk_sample) as statvfs:
        metrics = collect_disk_metrics()

    statvfs.assert_called_once_with("/")

    assert metrics == {
        "path": "/",
        "read_only": False,
        "total_bytes": 4096000,
        "used_bytes": 3276800,
        "free_bytes": 819200,
        "available_bytes": 614400,
        "reserved_bytes": 204800,
        "total_gib": 4096000 / GIB,
        "used_gib": 3276800 / GIB,
        "free_gib": 819200 / GIB,
        "available_gib": 614400 / GIB,
        "reserved_gib": 204800 / GIB,
        "usage_percent": pytest.approx(84.21052631578948, rel=1e-12),
    }


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/", "/"),
        ("/home", "/home"),
        ("/tmp", "/tmp"),
        ("/var/log", "/var/log"),
        ("/data storage", "/data storage"),
        (".", "."),
        ("relative/path", "relative/path"),
        (Path("/home"), "/home"),
        (Path("/var/log"), "/var/log"),
        (Path("."), "."),
    ],
)
def test_filesystem_paths(disk_sample, path, expected):
    """Support string and PathLike filesystem paths."""

    with patch(STATVFS_TARGET, return_value=disk_sample) as statvfs:
        metrics = collect_disk_metrics(path)

    statvfs.assert_called_once_with(expected)

    assert metrics["path"] == expected
    assert isinstance(metrics["path"], str)


@pytest.mark.parametrize(
    ("path", "error"),
    [
        ("", ValueError),
        (" ", ValueError),
        ("   ", ValueError),
        ("\t", ValueError),
        ("\n", ValueError),
        ("\x00", ValueError),
        ("/tmp\x00file", ValueError),
        (b"/tmp", TypeError),
        (None, TypeError),
        (123, TypeError),
        (True, TypeError),
        ([], TypeError),
        ({}, TypeError),
    ],
)
def test_invalid_filesystem_paths(path, error):
    """Reject invalid paths before querying the filesystem."""

    with patch(STATVFS_TARGET) as statvfs:
        with pytest.raises(error):
            collect_disk_metrics(path)

    statvfs.assert_not_called()


@pytest.mark.parametrize(
    "error",
    [
        FileNotFoundError("Path not found"),
        PermissionError("Permission denied"),
        NotADirectoryError("Not a directory"),
        OSError("Filesystem unavailable"),
    ],
)
def test_filesystem_errors(error):
    """Preserve the original filesystem exception as the cause."""

    with patch(STATVFS_TARGET, side_effect=error) as statvfs:
        with pytest.raises(RuntimeError, match="Unable to collect") as exc:
            collect_disk_metrics("/unavailable")

    statvfs.assert_called_once_with("/unavailable")

    assert exc.value.__cause__ is error
    assert "/unavailable" in str(exc.value)


@pytest.mark.parametrize(
    ("attribute", "value", "error"),
    [
        ("f_frsize", 0, ValueError),
        ("f_frsize", -1, ValueError),
        ("f_frsize", True, TypeError),
        ("f_frsize", 4096.5, TypeError),
        ("f_frsize", None, TypeError),
        ("f_blocks", -1, ValueError),
        ("f_blocks", True, TypeError),
        ("f_blocks", 1000.5, TypeError),
        ("f_blocks", "1000", TypeError),
        ("f_bfree", -1, ValueError),
        ("f_bfree", False, TypeError),
        ("f_bfree", 200.5, TypeError),
        ("f_bfree", None, TypeError),
        ("f_bavail", -1, ValueError),
        ("f_bavail", True, TypeError),
        ("f_bavail", 150.5, TypeError),
        ("f_bavail", "150", TypeError),
    ],
)
def test_invalid_filesystem_statistics(disk_sample, attribute, value, error):
    """Reject invalid filesystem counters and fragment sizes."""

    setattr(disk_sample, attribute, value)

    with patch(STATVFS_TARGET, return_value=disk_sample):
        with pytest.raises(error):
            collect_disk_metrics()


@pytest.mark.parametrize(
    ("total", "free", "available", "message"),
    [
        (100, 101, 50, "Free blocks cannot exceed total blocks"),
        (100, 50, 51, "Available blocks cannot exceed free blocks"),
        (0, 1, 0, "Free blocks cannot exceed total blocks"),
        (100, 0, 1, "Available blocks cannot exceed free blocks"),
    ],
)
def test_inconsistent_filesystem_statistics(
    disk_sample, total, free, available, message
):
    """Reject logically inconsistent filesystem statistics."""

    disk_sample.f_blocks = total
    disk_sample.f_bfree = free
    disk_sample.f_bavail = available

    with patch(STATVFS_TARGET, return_value=disk_sample):
        with pytest.raises(ValueError, match=message):
            collect_disk_metrics()


@pytest.mark.parametrize(
    "fragment_size",
    [512, 1024, 2048, 4096, 8192, 65536],
)
def test_filesystem_fragment_sizes(disk_sample, fragment_size):
    """Calculate byte counts using the reported fragment size."""

    disk_sample.f_frsize = fragment_size

    with patch(STATVFS_TARGET, return_value=disk_sample):
        metrics = collect_disk_metrics()

    assert metrics["total_bytes"] == 1000 * fragment_size
    assert metrics["used_bytes"] == 800 * fragment_size
    assert metrics["free_bytes"] == 200 * fragment_size
    assert metrics["available_bytes"] == 150 * fragment_size
    assert metrics["reserved_bytes"] == 50 * fragment_size


@pytest.mark.parametrize(
    ("flags", "expected"),
    [
        (0, False),
        (os.ST_RDONLY, True),
        (os.ST_NOSUID, False),
        (os.ST_RDONLY | os.ST_NOSUID, True),
    ],
)
def test_filesystem_read_only_flags(disk_sample, flags, expected):
    """Detect read-only filesystems using bitwise flag checks."""

    disk_sample.f_flag = flags

    with patch(STATVFS_TARGET, return_value=disk_sample):
        metrics = collect_disk_metrics()

    assert metrics["read_only"] is expected


def test_disk_capacity_invariants(disk_sample):
    """Verify relationships between filesystem capacity counters."""

    with patch(STATVFS_TARGET, return_value=disk_sample):
        metrics = collect_disk_metrics()

    assert metrics["total_bytes"] == (metrics["used_bytes"] + metrics["free_bytes"])

    assert metrics["free_bytes"] == (
        metrics["available_bytes"] + metrics["reserved_bytes"]
    )

    assert metrics["available_bytes"] <= metrics["free_bytes"]
    assert metrics["free_bytes"] <= metrics["total_bytes"]


def test_disk_report(disk_sample):
    """Verify the complete default disk report."""

    with patch(STATVFS_TARGET, return_value=disk_sample) as statvfs:
        report = get_disk_report()

    statvfs.assert_called_once_with("/")

    assert report["path"] == "/"
    assert report["status"] == "WARNING"
    assert report["warning_threshold"] == 80.0
    assert report["critical_threshold"] == 90.0
    assert report["read_only"] is False
    assert report["usage_percent"] == pytest.approx(84.21052631578948)

    assert set(report) == {
        "path",
        "read_only",
        "total_bytes",
        "used_bytes",
        "free_bytes",
        "available_bytes",
        "reserved_bytes",
        "total_gib",
        "used_gib",
        "free_gib",
        "available_gib",
        "reserved_gib",
        "usage_percent",
        "status",
        "warning_threshold",
        "critical_threshold",
    }


@pytest.mark.parametrize(
    ("total", "free", "available", "flags", "usage", "status"),
    [
        (100, 100, 100, 0, 0.0, "OK"),
        (100, 50, 50, 0, 50.0, "OK"),
        (100, 20, 20, 0, 80.0, "WARNING"),
        (100, 15, 15, 0, 85.0, "WARNING"),
        (100, 10, 10, 0, 90.0, "CRITICAL"),
        (100, 5, 5, 0, 95.0, "CRITICAL"),
        (100, 0, 0, 0, 100.0, "CRITICAL"),
        (100, 5, 0, 0, 100.0, "CRITICAL"),
        (100, 100, 0, 0, None, "UNKNOWN"),
        (0, 0, 0, 0, None, "UNKNOWN"),
        (100, 0, 0, os.ST_RDONLY, 100.0, "READ_ONLY"),
        (100, 50, 50, os.ST_RDONLY, 50.0, "READ_ONLY"),
        (0, 0, 0, os.ST_RDONLY, None, "READ_ONLY"),
    ],
)
def test_disk_report_scenarios(
    disk_sample, total, free, available, flags, usage, status
):
    """Simulate normal, critical and special filesystem states."""

    disk_sample.f_blocks = total
    disk_sample.f_bfree = free
    disk_sample.f_bavail = available
    disk_sample.f_flag = flags

    with patch(STATVFS_TARGET, return_value=disk_sample):
        report = get_disk_report("/simulated")

    assert report["path"] == "/simulated"
    assert report["status"] == status
    assert report["usage_percent"] == usage
    assert report["reserved_bytes"] == (free - available) * 4096


@pytest.mark.parametrize(
    ("warning", "critical", "expected"),
    [
        (85, 95, "OK"),
        (80, 90, "WARNING"),
        (70, 80, "CRITICAL"),
        (84.2, 84.3, "WARNING"),
        (84.22, 90, "OK"),
    ],
)
def test_disk_report_custom_thresholds(disk_sample, warning, critical, expected):
    """Apply custom thresholds without rounding utilization."""

    with patch(STATVFS_TARGET, return_value=disk_sample):
        report = get_disk_report("/data", warning, critical)

    assert report["status"] == expected
    assert report["warning_threshold"] == warning
    assert report["critical_threshold"] == critical


@pytest.mark.parametrize(
    ("warning", "critical", "error"),
    [
        (90, 80, ValueError),
        (80, 80, ValueError),
        (-1, 90, ValueError),
        (80, 101, ValueError),
        (True, 90, TypeError),
        (80, "90", TypeError),
    ],
)
def test_disk_report_invalid_thresholds(warning, critical, error):
    """Reject invalid thresholds before filesystem access."""

    with patch(STATVFS_TARGET) as statvfs:
        with pytest.raises(error):
            get_disk_report("/", warning, critical)

    statvfs.assert_not_called()


def test_disk_report_pathlike(disk_sample):
    """Support Path objects when generating reports."""

    with patch(STATVFS_TARGET, return_value=disk_sample) as statvfs:
        report = get_disk_report(Path("/data"))

    statvfs.assert_called_once_with("/data")

    assert report["path"] == "/data"


@pytest.mark.parametrize(
    ("total", "free", "available", "flags"),
    [
        (100, 50, 50, 0),
        (100, 0, 0, 0),
        (0, 0, 0, 0),
        (100, 0, 0, os.ST_RDONLY),
    ],
)
def test_disk_report_json_serialization(disk_sample, total, free, available, flags):
    """Ensure disk reports support strict JSON serialization."""

    disk_sample.f_blocks = total
    disk_sample.f_bfree = free
    disk_sample.f_bavail = available
    disk_sample.f_flag = flags

    with patch(STATVFS_TARGET, return_value=disk_sample):
        report = get_disk_report()

    serialized = json.dumps(report, allow_nan=False)
    restored = json.loads(serialized)

    assert restored == report


def test_disk_report_propagates_filesystem_errors():
    """Propagate collection failures through the report interface."""

    error = PermissionError("Permission denied")

    with patch(STATVFS_TARGET, side_effect=error):
        with pytest.raises(RuntimeError) as exc:
            get_disk_report("/restricted")

    assert exc.value.__cause__ is error
