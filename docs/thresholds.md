# Shared Resource Thresholds

## Overview

The shared threshold module centralizes numeric validation
and resource status classification across monitoring modules.

It reduces duplicated logic and ensures consistent threshold
evaluation.

## Module Location

`src/linux_monitor/thresholds.py`

## Supported Status Values

| Status | Meaning |
|--------|---------|
| OK | Resource utilization is below the warning threshold |
| WARNING | Utilization has reached the warning threshold |
| CRITICAL | Utilization has reached the critical threshold |

## Public Functions

| Function | Purpose |
|----------|---------|
| validate_number | Reject booleans and non-numeric inputs |
| validate_thresholds | Validate threshold configuration |
| evaluate_status | Classify resource utilization |

## Architecture

```mermaid
flowchart TD
    A["CPU Monitoring"] --> C["Shared Thresholds"]
    B["RAM Monitoring"] --> C
    C --> D["Numeric Validation"]
    D --> E["Threshold Validation"]
    E --> F["Status Evaluation"]
```

## Validation Rules

Thresholds must satisfy the following condition:

```text
0 <= warning < critical <= 100
```

Resource utilization must satisfy:

```text
0 <= usage <= 100
```

Boolean values, strings and unsupported input types are rejected.

Non-finite percentage values are rejected by range validation.

## Default Resource Thresholds

| Resource | Warning | Critical |
|----------|---------|----------|
| CPU | 70% | 90% |
| RAM | 75% | 90% |
| Swap | 50% | 80% |

Default thresholds are defined by the individual monitoring modules.

The shared evaluator accepts custom thresholds.

## Basic Usage

```python
from linux_monitor.thresholds import evaluate_status

status = evaluate_status(
    usage=82.5,
    warning=75.0,
    critical=90.0,
    resource="RAM",
)

print(status)
```

Expected output:

```text
WARNING
```

## Threshold Validation

```python
from linux_monitor.thresholds import validate_thresholds

validate_thresholds(
    warning=70.0,
    critical=90.0,
)
```

## Invalid Configuration Example

```python
from linux_monitor.thresholds import validate_thresholds

try:
    validate_thresholds(90, 70)
except ValueError as error:
    print(error)
```

## Boundary Evaluation

| Usage | Warning | Critical | Result |
|-------|---------|----------|--------|
| 69.999 | 70 | 90 | OK |
| 70 | 70 | 90 | WARNING |
| 89.999 | 70 | 90 | WARNING |
| 90 | 70 | 90 | CRITICAL |
| 100 | 70 | 90 | CRITICAL |

## Precision Policy

Resource utilization is evaluated before display rounding.

This prevents premature warning or critical alerts near
configured threshold boundaries.

## Design Principles

- Don't Repeat Yourself (DRY)
- Single Responsibility Principle
- Reusable components
- Explicit input validation
- Independent unit testing
- Resource-independent classification

## Automated Testing

```bash
python -m pytest tests/test_thresholds.py
```

```bash
python -m pytest tests/test_thresholds.py --cov=linux_monitor.thresholds --cov-branch --cov-report=term-missing
```

## Related Documentation

- [CPU Monitoring](cpu-monitoring.md)
- [Memory Monitoring](memory-monitoring.md)
- [Project README](../README.md)

## Swap Threshold Behavior

Swap capacity monitoring uses the shared threshold evaluator.

| Condition | Status |
|---|---|
| No swap capacity | DISABLED |
| Usage below 50% | OK |
| Usage from 50% to below 80% | WARNING |
| Usage at or above 80% | CRITICAL |

The swap module handles the DISABLED state separately.

Transfer activity is classified independently from capacity
thresholds.

See [Swap Monitoring](swap-monitoring.md) and
[Swap Activity Monitoring](swap-activity.md).
