# CPU Monitoring

## Overview

The CPU monitoring module collects processor utilization metrics
and evaluates system load against configurable thresholds.

## Module Location

`src/linux_monitor/cpu.py`

## Dependencies

- Python 3.12 or newer
- psutil

## Public Functions

| Function | Description |
|----------|-------------|
| validate_thresholds | Validate threshold configuration |
| get_cpu_status | Classify CPU utilization |
| collect_cpu_metrics | Collect CPU metrics |
| get_cpu_report | Generate a complete CPU report |

## Default Configuration

| Parameter | Default |
|-----------|---------|
| interval | 1.0 second |
| warning | 70% |
| critical | 90% |

## Threshold Classification

| CPU Usage | Status |
|-----------|--------|
| Below 70% | OK |
| 70% to below 90% | WARNING |
| 90% to 100% | CRITICAL |

## Usage

```python
import json

from linux_monitor.cpu import get_cpu_report

report = get_cpu_report()

print(json.dumps(report, indent=4))
```

## Custom Thresholds

```python
from linux_monitor.cpu import get_cpu_report

report = get_cpu_report(
    interval=2.0,
    warning=60.0,
    critical=85.0,
)

print(report)
```

## Example Output

```json
{
    "logical_cpus": 2,
    "physical_cores": 2,
    "usage_percent": 20.0,
    "per_cpu_percent": [
        10.0,
        30.0
    ],
    "status": "OK",
    "warning_threshold": 70.0,
    "critical_threshold": 90.0
}
```

## Measurement Method

CPU utilization is collected using a single blocking sampling
interval through psutil.cpu_percent with percpu=True.

Overall utilization is calculated as the arithmetic mean of
the logical CPU utilization values.

Threshold evaluation uses the unrounded average to prevent
premature warning and critical alerts.

Rounding should only be applied when displaying metrics.

Thresholds, utilization values and sampling intervals must
be numeric. Boolean values are explicitly rejected.

The logical CPU count is derived from the returned samples.

Physical core information may be unavailable in virtualized
environments. In this case, physical_cores is returned as null
in JSON output.

## Error Handling

| Condition | Exception |
|-----------|-----------|
| Invalid input types | TypeError |
| Invalid thresholds | ValueError |
| Invalid CPU usage | ValueError |
| Invalid sampling interval | ValueError |
| Empty CPU data | RuntimeError |
| Invalid CPU metrics | RuntimeError |
| CPU collection failure | RuntimeError |

## Testing

Run CPU tests:

```bash
python -m pytest tests/test_cpu.py
```

Run CPU tests with coverage:

```bash
python -m pytest tests/test_cpu.py --cov=linux_monitor --cov-branch --cov-report=term-missing
```

The tests use mocked system metrics to simulate high utilization,
multiple processors, missing hardware information and collection
failures without generating artificial CPU load.

## Limitations

- Collection blocks for the configured sampling interval.
- Physical core detection depends on the operating system.
- A single sample does not establish sustained high CPU usage.
- The module does not currently store historical metrics.
- Automatic notifications are not yet implemented.
