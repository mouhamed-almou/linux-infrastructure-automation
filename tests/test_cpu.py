"""Unit tests for CPU monitoring."""

import json
from unittest.mock import patch

import psutil
import pytest

from linux_monitor.cpu import (
    collect_cpu_metrics,
    get_cpu_report,
    get_cpu_status,
    validate_thresholds,
)


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (0, "OK"),
        (25, "OK"),
        (69.9, "OK"),
        (70, "WARNING"),
        (85, "WARNING"),
        (89.9, "WARNING"),
        (90, "CRITICAL"),
        (95, "CRITICAL"),
        (100, "CRITICAL"),
    ],
)
def test_cpu_status(usage, expected):
    """Verify default CPU threshold classification."""

    assert get_cpu_status(usage) == expected


@pytest.mark.parametrize(
    ("warning", "critical"),
    [
        (-10, 90),
        (70, 101),
        (90, 70),
        (80, 80),
    ],
)
def test_invalid_thresholds(warning, critical):
    """Reject invalid threshold combinations."""

    with pytest.raises(ValueError, match="Thresholds"):
        validate_thresholds(warning, critical)


@pytest.mark.parametrize(
    "usage",
    [-1, 101, float("nan"), float("inf")],
)
def test_invalid_cpu_usage(usage):
    """Reject invalid CPU utilization values."""

    with pytest.raises(ValueError, match="CPU usage"):
        get_cpu_status(usage)


@pytest.mark.parametrize(
    "interval",
    [0, -1, float("inf"), float("nan")],
)
def test_invalid_interval(interval):
    """Reject invalid sampling intervals."""

    with pytest.raises(ValueError, match="Sampling interval"):
        collect_cpu_metrics(interval)


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (49, "OK"),
        (50, "WARNING"),
        (74, "WARNING"),
        (75, "CRITICAL"),
    ],
)
def test_custom_thresholds(usage, expected):
    """Verify custom warning and critical thresholds."""

    result = get_cpu_status(
        usage=usage,
        warning=50,
        critical=75,
    )

    assert result == expected


@patch("linux_monitor.cpu.psutil.cpu_count", return_value=2)
@patch(
    "linux_monitor.cpu.psutil.cpu_percent",
    return_value=[10.0, 30.0],
)
def test_collect_cpu_metrics(mock_percent, mock_count):
    """Verify CPU metrics and average calculation."""

    metrics = collect_cpu_metrics(interval=1)

    assert metrics["logical_cpus"] == 2
    assert metrics["physical_cores"] == 2
    assert metrics["usage_percent"] == 20.0
    assert metrics["per_cpu_percent"] == [10.0, 30.0]

    mock_percent.assert_called_once_with(
        interval=1,
        percpu=True,
    )

    mock_count.assert_called_once_with(logical=False)


@patch("linux_monitor.cpu.psutil.cpu_count", return_value=32)
@patch(
    "linux_monitor.cpu.psutil.cpu_percent",
    return_value=[50.0] * 64,
)
def test_multiple_logical_cpus(mock_percent, mock_count):
    """Simulate a server with 64 logical CPUs."""

    metrics = collect_cpu_metrics()

    assert metrics["logical_cpus"] == 64
    assert metrics["physical_cores"] == 32
    assert metrics["usage_percent"] == 50.0


@patch("linux_monitor.cpu.psutil.cpu_count", return_value=None)
@patch(
    "linux_monitor.cpu.psutil.cpu_percent",
    return_value=[20.0, 40.0],
)
def test_missing_physical_cores(mock_percent, mock_count):
    """Handle unavailable physical core information."""

    metrics = collect_cpu_metrics()

    assert metrics["physical_cores"] is None
    assert metrics["usage_percent"] == 30.0


@patch(
    "linux_monitor.cpu.psutil.cpu_count",
    side_effect=NotImplementedError,
)
@patch(
    "linux_monitor.cpu.psutil.cpu_percent",
    return_value=[25.0, 35.0],
)
def test_physical_core_exception(mock_percent, mock_count):
    """Handle unsupported physical core detection."""

    metrics = collect_cpu_metrics()

    assert metrics["physical_cores"] is None


@patch(
    "linux_monitor.cpu.psutil.cpu_percent",
    return_value=[],
)
def test_empty_cpu_data(mock_percent):
    """Reject empty CPU utilization data."""

    with pytest.raises(RuntimeError, match="No CPU"):
        collect_cpu_metrics()


@pytest.mark.parametrize(
    "values",
    [
        [-1.0, 30.0],
        [20.0, 101.0],
        [float("nan"), 50.0],
    ],
)
def test_invalid_cpu_data(values):
    """Reject invalid metrics returned by psutil."""

    with (
        patch(
            "linux_monitor.cpu.psutil.cpu_percent",
            return_value=values,
        ),
        pytest.raises(RuntimeError, match="Invalid CPU"),
    ):
        collect_cpu_metrics()


@pytest.mark.parametrize(
    "error",
    [
        OSError("System error"),
        psutil.Error("CPU error"),
    ],
)
def test_cpu_collection_failure(error):
    """Handle operating system and psutil errors."""

    with (
        patch(
            "linux_monitor.cpu.psutil.cpu_percent",
            side_effect=error,
        ),
        pytest.raises(RuntimeError, match="Unable to collect") as exc,
    ):
        collect_cpu_metrics()

    assert exc.value.__cause__ is error


@patch("linux_monitor.cpu.psutil.cpu_count", return_value=2)
@patch(
    "linux_monitor.cpu.psutil.cpu_percent",
    return_value=[100.0, 100.0],
)
def test_critical_cpu_report(mock_percent, mock_count):
    """Simulate full CPU utilization."""

    report = get_cpu_report()

    assert report["usage_percent"] == 100.0
    assert report["status"] == "CRITICAL"
    assert report["warning_threshold"] == 70.0
    assert report["critical_threshold"] == 90.0


@patch("linux_monitor.cpu.psutil.cpu_count", return_value=2)
@patch(
    "linux_monitor.cpu.psutil.cpu_percent",
    return_value=[60.0, 70.0],
)
def test_custom_cpu_report(mock_percent, mock_count):
    """Verify custom thresholds in the final report."""

    report = get_cpu_report(
        warning=50,
        critical=80,
    )

    assert report["usage_percent"] == 65.0
    assert report["status"] == "WARNING"
    assert report["warning_threshold"] == 50
    assert report["critical_threshold"] == 80


@patch("linux_monitor.cpu.psutil.cpu_count", return_value=None)
@patch(
    "linux_monitor.cpu.psutil.cpu_percent",
    return_value=[12.5, 17.5],
)
def test_json_serialization(mock_percent, mock_count):
    """Verify strict JSON serialization."""

    report = get_cpu_report()

    serialized = json.dumps(report, allow_nan=False)
    restored = json.loads(serialized)

    assert restored == report
    assert restored["usage_percent"] == 15.0
    assert restored["physical_cores"] is None
    assert restored["status"] == "OK"


@patch("linux_monitor.cpu.psutil.cpu_percent")
def test_invalid_thresholds_before_collection(mock_percent):
    """Validate thresholds before collecting system metrics."""

    with pytest.raises(ValueError, match="Thresholds"):
        get_cpu_report(warning=95, critical=80)

    mock_percent.assert_not_called()


@pytest.mark.parametrize(
    ("values", "expected_usage", "expected_status"),
    [
        ([69.9] + [70.0] * 31, 69.996875, "OK"),
        ([89.9] + [90.0] * 31, 89.996875, "WARNING"),
    ],
)
def test_cpu_threshold_precision(values, expected_usage, expected_status):
    """Prevent premature alerts caused by rounding."""

    with (
        patch(
            "linux_monitor.cpu.psutil.cpu_percent",
            return_value=values,
        ),
        patch(
            "linux_monitor.cpu.psutil.cpu_count",
            return_value=16,
        ),
    ):
        report = get_cpu_report()

    assert report["usage_percent"] == pytest.approx(expected_usage, abs=1e-10)
    assert report["status"] == expected_status


@pytest.mark.parametrize(
    ("warning", "critical"),
    [
        (True, 90),
        (False, 90),
        (70, True),
        (70, False),
        ("70", 90),
        (70, "90"),
        (None, 90),
        (70, None),
    ],
)
def test_invalid_threshold_types(warning, critical):
    """Reject boolean and non-numeric threshold values."""

    with pytest.raises(TypeError, match="must be a number"):
        validate_thresholds(warning, critical)


@pytest.mark.parametrize(
    "usage",
    [True, False, "50", None],
)
def test_invalid_cpu_usage_types(usage):
    """Reject invalid CPU usage types."""

    with pytest.raises(TypeError, match="must be a number"):
        get_cpu_status(usage)


@pytest.mark.parametrize(
    "interval",
    [True, False, "1", None],
)
def test_invalid_interval_types(interval):
    """Reject invalid sampling interval types."""

    with pytest.raises(TypeError, match="must be a number"):
        collect_cpu_metrics(interval)
