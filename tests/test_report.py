"""Unit tests for unified monitoring report generation and serialization."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import call, patch

import pytest

from linux_monitor.config import DEFAULT_CONFIG_PATH
from linux_monitor.report import generate_report, serialize_report


@pytest.fixture
def config():
    """Provide custom monitoring thresholds and filesystem paths."""
    return {
        "cpu": {"warning": 60.0, "critical": 85.0},
        "memory": {"warning": 65.0, "critical": 88.0},
        "swap": {"warning": 40.0, "critical": 75.0},
        "disk": {
            "warning": 70.0,
            "critical": 95.0,
            "paths": ["/", "/home", "/var"],
        },
    }


@pytest.fixture
def monitors(config):
    """Replace configuration and monitoring dependencies with mocks."""
    with (
        patch("linux_monitor.report.load_config") as loader,
        patch("linux_monitor.report.get_cpu_report") as cpu,
        patch("linux_monitor.report.get_memory_report") as memory,
        patch("linux_monitor.report.get_swap_activity_report") as swap,
        patch("linux_monitor.report.get_disk_report") as disk,
    ):
        loader.return_value = config

        cpu.return_value = {
            "usage_percent": 32.5,
            "status": "OK",
        }

        memory.return_value = {
            "usage_percent": 72.0,
            "status": "WARNING",
        }

        swap.return_value = {
            "enabled": True,
            "usage_percent": 10.0,
            "status": "OK",
            "activity": "IDLE",
        }

        def disk_report(path, warning, critical):
            return {
                "path": path,
                "status": "OK",
                "warning_threshold": warning,
                "critical_threshold": critical,
            }

        disk.side_effect = disk_report

        yield {
            "loader": loader,
            "cpu": cpu,
            "memory": memory,
            "swap": swap,
            "disk": disk,
        }


def test_report_structure(monitors):
    """Return all required top-level report keys."""
    report = generate_report()

    assert isinstance(report, dict)
    assert set(report) == {"timestamp", "cpu", "memory", "swap", "disk"}
    assert isinstance(report["disk"], list)


def test_default_configuration_loaded_once(monitors):
    """Load the default configuration exactly once."""
    generate_report()

    monitors["loader"].assert_called_once_with(DEFAULT_CONFIG_PATH)


@pytest.mark.parametrize(
    "path",
    ["custom.yaml", Path("custom.yaml")],
)
def test_custom_configuration_path(monitors, path):
    """Forward custom configuration paths to the loader."""
    generate_report(path)

    monitors["loader"].assert_called_once_with(path)


def test_timestamp_is_utc(monitors):
    """Generate an ISO 8601 timestamp with a UTC offset."""
    report = generate_report()

    timestamp = datetime.fromisoformat(report["timestamp"])

    assert timestamp.tzinfo is not None
    assert timestamp.utcoffset() == timedelta(0)


def test_timestamp_generated_before_collection(monitors):
    """Record the UTC timestamp before collecting resource metrics."""
    fixed_time = datetime(2026, 12, 22, 12, 30, tzinfo=UTC)
    events = []

    def record_time(timezone):
        assert timezone == UTC
        events.append("timestamp")
        return fixed_time

    def collect_cpu(**kwargs):
        events.append("cpu")
        return {"status": "OK"}

    monitors["cpu"].side_effect = collect_cpu

    with patch("linux_monitor.report.datetime") as clock:
        clock.now.side_effect = record_time
        report = generate_report()

    assert events == ["timestamp", "cpu"]
    assert report["timestamp"] == fixed_time.isoformat()


@pytest.mark.parametrize("resource", ["cpu", "memory", "swap"])
def test_configured_thresholds(monitors, config, resource):
    """Forward configured thresholds without duplicate collection."""
    generate_report()

    monitors[resource].assert_called_once_with(
        warning=config[resource]["warning"],
        critical=config[resource]["critical"],
    )


@pytest.mark.parametrize("resource", ["cpu", "memory", "swap"])
def test_preserve_resource_reports(monitors, resource):
    """Preserve the complete resource report."""
    report = generate_report()

    assert report[resource] == monitors[resource].return_value


@pytest.mark.parametrize("status", ["OK", "WARNING", "CRITICAL"])
def test_preserve_cpu_status(monitors, status):
    """Preserve valid CPU monitoring states."""
    monitors["cpu"].return_value["status"] = status

    report = generate_report()

    assert report["cpu"]["status"] == status


def test_disabled_swap(monitors):
    """Preserve disabled swap capacity and activity."""
    monitors["swap"].return_value = {
        "enabled": False,
        "status": "DISABLED",
        "activity": "DISABLED",
        "sampling_interval_seconds": 0.0,
    }

    report = generate_report()

    assert report["swap"] == monitors["swap"].return_value
    monitors["swap"].assert_called_once()


@pytest.mark.parametrize("activity", ["ACTIVE", "IDLE"])
def test_swap_activity(monitors, activity):
    """Preserve the measured swap activity."""
    monitors["swap"].return_value["activity"] = activity

    report = generate_report()

    assert report["swap"]["activity"] == activity


def test_single_disk_path(monitors, config):
    """Return a list even for a single configured path."""
    config["disk"]["paths"] = ["/"]

    report = generate_report()

    assert isinstance(report["disk"], list)
    assert len(report["disk"]) == 1
    assert report["disk"][0]["path"] == "/"

    monitors["disk"].assert_called_once_with(
        path="/",
        warning=70.0,
        critical=95.0,
    )


def test_multiple_disk_paths(monitors, config):
    """Collect each configured filesystem exactly once and in order."""
    report = generate_report()

    paths = config["disk"]["paths"]

    assert [item["path"] for item in report["disk"]] == paths

    assert monitors["disk"].call_args_list == [
        call(path=path, warning=70.0, critical=95.0) for path in paths
    ]


@pytest.mark.parametrize(
    "status",
    ["OK", "WARNING", "CRITICAL", "READ_ONLY", "UNKNOWN"],
)
def test_preserve_disk_status(monitors, config, status):
    """Preserve filesystem-specific monitoring statuses."""
    config["disk"]["paths"] = ["/"]

    monitors["disk"].side_effect = None
    monitors["disk"].return_value = {
        "path": "/",
        "status": status,
    }

    report = generate_report()

    assert report["disk"] == [{"path": "/", "status": status}]


@pytest.mark.parametrize(
    "error",
    [
        ValueError("Invalid configuration"),
        FileNotFoundError("Configuration not found"),
        PermissionError("Permission denied"),
    ],
)
def test_configuration_errors(monitors, error):
    """Stop collection when configuration loading fails."""
    monitors["loader"].side_effect = error

    with pytest.raises(type(error)) as exc:
        generate_report()

    assert exc.value is error

    for resource in ("cpu", "memory", "swap", "disk"):
        monitors[resource].assert_not_called()


@pytest.mark.parametrize("resource", ["cpu", "memory", "swap", "disk"])
def test_collection_errors(monitors, resource):
    """Propagate resource collection failures."""
    error = RuntimeError(f"{resource} collection failed")
    monitors[resource].side_effect = error

    with pytest.raises(RuntimeError) as exc:
        generate_report()

    assert exc.value is error


def test_json_serialization(monitors):
    """Serialize a generated report into a JSON string."""
    report = generate_report()
    result = serialize_report(report)

    assert isinstance(result, str)
    assert json.loads(result) == report


def test_json_indentation():
    """Format JSON output using four spaces."""
    result = serialize_report({"status": "OK"})

    assert result == '{\n    "status": "OK"\n}'


@pytest.mark.parametrize(
    "value",
    [float("nan"), float("inf"), float("-inf")],
    ids=["nan", "positive-infinity", "negative-infinity"],
)
def test_reject_non_finite_values(value):
    """Reject non-finite floating-point values in nested reports."""
    report = {"cpu": {"usage_percent": value}}

    with pytest.raises(ValueError):
        serialize_report(report)


def test_reject_non_serializable_objects():
    """Reject objects unsupported by the JSON encoder."""
    with pytest.raises(TypeError):
        serialize_report({"invalid": object()})


def test_json_native_values():
    """Preserve JSON-compatible values during a round-trip."""
    report = {
        "enabled": True,
        "read_only": False,
        "error": None,
        "values": [0, 1.5, "OK"],
    }

    assert json.loads(serialize_report(report)) == report
