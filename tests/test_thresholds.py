"""Unit tests for shared resource threshold validation."""

import pytest

from linux_monitor.thresholds import (
    evaluate_status,
    validate_number,
    validate_thresholds,
)


@pytest.mark.parametrize(
    "value",
    [0, 1, 50, 100, 25.5, 99.99],
)
def test_valid_numeric_values(value):
    """Accept integer and floating-point values."""

    assert validate_number(value, "Test value") is None


@pytest.mark.parametrize(
    "value",
    [True, False, None, "70", [], {}, ()],
)
def test_invalid_numeric_types(value):
    """Reject booleans and non-numeric types."""

    with pytest.raises(TypeError, match="must be a number"):
        validate_number(value, "Test value")


@pytest.mark.parametrize(
    ("warning", "critical"),
    [
        (0, 100),
        (70, 90),
        (75, 90),
        (80, 95),
        (50.5, 85.5),
    ],
)
def test_valid_thresholds(warning, critical):
    """Accept valid threshold combinations."""

    assert validate_thresholds(warning, critical) is None


@pytest.mark.parametrize(
    ("warning", "critical"),
    [
        (-1, 90),
        (70, 101),
        (90, 70),
        (80, 80),
        (0, 0),
        (100, 100),
        (float("nan"), 90),
        (70, float("nan")),
        (float("-inf"), 90),
        (70, float("inf")),
    ],
)
def test_invalid_thresholds(warning, critical):
    """Reject invalid threshold ranges."""

    with pytest.raises(ValueError, match="Thresholds"):
        validate_thresholds(warning, critical)


@pytest.mark.parametrize(
    ("usage", "warning", "critical", "expected"),
    [
        (0, 70, 90, "OK"),
        (69.99, 70, 90, "OK"),
        (70, 70, 90, "WARNING"),
        (89.99, 70, 90, "WARNING"),
        (90, 70, 90, "CRITICAL"),
        (100, 70, 90, "CRITICAL"),
        (74.99, 75, 90, "OK"),
        (75, 75, 90, "WARNING"),
        (90, 75, 90, "CRITICAL"),
        (50, 50, 80, "WARNING"),
        (80, 50, 80, "CRITICAL"),
        (95, 80, 95, "CRITICAL"),
        (0, 0, 100, "WARNING"),
        (100, 0, 100, "CRITICAL"),
    ],
)
def test_resource_status(usage, warning, critical, expected):
    """Verify threshold classification for different resources."""

    result = evaluate_status(
        usage=usage,
        warning=warning,
        critical=critical,
    )

    assert result == expected


@pytest.mark.parametrize(
    "usage",
    [-1, 101, float("nan"), float("inf"), float("-inf")],
)
def test_invalid_usage_range(usage):
    """Reject utilization outside the allowed percentage range."""

    with pytest.raises(ValueError, match="usage must be between"):
        evaluate_status(usage, 70, 90)


@pytest.mark.parametrize(
    "usage",
    [True, False, None, "50"],
)
def test_invalid_usage_type(usage):
    """Reject non-numeric utilization values."""

    with pytest.raises(TypeError, match="must be a number"):
        evaluate_status(usage, 70, 90)


@pytest.mark.parametrize(
    "resource",
    ["CPU", "RAM", "SWAP", "DISK"],
)
def test_resource_error_message(resource):
    """Include the resource name in validation errors."""

    with pytest.raises(ValueError, match=f"{resource} usage"):
        evaluate_status(-1, 70, 90, resource=resource)


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (69.996875, "OK"),
        (70.000001, "WARNING"),
        (89.996875, "WARNING"),
        (90.000001, "CRITICAL"),
    ],
)
def test_threshold_precision(usage, expected):
    """Preserve precision near threshold boundaries."""

    assert evaluate_status(usage, 70, 90) == expected
