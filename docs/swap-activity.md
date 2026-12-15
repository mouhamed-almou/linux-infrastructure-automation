# Swap Activity Monitoring

## Overview

The swap activity module measures swap transfers over a
configurable sampling interval.

It combines capacity metrics with transfer deltas and rates.

## Module

`src/linux_monitor/swap_activity.py`

## Features

- Two-sample monitoring
- Monotonic elapsed time measurement
- Swap-in and swap-out transfer deltas
- Transfer rates in bytes per second
- Activity classification
- Counter reset detection
- Configurable sampling intervals
- JSON-compatible reports

## Monitoring Workflow

```mermaid
flowchart TD
    A[Collect initial swap metrics] --> B{Swap enabled?}
    B -->|No| C[Return disabled report]
    B -->|Yes| D[Wait for sampling interval]
    D --> E[Collect second sample]
    E --> F[Validate counters and elapsed time]
    F --> G[Calculate transfer rates]
    G --> H[Classify activity]
    H --> I[Return monitoring report]
```

## Basic Usage

```python
from linux_monitor.swap_activity import get_swap_activity_report

report = get_swap_activity_report(interval=1.0)

print(f"Status: {report['status']}")
print(f"Activity: {report['activity']}")
print(f"Swap In: {report['swap_in_bytes_per_second']:.2f} B/s")
print(f"Swap Out: {report['swap_out_bytes_per_second']:.2f} B/s")
```

## Custom Configuration

```python
from linux_monitor.swap_activity import get_swap_activity_report

report = get_swap_activity_report(
    interval=2.0,
    warning=40.0,
    critical=75.0,
)

print(report["activity"])
```

## Transfer Rate Calculation

```text
delta_bytes = current_counter - previous_counter

bytes_per_second = delta_bytes / elapsed_seconds
```

The calculation uses the measured elapsed time.

This accounts for scheduling delays during sampling.

## Example Calculation

| Metric | Value |
|---|---:|
| Previous counter | 4,096 bytes |
| Current counter | 24,576 bytes |
| Transferred data | 20,480 bytes |
| Elapsed time | 5 seconds |
| Transfer rate | 4,096 B/s |

## Activity Classification

| Activity | Meaning |
|---|---|
| IDLE | No transfers observed during sampling |
| ACTIVE | Incoming or outgoing transfers observed |
| DISABLED | Swap is disabled |

## Capacity and Activity

Capacity status and transfer activity are evaluated separately.

| Usage | Status | Activity |
|---:|---|---|
| 0% | OK | IDLE |
| 20% | OK | ACTIVE |
| 65% | WARNING | IDLE |
| 95% | CRITICAL | IDLE |
| 95% | CRITICAL | ACTIVE |

High swap occupancy can coexist with zero transfer activity.

Transfers may also occur while utilization remains low.

## Additional Report Fields

The activity report extends the swap capacity report.

| Field | Description |
|---|---|
| sampling_interval_seconds | Measured elapsed time |
| swap_in_delta_bytes | Incoming bytes during sampling |
| swap_out_delta_bytes | Outgoing bytes during sampling |
| swap_in_bytes_per_second | Incoming transfer rate |
| swap_out_bytes_per_second | Outgoing transfer rate |
| activity | Current transfer activity |

## Example Activity Fields

```json
{
    "sampling_interval_seconds": 2.0,
    "swap_in_delta_bytes": 1048576,
    "swap_out_delta_bytes": 2097152,
    "swap_in_bytes_per_second": 524288.0,
    "swap_out_bytes_per_second": 1048576.0,
    "activity": "ACTIVE"
}
```

## Error Handling

The monitoring implementation checks for conditions that
could produce misleading transfer rates.

- Invalid sampling intervals
- Negative transfer counters
- Decreasing or reset counters
- Failed metric collection
- Invalid elapsed time
- Inconsistent swap capacity between samples

## Performance Considerations

Activity monitoring is a blocking operation when swap is enabled.

A longer interval can provide a more representative measurement
while increasing the time required to generate a report.

Short intervals may capture temporary activity spikes.

## Operational Interpretation

Persistent swap activity combined with low available RAM
can indicate memory pressure.

A single ACTIVE sample does not establish that a server
is experiencing sustained memory pressure.

Additional investigation may include the following commands.

```bash
free -h
vmstat 1 5
swapon --show
cat /proc/pressure/memory
```

## Testing

```bash
python -m pytest tests/test_swap_activity.py -v \
    --cov=linux_monitor.swap_activity \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=100
```

Unit tests simulate activity without requiring actual
memory exhaustion or changes to system swap configuration.

## Related Documentation

- [Swap Capacity Monitoring](swap-monitoring.md)
- [Memory Monitoring](memory-monitoring.md)
- [Shared Thresholds](thresholds.md)
