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

**In development — CPU and physical memory monitoring implemented**

The toolkit currently supports CPU and physical memory monitoring
with reusable threshold evaluation, input validation and
JSON-compatible reports.

## Available Features

- CPU utilization monitoring
- Per-CPU utilization metrics
- Logical and physical CPU detection
- Physical memory monitoring
- Available and free memory metrics
- Byte-to-GiB conversion
- Configurable resource thresholds
- Shared threshold validation
- Graceful handling of missing optional memory metrics
- JSON-compatible reports
- Automated unit and regression testing

## Architecture

```mermaid
flowchart TD
    A["Linux Operating System"] --> B["psutil"]
    B --> C["CPU Monitoring"]
    B --> D["RAM Monitoring"]
    C --> E["Shared Threshold Evaluation"]
    D --> E
    E --> F["Resource Status"]
    F --> G["JSON-compatible Reports"]
```

## Technical Documentation

| Module | Documentation |
|--------|---------------|
| CPU Monitoring | [CPU Guide](docs/cpu-monitoring.md) |
| RAM Monitoring | [Memory Guide](docs/memory-monitoring.md) |
| Shared Thresholds | [Threshold Guide](docs/thresholds.md) |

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

- [x] Project structure
- [x] Python virtual environment setup
- [x] Python package configuration
- [x] Development dependencies
- [x] Linting and formatting configuration
- [x] CPU monitoring
- [x] Physical memory monitoring
- [x] Shared threshold evaluation
- [ ] Swap monitoring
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
│   └── thresholds.md
├── scripts/
├── src/
│   └── linux_monitor/
│       ├── __init__.py
│       ├── cpu.py
│       ├── memory.py
│       └── thresholds.py
├── tests/
│   ├── test_cpu.py
│   ├── test_memory.py
│   └── test_thresholds.py
├── .gitignore
├── CHANGELOG.md
├── README.md
└── pyproject.toml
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

Generate CPU and physical memory reports:

```python
import json

from linux_monitor.cpu import get_cpu_report
from linux_monitor.memory import get_memory_report

report = {
    "cpu": get_cpu_report(),
    "memory": get_memory_report(),
}

print(json.dumps(report, indent=4, allow_nan=False))
```

## Default Thresholds

| Resource | Warning | Critical |
|----------|---------|----------|
| CPU | 70% | 90% |
| RAM | 75% | 90% |

## Testing

Run all automated tests:

```bash
python -m pytest
```

Run tests with branch coverage:

```bash
python -m pytest --cov=linux_monitor --cov-branch --cov-report=term-missing --cov-fail-under=90
```

### Latest Local Validation

| Module | Tests | Coverage |
|--------|------:|---------:|
| CPU Monitoring | 57 | 100% |
| Memory Monitoring | 100 | 100% |
| Shared Thresholds | 59 | 100% |
| Total | 216 | 100% |

Validated locally on Ubuntu 26.04.1 LTS with Python 3.14.4.

Coverage includes statement and branch coverage.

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
