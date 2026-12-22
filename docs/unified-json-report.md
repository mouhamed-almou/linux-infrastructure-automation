# Unified JSON Monitoring Report

## Overview

The unified monitoring report provides a structured representation of
Linux system resources during a single monitoring cycle.

It combines CPU utilization, physical memory, swap occupancy, swap
activity and filesystem capacity using the existing monitoring modules.

The implementation preserves resource-specific metrics, statuses and
configured thresholds.

## Implementation

- Source: `src/linux_monitor/report.py`
- Tests: `tests/test_report.py`
- Configuration: `config/monitoring.yaml`

The module exposes two public functions.

| Function | Responsibility | Return type |
|---|---|---|
| `generate_report()` | Collect and aggregate resource reports | `dict[str, Any]` |
| `serialize_report()` | Serialize the report into strict JSON | `str` |

## Architecture

```mermaid
flowchart TD
    A[Monitoring YAML] --> B[Configuration Loader]
    B --> C[Report Generator]
    C --> D[CPU Report]
    C --> E[Memory Report]
    C --> F[Swap Activity Report]
    C --> G[Disk Reports]
    D --> H[Unified Dictionary]
    E --> H
    F --> H
    G --> H
    H --> I[JSON Serializer]
    I --> J[JSON String]
```

## Configuration

The report generator loads and validates the YAML configuration once
per invocation.

The default configuration path is `config/monitoring.yaml`, relative
to the current working directory.

```yaml
cpu:
  warning: 70.0
  critical: 90.0

memory:
  warning: 75.0
  critical: 90.0

swap:
  warning: 50.0
  critical: 80.0

disk:
  warning: 80.0
  critical: 90.0
  paths:
    - "/"
```

Configured thresholds are passed explicitly to each monitoring function.

The CPU and swap activity modules retain their default sampling intervals.

See the [YAML configuration guide](yaml-configuration.md) for validation
rules and configuration requirements.

## Basic Usage

Run the following command from the repository root with the project
virtual environment active.

```bash
python - <<'PYTHON'
from linux_monitor.report import generate_report, serialize_report

report = generate_report()
print(serialize_report(report))
PYTHON
```

## Custom Configuration

A custom configuration file can be supplied as a string or Path object.

```python
from pathlib import Path

from linux_monitor.report import generate_report

report = generate_report(Path("config/custom.yaml"))
```

The custom configuration file must exist and satisfy the same
validation rules as the default configuration.

## Accessing Individual Metrics

```python
from linux_monitor.report import generate_report

report = generate_report()

print(report["timestamp"])
print(report["cpu"]["usage_percent"])
print(report["memory"]["status"])
print(report["swap"]["activity"])

for disk in report["disk"]:
    print(disk["path"], disk["status"])
```

## Report Structure

| Field | JSON type | Description |
|---|---|---|
| `timestamp` | String | UTC collection start time |
| `cpu` | Object | CPU utilization and status |
| `memory` | Object | Physical memory metrics and status |
| `swap` | Object | Swap occupancy and transfer activity |
| `disk` | Array | One report per configured filesystem path |

Each resource preserves the metrics produced by its original module.

## Example Output

The following example uses simulated values and shows a subset of the
available resource fields.

```json
{
    "timestamp": "2026-12-22T22:45:58.719469+00:00",
    "cpu": {
        "usage_percent": 32.5,
        "status": "OK",
        "warning_threshold": 70.0,
        "critical_threshold": 90.0
    },
    "memory": {
        "usage_percent": 78.4,
        "status": "WARNING",
        "warning_threshold": 75.0,
        "critical_threshold": 90.0
    },
    "swap": {
        "enabled": true,
        "usage_percent": 12.5,
        "status": "OK",
        "activity": "IDLE",
        "warning_threshold": 50.0,
        "critical_threshold": 80.0
    },
    "disk": [
        {
            "path": "/",
            "read_only": false,
            "usage_percent": 74.4,
            "status": "OK",
            "warning_threshold": 80.0,
            "critical_threshold": 90.0
        }
    ]
}
```

## Collection Behavior

### Timestamp

The timestamp is generated using a timezone-aware UTC datetime and
formatted according to ISO 8601.

It records the beginning of metric collection after configuration
validation.

Resources are sampled sequentially, so their measurements may represent
slightly different points in time.

### CPU and Memory

CPU and physical memory reports are collected once per monitoring cycle.

Existing calculation and threshold evaluation logic is reused.

### Swap

The swap activity module already includes swap occupancy information.

The report generator calls `get_swap_activity_report()` once and avoids
an additional independent swap capacity collection.

When swap is enabled, the activity module uses two samples to calculate
transfer rates.

When swap is disabled, it returns the disabled state without waiting
for a second sample.

### Disk

Each configured filesystem path produces one disk report.

The output preserves configuration order and always uses a list,
including configurations containing a single path.

Multiple paths may refer to the same underlying filesystem.

## Resource States

| State | Meaning |
|---|---|
| `OK` | Utilization is below the warning threshold |
| `WARNING` | Utilization has reached the warning threshold |
| `CRITICAL` | Utilization has reached the critical threshold |
| `DISABLED` | Swap is disabled |
| `READ_ONLY` | The filesystem is read-only |
| `UNKNOWN` | Filesystem utilization cannot be determined |

Swap activity is reported separately using `ACTIVE`, `IDLE` or
`DISABLED`.

A critical resource state remains a valid monitoring result.

## Strict JSON Serialization

The serializer uses the Python standard library.

```python
json.dumps(report, indent=4, allow_nan=False)
```

The serializer rejects non-finite floating-point values.

- NaN
- Positive infinity
- Negative infinity

Unsupported Python objects raise TypeError.

## Error Handling

Configuration and collection errors propagate to the caller.

| Condition | Behavior |
|---|---|
| Invalid YAML or configuration | ValueError |
| Missing configuration file | FileNotFoundError |
| Configuration access denied | PermissionError |
| Resource collection failure | Original exception propagated |
| Invalid swap sampling | RuntimeError |
| Non-finite JSON number | ValueError |
| Unsupported JSON object | TypeError |

The generator stops when a collection error prevents completion.

It does not return a partial report.

## Automated Testing

The report module is covered by 39 automated tests.

Tests use pytest fixtures, parameterized inputs and mocked dependencies
to isolate report generation from live system resources.

The test suite verifies:

- Default and custom configuration paths.
- Configuration loading frequency.
- UTC timestamps.
- Threshold propagation.
- Resource collection call counts.
- Resource status preservation.
- Disabled swap behavior.
- Single and multiple filesystem paths.
- Configuration and collection failures.
- Strict JSON serialization.
- JSON round-trip consistency.

Run the report tests.

```bash
python -m pytest tests/test_report.py -q
```

Run the report tests with branch coverage enabled.

```bash
python -m pytest tests/test_report.py \
    -o addopts="--strict-markers --strict-config" \
    --cov=linux_monitor.report \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=90
```

## Local Validation

| Metric | Result |
|---|---:|
| Report tests passed | 39 |
| Report statements covered | 19/19 |
| Report branches detected | 0 |
| Report coverage | 100% |
| Complete regression tests passed | 788 |
| Project statements covered | 359/359 |
| Project branches covered | 118/118 |

Validation was performed locally on Ubuntu 26.04.1 LTS using Python
3.14.4.

## Current Limitations

- Collection is sequential.
- Configuration is loaded once per invocation.
- A global health status is not calculated.
- Reports are returned in memory.
- Persistent storage is outside the current implementation.

## Related Documentation

- [CPU monitoring](cpu-monitoring.md)
- [Memory monitoring](memory-monitoring.md)
- [Swap monitoring](swap-monitoring.md)
- [Swap activity](swap-activity.md)
- [Disk monitoring](disk-monitoring.md)
- [Shared thresholds](thresholds.md)
- [YAML configuration](yaml-configuration.md)
