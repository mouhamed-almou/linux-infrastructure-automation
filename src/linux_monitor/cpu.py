"""CPU resource monitoring and threshold evaluation."""

from math import isfinite
from statistics import mean
from typing import Literal, TypedDict

import psutil

CPUStatus = Literal["OK", "WARNING", "CRITICAL"]

DEFAULT_WARNING = 70.0
DEFAULT_CRITICAL = 90.0
DEFAULT_INTERVAL = 1.0


class CPUMetrics(TypedDict):
    """CPU metrics collected from the operating system."""

    logical_cpus: int
    physical_cores: int | None
    usage_percent: float
    per_cpu_percent: list[float]


class CPUReport(CPUMetrics):
    """CPU metrics with threshold evaluation."""

    status: CPUStatus
    warning_threshold: float
    critical_threshold: float


def validate_thresholds(
    warning: float,
    critical: float,
) -> None:
    """Validate CPU warning and critical thresholds."""

    if not 0 <= warning < critical <= 100:
        raise ValueError("Thresholds must satisfy 0 <= warning < critical <= 100")


def get_cpu_status(
    usage: float,
    warning: float = DEFAULT_WARNING,
    critical: float = DEFAULT_CRITICAL,
) -> CPUStatus:
    """Classify CPU usage according to configured thresholds."""

    validate_thresholds(warning, critical)

    if not 0 <= usage <= 100:
        raise ValueError("CPU usage must be between 0 and 100")

    if usage >= critical:
        return "CRITICAL"

    if usage >= warning:
        return "WARNING"

    return "OK"


def collect_cpu_metrics(
    interval: float = DEFAULT_INTERVAL,
) -> CPUMetrics:
    """Collect CPU metrics using a single sampling interval."""

    if not isfinite(interval) or interval <= 0:
        raise ValueError("Sampling interval must be positive and finite")

    try:
        per_cpu = psutil.cpu_percent(
            interval=interval,
            percpu=True,
        )
    except (OSError, psutil.Error) as exc:
        raise RuntimeError("Unable to collect CPU usage") from exc

    if not per_cpu:
        raise RuntimeError("No CPU utilization data available")

    if not all(0 <= value <= 100 for value in per_cpu):
        raise RuntimeError("Invalid CPU utilization data")

    try:
        physical_cores = psutil.cpu_count(logical=False)
    except (OSError, psutil.Error, NotImplementedError):
        physical_cores = None

    return {
        "logical_cpus": len(per_cpu),
        "physical_cores": physical_cores,
        "usage_percent": round(mean(per_cpu), 2),
        "per_cpu_percent": per_cpu,
    }


def get_cpu_report(
    interval: float = DEFAULT_INTERVAL,
    warning: float = DEFAULT_WARNING,
    critical: float = DEFAULT_CRITICAL,
) -> CPUReport:
    """Generate a JSON-compatible CPU monitoring report."""

    validate_thresholds(warning, critical)

    metrics = collect_cpu_metrics(interval)

    status = get_cpu_status(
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
