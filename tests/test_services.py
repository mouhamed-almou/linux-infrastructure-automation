"""Unit tests for read-only systemd service monitoring."""

import json
import subprocess
from unittest.mock import patch

import pytest

from linux_monitor.services import (
    SERVICE_PROPERTIES,
    SYSTEMCTL_TIMEOUT,
    collect_service_properties,
    get_service_report,
    get_service_status,
    validate_service_name,
)


@pytest.fixture
def properties():
    """Provide a typical running systemd service."""
    return {
        "Id": "ssh.service",
        "LoadState": "loaded",
        "ActiveState": "active",
        "SubState": "running",
        "UnitFileState": "enabled",
        "Result": "success",
    }


@pytest.fixture
def systemctl(properties):
    """Mock systemctl without accessing live services."""
    output = "\n".join(f"{key}={value}" for key, value in properties.items())

    with patch("linux_monitor.services.subprocess.run") as runner:
        runner.return_value = subprocess.CompletedProcess(
            args=["systemctl"],
            returncode=0,
            stdout=output + "\n",
            stderr="",
        )
        yield runner


@pytest.mark.parametrize(
    "service",
    [
        "ssh.service",
        "docker.service",
        "nginx.service",
        "fail2ban.service",
        "ufw.service",
        "cron.service",
        "systemd-journald.service",
        "worker@1.service",
        "custom_app.service",
        "application.v2.service",
        "a.service",
        "a" * 247 + ".service",
    ],
)
def test_valid_service_names(service):
    """Accept supported explicit service names."""
    assert validate_service_name(service) is None


@pytest.mark.parametrize(
    "service",
    [
        "",
        " ",
        "ssh",
        ".service",
        "ssh.socket",
        "ssh.timer",
        "ssh.service ",
        " ssh.service",
        "ssh service",
        "/etc/ssh.service",
        "../ssh.service",
        "--help.service",
        "-x.service",
        "*.service",
        "ssh;whoami.service",
        "ssh|test.service",
        "ssh$(id).service",
        "ssh\n.service",
        "ssh\x00.service",
        "worker@.service",
        "worker@@1.service",
        "a" * 248 + ".service",
    ],
)
def test_invalid_service_names(service, systemctl):
    """Reject invalid names before starting a subprocess."""
    with pytest.raises(ValueError):
        get_service_report(service)

    systemctl.assert_not_called()


@pytest.mark.parametrize("service", [None, 42, True, 1.5, [], {}, b"ssh.service"])
def test_invalid_service_types(service, systemctl):
    """Reject non-string service names."""
    with pytest.raises(TypeError):
        collect_service_properties(service)

    systemctl.assert_not_called()


def test_collect_service_properties(systemctl, properties):
    """Parse all requested service properties."""
    assert collect_service_properties("ssh.service") == properties


def test_systemctl_command(systemctl):
    """Use a read-only command with explicit arguments and a timeout."""
    collect_service_properties("ssh.service")

    systemctl.assert_called_once_with(
        [
            "systemctl",
            "show",
            "--no-pager",
            "--all",
            *(f"--property={name}" for name in SERVICE_PROPERTIES),
            "--",
            "ssh.service",
        ],
        capture_output=True,
        text=True,
        timeout=SYSTEMCTL_TIMEOUT,
        check=False,
        shell=False,
    )


@pytest.mark.parametrize(
    ("load_state", "active_state", "expected"),
    [
        ("loaded", "active", "ACTIVE"),
        ("loaded", "inactive", "INACTIVE"),
        ("loaded", "failed", "FAILED"),
        ("not-found", "inactive", "NOT_FOUND"),
        ("masked", "inactive", "MASKED"),
        ("loaded", "activating", "UNKNOWN"),
        ("loaded", "deactivating", "UNKNOWN"),
        ("loaded", "reloading", "UNKNOWN"),
        ("error", "inactive", "UNKNOWN"),
        ("bad-setting", "failed", "UNKNOWN"),
        ("unexpected", "active", "UNKNOWN"),
        ("loaded", "unexpected", "UNKNOWN"),
    ],
)
def test_service_status(load_state, active_state, expected):
    """Classify load and active states consistently."""
    assert get_service_status(load_state, active_state) == expected


def test_complete_service_report(systemctl):
    """Return a complete JSON-compatible service report."""
    report = get_service_report("ssh.service")

    assert report == {
        "service": "ssh.service",
        "load_state": "loaded",
        "active_state": "active",
        "sub_state": "running",
        "unit_file_state": "enabled",
        "result": "success",
        "status": "ACTIVE",
    }

    assert json.loads(json.dumps(report, allow_nan=False)) == report
    systemctl.assert_called_once()


@pytest.mark.parametrize(
    ("service", "load", "active", "sub", "unit", "result", "status"),
    [
        (
            "ufw.service",
            "loaded",
            "active",
            "exited",
            "enabled",
            "success",
            "ACTIVE",
        ),
        (
            "systemd-journald.service",
            "loaded",
            "active",
            "running",
            "static",
            "success",
            "ACTIVE",
        ),
        (
            "missing.service",
            "not-found",
            "inactive",
            "dead",
            "",
            "success",
            "NOT_FOUND",
        ),
        (
            "disabled.service",
            "loaded",
            "inactive",
            "dead",
            "disabled",
            "success",
            "INACTIVE",
        ),
        (
            "broken.service",
            "loaded",
            "failed",
            "failed",
            "enabled",
            "exit-code",
            "FAILED",
        ),
        (
            "masked.service",
            "masked",
            "inactive",
            "dead",
            "masked",
            "",
            "MASKED",
        ),
    ],
)
def test_service_scenarios(systemctl, service, load, active, sub, unit, result, status):
    """Handle representative systemd service conditions."""
    systemctl.return_value.stdout = (
        f"Id={service}\n"
        f"LoadState={load}\n"
        f"ActiveState={active}\n"
        f"SubState={sub}\n"
        f"UnitFileState={unit}\n"
        f"Result={result}\n"
    )

    report = get_service_report(service)

    assert report["service"] == service
    assert report["status"] == status
    assert report["sub_state"] == sub
    assert report["unit_file_state"] == unit
    assert report["result"] == result


@pytest.mark.parametrize(
    "error",
    [
        FileNotFoundError("systemctl not found"),
        PermissionError("Permission denied"),
        OSError("Execution failed"),
    ],
)
def test_execution_errors(systemctl, error):
    """Preserve the original operating system exception."""
    systemctl.side_effect = error

    with pytest.raises(RuntimeError, match="Unable to execute") as exc:
        get_service_report("ssh.service")

    assert exc.value.__cause__ is error


def test_timeout(systemctl):
    """Handle subprocess timeouts."""
    error = subprocess.TimeoutExpired(
        cmd=["systemctl"],
        timeout=SYSTEMCTL_TIMEOUT,
    )

    systemctl.side_effect = error

    with pytest.raises(RuntimeError, match="timed out") as exc:
        get_service_report("ssh.service")

    assert exc.value.__cause__ is error


@pytest.mark.parametrize(
    ("stderr", "expected"),
    [
        ("Access denied\n", "Access denied"),
        ("", "exit code 1"),
        ("   ", "exit code 1"),
    ],
)
def test_nonzero_return_code(systemctl, stderr, expected):
    """Handle unsuccessful systemctl execution."""
    systemctl.return_value.returncode = 1
    systemctl.return_value.stderr = stderr

    with pytest.raises(RuntimeError, match=expected):
        get_service_report("ssh.service")


@pytest.mark.parametrize(
    "output",
    [
        "",
        "Id=ssh.service\n",
        "LoadState=loaded\nActiveState=active\n",
    ],
)
def test_incomplete_output(systemctl, output):
    """Reject incomplete property sets."""
    systemctl.return_value.stdout = output

    with pytest.raises(RuntimeError, match="Incomplete"):
        collect_service_properties("ssh.service")


@pytest.mark.parametrize(
    "line",
    [
        "invalid",
        "=unexpected",
        "UnexpectedProperty=value",
        "Id=duplicate.service",
        "ActiveState=inactive",
    ],
)
def test_malformed_output(systemctl, line):
    """Reject malformed, unknown and duplicate properties."""
    systemctl.return_value.stdout += line + "\n"

    with pytest.raises(RuntimeError, match="Malformed"):
        collect_service_properties("ssh.service")


@pytest.mark.parametrize(
    "key",
    ["Id", "LoadState", "ActiveState", "SubState"],
)
def test_empty_required_properties(systemctl, properties, key):
    """Reject empty mandatory property values."""
    properties[key] = ""

    systemctl.return_value.stdout = "\n".join(
        f"{name}={value}" for name, value in properties.items()
    )

    with pytest.raises(RuntimeError, match="Empty required property"):
        collect_service_properties("ssh.service")


def test_property_order_is_irrelevant(systemctl, properties):
    """Accept properties regardless of their output order."""
    systemctl.return_value.stdout = "\n".join(
        f"{key}={value}" for key, value in reversed(properties.items())
    )

    assert collect_service_properties("ssh.service") == properties


def test_single_collection_per_report(systemctl):
    """Avoid redundant service property collection."""
    get_service_report("ssh.service")

    assert systemctl.call_count == 1
