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

**In development — CPU monitoring implemented**

The CPU monitoring module provides resource utilization metrics,
configurable thresholds and JSON-compatible reports.

Additional monitoring and administration features are planned.

## Available Features

- CPU utilization monitoring
- Per-CPU utilization metrics
- Logical CPU count
- Physical core detection when available
- Configurable warning and critical thresholds
- CPU status classification
- JSON-compatible reports
- Automated CPU unit tests

## CPU Monitoring Documentation

[CPU Monitoring Guide](docs/cpu-monitoring.md)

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
- [ ] Memory and swap monitoring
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
- [ ] Full integration test suite
- [ ] GitHub Actions CI

## Project Structure

```text
linux-infrastructure-automation/
├── .github/
│   └── workflows/
├── config/
├── docs/
│   └── cpu-monitoring.md
├── scripts/
├── src/
│   └── linux_monitor/
│       ├── __init__.py
│       └── cpu.py
├── tests/
│   └── test_cpu.py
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

Generate a CPU monitoring report:

```python
import json

from linux_monitor.cpu import get_cpu_report

report = get_cpu_report(
    interval=1.0,
    warning=70.0,
    critical=90.0,
)

print(json.dumps(report, indent=4))
```

## Testing

Run the automated test suite:

```bash
python -m pytest
```

Run tests with branch coverage:

```bash
python -m pytest --cov=linux_monitor --cov-branch --cov-report=term-missing --cov-fail-under=90
```

The CPU monitoring test suite covers threshold classification,
invalid inputs, unavailable system information, operating system
errors and JSON serialization.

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
