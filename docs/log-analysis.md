# Advanced Linux System Log Analysis

## Overview

The log analysis module collects a bounded sample of accessible
Linux journal events and generates aggregated statistics for
event severity, service identifiers and SSH authentication activity.

The implementation uses journalctl JSON output and Python standard
library modules.

## Implementation

- Source: `src/linux_monitor/logs.py`
- Tests: `tests/test_logs.py`

## Requirements

- Python 3.12 or newer.
- Linux with systemd-journald.
- An accessible journalctl executable.
- Permission to read the required journal entries.

The module runs with the permissions of the current user.

## Architecture

```mermaid
flowchart TD
    A[Linux Journal] --> B[Journal Collection]
    B --> C[JSON Parsing]
    C --> D[Severity Classification]
    C --> E[Service Identification]
    C --> F[SSH Event Analysis]
    D --> G[Aggregated Statistics]
    E --> G
    F --> G
    G --> H[JSON-compatible Report]
```

## Public Functions

| Function | Responsibility |
|---|---|
| `validate_limit()` | Validate collection limits |
| `collect_journal_entries()` | Collect bounded journal output |
| `parse_journal_entry()` | Parse JSON journal records |
| `get_severity()` | Normalize journal priorities |
| `get_service_identifier()` | Identify event sources |
| `analyze_ssh_events()` | Count SSH authentication events |
| `get_log_report()` | Generate aggregated statistics |

## Basic Usage

Run the following command from the repository root with the
project virtual environment active.

```bash
python - <<'PYTHON'
import json

from linux_monitor.logs import get_log_report

report = get_log_report(limit=500)

print(json.dumps(report, indent=4, allow_nan=False))
PYTHON
```

## Journal Collection

The module uses journalctl with JSON output and a bounded
number of requested entries.

```bash
journalctl --no-pager --quiet \
    --output=json \
    --lines=100 \
    --output-fields=PRIORITY,_SYSTEMD_UNIT,SYSLOG_IDENTIFIER,MESSAGE
```

### Collection Parameters

| Parameter | Value |
|---|---:|
| Default event limit | 100 |
| Minimum event limit | 1 |
| Maximum event limit | 10000 |
| Command timeout | 15 seconds |

Subprocess execution uses explicit arguments with shell
interpretation disabled.

The event limit controls the number of requested entries.
It does not impose a separate byte-size limit.

## Journal Fields

| Field | Purpose |
|---|---|
| `PRIORITY` | Event severity |
| `_SYSTEMD_UNIT` | Systemd unit identification |
| `SYSLOG_IDENTIFIER` | Alternative event identifier |
| `MESSAGE` | Internal SSH event classification |

Raw message contents are excluded from aggregated reports.

## Severity Classification

The module supports standard Linux journal priorities.

| Priority | Severity | Meaning |
|---:|---|---|
| 0 | EMERG | Emergency |
| 1 | ALERT | Immediate attention |
| 2 | CRIT | Critical condition |
| 3 | ERR | Error |
| 4 | WARNING | Warning |
| 5 | NOTICE | Significant event |
| 6 | INFO | Informational event |
| 7 | DEBUG | Debugging information |
| Other | UNKNOWN | Missing or unsupported priority |

Both integer and single-character string priorities are supported.

Invalid priority values are classified as UNKNOWN.

## Severity Filtering

```python
from linux_monitor.logs import get_log_report

warnings = get_log_report(limit=500, severity="WARNING")

print(warnings["total_entries"])
print(warnings["severity"])
```

Filtering applies to the collected sample and matches an exact
severity label.

The example selects warning events from the latest 500 accessible
journal entries.

Supported severity names are case-sensitive.

## Service Statistics

Events are grouped using the following priority order:

1. A supported systemd unit identifier.
2. A supported syslog identifier.
3. UNKNOWN.

The implementation validates identifier characters and length
before including them in service statistics.

Unsupported identifiers fall back to the next available source.

```python
from linux_monitor.logs import get_log_report

report = get_log_report(limit=500)

for service, count in report["services"].items():
    print(service, count)
```

Service counts are returned in descending frequency order.

## SSH Authentication Analysis

The module recognizes selected authentication message patterns
associated with OpenSSH services and identifiers.

Supported service units:

- `ssh.service`
- `sshd.service`

Supported identifiers:

- `sshd`
- `sshd-session`

### Authentication Counters

| Counter | Description |
|---|---|
| `accepted` | Recognized successful authentication messages |
| `failed` | Recognized failed authentication messages |
| `invalid_user` | Recognized invalid-user messages |

```python
from linux_monitor.logs import get_log_report

report = get_log_report(limit=1000)

print(report["ssh_authentication"])
```

Authentication categories may overlap.

A failed authentication message referring to an invalid user
can increment both failed and invalid_user counters.

These counters represent matching journal records rather than
unique authentication sessions.

## Report Structure

| Field | Description |
|---|---|
| `timestamp` | UTC report generation timestamp |
| `requested_limit` | Requested journal sample size |
| `severity_filter` | Selected severity or null |
| `total_entries` | Number of selected valid records |
| `invalid_entries` | Number of malformed or unsupported records |
| `severity` | Event counts grouped by severity |
| `services` | Event counts grouped by identifier |
| `ssh_authentication` | SSH authentication statistics |

## Example Output

The following example uses synthetic aggregated data.

```json
{
    "timestamp": "2026-12-27T15:00:00+00:00",
    "requested_limit": 100,
    "severity_filter": null,
    "total_entries": 100,
    "invalid_entries": 0,
    "severity": {
        "EMERG": 0,
        "ALERT": 0,
        "CRIT": 0,
        "ERR": 3,
        "WARNING": 12,
        "NOTICE": 15,
        "INFO": 70,
        "DEBUG": 0,
        "UNKNOWN": 0
    },
    "services": {
        "systemd": 40,
        "ssh.service": 25,
        "nginx.service": 20,
        "kernel": 15
    },
    "ssh_authentication": {
        "accepted": 5,
        "failed": 2,
        "invalid_user": 1
    }
}
```

## Error Handling

| Condition | Behavior |
|---|---|
| Invalid limit type | TypeError |
| Limit outside the supported range | ValueError |
| Invalid severity type | TypeError |
| Unsupported severity | ValueError |
| Missing journalctl executable | RuntimeError |
| Command timeout | RuntimeError |
| Non-zero command exit code | RuntimeError |
| Malformed JSON record | Counted as invalid |
| Empty journal output | Empty statistics |
| Missing priority | UNKNOWN |
| Missing service identifier | UNKNOWN |
| Non-text SSH message | Skipped during SSH analysis |

Blank input lines are ignored.

Valid records remain available when individual JSON records
cannot be parsed.

## Security and Privacy

The module performs read-only journal queries.

- No automatic privilege escalation.
- No modification or deletion of journal entries.
- No automatic service configuration changes.
- No raw messages in aggregated reports.
- No extraction of authentication usernames or source IP addresses
  into dedicated report fields.

Service identifiers remain visible in the report and may contain
environment-specific information.

The low-level journal collection function returns raw records
and should be handled as sensitive data.

Review aggregated reports before sharing them externally.

## Automated Testing

The module includes 130 automated tests.

Tests use synthetic journal entries, mocked subprocess calls,
pytest fixtures and parameterized inputs.

Test scenarios include:

- Collection limits.
- Journal command construction.
- Empty journal responses.
- Execution failures and timeouts.
- JSON parsing.
- Malformed journal records.
- Severity classification and filtering.
- Service identifier fallback.
- SSH authentication event classification.
- Missing and unexpected field types.
- Aggregated event count consistency.
- JSON serialization compatibility.
- Exclusion of raw authentication messages.

Run the log analysis tests.

```bash
python -m pytest tests/test_logs.py \
    -o addopts="--strict-markers --strict-config" \
    --cov=linux_monitor.logs \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=90
```

## Local Validation

| Metric | Result |
|---|---:|
| Log analysis tests | 130 passed |
| Module statements covered | 103/103 |
| Module branches covered | 46/46 |
| Module coverage | 100% |
| Complete regression suite | 1153 passed |
| Project statements covered | 745/745 |
| Project branches covered | 288/288 |

Validated locally on Ubuntu 26.04.1 LTS using Python 3.14.4
and systemd 259.

## Operational Limitations

- Collection is limited to locally accessible journal entries.
- The module analyzes bounded samples.
- Severity filtering occurs after collection.
- SSH detection depends on supported message formats.
- Authentication counters can overlap.
- Missing permissions can restrict journal visibility.
- An empty or limited sample does not establish system health.
- Service identifiers are not a complete anonymization mechanism.
- Continuous streaming and remote collection are outside the scope.

## Related Documentation

- [Systemd Service Monitoring](service-monitoring.md)
- [Security Configuration Checks](security-checks.md)
- [Unified JSON Report](unified-json-report.md)
