"""Linux filesystem capacity monitoring and threshold evaluation."""

import os
from typing import Literal, TypedDict

from linux_monitor.thresholds import (
    ResourceStatus,
    evaluate_status,
    validate_thresholds,
)
from linux_monitor.units import bytes_to_gib, validate_bytes

DEFAULT_WARNING = 80.0
DEFAULT_CRITICAL = 90.0

DiskStatus = ResourceStatus | Literal["READ_ONLY", "UNKNOWN"]


class DiskMetrics(TypedDict):
    """Filesystem capacity metrics from a single snapshot."""

    path: str
    read_only: bool
    total_bytes: int
    used_bytes: int
    free_bytes: int
    available_bytes: int
    reserved_bytes: int
    total_gib: float
    used_gib: float
    free_gib: float
    available_gib: float
    reserved_gib: float
    usage_percent: float | None


class DiskReport(DiskMetrics):
    """Filesystem capacity metrics and threshold status."""

    status: DiskStatus
    warning_threshold: float
    critical_threshold: float


def calculate_disk_usage(
    used: int,
    available: int,
) -> float | None:
    """Calculate utilization using user-accessible capacity."""

    validate_bytes(used, "Used disk space")
    validate_bytes(available, "Available disk space")

    usable = used + available

    if usable == 0:
        return None

    return used * 100 / usable


def get_disk_status(
    usage: float | None,
    warning: float = DEFAULT_WARNING,
    critical: float = DEFAULT_CRITICAL,
    *,
    read_only: bool = False,
) -> DiskStatus:
    """Evaluate disk utilization without display rounding."""

    validate_thresholds(warning, critical)

    if not isinstance(read_only, bool):
        raise TypeError("Read-only flag must be a boolean")

    if usage is None:
        return "READ_ONLY" if read_only else "UNKNOWN"

    status = evaluate_status(
        usage,
        warning,
        critical,
        resource="Disk",
    )

    if read_only:
        return "READ_ONLY"

    return status


def collect_disk_metrics(
    path: str | os.PathLike[str] = "/",
) -> DiskMetrics:
    """Collect filesystem capacity metrics for an existing path."""

    filesystem_path = os.fspath(path)

    if not isinstance(filesystem_path, str):
        raise TypeError("Filesystem path must be a string")

    if not filesystem_path.strip():
        raise ValueError("Filesystem path cannot be empty")

    if "\x00" in filesystem_path:
        raise ValueError("Filesystem path contains a null byte")

    try:
        stats = os.statvfs(filesystem_path)
    except OSError as error:
        raise RuntimeError(
            f"Unable to collect disk metrics for {filesystem_path!r}"
        ) from error

    fragment_size = stats.f_frsize

    validate_bytes(fragment_size, "Fragment size")
    validate_bytes(stats.f_blocks, "Total block count")
    validate_bytes(stats.f_bfree, "Free block count")
    validate_bytes(stats.f_bavail, "Available block count")

    if fragment_size == 0:
        raise ValueError("Fragment size must be greater than zero")

    if stats.f_bfree > stats.f_blocks:
        raise ValueError("Free blocks cannot exceed total blocks")

    if stats.f_bavail > stats.f_bfree:
        raise ValueError("Available blocks cannot exceed free blocks")

    total = stats.f_blocks * fragment_size
    free = stats.f_bfree * fragment_size
    available = stats.f_bavail * fragment_size

    used = total - free
    reserved = free - available

    usage = calculate_disk_usage(used, available)

    read_only = bool(stats.f_flag & os.ST_RDONLY)

    return {
        "path": filesystem_path,
        "read_only": read_only,
        "total_bytes": total,
        "used_bytes": used,
        "free_bytes": free,
        "available_bytes": available,
        "reserved_bytes": reserved,
        "total_gib": bytes_to_gib(total),
        "used_gib": bytes_to_gib(used),
        "free_gib": bytes_to_gib(free),
        "available_gib": bytes_to_gib(available),
        "reserved_gib": bytes_to_gib(reserved),
        "usage_percent": usage,
    }


def get_disk_report(
    path: str | os.PathLike[str] = "/",
    warning: float = DEFAULT_WARNING,
    critical: float = DEFAULT_CRITICAL,
) -> DiskReport:
    """Generate a JSON-compatible filesystem capacity report."""

    validate_thresholds(warning, critical)

    metrics = collect_disk_metrics(path)

    status = get_disk_status(
        metrics["usage_percent"],
        warning,
        critical,
        read_only=metrics["read_only"],
    )

    return {
        **metrics,
        "status": status,
        "warning_threshold": warning,
        "critical_threshold": critical,
    }
