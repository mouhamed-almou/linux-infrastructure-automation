# Changelog

All notable changes to this project will be documented here.

## [Unreleased]

## [1.0.0] - 2026-12-27

### Added

- MIT license and project metadata.
- Project homepage, repository and documentation links.

- GitHub Actions continuous integration workflow.
- Automated checks for pushes and pull requests targeting main.
- Ubuntu 26.04 runner configuration.
- Python 3.12, 3.13 and 3.14 compatibility matrix.
- Automated dependency validation and Ruff checks.
- Automated pytest execution with branch coverage.
- Minimum combined coverage enforcement of 90%.
- Read-only workflow permissions.
- Dynamic CI status badge.
- Continuous integration technical documentation.

- Read-only Linux journal analysis.
- Bounded journal collection through journalctl.
- JSON journal entry parsing.
- Standard severity classification and filtering.
- Service identifier fallback and event statistics.
- Aggregated SSH authentication event counters.
- Malformed journal record handling.
- JSON-compatible log analysis reports.
- 130 automated log analysis tests.
- Advanced log analysis technical documentation.

- Local directory backup and restore automation.
- Compressed TAR.GZ archive creation.
- UTC timestamp-based archive naming.
- SHA-256 checksum generation and verification.
- Controlled restoration into new directories.
- Archive member validation and extraction filtering.
- Configurable backup retention with default dry-run behavior.
- JSON-compatible backup operation reports.
- 78 automated backup and restore tests.
- Backup and restore technical documentation.

- Read-only Linux security configuration checks.
- Effective global SSH authentication settings.
- UFW runtime status and default firewall policy reporting.
- Fail2ban server availability and SSH jail statistics.
- Aggregated JSON-compatible security reports.
- Noninteractive administrative command execution.
- Permission, timeout and malformed output handling.
- 74 automated security monitoring tests.
- Security configuration checks technical documentation.

- Read-only systemd service monitoring.
- Service property collection through systemctl show.
- Explicit service name validation.
- Subprocess timeout and execution error handling.
- Active, inactive, failed, missing and masked service detection.
- JSON-compatible service reports.
- 83 automated service monitoring tests.
- Systemd service monitoring technical documentation.

- Unified JSON monitoring report for CPU, memory, swap and disks.
- Timezone-aware UTC timestamps in ISO 8601 format.
- Integration with validated YAML monitoring thresholds.
- Ordered reporting for multiple filesystem paths.
- Combined swap capacity and activity reporting.
- Strict JSON serialization with non-finite value rejection.
- 39 automated unified report tests.
- Unified JSON report technical documentation.

- Centralized YAML monitoring configuration.
- Configuration loading through PyYAML safe_load.
- Resource section and threshold validation.
- Absolute filesystem path validation.
- 132 automated YAML configuration tests.
- Disk threshold integration tests.
- YAML configuration technical documentation.

- Linux filesystem capacity monitoring using os.statvfs().
- User-accessible disk utilization calculations.
- Reserved and available disk space reporting.
- Read-only filesystem detection.
- Configurable disk warning and critical thresholds.
- Zero-capacity filesystem handling.
- JSON-compatible disk capacity reports.
- Shared byte validation and GiB conversion utilities.
- 198 automated disk capacity tests.
- 81 automated shared unit conversion and validation tests.
- Disk monitoring technical documentation.

- Swap capacity and utilization monitoring.
- Swap availability detection and disabled state handling.
- Configurable swap warning and critical thresholds.
- Swap activity monitoring using two samples.
- Swap-in and swap-out transfer rate calculations.
- Monotonic sampling interval measurement.
- Transfer counter reset detection.
- 68 swap capacity tests and 54 swap activity tests.
- Technical documentation for swap monitoring.
- Physical memory monitoring with psutil.
- Available-memory-based utilization calculations.
- Byte-to-GiB conversion.
- Configurable RAM warning and critical thresholds.
- Shared resource threshold validation and evaluation.
- Optional memory metric validation.
- Graceful degradation for oversized optional metrics.
- 100 automated memory monitoring tests.
- 59 independent shared threshold tests.
- Memory monitoring technical documentation.
- Shared thresholds technical documentation.
- Project architecture diagrams.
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

### Changed

- Expanded the regression test suite to 749 passing tests.
- Maintained 100% local statement and branch coverage across 340 statements and 118 branches.
- Updated the architecture diagram and project structure.
- Added configuration-driven monitoring examples.

- Refactored memory and swap modules to reuse shared units.
- Expanded the regression test suite to 617 passing tests.
- Achieved 100% local statement and branch coverage across 282 statements and 84 branches.
- Updated the architecture diagram, project structure and monitoring examples.

- Refactored CPU monitoring to reuse shared threshold logic.
- Expanded automated regression testing to 216 tests.
- Updated project structure and monitoring examples.
