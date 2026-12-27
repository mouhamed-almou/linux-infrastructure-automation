# Continuous Integration

## Overview

The project uses GitHub Actions to automate dependency validation,
code quality checks and regression testing across multiple Python
versions.

The CI workflow runs in isolated GitHub-hosted Ubuntu environments.

[View workflow](../.github/workflows/ci.yml)

[View workflow runs](https://github.com/mouhamed-almou/linux-infrastructure-automation/actions/workflows/ci.yml)

## Workflow configuration

| Setting | Value |
|---|---|
| Workflow name | CI |
| Workflow file | `.github/workflows/ci.yml` |
| Runner | Ubuntu 26.04 |
| Python versions | 3.12, 3.13, 3.14 |
| Minimum coverage | 90% |
| Branch coverage | Enabled |
| Fail-fast | Disabled |
| Repository contents | Read-only |

## Workflow triggers

The workflow runs automatically on:

- Pushes to the main branch.
- Pull requests targeting the main branch.

```yaml
"on":
  push:
    branches:
      - main
  pull_request:
    branches:
      - main
```

Changes pushed to a feature branch with an open pull request
trigger a new pull request validation run.

## Pipeline architecture

```mermaid
flowchart TD
    A[Push or Pull Request] --> B[GitHub Actions]
    B --> C[Python Version Matrix]
    C --> D[Python 3.12]
    C --> E[Python 3.13]
    C --> F[Python 3.14]
    D --> G[Independent Quality Checks]
    E --> G
    F --> G
    G --> H[Workflow Results]
```

## Python compatibility matrix

The workflow validates the project using three Python versions.

```yaml
strategy:
  fail-fast: false
  matrix:
    python-version: ["3.12", "3.13", "3.14"]
```

Each matrix job receives an independent runner environment.

Disabling fail-fast allows the other matrix jobs to continue
when one Python version encounters a failure.

This helps identify version-specific compatibility problems.

## Workflow steps

| Step | Purpose |
|---|---|
| Checkout repository | Retrieve the project source code |
| Set up Python | Configure the matrix Python version |
| Display Python version | Record the active interpreter version |
| Install dependencies | Install runtime and development packages |
| Check dependencies | Detect dependency conflicts |
| Run Ruff lint checks | Detect code quality violations |
| Check code formatting | Verify formatting consistency |
| Run tests with coverage | Execute tests and enforce coverage |

## Dependency installation

Runtime and development dependencies are defined in
[pyproject.toml](../pyproject.toml).

```bash
python -m pip install -e ".[dev]"
```

The development dependency group provides pytest, pytest-cov
and Ruff.

Dependency consistency is checked using:

```bash
python -m pip check
```

## Code quality

### Linting

```bash
ruff check src tests
```

Ruff checks the source code and test suite using the rules
configured in pyproject.toml.

### Formatting

```bash
ruff format --check src tests
```

Formatting checks detect files that require reformatting
without modifying repository contents.

## Automated testing

The workflow executes the complete pytest suite.

```bash
python -m pytest \
    -o addopts="--strict-markers --strict-config" \
    -q \
    --tb=short \
    --cov=linux_monitor \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=90
```

The test suite covers:

- CPU monitoring.
- Physical memory monitoring.
- Swap capacity and activity.
- Disk capacity monitoring.
- Shared thresholds and unit conversions.
- YAML configuration validation.
- Unified JSON reporting.
- Systemd service monitoring.
- SSH, UFW and Fail2ban security checks.
- Backup and restore automation.
- Linux journal analysis.

Mocking, fixtures and temporary directories allow automated
tests to run independently of production infrastructure.

## Coverage policy

| Policy | Value |
|---|---|
| Minimum combined coverage | 90% |
| Statement coverage target | 100% |
| Branch coverage target | 100% |
| Missing lines report | Enabled |

The workflow fails if the combined coverage falls below
the configured minimum.

The coverage target is higher than the enforced minimum.

## Security permissions

```yaml
permissions:
  contents: read
```

The workflow follows the principle of least privilege.

Repository contents are available for checkout.
The workflow does not require repository write access,
production credentials or deployment secrets.

## Local validation

Developers can reproduce the quality checks locally from
the repository root with the development environment active.

```bash
python -m pip check
ruff check src tests
ruff format --check src tests

python -m pytest \
    -o addopts="--strict-markers --strict-config" \
    -q \
    --tb=short \
    --cov=linux_monitor \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=90
```

## Initial remote validation

The first pull request workflow run completed successfully
on all three configured Python versions.

| Python | Runner | Result |
|---|---|---|
| 3.12 | Ubuntu 26.04 | Passed |
| 3.13 | Ubuntu 26.04 | Passed |
| 3.14 | Ubuntu 26.04 | Passed |

- [Initial workflow run](https://github.com/mouhamed-almou/linux-infrastructure-automation/actions/runs/52132295121)
- [Implementation pull request](https://github.com/mouhamed-almou/linux-infrastructure-automation/pull/22)

## Troubleshooting

When a workflow fails:

1. Open the Actions tab.
2. Select the failed workflow run.
3. Identify the affected Python version.
4. Inspect the failed step and its logs.
5. Reproduce the failure locally when possible.
6. Apply the correction and push a new commit.
7. Verify the new workflow execution.

## Current limitations

- Linux runners only.
- Python versions outside the configured matrix are untested by CI.
- Dependency versions are resolved from package constraints.
- No automated deployment.
- No production infrastructure access.
- Merge enforcement depends on repository branch protection settings.

## Related documentation

- [Project README](../README.md)
- [Project configuration](../pyproject.toml)
- [CI workflow](../.github/workflows/ci.yml)
- [Changelog](../CHANGELOG.md)
