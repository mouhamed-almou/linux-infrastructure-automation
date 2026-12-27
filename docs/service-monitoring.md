# Systemd Service Monitoring

## Overview

The service monitoring module provides read-only inspection of Linux
services managed by systemd.

It retrieves service properties through systemctl and converts them
into structured, JSON-compatible Python dictionaries.

The module supports operational monitoring without starting, stopping,
restarting or reconfiguring system services.

## Implementation

- Source: `src/linux_monitor/services.py`
- Tests: `tests/test_services.py`

The implementation uses Python standard library modules.

- `subprocess` for systemctl execution.
- `re` for service name validation.
- `typing` for supported monitoring states.

## Requirements

- Linux with systemd running as the service manager.
- An accessible systemctl executable.
- Permission to query service properties.
- Python 3.12 or newer.

## Architecture

```mermaid
flowchart TD
    A[Service Name] --> B[Input Validation]
    B --> C[systemctl show]
    C --> D[Property Parsing]
    D --> E[State Classification]
    E --> F[Service Report]
```

## Public Functions

| Function | Responsibility |
|---|---|
| `validate_service_name()` | Validate supported service names |
| `collect_service_properties()` | Retrieve and parse systemd properties |
| `get_service_status()` | Classify the service state |
| `get_service_report()` | Generate a JSON-compatible report |

## Basic Usage

Run from the repository root with the virtual environment active.

```bash
python - <<'PYTHON'
import json

from linux_monitor.services import get_service_report

report = get_service_report("ssh.service")

print(json.dumps(report, indent=4, allow_nan=False))
PYTHON
```

## Monitoring Multiple Services

```python
from linux_monitor.services import get_service_report

services = [
    "ssh.service",
    "docker.service",
    "nginx.service",
    "fail2ban.service",
    "ufw.service",
]

reports = [get_service_report(service) for service in services]

for report in reports:
    print(report["service"], report["status"])
```

Each invocation collects properties for one service.

## Report Structure

| Field | Description |
|---|---|
| `service` | Unit identifier returned by systemd |
| `load_state` | Unit loading state |
| `active_state` | High-level operational state |
| `sub_state` | Detailed service state |
| `unit_file_state` | Unit file enablement state |
| `result` | Service execution result |
| `status` | Normalized monitoring status |

## Example Reports

### Running Service

```json
{
    "service": "ssh.service",
    "load_state": "loaded",
    "active_state": "active",
    "sub_state": "running",
    "unit_file_state": "enabled",
    "result": "success",
    "status": "ACTIVE"
}
```

### Active Service with an Exited Process

```json
{
    "service": "ufw.service",
    "load_state": "loaded",
    "active_state": "active",
    "sub_state": "exited",
    "unit_file_state": "enabled",
    "result": "success",
    "status": "ACTIVE"
}
```

An active service may have completed its initial process while
remaining active from the perspective of systemd.

A service state alone does not establish whether firewall rules
are correctly configured or enforced.

### Missing Service

```json
{
    "service": "nonexistent-portfolio-test.service",
    "load_state": "not-found",
    "active_state": "inactive",
    "sub_state": "dead",
    "unit_file_state": "",
    "result": "success",
    "status": "NOT_FOUND"
}
```

A successful systemctl query can return a missing unit.

The module checks LoadState explicitly to distinguish a missing
service from an installed but inactive service.

## State Classification

| LoadState | ActiveState | Monitoring status |
|---|---|---|
| loaded | active | ACTIVE |
| loaded | inactive | INACTIVE |
| loaded | failed | FAILED |
| not-found | Any | NOT_FOUND |
| masked | Any | MASKED |
| Other | Any | UNKNOWN |
| loaded | Other | UNKNOWN |

LoadState takes precedence over ActiveState.

Transient states such as activating, deactivating and reloading
are classified as UNKNOWN.

UnitFileState is preserved separately because enablement and
runtime state describe different aspects of a service.

A static unit can be active and operating normally.

## Service Name Validation

The module supports explicit service names and common instantiated
unit names.

Examples of supported inputs:

- `ssh.service`
- `docker.service`
- `systemd-journald.service`
- `worker@1.service`

Validation rejects unsupported names, non-string inputs, whitespace,
paths, shell metacharacters, leading command options and names
exceeding 255 characters.

The supported naming convention intentionally covers a subset
of valid systemd unit names.

## Subprocess Execution

Service properties are collected using systemctl show.

```bash
systemctl show --no-pager --all \
    --property=Id \
    --property=LoadState \
    --property=ActiveState \
    --property=SubState \
    --property=UnitFileState \
    --property=Result \
    -- ssh.service
```

The Python implementation uses:

- An explicit argument list.
- `shell=False`.
- Captured standard output and standard error.
- A 10-second execution timeout.
- Explicit return code validation.

Property order does not affect parsing.

Duplicate, unexpected and missing properties are rejected.

## Error Handling

| Condition | Exception |
|---|---|
| Non-string service name | TypeError |
| Invalid service name | ValueError |
| Missing systemctl executable | RuntimeError |
| Permission or execution failure | RuntimeError |
| Command timeout | RuntimeError |
| Non-zero command exit code | RuntimeError |
| Malformed property output | RuntimeError |
| Incomplete property output | RuntimeError |

Missing units produce NOT_FOUND when systemctl successfully returns
the corresponding not-found property set.

Subprocess execution errors preserve their original exception
through exception chaining where applicable.

## Automated Testing

The module includes 83 automated tests using pytest fixtures,
parameterized inputs and mocked subprocess responses.

Test coverage includes:

- Valid and invalid service names.
- Supported service states.
- Active services with exited processes.
- Static unit file states.
- Missing and masked services.
- Execution failures and timeouts.
- Malformed and incomplete output.
- Property order independence.
- JSON serialization compatibility.
- Single subprocess invocation per report.

Run the service monitoring tests.

```bash
python -m pytest tests/test_services.py \
    -o addopts="--strict-markers --strict-config" \
    --cov=linux_monitor.services \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=90
```

## Local Validation

| Metric | Result |
|---|---:|
| Service monitoring tests | 83 passed |
| Module statements covered | 54/54 |
| Module branches covered | 28/28 |
| Module coverage | 100% |
| Complete regression suite | 871 passed |
| Project statements covered | 413/413 |
| Project branches covered | 146/146 |

Validated locally on Ubuntu 26.04.1 LTS with Python 3.14.4
and systemd 259.

## Operational Limitations

- Only system services are supported.
- The module requires access to systemd.
- Service monitoring is read-only.
- Service recovery and configuration changes are outside its scope.
- Service state does not guarantee application-level availability.
- Each service requires a separate subprocess invocation.
- Service reports are independent of the unified resource report.

## Related Documentation

- [Unified JSON Report](unified-json-report.md)
- [YAML Configuration](yaml-configuration.md)
