# YAML Configuration

## Overview

The configuration module centralizes resource monitoring
thresholds and filesystem paths in a YAML document.

It provides configuration loading and validation through
PyYAML and the existing shared threshold utilities.

## Module Location

| File | Responsibility |
|---|---|
| `config/monitoring.yaml` | Default configuration |
| `src/linux_monitor/config.py` | Configuration loading and validation |
| `src/linux_monitor/thresholds.py` | Shared threshold validation |
| `tests/test_config.py` | Automated configuration tests |

## Architecture

```mermaid
flowchart TD
    A[monitoring.yaml] --> B[load_config]
    B --> C[yaml.safe_load]
    C --> D[validate_config]
    D --> E[Threshold validation]
    D --> F[Disk path validation]
    E --> G[Validated configuration]
    F --> G
    G --> H[Monitoring application]
```

## Default Configuration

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

## Default Thresholds

| Resource | Warning | Critical |
|---|---:|---:|
| CPU | 70% | 90% |
| Memory | 75% | 90% |
| Swap | 50% | 80% |
| Disk | 80% | 90% |

## Configuration Rules

All four resource sections are required.

- Resource sections must be mappings.
- Unknown resource sections are rejected.
- Unknown settings are rejected.
- Warning and critical thresholds must be numeric.
- Boolean threshold values are rejected.
- Disk paths must be supplied as a non-empty list.
- Each filesystem path must be an absolute string.

Threshold values must satisfy the following condition.

```text
0 <= warning < critical <= 100
```

## Loading Configuration

Run this example from the repository root.

```python
from linux_monitor.config import load_config

config = load_config()

print(config["cpu"]["warning"])
print(config["disk"]["paths"])
```

## Custom Configuration File

```python
from pathlib import Path

from linux_monitor.config import load_config

config = load_config(Path("config/monitoring.yaml"))

print(config["memory"])
```

## Disk Monitoring Integration

The caller passes the validated settings to the monitoring
functions explicitly.

```python
import json

from linux_monitor.config import load_config
from linux_monitor.disk import get_disk_report

config = load_config()
disk = config["disk"]

for path in disk["paths"]:
    report = get_disk_report(
        path=path,
        warning=disk["warning"],
        critical=disk["critical"],
    )

    print(json.dumps(report, indent=4, allow_nan=False))
```

## Public Functions

| Function | Responsibility |
|---|---|
| `load_config()` | Read and validate YAML configuration |
| `validate_config()` | Validate resource sections and settings |
| `validate_disk_paths()` | Validate filesystem path structure |

## Error Handling

| Exception | Condition |
|---|---|
| `FileNotFoundError` | Missing configuration file |
| `PermissionError` | Insufficient read permissions |
| `IsADirectoryError` | Directory supplied as a file |
| `TypeError` | Invalid configuration data type |
| `ValueError` | Invalid values, missing keys or malformed YAML |

Malformed YAML errors preserve the original parser exception
through Python exception chaining.

## Testing

The configuration tests use temporary directories, isolated
configuration files and parameterized test cases.

Covered scenarios include:

- Valid default and custom configurations.
- Missing and unknown resource sections.
- Invalid threshold combinations.
- Invalid filesystem paths.
- Empty and malformed YAML documents.
- Missing files and permission errors.
- Custom disk threshold integration.
- Configuration preservation during validation.

Run the configuration test suite.

```bash
python -m pytest tests/test_config.py --cov=linux_monitor.config --cov-branch
```

## Local Validation Results

| Metric | Result |
|---|---:|
| Configuration tests passed | 132 |
| Statements covered | 58/58 |
| Branches covered | 34/34 |
| Statement coverage | 100% |
| Branch coverage | 100% |
| Complete regression suite | 749 passed |

## Current Limitations

- Configuration is loaded on demand.
- Automatic configuration reloading is not implemented.
- The default configuration path is relative to the working directory.
- Filesystem accessibility is checked during monitoring.
- Duplicate YAML mapping keys are not explicitly rejected.
- Monitoring functions retain their existing default arguments.

## Related Documentation

- [CPU Monitoring](cpu-monitoring.md)
- [Memory Monitoring](memory-monitoring.md)
- [Swap Monitoring](swap-monitoring.md)
- [Swap Activity](swap-activity.md)
- [Disk Monitoring](disk-monitoring.md)
- [Shared Thresholds](thresholds.md)
