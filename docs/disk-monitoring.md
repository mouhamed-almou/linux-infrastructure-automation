# Disk Capacity Monitoring

## Overview

The disk monitoring module collects Linux filesystem capacity
metrics and evaluates utilization against configurable thresholds.

It distinguishes free space from user-available space, accounts
for reserved blocks and handles read-only filesystems separately.

The implementation uses the Python standard library through
`os.statvfs()`.

## Module Location

- Source: `src/linux_monitor/disk.py`
- Tests: `tests/test_disk.py`
- Shared thresholds: `src/linux_monitor/thresholds.py`
- Shared units: `src/linux_monitor/units.py`

## Architecture

```mermaid
flowchart TD
    A[get_disk_report] --> B[Validate thresholds]
    B --> C[collect_disk_metrics]
    C --> D[os.statvfs]
    D --> E[Validate filesystem counters]
    E --> F[Calculate capacity metrics]
    F --> G[Calculate utilization]
    G --> H[get_disk_status]
    H --> I[JSON-compatible report]
```

## Filesystem Statistics

The module retrieves filesystem statistics from a single
`os.statvfs()` call.

| Attribute | Description |
|---|---|
| `f_blocks` | Total filesystem blocks |
| `f_bfree` | Total free blocks |
| `f_bavail` | Blocks available to unprivileged users |
| `f_frsize` | Fragment size in bytes |
| `f_flag` | Filesystem mount flags |

## Capacity Calculations

All capacity calculations use integer byte counts before
conversion to GiB.

```python
total = f_blocks * f_frsize
free = f_bfree * f_frsize
available = f_bavail * f_frsize

used = total - free
reserved = free - available
```

The following relationships must remain valid.

```text
total = used + free
free = available + reserved
```

### Utilization Percentage

Disk utilization is calculated using the capacity accessible
to ordinary users.

```python
usage_percent = used * 100 / (used + available)
```

Example filesystem statistics.

| Metric | Value |
|---|---:|
| Total | 100 GiB |
| Used | 80 GiB |
| Free | 20 GiB |
| Available | 15 GiB |
| Reserved | 5 GiB |

The resulting utilization is approximately 84.21%.

Reserved space is excluded from user-accessible capacity.

When both used and available capacity are zero, the utilization
percentage is returned as `None`.

### Unit Conversion

The shared unit conversion utility uses binary units.

```python
BYTES_PER_GIB = 1024**3
```

One GiB equals 1,073,741,824 bytes.

Values are preserved without display rounding during calculations.

## Default Thresholds

| Status | Condition |
|---|---|
| `OK` | Usage below 80% |
| `WARNING` | Usage from 80% to below 90% |
| `CRITICAL` | Usage at or above 90% |
| `READ_ONLY` | Read-only filesystem |
| `UNKNOWN` | Undefined utilization on a writable filesystem |

Custom thresholds must satisfy the following condition.

```text
0 <= warning < critical <= 100
```

Threshold evaluation uses the original utilization percentage.

For example, 79.9999% remains `OK` even when its displayed
value rounds to 80.00%.

## Read-Only Filesystems

Read-only filesystems are identified through the mount flags.

```python
read_only = bool(stats.f_flag & os.ST_RDONLY)
```

Read-only media, including mounted ISO images, may report
100% utilization.

The module returns `READ_ONLY` to avoid misleading writable
capacity alerts.

The utilization percentage remains available when calculable.

## Usage

### Monitor the Root Filesystem

```python
import json

from linux_monitor.disk import get_disk_report

report = get_disk_report("/")

print(json.dumps(report, indent=4))
```

### Monitor a Specific Path

```python
from pathlib import Path

from linux_monitor.disk import get_disk_report

report = get_disk_report(Path("/home"))

print(report["status"])
print(report["usage_percent"])
```

The supplied path must exist and be accessible.

Different paths can belong to the same underlying filesystem.

### Configure Custom Thresholds

```python
from linux_monitor.disk import get_disk_report

report = get_disk_report(
    path="/",
    warning=70.0,
    critical=85.0,
)

print(report["status"])
```

### Collect Raw Metrics

```python
from linux_monitor.disk import collect_disk_metrics

metrics = collect_disk_metrics("/")

print(metrics["available_gib"])
print(metrics["reserved_gib"])
```

## Example JSON Report

The following example uses simulated filesystem statistics.

```json
{
    "path": "/",
    "read_only": false,
    "total_bytes": 107374182400,
    "used_bytes": 85899345920,
    "free_bytes": 21474836480,
    "available_bytes": 16106127360,
    "reserved_bytes": 5368709120,
    "total_gib": 100.0,
    "used_gib": 80.0,
    "free_gib": 20.0,
    "available_gib": 15.0,
    "reserved_gib": 5.0,
    "usage_percent": 84.21052631578948,
    "status": "WARNING",
    "warning_threshold": 80.0,
    "critical_threshold": 90.0
}
```

## Public Functions

| Function | Responsibility |
|---|---|
| `calculate_disk_usage()` | Calculate utilization |
| `get_disk_status()` | Evaluate capacity thresholds |
| `collect_disk_metrics()` | Collect filesystem metrics |
| `get_disk_report()` | Generate a complete report |

## Error Handling

| Exception | Condition |
|---|---|
| `TypeError` | Invalid argument or counter type |
| `ValueError` | Invalid values, paths or thresholds |
| `RuntimeError` | Filesystem statistics collection failure |

Filesystem access errors preserve the original exception
through Python exception chaining.

```python
from linux_monitor.disk import get_disk_report

try:
    report = get_disk_report("/nonexistent/path")
except RuntimeError as error:
    print(error)
    print(error.__cause__)
```

The module validates filesystem counter consistency and
rejects invalid fragment sizes.

## Testing

The test suite uses pytest and `unittest.mock.patch` to
simulate filesystem statistics without allocating disk space.

Covered scenarios include:

- Empty and full filesystems.
- Reserved filesystem blocks.
- Zero usable capacity.
- Read-only mount flags.
- Default and custom thresholds.
- Threshold boundary conditions.
- Invalid filesystem counters.
- Missing paths and permission errors.
- PathLike argument support.
- JSON serialization.
- Capacity invariants.

Run the disk monitoring tests from the repository root.

```bash
python -m pytest tests/test_disk.py \
    --cov=linux_monitor.disk \
    --cov-branch \
    --cov-report=term-missing \
    --cov-fail-under=90
```

### Local Validation Results

| Metric | Result |
|---|---:|
| Disk tests passed | 198 |
| Statements covered | 62/62 |
| Branches covered | 20/20 |
| Statement coverage | 100% |
| Branch coverage | 100% |

Validated locally on Ubuntu 26.04.1 LTS with Python 3.14.4.

## Current Limitations

- Monitoring is performed on demand.
- Each report represents a single filesystem snapshot.
- Mount points are supplied explicitly.
- Inode utilization is outside the current scope.
- Disk I/O performance is outside the current scope.
- The module does not modify filesystem contents or mount settings.

## Related Documentation

- [CPU Monitoring](cpu-monitoring.md)
- [Memory Monitoring](memory-monitoring.md)
- [Swap Monitoring](swap-monitoring.md)
- [Swap Activity](swap-activity.md)
- [Threshold Evaluation](thresholds.md)
