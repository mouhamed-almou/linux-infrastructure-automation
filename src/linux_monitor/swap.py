"""Linux swap capacity and utilization monitoring."""

from typing import Literal, TypedDict

import psutil

from linux_monitor.memory import bytes_to_gib
from linux_monitor.thresholds import (
    ResourceStatus,
    evaluate_status,
    validate_thresholds,
)

DEFAULT_WARNING = 50.0
DEFAULT_CRITICAL = 80.0

SwapStatus = ResourceStatus | Literal["DISABLED"]


class SwapMetrics(TypedDict):
    """Swap capacity and cumulative transfer metrics."""

    enabled: bool
    total_bytes: int
    used_bytes: int
    free_bytes: int
    total_gib: float
    used_gib: float
    free_gib: float
    usage_percent: float
    swap_in_bytes: int
    swap_out_bytes: int


class SwapReport(SwapMetrics):
    """Swap metrics with configurable threshold evaluation."""

    status: SwapStatus
    warning_threshold: float
    critical_threshold: float


def _validate_counter(value: int, name: str) -> None:
    """Validate a non-negative integer counter."""

    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")

    if value < 0:
        raise ValueError(f"{name} cannot be negative")


def calculate_swap_usage(total: int, used: int) -> float:
    """Calculate swap occupancy without premature rounding."""

    _validate_counter(total, "Total swap")
    _validate_counter(used, "Used swap")

    if used > total:
        raise ValueError("Used swap cannot exceed total swap")

    if total == 0:
        return 0.0

    return used * 100 / total


def get_swap_status(
    usage: float,
    enabled: bool,
    warning: float = DEFAULT_WARNING,
    critical: float = DEFAULT_CRITICAL,
) -> SwapStatus:
    """Classify swap utilization or report disabled swap."""

    if not isinstance(enabled, bool):
        raise TypeError("Enabled must be a boolean")

    status = evaluate_status(
        usage=usage,
        warning=warning,
        critical=critical,
        resource="SWAP",
    )

    if not enabled:
        if usage != 0:
            raise ValueError("Disabled swap must have zero usage")

        return "DISABLED"

    return status


def collect_swap_metrics() -> SwapMetrics:
    """Collect swap capacity and cumulative transfer counters."""

    try:
        swap = psutil.swap_memory()
    except (OSError, psutil.Error) as exc:
        raise RuntimeError("Unable to collect swap metrics") from exc

    try:
        total = swap.total
        used = swap.used
        free = swap.free
        swap_in = swap.sin
        swap_out = swap.sout

        usage = calculate_swap_usage(total, used)

        _validate_counter(free, "Free swap")
        _validate_counter(swap_in, "Swap in")
        _validate_counter(swap_out, "Swap out")

        if used + free != total:
            raise ValueError("Inconsistent swap capacity metrics")

    except (AttributeError, TypeError, ValueError) as exc:
        raise RuntimeError("Invalid swap metrics") from exc

    return {
        "enabled": total > 0,
        "total_bytes": total,
        "used_bytes": used,
        "free_bytes": free,
        "total_gib": bytes_to_gib(total),
        "used_gib": bytes_to_gib(used),
        "free_gib": bytes_to_gib(free),
        "usage_percent": usage,
        "swap_in_bytes": swap_in,
        "swap_out_bytes": swap_out,
    }


def get_swap_report(
    warning: float = DEFAULT_WARNING,
    critical: float = DEFAULT_CRITICAL,
) -> SwapReport:
    """Generate a JSON-compatible swap occupancy report."""

    validate_thresholds(warning, critical)

    metrics = collect_swap_metrics()

    status = get_swap_status(
        usage=metrics["usage_percent"],
        enabled=metrics["enabled"],
        warning=warning,
        critical=critical,
    )

    return {
        **metrics,
        "status": status,
        "warning_threshold": warning,
        "critical_threshold": critical,
    }
