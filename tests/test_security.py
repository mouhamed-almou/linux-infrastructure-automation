"""Unit tests for read-only Linux security checks."""

import json
import subprocess
from unittest.mock import call, patch

import pytest

from linux_monitor import security


@pytest.fixture
def ssh_output():
    """Provide effective OpenSSH settings."""
    return (
        "port 22\n"
        "usepam yes\n"
        "maxauthtries 6\n"
        "permitrootlogin no\n"
        "pubkeyauthentication yes\n"
        "passwordauthentication no\n"
        "kbdinteractiveauthentication no\n"
        "permitemptypasswords no\n"
    )


@pytest.fixture
def ufw_output():
    """Provide active UFW settings."""
    return (
        "Status: active\n"
        "Logging: on (low)\n"
        "Default: deny (incoming), allow (outgoing), deny (routed)\n"
        "New profiles: skip\n"
    )


@pytest.fixture
def jail_output():
    """Provide simulated SSH jail statistics."""
    return (
        "Status for the jail: sshd\n"
        "|- Filter\n"
        "|  |- Currently failed: 2\n"
        "|  |- Total failed: 15\n"
        "`- Actions\n"
        "   |- Currently banned: 1\n"
        "   |- Total banned: 4\n"
        "   `- Banned IP list: 192.0.2.10\n"
    )


@pytest.fixture
def responses(ssh_output, ufw_output, jail_output):
    """Provide isolated command responses."""
    return {
        "ssh": ssh_output,
        "ufw": ufw_output,
        "ping": "Server replied: pong\n",
        "jails": "Status\n|- Number of jail: 1\n`- Jail list: sshd\n",
        "sshd_jail": jail_output,
    }


@pytest.fixture
def checks(responses):
    """Replace all live monitoring dependencies."""
    with (
        patch.object(security, "get_service_report") as service,
        patch.object(security, "_run_check") as command,
    ):
        service.return_value = {"status": "ACTIVE"}
        command.side_effect = responses.__getitem__
        yield service, command


@pytest.fixture
def runner():
    """Mock command execution and tool availability."""
    with (
        patch.object(security.Path, "is_file", return_value=True),
        patch.object(security.subprocess, "run") as process,
    ):
        process.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout="valid output\n",
            stderr="",
        )
        yield process


@pytest.mark.parametrize("name", security.COMMANDS)
def test_command_execution(name, runner):
    """Execute only predefined commands through noninteractive sudo."""
    result = security._run_check(name)

    assert result == "valid output\n"

    args, kwargs = runner.call_args

    assert args[0] == [
        "/usr/bin/sudo",
        "-n",
        "--",
        *security.COMMANDS[name],
    ]
    assert kwargs["shell"] is False
    assert kwargs["timeout"] == 10
    assert kwargs["capture_output"] is True
    assert kwargs["text"] is True
    assert kwargs["check"] is False
    assert kwargs["env"]["LC_ALL"] == "C"
    runner.assert_called_once()


def test_unknown_command(runner):
    """Reject unknown command identifiers."""
    with pytest.raises(KeyError):
        security._run_check("unknown")

    runner.assert_not_called()


def test_missing_tool(runner):
    """Reject missing administrative tools before execution."""
    with (
        patch.object(security.Path, "is_file", return_value=False),
        pytest.raises(FileNotFoundError),
    ):
        security._run_check("ssh")

    runner.assert_not_called()


def test_timeout(runner):
    """Handle command execution timeouts."""
    error = subprocess.TimeoutExpired("sshd", 10)
    runner.side_effect = error

    with pytest.raises(RuntimeError, match="timed out") as exc:
        security._run_check("ssh")

    assert exc.value.__cause__ is error


@pytest.mark.parametrize(
    "error",
    [
        OSError("Execution failure"),
        FileNotFoundError("Missing executable"),
        PermissionError("Access denied"),
    ],
)
def test_execution_errors(runner, error):
    """Preserve operating system exceptions."""
    runner.side_effect = error

    with pytest.raises(RuntimeError, match="Unable to execute") as exc:
        security._run_check("ufw")

    assert exc.value.__cause__ is error


def test_sudo_permission_error(runner):
    """Report unavailable administrative access."""
    runner.return_value.returncode = 1
    runner.return_value.stderr = "sudo: a password is required"

    with pytest.raises(PermissionError):
        security._run_check("ssh")


def test_nonzero_command_exit(runner):
    """Reject unsuccessful commands without exposing stderr."""
    runner.return_value.returncode = 1
    runner.return_value.stderr = "internal diagnostic details"

    with pytest.raises(RuntimeError, match="Security check failed") as exc:
        security._run_check("ping")

    assert "internal diagnostic details" not in str(exc.value)


@pytest.mark.parametrize("output", ["", " ", "\n", "\t"])
def test_empty_output(runner, output):
    """Reject empty command output."""
    runner.return_value.stdout = output

    with pytest.raises(ValueError, match="Empty command output"):
        security._run_check("ssh")


@pytest.mark.parametrize(
    ("value", "expected"),
    [("yes", True), ("no", False)],
)
def test_boolean_values(value, expected):
    """Parse explicit SSH boolean values."""
    assert security._parse_boolean(value) is expected


@pytest.mark.parametrize("value", ["", "true", "1", "unknown", "YES"])
def test_invalid_boolean_values(value):
    """Reject unsupported SSH boolean values."""
    with pytest.raises(ValueError):
        security._parse_boolean(value)


@pytest.mark.parametrize("value", ["-1", "1.5", "", "abc", "+2"])
def test_invalid_counters(value):
    """Reject invalid monitoring counters."""
    with pytest.raises(ValueError):
        security._parse_counter(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [("0", 0), ("15", 15), ("1000", 1000)],
)
def test_valid_counters(value, expected):
    """Convert non-negative counters to integers."""
    assert security._parse_counter(value) == expected


def test_ssh_report(checks):
    """Collect SSH authentication settings."""
    service, command = checks

    report = security.get_ssh_report()

    assert report == {
        "service_status": "ACTIVE",
        "permit_root_login": "no",
        "password_authentication": False,
        "public_key_authentication": True,
        "keyboard_interactive_authentication": False,
        "permit_empty_passwords": False,
        "use_pam": True,
        "max_auth_tries": 6,
    }

    service.assert_called_once_with("ssh.service")
    command.assert_called_once_with("ssh")


@pytest.mark.parametrize(
    "policy",
    [
        "yes",
        "no",
        "prohibit-password",
        "without-password",
        "forced-commands-only",
    ],
)
def test_ssh_root_login_policies(checks, responses, policy):
    """Preserve supported SSH root login policies."""
    responses["ssh"] = responses["ssh"].replace(
        "permitrootlogin no",
        f"permitrootlogin {policy}",
    )

    assert security.get_ssh_report()["permit_root_login"] == policy


@pytest.mark.parametrize(
    ("original", "replacement"),
    [
        ("permitrootlogin no", "permitrootlogin invalid"),
        ("maxauthtries 6", "maxauthtries 0"),
        ("maxauthtries 6", "maxauthtries invalid"),
        ("passwordauthentication no", "passwordauthentication maybe"),
        ("usepam yes", ""),
        ("usepam yes", "usepam"),
    ],
)
def test_invalid_ssh_output(checks, responses, original, replacement):
    """Reject invalid SSH settings."""
    responses["ssh"] = responses["ssh"].replace(original, replacement)

    with pytest.raises(ValueError):
        security.get_ssh_report()


def test_duplicate_ssh_setting(checks, responses):
    """Reject duplicate SSH settings."""
    responses["ssh"] += "usepam no\n"

    with pytest.raises(ValueError, match="Malformed"):
        security.get_ssh_report()


def test_ssh_unrelated_settings(checks, responses):
    """Ignore unrelated settings and empty lines."""
    responses["ssh"] += "\nloglevel INFO\n"

    assert security.get_ssh_report()["max_auth_tries"] == 6


def test_ufw_active(checks):
    """Parse active firewall policies."""
    service, command = checks

    report = security.get_ufw_report()

    assert report == {
        "service_status": "ACTIVE",
        "enabled": True,
        "logging": "on (low)",
        "incoming": "deny",
        "outgoing": "allow",
        "routed": "deny",
    }

    service.assert_called_once_with("ufw.service")
    command.assert_called_once_with("ufw")


def test_ufw_inactive(checks, responses):
    """Avoid inventing policy values for an inactive firewall."""
    responses["ufw"] = "Status: inactive\n"

    report = security.get_ufw_report()

    assert report["enabled"] is False
    assert report["logging"] is None
    assert report["incoming"] is None
    assert report["outgoing"] is None
    assert report["routed"] is None


@pytest.mark.parametrize("logging", ["off", "on", "on (high)", "on (medium)"])
def test_ufw_logging(checks, responses, logging):
    """Preserve firewall logging settings."""
    responses["ufw"] = responses["ufw"].replace("on (low)", logging)

    assert security.get_ufw_report()["logging"] == logging


@pytest.mark.parametrize(
    ("original", "replacement"),
    [
        ("Status: active", "Status: unknown"),
        ("Logging: on (low)", "Logging: invalid"),
        ("deny (incoming)", "invalid (incoming)"),
        ("Logging: on (low)", ""),
        ("Status: active", "Status: active\nStatus: inactive"),
    ],
)
def test_invalid_ufw_output(checks, responses, original, replacement):
    """Reject malformed or incomplete firewall output."""
    responses["ufw"] = responses["ufw"].replace(original, replacement)

    with pytest.raises(ValueError):
        security.get_ufw_report()


def test_ufw_disabled_routing(checks, responses):
    """Parse a disabled routed policy."""
    responses["ufw"] = responses["ufw"].replace("deny (routed)", "disabled (routed)")

    assert security.get_ufw_report()["routed"] == "disabled"


def test_fail2ban_report(checks):
    """Return Fail2ban jail statistics without IP addresses."""
    service, command = checks

    report = security.get_fail2ban_report()

    assert report == {
        "service_status": "ACTIVE",
        "server_available": True,
        "sshd_jail_enabled": True,
        "currently_failed": 2,
        "total_failed": 15,
        "currently_banned": 1,
        "total_banned": 4,
    }

    assert "192.0.2.10" not in json.dumps(report)
    service.assert_called_once_with("fail2ban.service")

    assert command.call_args_list == [
        call("ping"),
        call("jails"),
        call("sshd_jail"),
    ]


@pytest.mark.parametrize("status", ["INACTIVE", "FAILED", "NOT_FOUND", "MASKED"])
def test_unavailable_fail2ban_service(checks, status):
    """Skip client execution when the service is unavailable."""
    service, command = checks
    service.return_value = {"status": status}

    report = security.get_fail2ban_report()

    assert report["service_status"] == status
    assert report["server_available"] is None
    assert report["sshd_jail_enabled"] is None
    command.assert_not_called()


def test_invalid_ping_response(checks, responses):
    """Reject unexpected Fail2ban ping output."""
    responses["ping"] = "Unexpected response"

    with pytest.raises(ValueError, match="ping"):
        security.get_fail2ban_report()


@pytest.mark.parametrize(
    "output",
    [
        "Number of jail: 0\nJail list:\n",
        "Number of jail: 1\nJail list: nginx-http-auth\n",
    ],
)
def test_missing_ssh_jail(checks, responses, output):
    """Handle an unavailable SSH jail."""
    responses["jails"] = output

    report = security.get_fail2ban_report()

    assert report["sshd_jail_enabled"] is False
    assert report["currently_failed"] is None
    assert report["currently_banned"] is None
    assert checks[1].call_count == 2


def test_multiple_jails(checks, responses):
    """Identify the SSH jail among multiple configured jails."""
    responses["jails"] = "Number of jail: 3\nJail list: nginx-http-auth, sshd, custom\n"

    assert security.get_fail2ban_report()["sshd_jail_enabled"] is True


def test_invalid_jail_count(checks, responses):
    """Reject inconsistent jail counts."""
    responses["jails"] = "Number of jail: 2\nJail list: sshd\n"

    with pytest.raises(ValueError, match="Inconsistent"):
        security.get_fail2ban_report()


@pytest.mark.parametrize(
    "label",
    [
        "Currently failed",
        "Total failed",
        "Currently banned",
        "Total banned",
    ],
)
def test_missing_jail_counter(checks, responses, label):
    """Reject missing SSH jail counters."""
    responses["sshd_jail"] = responses["sshd_jail"].replace(label, "missing")

    with pytest.raises(ValueError, match="Missing"):
        security.get_fail2ban_report()


def test_security_report(checks):
    """Aggregate all three security reports."""
    service, command = checks

    report = security.get_security_report()

    assert set(report) == {"ssh", "ufw", "fail2ban"}
    assert report["ssh"]["permit_root_login"] == "no"
    assert report["ufw"]["enabled"] is True
    assert report["fail2ban"]["sshd_jail_enabled"] is True

    assert service.call_args_list == [
        call("ssh.service"),
        call("ufw.service"),
        call("fail2ban.service"),
    ]

    assert command.call_count == 5
    assert json.loads(json.dumps(report, allow_nan=False)) == report


def test_security_report_error_propagation(checks):
    """Propagate collection errors without returning partial results."""
    _, command = checks
    command.side_effect = PermissionError("Access denied")

    with pytest.raises(PermissionError):
        security.get_security_report()

    command.assert_called_once_with("ssh")
