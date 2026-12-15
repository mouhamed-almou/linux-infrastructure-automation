"""Measure Linux swap transfer activity over time."""

import time
from math import isfinite
from typing import Literal, TypedDict

from linux_monitor.swap import (
    DEFAULT_CRITICAL,
    DEFAULT_WARNING,
    SwapReport,
    get_swap_report,
)
from linux_monitor.thresholds import validate_number

DEFAULT_INTERVAL = 1.0

ActivityStatus = Literal["IDLE", "ACTIVE", "DISABLED"]


class SwapActivity(TypedDict):
    """Swap transfer activity during a sampling interval."""

    sampling_interval_seconds: float
    swap_in_delta_bytes: int
    swap_out_delta_bytes: int
    swap_in_bytes_per_second: float
    swap_out_bytes_per_second: float
    activity: ActivityStatus


class SwapActivityReport(SwapReport, SwapActivity):
    """Combined swap capacity and activity report."""


def validate_interval(interval: float) -> None:
    """Validate a positive and finite sampling interval."""

    validate_number(interval, "Sampling interval")

    if not isfinite(interval) or interval <= 0:
        raise ValueError("Sampling interval must be positive and finite")


def calculate_transfer_rate(
    previous: int,
    current: int,
    elapsed: float,
) -> float:
    """Calculate bytes transferred per second."""

    validate_interval(elapsed)

    for value in (previous, current):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("Transfer counters must be integers")

        if value < 0:
            raise ValueError("Transfer counters cannot be negative")

    if current < previous:
        raise ValueError("Transfer counter decreased or was reset")

    return (current - previous) / elapsed


def get_swap_activity_report(
    interval: float = DEFAULT_INTERVAL,
    warning: float = DEFAULT_WARNING,
    critical: float = DEFAULT_CRITICAL,
) -> SwapActivityReport:
    """Collect swap occupancy and measure live transfer rates."""

    validate_interval(interval)

    first = get_swap_report(
        warning=warning,
        critical=critical,
    )

    if not first["enabled"]:
        return {
            **first,
            "sampling_interval_seconds": 0.0,
            "swap_in_delta_bytes": 0,
            "swap_out_delta_bytes": 0,
            "swap_in_bytes_per_second": 0.0,
            "swap_out_bytes_per_second": 0.0,
            "activity": "DISABLED",
        }

    start = time.monotonic()

    time.sleep(interval)

    second = get_swap_report(
        warning=warning,
        critical=critical,
    )

    elapsed = time.monotonic() - start

    if not second["enabled"]:
        raise RuntimeError("Swap was disabled during sampling")

    if first["total_bytes"] != second["total_bytes"]:
        raise RuntimeError("Swap capacity changed during sampling")

    try:
        swap_in_rate = calculate_transfer_rate(
            first["swap_in_bytes"],
            second["swap_in_bytes"],
            elapsed,
        )

        swap_out_rate = calculate_transfer_rate(
            first["swap_out_bytes"],
            second["swap_out_bytes"],
            elapsed,
        )

    except ValueError as exc:
        raise RuntimeError("Invalid swap activity sample") from exc

    swap_in_delta = second["swap_in_bytes"] - first["swap_in_bytes"]
    swap_out_delta = second["swap_out_bytes"] - first["swap_out_bytes"]

    activity: ActivityStatus

    if swap_in_delta > 0 or swap_out_delta > 0:
        activity = "ACTIVE"
    else:
        activity = "IDLE"

    return {
        **second,
        "sampling_interval_seconds": elapsed,
        "swap_in_delta_bytes": swap_in_delta,
        "swap_out_delta_bytes": swap_out_delta,
        "swap_in_bytes_per_second": swap_in_rate,
        "swap_out_bytes_per_second": swap_out_rate,
        "activity": activity,
    }
