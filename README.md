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

**In development — Initial project setup**

The Python package structure and development environment
are configured. Monitoring and administration features
are under development.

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
- [ ] CPU monitoring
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
- [ ] Automated test suite
- [ ] GitHub Actions CI

## Project Structure

```text
linux-infrastructure-automation/
├── .github/
│   └── workflows/
├── config/
├── docs/
├── scripts/
├── src/
│   └── linux_monitor/
│       └── __init__.py
├── tests/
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

## Testing

Pytest and coverage reporting are configured.
The automated test suite will be introduced alongside
the implementation of monitoring features.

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
