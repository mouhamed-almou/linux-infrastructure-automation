"""Generate and serialize unified Linux resource monitoring reports."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from linux_monitor.config import DEFAULT_CONFIG_PATH, load_config
from linux_monitor.cpu import get_cpu_report
from linux_monitor.disk import get_disk_report
from linux_monitor.memory import get_memory_report
from linux_monitor.swap_activity import get_swap_activity_report


def generate_report(
    config_path: str | Path = DEFAULT_CONFIG_PATH,
) -> dict[str, Any]:
    """Generate a unified resource monitoring report.

    Load and validate the monitoring configuration once, then collect
    CPU, memory, swap activity, and filesystem capacity reports.

    The UTC timestamp represents the start of metric collection.
    Configuration and collection errors propagate to the caller.
    """
    config = load_config(config_path)

    timestamp = datetime.now(UTC).isoformat()

    cpu = get_cpu_report(
        warning=config["cpu"]["warning"],
        critical=config["cpu"]["critical"],
    )

    memory = get_memory_report(
        warning=config["memory"]["warning"],
        critical=config["memory"]["critical"],
    )

    swap = get_swap_activity_report(
        warning=config["swap"]["warning"],
        critical=config["swap"]["critical"],
    )

    disk = [
        get_disk_report(
            path=path,
            warning=config["disk"]["warning"],
            critical=config["disk"]["critical"],
        )
        for path in config["disk"]["paths"]
    ]

    return {
        "timestamp": timestamp,
        "cpu": cpu,
        "memory": memory,
        "swap": swap,
        "disk": disk,
    }


def serialize_report(report: dict[str, Any]) -> str:
    """Serialize a monitoring report as formatted, strict JSON.

    Raise ValueError if the report contains non-finite floating-point
    values and TypeError if a value cannot be serialized.
    """
    return json.dumps(report, indent=4, allow_nan=False)
