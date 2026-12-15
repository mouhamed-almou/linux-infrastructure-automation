# Swap Capacity Monitoring

## Overview

The swap monitoring module collects swap capacity and utilization
metrics from Linux systems using Python and psutil.

It supports systems with and without configured swap space.

## Module

`src/linux_monitor/swap.py`

## Features

- Swap availability detection
- Total, used and free swap capacity
- Byte and GiB measurements
- Utilization percentage
- Configurable warning and critical thresholds
- Cumulative swap transfer counters
- JSON-compatible reports
- Input validation
- Disabled swap handling

## Basic Usage

```python
from linux_monitor.swap import get_swap_report

report = get_swap_report()

print(f"Enabled: {report['enabled']}")
print(f"Total: {report['total_gib']:.2f} GiB")
print(f"Used: {report['used_gib']:.2f} GiB")
print(f"Free: {report['free_gib']:.2f} GiB")
print(f"Usage: {report['usage_percent']:.2f}%")
print(f"Status: {report['status']}")
```

## Custom Thresholds

```python
from linux_monitor.swap import get_swap_report

report = get_swap_report(
    warning=40.0,
    critical=75.0,
)

print(report["status"])
```

## Utilization Calculation

Swap utilization is calculated from used and total swap capacity.

```text
usage_percent = (used_bytes / total_bytes) * 100
```

When total capacity is zero, utilization is reported as 0.0
and the status is DISABLED.

Threshold evaluation uses the calculated percentage before
display rounding.

## Default Thresholds

| Condition | Status |
|---|---|
| Swap disabled | DISABLED |
| Usage below 50% | OK |
| Usage from 50% to below 80% | WARNING |
| Usage at or above 80% | CRITICAL |

Thresholds can be adjusted to match workload requirements.

## Report Fields

| Field | Description |
|---|---|
| enabled | Whether swap capacity is available |
| total_bytes | Total swap capacity in bytes |
| used_bytes | Occupied swap space in bytes |
| free_bytes | Available swap space in bytes |
| total_gib | Total capacity in GiB |
| used_gib | Used capacity in GiB |
| free_gib | Free capacity in GiB |
| usage_percent | Swap utilization percentage |
| swap_in_bytes | Cumulative incoming swap transfers |
| swap_out_bytes | Cumulative outgoing swap transfers |
| status | Current capacity status |
| warning_threshold | Configured warning threshold |
| critical_threshold | Configured critical threshold |

## Example JSON Report

```json
{
    "enabled": true,
    "total_bytes": 4294967296,
    "used_bytes": 1073741824,
    "free_bytes": 3221225472,
    "total_gib": 4.0,
    "used_gib": 1.0,
    "free_gib": 3.0,
    "usage_percent": 25.0,
    "swap_in_bytes": 1048576,
    "swap_out_bytes": 2097152,
    "status": "OK",
    "warning_threshold": 50.0,
    "critical_threshold": 80.0
}
```

## Disabled Swap

Systems without configured swap are supported.

Expected capacity values include the following.

- enabled is false
- Total capacity is zero
- Used capacity is zero
- Free capacity is zero
- Utilization is zero
- Status is DISABLED

Historical transfer counters may remain nonzero.

## Validation

The module validates the consistency of collected metrics.

- Capacity values must be non-negative integers.
- Boolean values are rejected as integer inputs.
- Used capacity cannot exceed total capacity.
- Used and free capacity must match total capacity.
- Thresholds must satisfy the shared validation rules.

## Operational Considerations

Occupied swap can remain allocated after memory pressure
has decreased.

Swap utilization alone cannot establish whether a system
is experiencing performance degradation.

Review swap transfer rates and available physical memory
when investigating memory pressure.

## Testing

```bash
python -m pytest tests/test_swap.py -v \
    --cov=linux_monitor.swap \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=100
```

## Related Documentation

- [Memory Monitoring](memory-monitoring.md)
- [Swap Activity Monitoring](swap-activity.md)
- [Shared Thresholds](thresholds.md)
