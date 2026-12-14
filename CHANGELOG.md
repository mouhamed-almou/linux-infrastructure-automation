# Changelog

All notable changes to this project will be documented here.

## [Unreleased]

### Added

- CPU resource monitoring module.
- Per-CPU utilization and average CPU usage.
- Configurable warning and critical thresholds.
- CPU status classification.
- JSON-compatible CPU reports.
- Error handling for unavailable system metrics.
- Automated CPU unit tests with mocked dependencies.
- CPU monitoring technical documentation.
- Initial project structure.
- Python package configuration using pyproject.toml.
- Editable installation support.
- Development dependencies.
- Pytest configuration.
- Code coverage configuration.
- Ruff linting and formatting configuration.
- Git ignore rules.
- Initial project documentation.

### Fixed

- Prevent premature CPU alerts caused by rounding.
- Reject boolean and non-numeric threshold values.
- Validate CPU usage and sampling interval input types.
- Add regression tests for threshold precision and input types.
