"""Unit tests for swap transfer rates and activity monitoring."""

import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from linux_monitor.swap_activity import (
    calculate_transfer_rate,
    get_swap_activity_report,
    validate_interval,
)

GIB = 1024**3


def make_swap_sample(
    total=4 * GIB,
    used=2 * GIB,
    swap_in=0,
    swap_out=0,
):
    """Create a simulated swap measurement."""

    return SimpleNamespace(
        total=total,
        used=used,
        free=total - used,
        sin=swap_in,
        sout=swap_out,
    )


@pytest.mark.parametrize(
    "interval",
    [0.1, 0.5, 1, 5, 60, 300],
)
def test_valid_interval(interval):
    """Accept positive finite sampling intervals."""

    assert validate_interval(interval) is None


@pytest.mark.parametrize(
    "interval",
    [0, -1, float("nan"), float("inf"), float("-inf")],
)
def test_invalid_interval(interval):
    """Reject invalid numeric intervals."""

    with pytest.raises(ValueError, match="Sampling interval"):
        validate_interval(interval)


@pytest.mark.parametrize(
    "interval",
    [True, False, None, "1", [], {}],
)
def test_invalid_interval_type(interval):
    """Reject non-numeric interval types."""

    with pytest.raises(TypeError, match="must be a number"):
        validate_interval(interval)


@pytest.mark.parametrize(
    ("previous", "current", "elapsed", "expected"),
    [
        (0, 0, 1, 0.0),
        (0, 4096, 1, 4096.0),
        (4096, 24576, 5, 4096.0),
        (0, 1048576, 2, 524288.0),
        (100, 200, 0.5, 200.0),
        (8192, 8192, 3, 0.0),
        (0, 60000, 60, 1000.0),
        (0, 300000, 300, 1000.0),
        (0, 1, 3, 1 / 3),
    ],
)
def test_transfer_rate(previous, current, elapsed, expected):
    """Verify byte transfer rates."""

    result = calculate_transfer_rate(previous, current, elapsed)

    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    ("previous", "current", "error"),
    [
        (-1, 100, ValueError),
        (0, -100, ValueError),
        (100, 50, ValueError),
        (True, 100, TypeError),
        (0, False, TypeError),
        ("0", 100, TypeError),
        (0, None, TypeError),
        (0.5, 100, TypeError),
        (0, 100.5, TypeError),
    ],
)
def test_invalid_transfer_counters(previous, current, error):
    """Reject invalid transfer counters."""

    with pytest.raises(error):
        calculate_transfer_rate(previous, current, 1)


def test_counter_reset():
    """Detect decreasing counters."""

    with pytest.raises(ValueError, match="reset"):
        calculate_transfer_rate(100000, 100, 5)


def test_idle_swap_activity():
    """Distinguish historical transfers from current activity."""

    sample = make_swap_sample(
        used=0,
        swap_in=0,
        swap_out=4096,
    )

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            return_value=sample,
        ) as mock_swap,
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        clock.monotonic.side_effect = [100.0, 105.0]

        report = get_swap_activity_report(interval=5)

    assert mock_swap.call_count == 2
    clock.sleep.assert_called_once_with(5)

    assert report["activity"] == "IDLE"
    assert report["status"] == "OK"
    assert report["swap_out_bytes"] == 4096
    assert report["swap_in_delta_bytes"] == 0
    assert report["swap_out_delta_bytes"] == 0
    assert report["swap_in_bytes_per_second"] == 0.0
    assert report["swap_out_bytes_per_second"] == 0.0


@pytest.mark.parametrize(
    ("swap_in", "swap_out"),
    [
        (4096, 0),
        (0, 4096),
        (4096, 8192),
        (1048576, 2097152),
    ],
)
def test_active_swap_transfers(swap_in, swap_out):
    """Detect incoming and outgoing swap activity."""

    first = make_swap_sample()
    second = make_swap_sample(
        swap_in=swap_in,
        swap_out=swap_out,
    )

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            side_effect=[first, second],
        ),
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        clock.monotonic.side_effect = [100.0, 102.0]

        report = get_swap_activity_report(interval=2)

    assert report["activity"] == "ACTIVE"
    assert report["status"] == "WARNING"
    assert report["swap_in_delta_bytes"] == swap_in
    assert report["swap_out_delta_bytes"] == swap_out
    assert report["swap_in_bytes_per_second"] == swap_in / 2
    assert report["swap_out_bytes_per_second"] == swap_out / 2


def test_disabled_swap_skips_sampling():
    """Avoid unnecessary waiting when swap is disabled."""

    sample = make_swap_sample(total=0, used=0)

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            return_value=sample,
        ) as mock_swap,
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        report = get_swap_activity_report(interval=60)

    mock_swap.assert_called_once_with()
    clock.sleep.assert_not_called()
    clock.monotonic.assert_not_called()

    assert report["activity"] == "DISABLED"
    assert report["status"] == "DISABLED"
    assert report["sampling_interval_seconds"] == 0.0
    assert report["swap_in_bytes_per_second"] == 0.0
    assert report["swap_out_bytes_per_second"] == 0.0


def test_swap_disabled_during_sampling():
    """Detect swap being disabled between samples."""

    first = make_swap_sample()
    second = make_swap_sample(total=0, used=0)

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            side_effect=[first, second],
        ),
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        clock.monotonic.side_effect = [100.0, 101.0]

        with pytest.raises(RuntimeError, match="disabled during"):
            get_swap_activity_report()


def test_swap_capacity_change():
    """Detect a capacity change during sampling."""

    first = make_swap_sample()
    second = make_swap_sample(total=8 * GIB)

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            side_effect=[first, second],
        ),
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        clock.monotonic.side_effect = [100.0, 101.0]

        with pytest.raises(RuntimeError, match="capacity changed"):
            get_swap_activity_report()


@pytest.mark.parametrize(
    ("first_in", "first_out", "second_in", "second_out"),
    [
        (1000, 0, 100, 0),
        (0, 1000, 0, 100),
        (1000, 1000, 100, 100),
    ],
)
def test_counter_reset_during_sampling(
    first_in,
    first_out,
    second_in,
    second_out,
):
    """Reject samples containing counter resets."""

    first = make_swap_sample(
        swap_in=first_in,
        swap_out=first_out,
    )

    second = make_swap_sample(
        swap_in=second_in,
        swap_out=second_out,
    )

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            side_effect=[first, second],
        ),
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        clock.monotonic.side_effect = [100.0, 101.0]

        with pytest.raises(RuntimeError, match="Invalid swap activity"):
            get_swap_activity_report()


@pytest.mark.parametrize(
    "elapsed",
    [0, -1],
)
def test_invalid_elapsed_time(elapsed):
    """Reject invalid elapsed sampling time."""

    sample = make_swap_sample()

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            return_value=sample,
        ),
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        clock.monotonic.side_effect = [100.0, 100.0 + elapsed]

        with pytest.raises(RuntimeError, match="Invalid swap activity"):
            get_swap_activity_report()


def test_actual_elapsed_time():
    """Use actual elapsed time instead of requested interval."""

    first = make_swap_sample()
    second = make_swap_sample(swap_out=6000)

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            side_effect=[first, second],
        ),
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        clock.monotonic.side_effect = [100.0, 103.0]

        report = get_swap_activity_report(interval=2)

    assert report["sampling_interval_seconds"] == 3.0
    assert report["swap_out_bytes_per_second"] == 2000.0


def test_long_sampling_interval():
    """Simulate five minutes without waiting in real time."""

    first = make_swap_sample()
    second = make_swap_sample(swap_in=300000)

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            side_effect=[first, second],
        ),
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        clock.monotonic.side_effect = [100.0, 400.0]

        report = get_swap_activity_report(interval=300)

    clock.sleep.assert_called_once_with(300)

    assert report["sampling_interval_seconds"] == 300
    assert report["swap_in_bytes_per_second"] == 1000.0
    assert report["activity"] == "ACTIVE"


def test_swap_activity_json():
    """Verify complete report serialization."""

    sample = make_swap_sample()

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            return_value=sample,
        ),
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        clock.monotonic.side_effect = [10.0, 11.0]

        report = get_swap_activity_report()

    serialized = json.dumps(report, allow_nan=False)

    assert json.loads(serialized) == report


def test_custom_activity_thresholds():
    """Apply custom thresholds to the final swap sample."""

    sample = make_swap_sample()

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
            return_value=sample,
        ),
        patch(
            "linux_monitor.swap_activity.time",
        ) as clock,
    ):
        clock.monotonic.side_effect = [10.0, 11.0]

        report = get_swap_activity_report(
            warning=60,
            critical=90,
        )

    assert report["status"] == "OK"
    assert report["warning_threshold"] == 60
    assert report["critical_threshold"] == 90


def test_invalid_interval_before_collection():
    """Validate sampling arguments before system access."""

    with (
        patch(
            "linux_monitor.swap.psutil.swap_memory",
        ) as mock_swap,
        pytest.raises(ValueError, match="Sampling interval"),
    ):
        get_swap_activity_report(interval=0)

    mock_swap.assert_not_called()
