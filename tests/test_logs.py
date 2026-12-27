"""Isolated tests for Linux system journal analysis."""

import json
import subprocess
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest

from linux_monitor import logs


@pytest.fixture
def ssh_entry():
    """Provide a synthetic SSH journal event."""
    return {
        "_SYSTEMD_UNIT": "ssh.service",
        "SYSLOG_IDENTIFIER": "sshd",
        "PRIORITY": "6",
        "MESSAGE": "Accepted publickey for testuser from 192.0.2.10 port 50000",
    }


@pytest.fixture
def sample_entries(ssh_entry):
    """Provide synthetic journal events with different severities."""
    return [
        ssh_entry,
        {
            "_SYSTEMD_UNIT": "ssh.service",
            "SYSLOG_IDENTIFIER": "sshd",
            "PRIORITY": "4",
            "MESSAGE": "Failed password for demo from 192.0.2.20 port 50001",
        },
        {
            "SYSLOG_IDENTIFIER": "sshd",
            "PRIORITY": "4",
            "MESSAGE": "Invalid user example from 192.0.2.30 port 50002",
        },
        {
            "_SYSTEMD_UNIT": "nginx.service",
            "PRIORITY": "3",
            "MESSAGE": "Synthetic application error",
        },
        {
            "SYSLOG_IDENTIFIER": "kernel",
            "PRIORITY": "5",
            "MESSAGE": "Synthetic kernel notification",
        },
        {
            "MESSAGE": "Unknown event",
        },
    ]


@pytest.fixture
def collection(sample_entries):
    """Replace live journal collection with synthetic JSON records."""
    with patch.object(logs, "collect_journal_entries") as collector:
        collector.return_value = [json.dumps(item) for item in sample_entries]
        yield collector


@pytest.fixture
def runner():
    """Mock journalctl subprocess execution."""
    with patch.object(logs.subprocess, "run") as process:
        process.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout='{"PRIORITY":"6"}\n',
            stderr="",
        )
        yield process


@pytest.mark.parametrize("limit", [1, 10, 100, 1000, 10000])
def test_valid_limits(limit):
    """Accept supported collection limits."""
    assert logs.validate_limit(limit) is None


@pytest.mark.parametrize("limit", [0, -1, -100, 10001, 100000])
def test_invalid_limits(limit, runner):
    """Reject limits outside the supported range."""
    with pytest.raises(ValueError):
        logs.collect_journal_entries(limit)

    runner.assert_not_called()


@pytest.mark.parametrize("limit", [None, True, False, 1.5, "100", [], {}])
def test_invalid_limit_types(limit, runner):
    """Reject invalid collection parameter types."""
    with pytest.raises(TypeError):
        logs.collect_journal_entries(limit)

    runner.assert_not_called()


@pytest.mark.parametrize(
    ("priority", "expected"),
    [
        ("0", "EMERG"),
        ("1", "ALERT"),
        ("2", "CRIT"),
        ("3", "ERR"),
        ("4", "WARNING"),
        ("5", "NOTICE"),
        ("6", "INFO"),
        ("7", "DEBUG"),
    ],
)
def test_string_priorities(priority, expected):
    """Normalize systemd string priorities."""
    assert logs.get_severity(priority) == expected


@pytest.mark.parametrize("priority", range(8))
def test_integer_priorities(priority):
    """Support integer priorities."""
    assert logs.get_severity(priority) == logs.SEVERITIES[priority]


@pytest.mark.parametrize(
    "priority",
    [
        None,
        True,
        False,
        -1,
        8,
        99,
        "8",
        "10",
        "01",
        "",
        "invalid",
        1.5,
        [],
        {},
    ],
)
def test_unknown_priority(priority):
    """Classify unsupported priorities as UNKNOWN."""
    assert logs.get_severity(priority) == "UNKNOWN"


def test_journal_command(runner):
    """Execute a bounded read-only journal command."""
    logs.collect_journal_entries(100)

    args, kwargs = runner.call_args

    assert args[0] == [
        "journalctl",
        "--no-pager",
        "--quiet",
        "--output=json",
        "--lines=100",
        "--output-fields=" + ",".join(logs.JOURNAL_FIELDS),
    ]

    assert kwargs["capture_output"] is True
    assert kwargs["text"] is True
    assert kwargs["timeout"] == 15
    assert kwargs["check"] is False
    assert kwargs["shell"] is False

    runner.assert_called_once()


def test_collection_limit(runner):
    """Never return more records than requested."""
    runner.return_value.stdout = '{"PRIORITY":"6"}\n' * 10

    result = logs.collect_journal_entries(3)

    assert len(result) == 3


def test_empty_journal(runner):
    """Support an empty journal response."""
    runner.return_value.stdout = ""

    assert logs.collect_journal_entries() == []


def test_command_timeout(runner):
    """Handle journal collection timeouts."""
    error = subprocess.TimeoutExpired("journalctl", 15)
    runner.side_effect = error

    with pytest.raises(RuntimeError, match="timed out") as exc:
        logs.collect_journal_entries()

    assert exc.value.__cause__ is error


@pytest.mark.parametrize(
    "error",
    [
        FileNotFoundError("Missing executable"),
        PermissionError("Permission denied"),
        OSError("Execution failure"),
    ],
)
def test_command_execution_errors(runner, error):
    """Preserve the original execution exception."""
    runner.side_effect = error

    with pytest.raises(RuntimeError, match="Unable to execute") as exc:
        logs.collect_journal_entries()

    assert exc.value.__cause__ is error


def test_command_failure(runner):
    """Avoid exposing command error details in public exceptions."""
    runner.return_value.returncode = 1
    runner.return_value.stderr = "private diagnostic details"

    with pytest.raises(RuntimeError, match="collection failed") as exc:
        logs.collect_journal_entries()

    assert "private diagnostic details" not in str(exc.value)


def test_parse_valid_entry(ssh_entry):
    """Parse a JSON object."""
    assert logs.parse_journal_entry(json.dumps(ssh_entry)) == ssh_entry


def test_parse_empty_object():
    """Accept an object containing no optional fields."""
    assert logs.parse_journal_entry("{}") == {}


@pytest.mark.parametrize(
    "line",
    [
        "",
        "invalid",
        "{",
        '{"broken":}',
        "null",
        "true",
        "123",
        "[]",
        '"text"',
    ],
)
def test_invalid_journal_entries(line):
    """Reject malformed JSON and unsupported structures."""
    assert logs.parse_journal_entry(line) is None


@pytest.mark.parametrize("line", [None, 42, [], {}, True])
def test_invalid_entry_type(line):
    """Require a string containing JSON."""
    with pytest.raises(TypeError):
        logs.parse_journal_entry(line)


def test_excessive_json_nesting():
    """Handle excessive JSON nesting."""
    with patch.object(logs.json, "loads", side_effect=RecursionError):
        assert logs.parse_journal_entry("{}") is None


def test_service_unit_precedence():
    """Prefer the systemd unit over the syslog identifier."""
    entry = {
        "_SYSTEMD_UNIT": "ssh.service",
        "SYSLOG_IDENTIFIER": "sshd",
    }

    assert logs.get_service_identifier(entry) == "ssh.service"


def test_identifier_fallback():
    """Use the syslog identifier when the unit is unavailable."""
    entry = {"SYSLOG_IDENTIFIER": "kernel"}

    assert logs.get_service_identifier(entry) == "kernel"


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        [],
        {},
        42,
        "invalid identifier",
        "user@example",
        "192.0.2.10",
        "a" * 129,
    ],
)
def test_invalid_service_identifier(value):
    """Avoid unsupported service labels."""
    entry = {"_SYSTEMD_UNIT": value}

    assert logs.get_service_identifier(entry) == "UNKNOWN"


def test_invalid_unit_with_valid_fallback():
    """Use a valid fallback after an invalid unit."""
    entry = {
        "_SYSTEMD_UNIT": [],
        "SYSLOG_IDENTIFIER": "sshd",
    }

    assert logs.get_service_identifier(entry) == "sshd"


@pytest.mark.parametrize(
    ("message", "accepted", "failed", "invalid"),
    [
        ("Accepted publickey for demo from 192.0.2.1", 1, 0, 0),
        ("Accepted password for demo from 192.0.2.2", 1, 0, 0),
        ("Failed password for demo from 192.0.2.3", 0, 1, 0),
        ("Failed publickey for demo from 192.0.2.4", 0, 1, 0),
        ("Invalid user demo from 192.0.2.5", 0, 0, 1),
        ("Failed password for invalid user demo from 192.0.2.6", 0, 1, 1),
        ("Connection closed by remote host", 0, 0, 0),
        ("Accepted publickey for demo from 2001:db8::1", 1, 0, 0),
        ("", 0, 0, 0),
    ],
)
def test_ssh_event_classification(message, accepted, failed, invalid):
    """Classify SSH events using synthetic log messages."""
    entry = {
        "SYSLOG_IDENTIFIER": "sshd",
        "MESSAGE": message,
    }

    assert logs.analyze_ssh_events([entry]) == {
        "accepted": accepted,
        "failed": failed,
        "invalid_user": invalid,
    }


@pytest.mark.parametrize(
    "identifier",
    ["sshd", "sshd-session"],
)
def test_ssh_identifiers(identifier):
    """Recognize supported OpenSSH identifiers."""
    entry = {
        "SYSLOG_IDENTIFIER": identifier,
        "MESSAGE": "Accepted publickey for demo from 192.0.2.1",
    }

    assert logs.analyze_ssh_events([entry])["accepted"] == 1


@pytest.mark.parametrize("unit", ["ssh.service", "sshd.service"])
def test_ssh_units(unit):
    """Recognize SSH systemd units."""
    entry = {
        "_SYSTEMD_UNIT": unit,
        "MESSAGE": "Failed password for demo from 192.0.2.1",
    }

    assert logs.analyze_ssh_events([entry])["failed"] == 1


def test_ignore_non_ssh_service(ssh_entry):
    """Ignore authentication-like messages from unrelated services."""
    ssh_entry["_SYSTEMD_UNIT"] = "nginx.service"
    ssh_entry["SYSLOG_IDENTIFIER"] = "nginx"

    assert logs.analyze_ssh_events([ssh_entry])["accepted"] == 0


@pytest.mark.parametrize("message", [None, [], {}, 123, True])
def test_invalid_ssh_message(ssh_entry, message):
    """Ignore non-text SSH messages."""
    ssh_entry["MESSAGE"] = message

    assert logs.analyze_ssh_events([ssh_entry]) == {
        "accepted": 0,
        "failed": 0,
        "invalid_user": 0,
    }


def test_empty_ssh_events():
    """Return zero counters for an empty event collection."""
    assert logs.analyze_ssh_events([]) == {
        "accepted": 0,
        "failed": 0,
        "invalid_user": 0,
    }


def test_aggregated_report(collection):
    """Generate complete severity and service statistics."""
    report = logs.get_log_report()

    assert report["total_entries"] == 6
    assert report["invalid_entries"] == 0
    assert report["requested_limit"] == 100
    assert report["severity_filter"] is None

    assert report["severity"]["INFO"] == 1
    assert report["severity"]["WARNING"] == 2
    assert report["severity"]["ERR"] == 1
    assert report["severity"]["NOTICE"] == 1
    assert report["severity"]["UNKNOWN"] == 1

    assert report["services"]["ssh.service"] == 2
    assert report["services"]["sshd"] == 1
    assert report["services"]["UNKNOWN"] == 1

    assert report["ssh_authentication"] == {
        "accepted": 1,
        "failed": 1,
        "invalid_user": 1,
    }

    collection.assert_called_once_with(100)


def test_report_totals(collection):
    """Ensure grouped statistics match the selected event count."""
    report = logs.get_log_report()

    assert sum(report["severity"].values()) == report["total_entries"]
    assert sum(report["services"].values()) == report["total_entries"]


def test_report_timestamp(collection):
    """Generate a timezone-aware UTC timestamp."""
    report = logs.get_log_report()
    timestamp = datetime.fromisoformat(report["timestamp"])

    assert timestamp.utcoffset() == timedelta(0)


def test_report_custom_limit(collection):
    """Forward the requested collection limit."""
    logs.get_log_report(limit=500)

    collection.assert_called_once_with(500)


@pytest.mark.parametrize(
    ("severity", "count"),
    [
        ("EMERG", 0),
        ("ALERT", 0),
        ("CRIT", 0),
        ("ERR", 1),
        ("WARNING", 2),
        ("NOTICE", 1),
        ("INFO", 1),
        ("DEBUG", 0),
        ("UNKNOWN", 1),
    ],
)
def test_severity_filter(collection, severity, count):
    """Filter the collected sample by exact severity."""
    report = logs.get_log_report(severity=severity)

    assert report["severity_filter"] == severity
    assert report["total_entries"] == count
    assert report["severity"][severity] == count
    assert sum(report["severity"].values()) == count


@pytest.mark.parametrize("severity", ["invalid", "warning", "", "ERROR"])
def test_unsupported_severity(collection, severity):
    """Reject unsupported severity names before collection."""
    with pytest.raises(ValueError):
        logs.get_log_report(severity=severity)

    collection.assert_not_called()


@pytest.mark.parametrize("severity", [True, 1, [], {}])
def test_invalid_severity_type(collection, severity):
    """Reject non-string severity filters."""
    with pytest.raises(TypeError):
        logs.get_log_report(severity=severity)

    collection.assert_not_called()


def test_invalid_records_count(collection):
    """Count malformed records while preserving valid statistics."""
    collection.return_value = [
        '{"PRIORITY":"6"}',
        "invalid",
        "{",
        "[]",
        "",
        "   ",
    ]

    report = logs.get_log_report()

    assert report["total_entries"] == 1
    assert report["invalid_entries"] == 3
    assert report["severity"]["INFO"] == 1


def test_empty_report(collection):
    """Handle an empty journal without errors."""
    collection.return_value = []

    report = logs.get_log_report()

    assert report["total_entries"] == 0
    assert report["invalid_entries"] == 0
    assert report["services"] == {}
    assert sum(report["severity"].values()) == 0


def test_report_privacy(collection):
    """Exclude raw messages and authentication details."""
    report = logs.get_log_report()

    serialized = json.dumps(report, allow_nan=False)

    assert "192.0.2.10" not in serialized
    assert "192.0.2.20" not in serialized
    assert "testuser" not in serialized
    assert "Accepted publickey" not in serialized
    assert "Failed password" not in serialized
    assert "MESSAGE" not in serialized


def test_json_round_trip(collection):
    """Preserve the report during JSON serialization."""
    report = logs.get_log_report()

    assert json.loads(json.dumps(report, allow_nan=False)) == report


def test_collection_failure_propagation(collection):
    """Propagate journal collection errors."""
    collection.side_effect = RuntimeError("Journal unavailable")

    with pytest.raises(RuntimeError, match="Journal unavailable"):
        logs.get_log_report()
