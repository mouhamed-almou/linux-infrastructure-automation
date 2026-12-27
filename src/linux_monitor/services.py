"""Read-only monitoring of Linux systemd services."""

import re
import subprocess
from typing import Literal

SYSTEMCTL_TIMEOUT = 10

SERVICE_PROPERTIES = (
    "Id",
    "LoadState",
    "ActiveState",
    "SubState",
    "UnitFileState",
    "Result",
)

SERVICE_PATTERN = re.compile(
    r"[A-Za-z0-9_][A-Za-z0-9_.:-]*(?:@[A-Za-z0-9_.:-]+)?\.service"
)

ServiceStatus = Literal[
    "ACTIVE",
    "INACTIVE",
    "FAILED",
    "NOT_FOUND",
    "MASKED",
    "UNKNOWN",
]


def validate_service_name(service: str) -> None:
    """Validate a supported, explicit systemd service unit name."""
    if not isinstance(service, str):
        raise TypeError("Service name must be a string")

    if len(service) > 255 or SERVICE_PATTERN.fullmatch(service) is None:
        raise ValueError("Invalid systemd service name")


def collect_service_properties(service: str) -> dict[str, str]:
    """Collect systemd properties without modifying the service."""
    validate_service_name(service)

    command = [
        "systemctl",
        "show",
        "--no-pager",
        "--all",
        *(f"--property={name}" for name in SERVICE_PROPERTIES),
        "--",
        service,
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=SYSTEMCTL_TIMEOUT,
            check=False,
            shell=False,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"systemctl timed out for {service}") from error
    except OSError as error:
        raise RuntimeError(f"Unable to execute systemctl for {service}") from error

    if result.returncode != 0:
        detail = result.stderr.strip() or f"exit code {result.returncode}"
        raise RuntimeError(f"systemctl failed for {service}: {detail}")

    properties: dict[str, str] = {}

    for line in result.stdout.splitlines():
        key, separator, value = line.partition("=")

        if not separator or key not in SERVICE_PROPERTIES or key in properties:
            raise RuntimeError("Malformed systemctl output")

        properties[key] = value

    if set(properties) != set(SERVICE_PROPERTIES):
        raise RuntimeError("Incomplete systemctl output")

    for key in ("Id", "LoadState", "ActiveState", "SubState"):
        if not properties[key].strip():
            raise RuntimeError(f"Empty required property: {key}")

    return properties


def get_service_status(load_state: str, active_state: str) -> ServiceStatus:
    """Classify a service using its load and active states."""
    if load_state == "not-found":
        return "NOT_FOUND"

    if load_state == "masked":
        return "MASKED"

    if load_state != "loaded":
        return "UNKNOWN"

    if active_state == "active":
        return "ACTIVE"

    if active_state == "inactive":
        return "INACTIVE"

    if active_state == "failed":
        return "FAILED"

    return "UNKNOWN"


def get_service_report(service: str) -> dict[str, str]:
    """Generate a JSON-compatible systemd service report."""
    properties = collect_service_properties(service)

    status = get_service_status(
        load_state=properties["LoadState"],
        active_state=properties["ActiveState"],
    )

    return {
        "service": properties["Id"],
        "load_state": properties["LoadState"],
        "active_state": properties["ActiveState"],
        "sub_state": properties["SubState"],
        "unit_file_state": properties["UnitFileState"],
        "result": properties["Result"],
        "status": status,
    }
