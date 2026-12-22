"""Load and validate Linux resource monitoring configuration."""

from pathlib import Path
from typing import Any

import yaml

from linux_monitor.thresholds import validate_thresholds

DEFAULT_CONFIG_PATH = Path("config/monitoring.yaml")

RESOURCE_NAMES = ("cpu", "memory", "swap", "disk")

THRESHOLD_KEYS = {"warning", "critical"}


def validate_disk_paths(paths: object) -> None:
    """Validate a non-empty list of absolute filesystem paths."""

    if not isinstance(paths, list):
        raise TypeError("Disk paths must be a list")

    if not paths:
        raise ValueError("Disk paths cannot be empty")

    for path in paths:
        if not isinstance(path, str):
            raise TypeError("Each disk path must be a string")

        if not path.strip():
            raise ValueError("Disk path cannot be empty")

        if "\x00" in path:
            raise ValueError("Disk path contains a null byte")

        if not Path(path).is_absolute():
            raise ValueError(f"Disk path must be absolute: {path!r}")


def validate_config(config: object) -> None:
    """Validate resource sections, thresholds and filesystem paths."""

    if not isinstance(config, dict):
        raise TypeError("Configuration must be a mapping")

    expected_resources = set(RESOURCE_NAMES)

    missing = expected_resources - set(config)
    unknown = set(config) - expected_resources

    if missing:
        raise ValueError(f"Missing resource sections: {sorted(missing)}")

    if unknown:
        raise ValueError(f"Unknown resource sections: {unknown!r}")

    for resource in RESOURCE_NAMES:
        settings = config[resource]

        if not isinstance(settings, dict):
            raise TypeError(f"{resource} configuration must be a mapping")

        expected_keys = THRESHOLD_KEYS.copy()

        if resource == "disk":
            expected_keys.add("paths")

        missing_keys = expected_keys - set(settings)
        unknown_keys = set(settings) - expected_keys

        if missing_keys:
            raise ValueError(f"Missing keys for {resource}: {sorted(missing_keys)}")

        if unknown_keys:
            raise ValueError(f"Unknown keys for {resource}: {unknown_keys!r}")

        validate_thresholds(
            settings["warning"],
            settings["critical"],
        )

        if resource == "disk":
            validate_disk_paths(settings["paths"])


def load_config(
    path: str | Path = DEFAULT_CONFIG_PATH,
) -> dict[str, Any]:
    """Load and validate a YAML monitoring configuration file."""

    config_path = Path(path)

    try:
        with config_path.open(encoding="utf-8") as file:
            config = yaml.safe_load(file)
    except yaml.YAMLError as error:
        raise ValueError(f"Invalid YAML configuration: {config_path}") from error

    if config is None:
        raise ValueError("Configuration file cannot be empty")

    validate_config(config)

    return config
