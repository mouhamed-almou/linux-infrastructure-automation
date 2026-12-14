"""Unit tests for physical memory monitoring."""

import json
from types import SimpleNamespace
from unittest.mock import patch

import psutil
import pytest

from linux_monitor.memory import (
    bytes_to_gib,
    calculate_memory_usage,
    collect_memory_metrics,
    get_memory_report,
    get_memory_status,
)

GIB = 1024**3


@pytest.fixture
def memory_sample():
    """Provide simulated memory metrics for an 8 GiB server."""

    return SimpleNamespace(
        total=8 * GIB,
        available=4 * GIB,
        used=4 * GIB,
        free=1 * GIB,
        cached=2 * GIB,
        buffers=512 * 1024**2,
        shared=128 * 1024**2,
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, 0.0),
        (GIB // 2, 0.5),
        (GIB, 1.0),
        (2 * GIB, 2.0),
        (4 * GIB, 4.0),
        (8 * GIB, 8.0),
        (16 * GIB, 16.0),
        (64 * GIB, 64.0),
        (128 * GIB, 128.0),
    ],
)
def test_bytes_to_gib(value, expected):
    """Verify byte-to-GiB conversion."""

    assert bytes_to_gib(value) == expected


@pytest.mark.parametrize(
    "value",
    [True, False, None, "1024", 10.5, [], {}],
)
def test_invalid_byte_types(value):
    """Reject non-integer byte values."""

    with pytest.raises(TypeError, match="must be an integer"):
        bytes_to_gib(value)


@pytest.mark.parametrize("value", [-1, -1024, -GIB])
def test_negative_bytes(value):
    """Reject negative byte counts."""

    with pytest.raises(ValueError, match="cannot be negative"):
        bytes_to_gib(value)


@pytest.mark.parametrize(
    ("total", "available", "expected"),
    [
        (1000, 1000, 0.0),
        (1000, 750, 25.0),
        (1000, 500, 50.0),
        (1000, 250, 75.0),
        (1000, 100, 90.0),
        (1000, 0, 100.0),
        (3, 2, 100 / 3),
        (3, 1, 200 / 3),
    ],
)
def test_memory_usage_calculation(total, available, expected):
    """Verify utilization using available physical memory."""

    result = calculate_memory_usage(total, available)

    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    ("total", "available", "error"),
    [
        (0, 0, ValueError),
        (-1, 0, ValueError),
        (100, -1, ValueError),
        (100, 101, ValueError),
        (True, 50, TypeError),
        (100, False, TypeError),
        ("100", 50, TypeError),
        (100, None, TypeError),
        (100.5, 50, TypeError),
        (100, 25.5, TypeError),
    ],
)
def test_invalid_memory_values(total, available, error):
    """Reject invalid physical memory values."""

    with pytest.raises(error):
        calculate_memory_usage(total, available)


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (0, "OK"),
        (50, "OK"),
        (74.999, "OK"),
        (75, "WARNING"),
        (80, "WARNING"),
        (89.999, "WARNING"),
        (90, "CRITICAL"),
        (95, "CRITICAL"),
        (100, "CRITICAL"),
    ],
)
def test_memory_status(usage, expected):
    """Verify default RAM thresholds."""

    assert get_memory_status(usage) == expected


@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        (49, "OK"),
        (50, "WARNING"),
        (79, "WARNING"),
        (80, "CRITICAL"),
    ],
)
def test_custom_memory_thresholds(usage, expected):
    """Verify custom RAM thresholds."""

    result = get_memory_status(
        usage=usage,
        warning=50,
        critical=80,
    )

    assert result == expected


def test_collect_memory_metrics(memory_sample):
    """Verify collection of physical memory metrics."""

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory_sample,
    ) as mock_memory:
        metrics = collect_memory_metrics()

    mock_memory.assert_called_once_with()

    assert metrics["total_bytes"] == 8 * GIB
    assert metrics["available_bytes"] == 4 * GIB
    assert metrics["used_bytes"] == 4 * GIB
    assert metrics["free_bytes"] == GIB
    assert metrics["cached_bytes"] == 2 * GIB
    assert metrics["buffers_bytes"] == 512 * 1024**2
    assert metrics["shared_bytes"] == 128 * 1024**2

    assert metrics["total_gib"] == 8.0
    assert metrics["available_gib"] == 4.0
    assert metrics["used_gib"] == 4.0
    assert metrics["free_gib"] == 1.0
    assert metrics["usage_percent"] == 50.0


@pytest.mark.parametrize(
    ("total", "available", "expected_usage", "expected_status"),
    [
        (4, 2, 50.0, "OK"),
        (16, 4, 75.0, "WARNING"),
        (64, 4, 93.75, "CRITICAL"),
        (128, 64, 50.0, "OK"),
    ],
)
def test_simulated_servers(
    total,
    available,
    expected_usage,
    expected_status,
):
    """Simulate servers with different memory capacities."""

    memory = SimpleNamespace(
        total=total * GIB,
        available=available * GIB,
        used=(total - available) * GIB,
        free=available * GIB // 2,
    )

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory,
    ):
        report = get_memory_report()

    assert report["total_gib"] == total
    assert report["available_gib"] == available
    assert report["usage_percent"] == pytest.approx(expected_usage)
    assert report["status"] == expected_status


def test_available_memory_instead_of_free(memory_sample):
    """Prevent false alerts caused by low free memory."""

    memory_sample.free = 128 * 1024**2

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory_sample,
    ):
        report = get_memory_report()

    assert report["usage_percent"] == 50.0
    assert report["status"] == "OK"


def test_missing_optional_metrics():
    """Handle unavailable cached, buffer and shared metrics."""

    memory = SimpleNamespace(
        total=8 * GIB,
        available=4 * GIB,
        used=4 * GIB,
        free=GIB,
    )

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory,
    ):
        report = get_memory_report()

    assert report["cached_bytes"] is None
    assert report["buffers_bytes"] is None
    assert report["shared_bytes"] is None
    assert report["status"] == "OK"


@pytest.mark.parametrize(
    "attribute",
    ["total", "available", "used", "free"],
)
def test_missing_required_metrics(memory_sample, attribute):
    """Reject missing required memory information."""

    delattr(memory_sample, attribute)

    with (
        patch(
            "linux_monitor.memory.psutil.virtual_memory",
            return_value=memory_sample,
        ),
        pytest.raises(RuntimeError, match="Invalid memory metrics"),
    ):
        collect_memory_metrics()


@pytest.mark.parametrize(
    ("attribute", "value"),
    [
        ("total", 0),
        ("total", -1),
        ("available", 9 * GIB),
        ("used", 9 * GIB),
        ("free", 9 * GIB),
        ("used", -1),
        ("free", -1),
        ("cached", -1),
        ("buffers", True),
        ("shared", "invalid"),
    ],
)
def test_invalid_collected_metrics(memory_sample, attribute, value):
    """Reject invalid metrics returned by the operating system."""

    setattr(memory_sample, attribute, value)

    with (
        patch(
            "linux_monitor.memory.psutil.virtual_memory",
            return_value=memory_sample,
        ),
        pytest.raises(RuntimeError, match="Invalid memory metrics"),
    ):
        collect_memory_metrics()


@pytest.mark.parametrize(
    "error",
    [
        OSError("Operating system failure"),
        psutil.Error("Memory collection failure"),
    ],
)
def test_memory_collection_failure(error):
    """Handle operating system and psutil exceptions."""

    with (
        patch(
            "linux_monitor.memory.psutil.virtual_memory",
            side_effect=error,
        ),
        pytest.raises(RuntimeError, match="Unable to collect") as exc,
    ):
        collect_memory_metrics()

    assert exc.value.__cause__ is error


def test_memory_json_serialization(memory_sample):
    """Verify strict JSON serialization."""

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory_sample,
    ):
        report = get_memory_report()

    serialized = json.dumps(report, allow_nan=False)
    restored = json.loads(serialized)

    assert restored == report
    assert restored["status"] == "OK"
    assert restored["warning_threshold"] == 75.0
    assert restored["critical_threshold"] == 90.0


def test_custom_memory_report(memory_sample):
    """Verify custom thresholds in the final report."""

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory_sample,
    ):
        report = get_memory_report(
            warning=40,
            critical=80,
        )

    assert report["status"] == "WARNING"
    assert report["warning_threshold"] == 40
    assert report["critical_threshold"] == 80


def test_validate_thresholds_before_collection():
    """Reject invalid thresholds before accessing system metrics."""

    with (
        patch(
            "linux_monitor.memory.psutil.virtual_memory",
        ) as mock_memory,
        pytest.raises(ValueError, match="Thresholds"),
    ):
        get_memory_report(warning=95, critical=80)

    mock_memory.assert_not_called()


@pytest.mark.parametrize(
    ("available", "expected"),
    [
        (25001, "OK"),
        (25000, "WARNING"),
        (10001, "WARNING"),
        (10000, "CRITICAL"),
    ],
)
def test_memory_threshold_precision(available, expected):
    """Prevent premature alerts caused by display rounding."""

    usage = calculate_memory_usage(100000, available)

    assert get_memory_status(usage) == expected


@pytest.mark.parametrize(
    "attribute",
    ["cached", "buffers", "shared"],
)
def test_oversized_optional_metrics(memory_sample, attribute):
    """Discard optional metrics exceeding physical memory."""

    setattr(memory_sample, attribute, 100 * GIB)

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory_sample,
    ):
        report = get_memory_report()

    assert report[f"{attribute}_bytes"] is None
    assert report["usage_percent"] == 50.0
    assert report["status"] == "OK"


@pytest.mark.parametrize(
    "attribute",
    ["cached", "buffers", "shared"],
)
def test_optional_metrics_equal_total(memory_sample, attribute):
    """Accept optional metrics equal to total memory."""

    setattr(memory_sample, attribute, memory_sample.total)

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory_sample,
    ):
        report = get_memory_report()

    assert report[f"{attribute}_bytes"] == memory_sample.total


@pytest.mark.parametrize(
    "attribute",
    ["cached", "buffers", "shared"],
)
def test_zero_optional_metrics(memory_sample, attribute):
    """Accept zero-valued optional metrics."""

    setattr(memory_sample, attribute, 0)

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory_sample,
    ):
        report = get_memory_report()

    assert report[f"{attribute}_bytes"] == 0


def test_all_oversized_optional_metrics(memory_sample):
    """Preserve monitoring when optional metrics are oversized."""

    memory_sample.cached = 100 * GIB
    memory_sample.buffers = 100 * GIB
    memory_sample.shared = 100 * GIB

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory_sample,
    ):
        report = get_memory_report()

    assert report["cached_bytes"] is None
    assert report["buffers_bytes"] is None
    assert report["shared_bytes"] is None
    assert report["usage_percent"] == 50.0
    assert report["status"] == "OK"

    serialized = json.dumps(report, allow_nan=False)
    assert json.loads(serialized) == report


@pytest.mark.parametrize(
    "capacity",
    [256, 512, 1024, 2048, 4096],
)
def test_large_memory_servers(capacity):
    """Verify monitoring on high-capacity servers."""

    total = capacity * GIB

    memory = SimpleNamespace(
        total=total,
        available=total // 4,
        used=total * 3 // 4,
        free=total // 8,
    )

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory,
    ):
        report = get_memory_report()

    assert report["total_gib"] == capacity
    assert report["usage_percent"] == 75.0
    assert report["status"] == "WARNING"


def test_memory_exhaustion():
    """Report critical status when memory is exhausted."""

    memory = SimpleNamespace(
        total=8 * GIB,
        available=0,
        used=8 * GIB,
        free=0,
    )

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory,
    ):
        report = get_memory_report()

    assert report["usage_percent"] == 100.0
    assert report["status"] == "CRITICAL"


@pytest.mark.parametrize(
    ("available", "expected"),
    [
        (25001, "OK"),
        (25000, "WARNING"),
        (10001, "WARNING"),
        (10000, "CRITICAL"),
    ],
)
def test_complete_report_precision(available, expected):
    """Preserve threshold precision in the complete report."""

    memory = SimpleNamespace(
        total=100000,
        available=available,
        used=100000 - available,
        free=available,
    )

    with patch(
        "linux_monitor.memory.psutil.virtual_memory",
        return_value=memory,
    ):
        report = get_memory_report()

    assert report["status"] == expected
