"""Read-only Linux journal analysis and aggregated event reporting."""

import json
import re
import subprocess
from collections import Counter
from datetime import UTC, datetime
from typing import Any

DEFAULT_LIMIT = 100
MAX_LIMIT = 10_000
COMMAND_TIMEOUT = 15

SEVERITIES = (
    "EMERG",
    "ALERT",
    "CRIT",
    "ERR",
    "WARNING",
    "NOTICE",
    "INFO",
    "DEBUG",
)

JOURNAL_FIELDS = (
    "PRIORITY",
    "_SYSTEMD_UNIT",
    "SYSLOG_IDENTIFIER",
    "MESSAGE",
)

SSH_UNITS = {"ssh.service", "sshd.service"}
SSH_IDENTIFIERS = {"sshd", "sshd-session"}

SAFE_IDENTIFIER = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}")

SSH_ACCEPTED = re.compile(
    r"^Accepted \S+ for \S+ from \S+",
    re.IGNORECASE,
)

SSH_FAILED = re.compile(
    r"^Failed \S+ for (?:invalid user )?\S+ from \S+",
    re.IGNORECASE,
)

SSH_INVALID_USER = re.compile(
    r"^(?:Invalid user |Failed \S+ for invalid user )\S+ from \S+",
    re.IGNORECASE,
)


def validate_limit(limit: int) -> None:
    """Validate the maximum number of journal entries."""
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise TypeError("Journal limit must be an integer")

    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError(f"Journal limit must be between 1 and {MAX_LIMIT}")


def get_severity(priority: object) -> str:
    """Convert a journal priority to a normalized severity label."""
    if isinstance(priority, bool):
        return "UNKNOWN"

    if isinstance(priority, int) and 0 <= priority < len(SEVERITIES):
        return SEVERITIES[priority]

    if isinstance(priority, str) and priority in "01234567" and len(priority) == 1:
        return SEVERITIES[int(priority)]

    return "UNKNOWN"


def collect_journal_entries(limit: int = DEFAULT_LIMIT) -> list[str]:
    """Collect a bounded sample of accessible journal entries."""
    validate_limit(limit)

    command = [
        "journalctl",
        "--no-pager",
        "--quiet",
        "--output=json",
        f"--lines={limit}",
        "--output-fields=" + ",".join(JOURNAL_FIELDS),
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError("Journal collection timed out") from error
    except OSError as error:
        raise RuntimeError("Unable to execute journalctl") from error

    if result.returncode != 0:
        raise RuntimeError("Journal collection failed")

    return result.stdout.split("\n")[:limit] if result.stdout else []


def parse_journal_entry(line: str) -> dict[str, Any] | None:
    """Parse one journal JSON object without exposing malformed input."""
    if not isinstance(line, str):
        raise TypeError("Journal entry must be a string")

    try:
        entry = json.loads(line)
    except (json.JSONDecodeError, RecursionError):
        return None

    if not isinstance(entry, dict):
        return None

    return entry


def get_service_identifier(entry: dict[str, Any]) -> str:
    """Return a supported unit or identifier, falling back to UNKNOWN."""
    for field in ("_SYSTEMD_UNIT", "SYSLOG_IDENTIFIER"):
        value = entry.get(field)

        if (
            isinstance(value, str)
            and SAFE_IDENTIFIER.fullmatch(value)
            and not re.fullmatch(r"[0-9.]+", value)
        ):
            return value

    return "UNKNOWN"


def analyze_ssh_events(entries: list[dict[str, Any]]) -> dict[str, int]:
    """Count selected OpenSSH authentication events without raw messages."""
    counts = {
        "accepted": 0,
        "failed": 0,
        "invalid_user": 0,
    }

    for entry in entries:
        unit = entry.get("_SYSTEMD_UNIT")
        identifier = entry.get("SYSLOG_IDENTIFIER")

        is_ssh_unit = isinstance(unit, str) and unit in SSH_UNITS
        is_ssh_identifier = (
            isinstance(identifier, str) and identifier in SSH_IDENTIFIERS
        )

        if not (is_ssh_unit or is_ssh_identifier):
            continue

        message = entry.get("MESSAGE")

        if not isinstance(message, str):
            continue

        if SSH_ACCEPTED.match(message):
            counts["accepted"] += 1

        if SSH_FAILED.match(message):
            counts["failed"] += 1

        if SSH_INVALID_USER.match(message):
            counts["invalid_user"] += 1

    return counts


def get_log_report(
    limit: int = DEFAULT_LIMIT,
    severity: str | None = None,
) -> dict[str, Any]:
    """Generate an aggregated report from a bounded journal sample."""
    if severity is not None:
        if not isinstance(severity, str):
            raise TypeError("Severity must be a string or None")

        if severity not in (*SEVERITIES, "UNKNOWN"):
            raise ValueError("Unsupported severity")

    timestamp = datetime.now(UTC).isoformat()
    lines = collect_journal_entries(limit)

    severity_counts = dict.fromkeys((*SEVERITIES, "UNKNOWN"), 0)
    service_counts: Counter[str] = Counter()

    selected = []
    invalid_entries = 0

    for line in lines:
        if not line.strip():
            continue

        entry = parse_journal_entry(line)

        if entry is None:
            invalid_entries += 1
            continue

        level = get_severity(entry.get("PRIORITY"))

        if severity is not None and level != severity:
            continue

        severity_counts[level] += 1
        service_counts[get_service_identifier(entry)] += 1
        selected.append(entry)

    return {
        "timestamp": timestamp,
        "requested_limit": limit,
        "severity_filter": severity,
        "total_entries": len(selected),
        "invalid_entries": invalid_entries,
        "severity": severity_counts,
        "services": dict(service_counts.most_common()),
        "ssh_authentication": analyze_ssh_events(selected),
    }
