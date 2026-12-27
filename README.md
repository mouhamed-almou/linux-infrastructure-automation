# Linux Infrastructure Automation

![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![Platform](https://img.shields.io/badge/Platform-Linux-orange)
[![Release](https://img.shields.io/github/v/release/mouhamed-almou/linux-infrastructure-automation)](https://github.com/mouhamed-almou/linux-infrastructure-automation/releases/latest)
![Version](https://img.shields.io/badge/Version-1.0.0-blue)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![CI](https://github.com/mouhamed-almou/linux-infrastructure-automation/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mouhamed-almou/linux-infrastructure-automation/actions/workflows/ci.yml)
![Local Tests](https://img.shields.io/badge/Local%20Tests-1153%20Passed-brightgreen)
![Local Coverage](https://img.shields.io/badge/Local%20Coverage-100%25-brightgreen)

A Linux infrastructure automation toolkit designed to simplify
server monitoring, system administration and routine maintenance.

## Overview

Managing Linux servers often involves repetitive tasks such as
checking resource usage, inspecting services, reviewing logs
and maintaining backups.

This project aims to automate these operations using Python,
Bash and native Linux utilities.

## Project Status

Active development.

CPU, physical memory, swap capacity, swap activity and disk
capacity monitoring are implemented and covered by automated tests.

A unified JSON report combines these resources using validated
YAML configuration and a UTC timestamp.

Read-only systemd service monitoring provides structured
service state inspection and execution error handling.

Read-only security checks cover SSH authentication settings,
UFW default firewall policies and Fail2ban SSH jail statistics.

Local backup automation supports compressed archives, SHA-256
integrity verification, controlled restoration and retention policies.

Linux journal analysis provides severity classification, service
statistics and aggregated SSH authentication event counters.

The latest local validation completed successfully with
1153 passing tests and 100% statement and branch coverage.

## Available Features

| Feature | Status |
|---|---|
| CPU monitoring | Implemented |
| Per-CPU utilization | Implemented |
| Physical memory monitoring | Implemented |
| Swap capacity monitoring | Implemented |
| Swap activity monitoring | Implemented |
| Disk capacity monitoring | Implemented |
| Reserved disk space calculation | Implemented |
| Read-only filesystem detection | Implemented |
| Configurable thresholds | Implemented |
| YAML configuration loading | Implemented |
| YAML configuration validation | Implemented |
| Shared threshold validation | Implemented |
| Shared byte validation and GiB conversion | Implemented |
| JSON-compatible resource reports | Implemented |
| Unified JSON monitoring report | Implemented |
| Strict JSON serialization | Implemented |
| UTC report timestamps | Implemented |
| Systemd service monitoring | Implemented |
| Service state classification | Implemented |
| SSH configuration checks | Implemented |
| UFW firewall monitoring | Implemented |
| Fail2ban SSH jail monitoring | Implemented |
| Aggregated security reports | Implemented |
| Compressed directory backups | Implemented |
| SHA-256 integrity verification | Implemented |
| Controlled backup restoration | Implemented |
| Backup retention and dry-run mode | Implemented |
| Linux journal analysis | Implemented |
| Log severity classification and filtering | Implemented |
| Service event statistics | Implemented |
| SSH authentication event analysis | Implemented |
| Automated unit tests | Implemented |

## Architecture

```mermaid
flowchart TD
    A[Linux System] --> B[psutil]
    A --> I[os.statvfs]
    B --> C[CPU Monitoring]
    B --> D[Memory Monitoring]
    B --> E[Swap Monitoring]
    E --> F[Swap Activity Monitoring]
    I --> J[Disk Monitoring]
    G[Shared Thresholds] --> C
    G --> D
    G --> E
    G --> J
    K[Shared Units] --> D
    K --> E
    K --> J
    C --> H[JSON-compatible Reports]
    D --> H
    E --> H
    F --> H
    J --> H
    L[monitoring.yaml] --> M[Configuration Loader]
    G --> M
    M --> N[Validated Settings]
    M --> Report[Unified Report Generator]
    C --> Report
    D --> Report
    F --> Report
    Report --> Serializer[Strict JSON Serialization]
    J --> Report
    A --> Systemd[systemd]
    Systemd --> Systemctl[systemctl show]
    Systemctl --> Services[Service Monitoring]
    Services --> ServiceReport[Service Report]
    ServiceReport --> Security[Security Checks]
    AdminTools[SSH UFW Fail2ban] --> Security
    Security --> SecurityReport[Security Report]
    SourceData[Local Directory] --> Backup[Backup Automation]
    Backup --> Archive[Compressed Archive]
    Archive --> Integrity[SHA-256 Verification]
    Integrity --> Restore[Controlled Restore]
    Archive --> Retention[Retention Policy]
    A --> Journal[Linux Journal]
    Journal --> LogAnalysis[Log Analysis]
    LogAnalysis --> LogReport[Aggregated Log Report]
```

## Technical Documentation

- [CPU Monitoring](docs/cpu-monitoring.md)
- [Memory Monitoring](docs/memory-monitoring.md)
- [Swap Capacity Monitoring](docs/swap-monitoring.md)
- [Swap Activity Monitoring](docs/swap-activity.md)
- [Disk Capacity Monitoring](docs/disk-monitoring.md)
- [YAML Configuration](docs/yaml-configuration.md)
- [Unified JSON Report](docs/unified-json-report.md)
- [Systemd Service Monitoring](docs/service-monitoring.md)
- [Security Configuration Checks](docs/security-checks.md)
- [Backup and Restore Automation](docs/backup-restore.md)
- [Advanced Log Analysis](docs/log-analysis.md)
- [Continuous Integration](docs/continuous-integration.md)
- [Shared Thresholds](docs/thresholds.md)

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Linux | Target operating system |
| Python | Application logic |
| Bash | System automation |
| psutil | CPU, memory and swap monitoring |
| `os.statvfs()` | Filesystem capacity statistics |
| PyYAML | Configuration loading and validation |
| Pytest | Automated testing |
| Pytest-cov | Test coverage |
| Ruff | Linting and formatting |
| GitHub Actions | Automated continuous integration |

## Development Roadmap

### Completed

- [x] Project structure
- [x] Python virtual environment setup
- [x] Python package configuration
- [x] Development dependencies
- [x] Linting and formatting configuration
- [x] CPU monitoring
- [x] Physical memory monitoring
- [x] Swap capacity monitoring
- [x] Swap activity monitoring
- [x] Disk capacity monitoring
- [x] Shared threshold evaluation
- [x] Shared byte validation and unit conversion
- [x] Individual JSON-compatible resource reports
- [x] CPU monitoring test suite
- [x] Memory monitoring test suite
- [x] Swap monitoring test suites
- [x] Disk monitoring test suite
- [x] Shared threshold test suite
- [x] Shared units test suite
- [x] YAML configuration
- [x] YAML configuration test suite
- [x] Unified JSON report
- [x] Strict JSON serialization
- [x] Unified report test suite
- [x] Systemd service monitoring
- [x] Service monitoring test suite
- [x] SSH configuration checks
- [x] UFW and Fail2ban checks
- [x] Security monitoring test suite
- [x] Backup and restore automation
- [x] SHA-256 backup integrity verification
- [x] Backup retention policies
- [x] Backup automation test suite
- [x] System log analysis
- [x] Journal severity filtering
- [x] SSH authentication event statistics
- [x] Log analysis test suite

- [x] GitHub Actions CI

### Releases

See [GitHub Releases](https://github.com/mouhamed-almou/linux-infrastructure-automation/releases) for published versions and release notes.

## Project Structure

```text
linux-infrastructure-automation/
├── .github/
│   └── workflows/
│       └── ci.yml
├── config/
│   └── monitoring.yaml
├── docs/
│   ├── cpu-monitoring.md
│   ├── disk-monitoring.md
│   ├── memory-monitoring.md
│   ├── swap-monitoring.md
│   ├── swap-activity.md
│   ├── thresholds.md
│   ├── backup-restore.md
│   ├── continuous-integration.md
│   ├── log-analysis.md
│   ├── security-checks.md
│   ├── service-monitoring.md
│   ├── unified-json-report.md
│   └── yaml-configuration.md
├── scripts/
├── src/
│   └── linux_monitor/
│       ├── __init__.py
│       ├── config.py
│       ├── report.py
│       ├── backup.py
│       ├── logs.py
│       ├── security.py
│       ├── services.py
│       ├── cpu.py
│       ├── disk.py
│       ├── memory.py
│       ├── swap.py
│       ├── swap_activity.py
│       ├── thresholds.py
│       └── units.py
├── tests/
│   ├── test_config.py
│   ├── test_report.py
│   ├── test_backup.py
│   ├── test_logs.py
│   ├── test_security.py
│   ├── test_services.py
│   ├── test_cpu.py
│   ├── test_disk.py
│   ├── test_memory.py
│   ├── test_swap.py
│   ├── test_swap_activity.py
│   ├── test_thresholds.py
│   └── test_units.py
├── .gitignore
├── CHANGELOG.md
├── pyproject.toml
├── LICENSE
└── README.md
```

## Requirements

- Linux
- Python 3.12 or newer
- Python venv
- Git

## Installation

Clone the repository:

```bash
git clone https://github.com/mouhamed-almou/linux-infrastructure-automation.git
cd linux-infrastructure-automation
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project with development dependencies:

```bash
python -m pip install -e ".[dev]"
```

Verify the installation:

```bash
python -m pip check
python -c "import linux_monitor; print('Import successful')"
```

## Code Quality

Run the linter:

```bash
ruff check src tests
```

Check code formatting:

```bash
ruff format --check src tests
```

## Usage

### Advanced Log Analysis

Collect a bounded sample of accessible Linux journal events.

```bash
python - <<'PYTHON'
import json

from linux_monitor.logs import get_log_report

report = get_log_report(limit=500)

print(json.dumps(report, indent=4, allow_nan=False))
PYTHON
```

Filter the collected sample by severity.

```python
from linux_monitor.logs import get_log_report

warnings = get_log_report(limit=500, severity="WARNING")

print(warnings["total_entries"])
```

The report provides severity counts, service statistics and
aggregated SSH authentication counters.

See the [log analysis guide](docs/log-analysis.md)
for supported fields, filtering and operational limitations.

### Backup and Restore Automation

Create compressed local directory backups, verify their integrity
and restore files into a new destination directory.

```python
from linux_monitor.backup import (
    create_backup,
    restore_backup,
    verify_backup,
)

from pathlib import Path

source = Path("example-data")
destination = Path("example-backups")

report = create_backup(source, destination)
archive = destination / report["archive"]

if verify_backup(archive):
    restore_backup(archive, "example-restored")
```

The source and backup directories must already exist.
The restore destination must be new.

Retention uses dry-run mode by default.

See the [backup and restore guide](docs/backup-restore.md)
for a runnable temporary example, retention policies and limitations.

### Security Configuration Checks

Inspect SSH authentication settings, UFW default policies and
Fail2ban SSH jail statistics.

The administrative checks require appropriate sudo authorization.

```bash
sudo -v

python - <<'PYTHON'
import json

from linux_monitor.security import get_security_report

report = get_security_report()
print(json.dumps(report, indent=4, allow_nan=False))
PYTHON
```

The module performs read-only checks and preserves existing
security configuration.

See the [security checks guide](docs/security-checks.md)
for administrative requirements, supported settings and limitations.

### Systemd Service Monitoring

Inspect the state of a Linux service without modifying it.

```bash
python - <<'PYTHON'
import json

from linux_monitor.services import get_service_report

report = get_service_report("ssh.service")
print(json.dumps(report, indent=4, allow_nan=False))
PYTHON
```

Supported monitoring statuses include ACTIVE, INACTIVE, FAILED,
NOT_FOUND, MASKED and UNKNOWN.

This feature requires a running systemd service manager and systemctl.

See the [service monitoring guide](docs/service-monitoring.md)
for supported inputs, state classification and error handling.

### Unified JSON Report

Generate a single monitoring report using the configured CPU, memory,
swap and disk thresholds.

```bash
python - <<'PYTHON'
from linux_monitor.report import generate_report, serialize_report

report = generate_report()
print(serialize_report(report))
PYTHON
```

The report includes a UTC timestamp, resource-specific statuses,
configured thresholds and one disk report per configured path.

Swap capacity and activity are collected through the existing swap
activity module.

See the [Unified JSON Report guide](docs/unified-json-report.md)
for the complete API, output structure and error handling.

### CPU, Memory, Swap and Disk Monitoring

```python
import json

from linux_monitor.cpu import get_cpu_report
from linux_monitor.disk import get_disk_report
from linux_monitor.memory import get_memory_report
from linux_monitor.swap_activity import get_swap_activity_report

report = {
    "cpu": get_cpu_report(),
    "memory": get_memory_report(),
    "swap": get_swap_activity_report(interval=1.0),
    "disk": get_disk_report("/"),
}

print(json.dumps(report, indent=4, allow_nan=False))
```

### Swap Capacity Only

```python
from linux_monitor.swap import get_swap_report

report = get_swap_report()

print(f"Usage: {report['usage_percent']:.2f}%")
print(f"Status: {report['status']}")
```

### Custom Swap Thresholds

```python
from linux_monitor.swap_activity import get_swap_activity_report

report = get_swap_activity_report(
    interval=2.0,
    warning=40.0,
    critical=75.0,
)

print(report["status"])
print(report["activity"])
```

### Disk Capacity Monitoring

```python
import json

from linux_monitor.disk import get_disk_report

report = get_disk_report("/")

print(json.dumps(report, indent=4, allow_nan=False))
```

### Custom Disk Thresholds

```python
from linux_monitor.disk import get_disk_report

report = get_disk_report(
    path="/home",
    warning=70.0,
    critical=85.0,
)

print(report["status"])
print(report["available_gib"])
print(report["reserved_gib"])
```

### YAML Configuration

Monitoring thresholds and filesystem paths can be loaded
from `config/monitoring.yaml`.

```python
from linux_monitor.config import load_config
from linux_monitor.disk import get_disk_report

config = load_config()
disk = config["disk"]

for path in disk["paths"]:
    report = get_disk_report(
        path=path,
        warning=disk["warning"],
        critical=disk["critical"],
    )

    print(report["status"])
```

Run the example from the repository root.

See [YAML configuration guide](docs/yaml-configuration.md)
for configuration rules and usage examples.

## Default Thresholds

| Resource | Warning | Critical |
|---|---:|---:|
| CPU | 70% | 90% |
| RAM | 75% | 90% |
| Swap | 50% | 80% |
| Disk | 80% | 90% |

Thresholds are configurable and evaluated before display rounding.

Additional resource states include

- `DISABLED` for disabled swap.
- `READ_ONLY` for read-only filesystems.
- `UNKNOWN` for undefined writable filesystem utilization.

## Testing

Run the complete test suite.

```bash
python -m pytest
```

Generate a coverage report.

```bash
python -m pytest --cov=linux_monitor \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=90
```

### Latest Local Validation

| Test suite | Tests | Result |
|---|---:|---|
| CPU | 57 | Passed |
| Memory | 100 | Passed |
| Swap capacity | 68 | Passed |
| Swap activity | 54 | Passed |
| Disk capacity | 198 | Passed |
| Shared thresholds | 59 | Passed |
| Shared units | 81 | Passed |
| YAML configuration | 132 | Passed |
| Unified JSON report | 39 | Passed |
| Systemd service monitoring | 83 | Passed |
| Security configuration checks | 74 | Passed |
| Backup and restore automation | 78 | Passed |
| Advanced log analysis | 130 | Passed |
| **Total** | **1153** | **Passed** |

| Quality metric | Result |
|---|---:|
| Statement coverage | 100% |
| Branch coverage | 100% |
| Statements covered | 745/745 |
| Branches covered | 288/288 |
| Minimum required coverage | 90% |
| Ruff linting | Passed |
| Ruff formatting | Passed |
| Dependency validation | Passed |

Validation environment

- Ubuntu 26.04.1 LTS
- Python 3.14.4
- pytest 9.2.0
- VirtualBox virtual machine

The local test and coverage badges reflect the latest local validation.

## Continuous Integration

[GitHub Actions](https://github.com/mouhamed-almou/linux-infrastructure-automation/actions/workflows/ci.yml)
automatically validates pushes to main and pull requests targeting main.

| Configuration | Value |
|---|---|
| Runner | Ubuntu 26.04 |
| Python matrix | 3.12, 3.13, 3.14 |
| Dependency validation | pip check |
| Linting and formatting | Ruff |
| Automated testing | Pytest |
| Minimum combined coverage | 90% |
| Branch coverage | Enabled |

The initial pull request workflow passed on all three Python versions.

See the [continuous integration guide](docs/continuous-integration.md)
for workflow configuration, quality checks and troubleshooting.

## Security and Privacy

The project excludes local environment files, private keys,
generated logs and reports from version control through
.gitignore rules.

System administration features are developed and tested
in isolated environments.

## Development Principles

- Modular architecture
- Configuration-driven behavior
- Least privilege
- Clear error handling
- Automated testing
- Reproducible development setup
- Technical documentation

## Author

**Mouhamed Almou Inguidazane**

Aspiring DevOps & Cloud Engineer

- [GitHub](https://github.com/mouhamed-almou)
- [LinkedIn](https://www.linkedin.com/in/almou-inguidazane-mouhamed)

## License

This project is licensed under the [MIT License](LICENSE).

Copyright (c) 2026 Mouhamed Almou Inguidazane.
