# Linux Infrastructure Automation

![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![Platform](https://img.shields.io/badge/Platform-Linux-orange)
![Status](https://img.shields.io/badge/Status-In%20Development-yellow)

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

CPU, physical memory and swap monitoring are implemented
and covered by automated tests.

## Available Features

| Feature | Status |
|---|---|
| CPU monitoring | Implemented |
| Per-CPU utilization | Implemented |
| Physical memory monitoring | Implemented |
| Swap capacity monitoring | Implemented |
| Swap activity monitoring | Implemented |
| Configurable thresholds | Implemented |
| Shared threshold validation | Implemented |
| JSON-compatible resource reports | Implemented |
| Automated unit tests | Implemented |

## Architecture

```mermaid
flowchart TD
    A[Linux System] --> B[psutil]
    B --> C[CPU Monitoring]
    B --> D[Memory Monitoring]
    B --> E[Swap Monitoring]
    E --> F[Swap Activity Monitoring]
    G[Shared Thresholds] --> C
    G --> D
    G --> E
    C --> H[JSON-compatible Reports]
    D --> H
    E --> H
    F --> H
```

## Technical Documentation

- [CPU Monitoring](docs/cpu-monitoring.md)
- [Memory Monitoring](docs/memory-monitoring.md)
- [Swap Capacity Monitoring](docs/swap-monitoring.md)
- [Swap Activity Monitoring](docs/swap-activity.md)
- [Shared Thresholds](docs/thresholds.md)

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Linux | Target operating system |
| Python | Application logic |
| Bash | System automation |
| psutil | System resource monitoring |
| PyYAML | Configuration management |
| Pytest | Automated testing |
| Pytest-cov | Test coverage |
| Ruff | Linting and formatting |
| GitHub Actions | Planned continuous integration |

## Development Roadmap

- [x] Swap capacity monitoring
- [x] Swap activity monitoring

- [x] Project structure
- [x] Python virtual environment setup
- [x] Python package configuration
- [x] Development dependencies
- [x] Linting and formatting configuration
- [x] CPU monitoring
- [x] Physical memory monitoring
- [x] Shared threshold evaluation

- [ ] Disk usage monitoring
- [ ] System uptime and load average
- [ ] JSON reports
- [ ] Systemd service monitoring
- [ ] User and permission management
- [ ] SSH configuration checks
- [ ] Firewall and Fail2ban checks
- [ ] System log analysis
- [ ] Backup and restore
- [ ] Command-line interface
- [ ] Scheduled automation
- [x] CPU monitoring test suite
- [x] Memory monitoring test suite
- [x] Shared threshold test suite
- [ ] Full integration test suite
- [ ] GitHub Actions CI

## Project Structure

```text
linux-infrastructure-automation/
├── .github/
│   └── workflows/
├── config/
├── docs/
│   ├── cpu-monitoring.md
│   ├── memory-monitoring.md
│   ├── swap-monitoring.md
│   ├── swap-activity.md
│   └── thresholds.md
├── scripts/
├── src/
│   └── linux_monitor/
│       ├── __init__.py
│       ├── cpu.py
│       ├── memory.py
│       ├── swap.py
│       ├── swap_activity.py
│       └── thresholds.py
├── tests/
│   ├── test_cpu.py
│   ├── test_memory.py
│   ├── test_swap.py
│   ├── test_swap_activity.py
│   └── test_thresholds.py
├── .gitignore
├── CHANGELOG.md
├── pyproject.toml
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

### CPU, Memory and Swap Monitoring

```python
import json

from linux_monitor.cpu import get_cpu_report
from linux_monitor.memory import get_memory_report
from linux_monitor.swap_activity import get_swap_activity_report

report = {
    "cpu": get_cpu_report(),
    "memory": get_memory_report(),
    "swap": get_swap_activity_report(interval=1.0),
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

## Default Thresholds

| Resource | Warning | Critical |
|---|---:|---:|
| CPU | 70% | 90% |
| RAM | 75% | 90% |
| Swap | 50% | 80% |

Thresholds are configurable.

Swap monitoring also supports the DISABLED status.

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
| Shared thresholds | 59 | Passed |
| **Total** | **338** | **Passed** |

- Statement coverage 100%
- Branch coverage 100%
- Minimum required coverage 90%
- Ruff linting passed
- Ruff formatting passed

Validation environment

- Ubuntu 26.04.1 LTS
- Python 3.14.4
- pytest 9.2.0
- VirtualBox virtual machine

## Security and Privacy

The project excludes local environment files, private keys,
generated logs and reports from version control through
.gitignore rules.

System administration features will be developed and tested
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

A license has not yet been selected.
