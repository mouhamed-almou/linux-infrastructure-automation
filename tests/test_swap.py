"""Unit tests for swap capacity monitoring."""

import json
from types import SimpleNamespace
from unittest.mock import patch

import psutil
import pytest

from linux_monitor.swap import (
    calculate_swap_usage,
    collect_swap_metrics,
    get_swap_report,
    get_swap_status,
)

GIB = 1024**3


@pytest.fixture
def swap_sample():
    """Provide simulated swap metrics."""

    return SimpleNamespace(
        total=4 * GIB,
        used=2 * GIB,
        free=2 * GIB,
        sin=4096,
        sout=8192,
    )


@pytest.mark.parametrize(
    ("total", "used", "expected"),
    [
        (0, 0, 0.0),
        (1000, 0, 0.0),
        (1000, 250, 25.0),
        (1000, 500, 50.0),
        (1000, 750, 75.0),
        (1000, 800, 80.0),
        (1000, 1000, 100.0),
        (3, 1, 100 / 3),
        (3, 2, 200 / 3),
        (1024 * GIB, 512 * GIB, 50.0),
    ],
)
def test_swap_usage(total, used, expected):
    """Verify swap utilization calculations."""

    result = calculate_swap_usage(total, used)

    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    ("total", "used", "error"),
    [
        (-1, 0, ValueError),
        (100, -1, ValueError),
        (100, 101, ValueError),
        (0, 1, ValueError),
        (True, 0, TypeError),
        (100, False, TypeError),
        ("100", 50, TypeError),
        (100, None, TypeError),
        (100.5, 20, TypeError),
        (100, 20.5, TypeError),
    ],
)
def test_invalid_swap_usage(total, used, error):
    """Reject invalid capacity arguments."""

    with pytest.raises(error):
        calculate_swap_usage(total, used)


@pytest.mark.parametrize(
    ("usage", "enabled", "expected"),
    [
        (0, False, "DISABLED"),
        (0, True, "OK"),
        (25, True, "OK"),
        (49.999, True, "OK"),
        (50, True, "WARNING"),
        (60, True, "WARNING"),
        (79.999, True, "WARNING"),
        (80, True, "CRITICAL"),
        (95, True, "CRITICAL"),
        (100, True, "CRITICAL"),
    ],
)
def test_swap_status(usage, enabled, expected):
    """Verify default swap threshold classification."""

    assert get_swap_status(usage, enabled) == expected


@pytest.mark.parametrize(
    "enabled",
    [0, 1, None, "true", [], {}],
)
def test_invalid_enabled_type(enabled):
    """Require a boolean enabled flag."""

    with pytest.raises(TypeError, match="boolean"):
        get_swap_status(0, enabled)


@pytest.mark.parametrize("usage", [1, 50, 100])
def test_disabled_swap_nonzero_usage(usage):
    """Reject nonzero utilization when swap is disabled."""

    with pytest.raises(ValueError, match="zero usage"):
        get_swap_status(usage, False)


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (29.999, "OK"),
        (30, "WARNING"),
        (59.999, "WARNING"),
        (60, "CRITICAL"),
    ],
)
def test_custom_swap_thresholds(usage, expected):
    """Verify custom swap thresholds."""

    result = get_swap_status(
        usage=usage,
        enabled=True,
        warning=30,
        critical=60,
    )

    assert result == expected


def test_collect_swap_metrics(swap_sample):
    """Verify all collected swap metrics."""

    with patch(
        "linux_monitor.swap.psutil.swap_memory",
        return_value=swap_sample,
    ) as mock_swap:
        metrics = collect_swap_metrics()

    mock_swap.assert_called_once_with()

    assert metrics["enabled"] is True
    assert metrics["total_bytes"] == 4 * GIB
    assert metrics["used_bytes"] == 2 * GIB
    assert metrics["free_bytes"] == 2 * GIB
    assert metrics["total_gib"] == 4.0
    assert metrics["used_gib"] == 2.0
    assert metrics["free_gib"] == 2.0
    assert metrics["usage_percent"] == 50.0
    assert metrics["swap_in_bytes"] == 4096
    assert metrics["swap_out_bytes"] == 8192


def test_disabled_swap_report():
    """Handle a system without configured swap."""

    sample = SimpleNamespace(
        total=0,
        used=0,
        free=0,
        sin=0,
        sout=0,
    )

    with patch(
        "linux_monitor.swap.psutil.swap_memory",
        return_value=sample,
    ):
        report = get_swap_report()

    assert report["enabled"] is False
    assert report["usage_percent"] == 0.0
    assert report["status"] == "DISABLED"


def test_full_swap(swap_sample):
    """Report critical status for completely used swap."""

    swap_sample.used = swap_sample.total
    swap_sample.free = 0

    with patch(
        "linux_monitor.swap.psutil.swap_memory",
        return_value=swap_sample,
    ):
        report = get_swap_report()

    assert report["usage_percent"] == 100.0
    assert report["status"] == "CRITICAL"


@pytest.mark.parametrize(
    "attribute",
    ["total", "used", "free", "sin", "sout"],
)
def test_missing_swap_metrics(swap_sample, attribute):
    """Reject missing required metrics."""

    delattr(swap_sample, attribute)

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            return_value=swap_sample,
        ),
        pytest.raises(RuntimeError, match="Invalid swap metrics"),
    ):
        collect_swap_metrics()


@pytest.mark.parametrize(
    ("attribute", "value"),
    [
        ("total", -1),
        ("used", -1),
        ("free", -1),
        ("sin", -1),
        ("sout", -1),
        ("total", True),
        ("used", None),
        ("free", "invalid"),
        ("sin", False),
        ("sout", 1.5),
        ("used", 10 * GIB),
        ("free", 10 * GIB),
    ],
)
def test_invalid_collected_metrics(swap_sample, attribute, value):
    """Reject invalid system metrics."""

    setattr(swap_sample, attribute, value)

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            return_value=swap_sample,
        ),
        pytest.raises(RuntimeError, match="Invalid swap metrics"),
    ):
        collect_swap_metrics()


@pytest.mark.parametrize(
    "error",
    [
        OSError("Operating system failure"),
        psutil.Error("Swap collection failure"),
    ],
)
def test_swap_collection_failure(error):
    """Preserve the original collection exception."""

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            side_effect=error,
        ),
        pytest.raises(RuntimeError, match="Unable to collect") as exc,
    ):
        collect_swap_metrics()

    assert exc.value.__cause__ is error


def test_swap_json_serialization(swap_sample):
    """Verify strict JSON serialization."""

    with patch(
        "linux_monitor.swap.psutil.swap_memory",
        return_value=swap_sample,
    ):
        report = get_swap_report()

    serialized = json.dumps(report, allow_nan=False)

    assert json.loads(serialized) == report
    assert report["status"] == "WARNING"
    assert report["warning_threshold"] == 50.0
    assert report["critical_threshold"] == 80.0


def test_custom_swap_report(swap_sample):
    """Verify custom thresholds in the complete report."""

    with patch(
        "linux_monitor.swap.psutil.swap_memory",
        return_value=swap_sample,
    ):
        report = get_swap_report(warning=60, critical=90)

    assert report["status"] == "OK"
    assert report["warning_threshold"] == 60
    assert report["critical_threshold"] == 90


def test_invalid_thresholds_before_collection():
    """Reject invalid thresholds before collecting swap metrics."""

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
        ) as mock_swap,
        pytest.raises(ValueError, match="Thresholds"),
    ):
        get_swap_report(warning=90, critical=70)

    mock_swap.assert_not_called()
