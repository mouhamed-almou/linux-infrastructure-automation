# Physical Memory Monitoring

## Overview

The memory monitoring module collects physical memory metrics
from Linux systems using psutil.

It provides configurable utilization thresholds, input validation,
optional metric handling and JSON-compatible reports.

## Module Location

`src/linux_monitor/memory.py`

## Dependencies

- Python 3.12 or newer
- psutil
- Shared threshold evaluation module

## Architecture

```mermaid
flowchart TD
    A["Linux Memory"] --> B["psutil.virtual_memory"]
    B --> C["Collect Memory Metrics"]
    C --> D["Validate Memory Values"]
    D --> E["Calculate Utilization"]
    E --> F["Evaluate Thresholds"]
    F --> G["Memory Report"]
```

## Public Functions

| Function | Description |
|----------|-------------|
| bytes_to_gib | Convert bytes to GiB |
| calculate_memory_usage | Calculate memory utilization |
| get_memory_status | Evaluate memory thresholds |
| collect_memory_metrics | Collect physical memory metrics |
| get_memory_report | Generate a complete memory report |

## Available Metrics

| Field | Description |
|-------|-------------|
| total_bytes | Total physical memory |
| available_bytes | Estimated available memory |
| used_bytes | Used memory reported by psutil |
| free_bytes | Completely unused memory |
| cached_bytes | Cached memory, when available |
| buffers_bytes | Memory buffers, when available |
| shared_bytes | Shared memory, when available |
| total_gib | Total physical memory in GiB |
| available_gib | Available memory in GiB |
| used_gib | Used memory in GiB |
| free_gib | Free memory in GiB |
| usage_percent | Calculated memory utilization |
| status | Current resource status |
| warning_threshold | Configured warning threshold |
| critical_threshold | Configured critical threshold |

## Memory Utilization

Memory utilization is calculated using available physical memory.

```text
usage_percent = (total - available) * 100 / total
```

Linux uses memory for caching and buffering.
Available memory provides a more useful estimate of memory
capacity for new applications than completely free memory.

The used_bytes field is collected directly from psutil.
The utilization calculation is independently based on
total and available memory.

## Default Thresholds

| Memory Usage | Status |
|--------------|--------|
| Below 75% | OK |
| 75% to below 90% | WARNING |
| 90% to 100% | CRITICAL |

## Basic Usage

```python
import json

from linux_monitor.memory import get_memory_report

report = get_memory_report()

print(json.dumps(report, indent=4))
```

## Custom Thresholds

```python
from linux_monitor.memory import get_memory_report

report = get_memory_report(
    warning=60.0,
    critical=85.0,
)

print(report["status"])
```

## Human-Readable Output

```python
from linux_monitor.memory import get_memory_report

report = get_memory_report()

print(f"Total RAM: {report['total_gib']:.2f} GiB")
print(f"Available RAM: {report['available_gib']:.2f} GiB")
print(f"Memory usage: {report['usage_percent']:.2f}%")
print(f"Status: {report['status']}")
```

## Example JSON Report

```json
{
    "total_bytes": 8589934592,
    "available_bytes": 4294967296,
    "used_bytes": 4294967296,
    "free_bytes": 1073741824,
    "cached_bytes": 2147483648,
    "buffers_bytes": 536870912,
    "shared_bytes": 134217728,
    "total_gib": 8.0,
    "available_gib": 4.0,
    "used_gib": 4.0,
    "free_gib": 1.0,
    "usage_percent": 50.0,
    "status": "OK",
    "warning_threshold": 75.0,
    "critical_threshold": 90.0
}
```

## Input Validation

The module validates the following conditions:

- Byte counts must be non-negative integers.
- Boolean values are rejected.
- Total physical memory must be greater than zero.
- Available memory cannot exceed total memory.
- Used and free memory cannot exceed total memory.
- Warning thresholds must be lower than critical thresholds.
- Percentage thresholds must remain between 0 and 100.

## Graceful Degradation

The following metrics are optional:

- Cached memory
- Memory buffers
- Shared memory

Missing optional metrics are represented as null in JSON.

Optional metrics exceeding total physical memory are also
represented as null under the current validation policy.

Negative or incorrectly typed optional values are rejected.

This allows essential monitoring to continue when optional
system information is unavailable or unexpectedly large.

## Error Handling

| Condition | Exception |
|-----------|-----------|
| Invalid argument type | TypeError |
| Invalid threshold range | ValueError |
| Negative byte count | ValueError |
| Zero total memory | ValueError |
| Invalid collected memory metrics | RuntimeError |
| Operating system collection failure | RuntimeError |

## Automated Testing

Run memory unit tests:

```bash
python -m pytest tests/test_memory.py
```

Run memory coverage analysis:

```bash
python -m pytest tests/test_memory.py --cov=linux_monitor.memory --cov-branch --cov-report=term-missing
```

## Test Scenarios

- Byte-to-GiB conversion
- Memory utilization calculations
- Default and custom thresholds
- Boolean and invalid input rejection
- Simulated servers from 4 GiB to 4 TiB
- Memory exhaustion
- Missing optional metrics
- Invalid operating system metrics
- Graceful degradation
- Threshold boundary precision
- JSON serialization
- Operating system exceptions

## Limitations

- Reports represent individual memory snapshots.
- Historical memory usage is not currently stored.
- Swap monitoring is planned as a separate module.
- Automated notifications are not yet implemented.
- Optional metric availability depends on the platform.

## Related Documentation

- [CPU Monitoring](cpu-monitoring.md)
- [Shared Thresholds](thresholds.md)
- [Project README](../README.md)
