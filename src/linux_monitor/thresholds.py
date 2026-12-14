"""Shared numeric validation and resource threshold evaluation."""

from typing import Literal

ResourceStatus = Literal["OK", "WARNING", "CRITICAL"]


def validate_number(value: float, name: str) -> None:
    """Reject booleans and non-numeric input values."""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")


def validate_thresholds(
    warning: float,
    critical: float,
) -> None:
    """Validate warning and critical percentage thresholds."""

    validate_number(warning, "Warning threshold")
    validate_number(critical, "Critical threshold")

    if not 0 <= warning < critical <= 100:
        raise ValueError("Thresholds must satisfy 0 <= warning < critical <= 100")


def evaluate_status(
    usage: float,
    warning: float,
    critical: float,
    resource: str = "Resource",
) -> ResourceStatus:
    """Classify resource utilization using configurable thresholds."""

    validate_thresholds(warning, critical)
    validate_number(usage, f"{resource} usage")

    if not 0 <= usage <= 100:
        raise ValueError(f"{resource} usage must be between 0 and 100")

    if usage >= critical:
        return "CRITICAL"

    if usage >= warning:
        return "WARNING"

    return "OK"
