"""Linux physical memory monitoring and threshold evaluation."""

from typing import TypedDict

import psutil

from linux_monitor.thresholds import (
    ResourceStatus,
    evaluate_status,
    validate_thresholds,
)

DEFAULT_WARNING = 75.0
DEFAULT_CRITICAL = 90.0
BYTES_PER_GIB = 1024**3


class MemoryMetrics(TypedDict):
    """Physical memory metrics collected from the operating system."""

    total_bytes: int
    available_bytes: int
    used_bytes: int
    free_bytes: int
    cached_bytes: int | None
    buffers_bytes: int | None
    shared_bytes: int | None
    total_gib: float
    available_gib: float
    used_gib: float
    free_gib: float
    usage_percent: float


class MemoryReport(MemoryMetrics):
    """Physical memory metrics with threshold evaluation."""

    status: ResourceStatus
    warning_threshold: float
    critical_threshold: float


def _validate_bytes(value: int, name: str) -> None:
    """Validate a non-negative integer byte count."""

    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")

    if value < 0:
        raise ValueError(f"{name} cannot be negative")


def _optional_bytes(
    value: int | None,
    name: str,
    total: int,
) -> int | None:
    """Validate an optional metric against total physical memory."""

    if value is None:
        return None

    _validate_bytes(value, name)

    if value > total:
        return None

    return value


def bytes_to_gib(value: int) -> float:
    """Convert bytes to gibibytes without display rounding."""

    _validate_bytes(value, "Memory value")

    return value / BYTES_PER_GIB


def calculate_memory_usage(
    total: int,
    available: int,
) -> float:
    """Calculate memory usage based on available physical memory."""

    _validate_bytes(total, "Total memory")
    _validate_bytes(available, "Available memory")

    if total == 0:
        raise ValueError("Total memory must be greater than zero")

    if available > total:
        raise ValueError("Available memory cannot exceed total memory")

    return (total - available) * 100 / total


def get_memory_status(
    usage: float,
    warning: float = DEFAULT_WARNING,
    critical: float = DEFAULT_CRITICAL,
) -> ResourceStatus:
    """Classify physical memory utilization."""

    return evaluate_status(
        usage=usage,
        warning=warning,
        critical=critical,
        resource="RAM",
    )


def collect_memory_metrics() -> MemoryMetrics:
    """Collect and validate physical memory metrics."""

    try:
        memory = psutil.virtual_memory()
    except (OSError, psutil.Error) as exc:
        raise RuntimeError("Unable to collect memory metrics") from exc

    try:
        total = memory.total
        available = memory.available
        used = memory.used
        free = memory.free

        usage = calculate_memory_usage(total, available)

        _validate_bytes(used, "Used memory")
        _validate_bytes(free, "Free memory")

        if used > total or free > total:
            raise ValueError("Memory values cannot exceed total memory")

        cached = _optional_bytes(
            getattr(memory, "cached", None), "Cached memory", total
        )

        buffers = _optional_bytes(
            getattr(memory, "buffers", None), "Memory buffers", total
        )

        shared = _optional_bytes(
            getattr(memory, "shared", None), "Shared memory", total
        )

    except (AttributeError, TypeError, ValueError) as exc:
        raise RuntimeError("Invalid memory metrics") from exc

    return {
        "total_bytes": total,
        "available_bytes": available,
        "used_bytes": used,
        "free_bytes": free,
        "cached_bytes": cached,
        "buffers_bytes": buffers,
        "shared_bytes": shared,
        "total_gib": bytes_to_gib(total),
        "available_gib": bytes_to_gib(available),
        "used_gib": bytes_to_gib(used),
        "free_gib": bytes_to_gib(free),
        "usage_percent": usage,
    }


def get_memory_report(
    warning: float = DEFAULT_WARNING,
    critical: float = DEFAULT_CRITICAL,
) -> MemoryReport:
    """Generate a JSON-compatible physical memory report."""

    validate_thresholds(warning, critical)

    metrics = collect_memory_metrics()

    status = get_memory_status(
        usage=metrics["usage_percent"],
        warning=warning,
        critical=critical,
    )

    return {
        **metrics,
        "status": status,
        "warning_threshold": warning,
        "critical_threshold": critical,
    }
