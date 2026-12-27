# Linux Security Configuration Checks

## Overview

The security monitoring module provides read-only configuration
checks for OpenSSH, UFW and Fail2ban.

It combines systemd service monitoring with structured parsing
of administrative command output.

The module helps administrators review selected security settings
without modifying system configuration.

## Implementation

- Source: `src/linux_monitor/security.py`
- Tests: `tests/test_security.py`
- Shared service monitoring: `src/linux_monitor/services.py`

## Requirements

- Python 3.12 or newer.
- Linux with systemd.
- OpenSSH Server.
- UFW.
- Fail2ban.
- Administrative authorization for the required read-only commands.

The implementation uses Python standard library modules and the
existing systemd monitoring component.

## Architecture

```mermaid
flowchart TD
    A[Security Report] --> B[SSH Checks]
    A --> C[UFW Checks]
    A --> D[Fail2ban Checks]
    E[Systemd Monitoring] --> B
    E --> C
    E --> D
    B --> F[Structured Results]
    C --> F
    D --> F
    F --> G[JSON-compatible Dictionary]
```

## Public Functions

| Function | Responsibility |
|---|---|
| `get_ssh_report()` | Inspect SSH authentication settings |
| `get_ufw_report()` | Inspect firewall status and default policies |
| `get_fail2ban_report()` | Inspect Fail2ban and SSH jail statistics |
| `get_security_report()` | Aggregate all security checks |

## Basic Usage

Run the following commands from the repository root with the
project virtual environment active.

```bash
sudo -v

python - <<'PYTHON'
import json

from linux_monitor.security import get_security_report

report = get_security_report()

print(json.dumps(report, indent=4, allow_nan=False))
PYTHON
```

The Python application runs under the current user account.

Administrative commands use noninteractive sudo. Authorization
must already be available for the requested operations.

## SSH Configuration Monitoring

The SSH component retrieves effective global configuration using
the OpenSSH server configuration test interface.

```bash
sudo /usr/sbin/sshd -T
```

### Reported Settings

| Field | Description |
|---|---|
| `service_status` | Normalized systemd service state |
| `permit_root_login` | Root login policy |
| `password_authentication` | Password authentication setting |
| `public_key_authentication` | Public key authentication setting |
| `keyboard_interactive_authentication` | Interactive authentication setting |
| `permit_empty_passwords` | Empty password policy |
| `use_pam` | PAM integration |
| `max_auth_tries` | Authentication attempt limit |

The parser converts explicit yes and no values into Python booleans.

The root login policy is preserved as a string to support the
different OpenSSH policy values.

### Example

```python
from linux_monitor.security import get_ssh_report

report = get_ssh_report()

print(report["service_status"])
print(report["permit_root_login"])
print(report["password_authentication"])
```

The report covers global settings. Connection-specific Match rules
may produce different effective settings for particular users,
addresses or connection contexts.

## UFW Firewall Monitoring

The firewall component retrieves the current UFW status and
default traffic policies.

```bash
sudo /usr/sbin/ufw status verbose
```

### Reported Settings

| Field | Description |
|---|---|
| `service_status` | Systemd service state |
| `enabled` | UFW runtime status |
| `logging` | Firewall logging setting |
| `incoming` | Default incoming policy |
| `outgoing` | Default outgoing policy |
| `routed` | Default routed traffic policy |

The firewall runtime status is evaluated independently of the
systemd service state.

When UFW is inactive, unavailable policy and logging values are
represented using Python None or JSON null.

### Example

```python
from linux_monitor.security import get_ufw_report

report = get_ufw_report()

print(report["enabled"])
print(report["incoming"])
print(report["outgoing"])
```

Individual firewall rules and exceptions are outside the scope
of this component.

## Fail2ban Monitoring

The Fail2ban component checks service availability, server
responsiveness and SSH jail statistics.

The following read-only operations are used.

```bash
sudo /usr/bin/fail2ban-client ping
sudo /usr/bin/fail2ban-client status
sudo /usr/bin/fail2ban-client status sshd
```

### Reported Settings

| Field | Description |
|---|---|
| `service_status` | Systemd service state |
| `server_available` | Successful server response |
| `sshd_jail_enabled` | SSH jail presence |
| `currently_failed` | Current failure counter |
| `total_failed` | Total failure counter |
| `currently_banned` | Current ban counter |
| `total_banned` | Total ban counter |

The module skips Fail2ban client queries when the service is
not active.

Unavailable measurements are represented as null values.

When the SSH jail is absent, its statistics remain unavailable.

The report excludes banned IP addresses.

### Example

```python
from linux_monitor.security import get_fail2ban_report

report = get_fail2ban_report()

print(report["sshd_jail_enabled"])
print(report["currently_banned"])
```

## Example Security Report

The following example illustrates a successful collection using
representative configuration values.

```json
{
    "ssh": {
        "service_status": "ACTIVE",
        "permit_root_login": "no",
        "password_authentication": false,
        "public_key_authentication": true,
        "keyboard_interactive_authentication": false,
        "permit_empty_passwords": false,
        "use_pam": true,
        "max_auth_tries": 6
    },
    "ufw": {
        "service_status": "ACTIVE",
        "enabled": true,
        "logging": "on (low)",
        "incoming": "deny",
        "outgoing": "allow",
        "routed": "deny"
    },
    "fail2ban": {
        "service_status": "ACTIVE",
        "server_available": true,
        "sshd_jail_enabled": true,
        "currently_failed": 0,
        "total_failed": 0,
        "currently_banned": 0,
        "total_banned": 0
    }
}
```

## Command Execution

Administrative checks use a predefined command mapping.

Execution controls include:

- Absolute administrative executable paths.
- Explicit subprocess argument lists.
- Shell execution disabled.
- Noninteractive sudo.
- A 10-second timeout per command.
- Captured standard output and standard error.
- Explicit return code checking.
- Structured output validation.

The implementation requests the C locale for predictable parsing.
The effective command environment remains subject to sudo policy.

## Error Handling

| Condition | Exception |
|---|---|
| Missing administrative tool | FileNotFoundError |
| Administrative authorization unavailable | PermissionError |
| Command timeout | RuntimeError |
| Command execution failure | RuntimeError |
| Empty command output | ValueError |
| Malformed configuration output | ValueError |
| Missing required fields | ValueError |
| Invalid counters | ValueError |

The aggregated report propagates collection exceptions to its caller.

A failed required check prevents the generation of a complete report.

## Security and Privacy

The monitoring module does not:

- Modify SSH configuration.
- Change firewall rules.
- Ban or unban IP addresses.
- Restart system services.
- Modify sudoers.
- Request or store passwords.
- Include banned IP addresses in generated reports.

Generated reports may contain operational security information.
Review and sanitize them before sharing outside a trusted environment.

## Automated Testing

The security module includes 74 isolated automated tests.

Tests use pytest fixtures, parameterized inputs and mocked command
responses.

The test suite covers:

- SSH authentication settings.
- Root login policy variants.
- Firewall activation and default policies.
- Firewall logging settings.
- Fail2ban server responses.
- Missing and multiple jails.
- SSH jail counters.
- Missing executables.
- Insufficient administrative permissions.
- Execution timeouts.
- Empty and malformed output.
- JSON serialization compatibility.
- Aggregated report generation.

Run the security tests.

```bash
python -m pytest tests/test_security.py \
    -o addopts="--strict-markers --strict-config" \
    --cov=linux_monitor.security \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=90
```

## Local Validation

| Metric | Result |
|---|---:|
| Security tests | 74 passed |
| Module statements covered | 101/101 |
| Module branches covered | 44/44 |
| Module coverage | 100% |
| Complete regression suite | 945 passed |
| Project statements covered | 514/514 |
| Project branches covered | 190/190 |

Local validation environment:

- Ubuntu 26.04.1 LTS.
- Python 3.14.4.
- OpenSSH Server 10.2p1.
- UFW 0.36.2.
- Fail2ban 1.1.0.
- systemd 259.

## Current Limitations

- Configuration checks are local to the monitored machine.
- Administrative authorization is required for selected commands.
- Command output formats must match the supported parsers.
- SSH connection-specific configuration is outside the current scope.
- Firewall rule exceptions are outside the current scope.
- Only the sshd Fail2ban jail is inspected in detail.
- Service availability does not guarantee application security.
- The module does not perform automatic remediation.
- Results do not constitute a complete security compliance assessment.

## Related Documentation

- [Systemd Service Monitoring](service-monitoring.md)
- [Unified JSON Report](unified-json-report.md)
