"""Read-only SSH, UFW and Fail2ban configuration checks."""

import re
import subprocess
from pathlib import Path
from typing import Any

from linux_monitor.services import get_service_report

COMMAND_TIMEOUT = 10

COMMANDS = {
    "ssh": ("/usr/sbin/sshd", "-T"),
    "ufw": ("/usr/sbin/ufw", "status", "verbose"),
    "ping": ("/usr/bin/fail2ban-client", "ping"),
    "jails": ("/usr/bin/fail2ban-client", "status"),
    "sshd_jail": ("/usr/bin/fail2ban-client", "status", "sshd"),
}


def _run_check(name: str) -> str:
    """Execute a predefined read-only command without interactive prompts."""
    command = COMMANDS[name]

    if not Path(command[0]).is_file():
        raise FileNotFoundError(f"Required tool not found: {command[0]}")

    try:
        result = subprocess.run(
            ["/usr/bin/sudo", "-n", "--", *command],
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT,
            check=False,
            shell=False,
            env={
                "LC_ALL": "C",
                "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
            },
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"Security check timed out: {name}") from error
    except OSError as error:
        raise RuntimeError(f"Unable to execute security check: {name}") from error

    if result.returncode != 0:
        if result.stderr.lstrip().startswith("sudo:"):
            raise PermissionError(f"Administrative access unavailable: {name}")

        raise RuntimeError(f"Security check failed: {name}")

    if not result.stdout.strip():
        raise ValueError(f"Empty command output: {name}")

    return result.stdout


def _parse_boolean(value: str) -> bool:
    """Convert an explicit OpenSSH yes or no value."""
    if value not in {"yes", "no"}:
        raise ValueError("Invalid SSH boolean value")

    return value == "yes"


def _extract_field(output: str, label: str) -> str:
    """Extract one labeled field from command output."""
    matches = re.findall(
        rf"^[ \t|`+-]*{re.escape(label)}:[ \t]*(.*)$",
        output,
        flags=re.MULTILINE,
    )

    if len(matches) != 1:
        raise ValueError(f"Missing or duplicate field: {label}")

    return matches[0].strip()


def _parse_counter(value: str) -> int:
    """Parse a non-negative integer counter."""
    if re.fullmatch(r"[0-9]+", value) is None:
        raise ValueError("Invalid numeric counter")

    return int(value)


def get_ssh_report() -> dict[str, Any]:
    """Report effective global SSH authentication settings."""
    service = get_service_report("ssh.service")
    output = _run_check("ssh")

    required = {
        "permitrootlogin",
        "passwordauthentication",
        "pubkeyauthentication",
        "kbdinteractiveauthentication",
        "permitemptypasswords",
        "maxauthtries",
        "usepam",
    }

    settings: dict[str, str] = {}

    for line in output.splitlines():
        parts = line.split(maxsplit=1)

        if not parts or parts[0] not in required:
            continue

        if len(parts) != 2 or parts[0] in settings:
            raise ValueError("Malformed SSH configuration output")

        settings[parts[0]] = parts[1].strip()

    if set(settings) != required:
        raise ValueError("Incomplete SSH configuration output")

    root_login = settings["permitrootlogin"]

    if root_login not in {
        "yes",
        "no",
        "prohibit-password",
        "without-password",
        "forced-commands-only",
    }:
        raise ValueError("Invalid SSH root login policy")

    attempts = _parse_counter(settings["maxauthtries"])

    if attempts == 0:
        raise ValueError("Invalid SSH authentication attempt limit")

    return {
        "service_status": service["status"],
        "permit_root_login": root_login,
        "password_authentication": _parse_boolean(settings["passwordauthentication"]),
        "public_key_authentication": _parse_boolean(settings["pubkeyauthentication"]),
        "keyboard_interactive_authentication": _parse_boolean(
            settings["kbdinteractiveauthentication"]
        ),
        "permit_empty_passwords": _parse_boolean(settings["permitemptypasswords"]),
        "use_pam": _parse_boolean(settings["usepam"]),
        "max_auth_tries": attempts,
    }


def get_ufw_report() -> dict[str, Any]:
    """Report UFW runtime status, logging and default policies."""
    service = get_service_report("ufw.service")
    output = _run_check("ufw")

    status = _extract_field(output, "Status")

    if status not in {"active", "inactive"}:
        raise ValueError("Invalid UFW status")

    report: dict[str, Any] = {
        "service_status": service["status"],
        "enabled": status == "active",
        "logging": None,
        "incoming": None,
        "outgoing": None,
        "routed": None,
    }

    if status == "inactive":
        return report

    logging = _extract_field(output, "Logging")
    defaults = _extract_field(output, "Default")

    if re.fullmatch(r"(?:off|on(?: \([a-z]+\))?)", logging) is None:
        raise ValueError("Invalid UFW logging setting")

    policies = re.fullmatch(
        r"(allow|deny|reject) \(incoming\),\s*"
        r"(allow|deny|reject) \(outgoing\),\s*"
        r"(allow|deny|reject|disabled) \(routed\)",
        defaults,
    )

    if policies is None:
        raise ValueError("Invalid UFW default policies")

    report.update(
        {
            "logging": logging,
            "incoming": policies.group(1),
            "outgoing": policies.group(2),
            "routed": policies.group(3),
        }
    )

    return report


def get_fail2ban_report() -> dict[str, Any]:
    """Report Fail2ban availability and SSH jail counters."""
    service = get_service_report("fail2ban.service")

    report: dict[str, Any] = {
        "service_status": service["status"],
        "server_available": None,
        "sshd_jail_enabled": None,
        "currently_failed": None,
        "total_failed": None,
        "currently_banned": None,
        "total_banned": None,
    }

    if service["status"] != "ACTIVE":
        return report

    ping = _run_check("ping")

    if ping.strip() != "Server replied: pong":
        raise ValueError("Unexpected Fail2ban ping response")

    report["server_available"] = True

    output = _run_check("jails")
    count = _parse_counter(_extract_field(output, "Number of jail"))
    jail_list = _extract_field(output, "Jail list")

    jails = [item.strip() for item in jail_list.split(",") if item.strip()]

    if len(jails) != count:
        raise ValueError("Inconsistent Fail2ban jail count")

    report["sshd_jail_enabled"] = "sshd" in jails

    if not report["sshd_jail_enabled"]:
        return report

    jail_output = _run_check("sshd_jail")

    fields = {
        "currently_failed": "Currently failed",
        "total_failed": "Total failed",
        "currently_banned": "Currently banned",
        "total_banned": "Total banned",
    }

    for key, label in fields.items():
        report[key] = _parse_counter(_extract_field(jail_output, label))

    return report


def get_security_report() -> dict[str, Any]:
    """Aggregate SSH, UFW and Fail2ban security checks."""
    return {
        "ssh": get_ssh_report(),
        "ufw": get_ufw_report(),
        "fail2ban": get_fail2ban_report(),
    }
