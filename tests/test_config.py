"""Unit tests for YAML monitoring configuration."""

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

from linux_monitor.config import (
    DEFAULT_CONFIG_PATH,
    load_config,
    validate_config,
    validate_disk_paths,
)
from linux_monitor.disk import get_disk_status


@pytest.fixture
def valid_config():
    """Provide an independent valid monitoring configuration."""

    return {
        "cpu": {"warning": 70.0, "critical": 90.0},
        "memory": {"warning": 75.0, "critical": 90.0},
        "swap": {"warning": 50.0, "critical": 80.0},
        "disk": {
            "warning": 80.0,
            "critical": 90.0,
            "paths": ["/"],
        },
    }


def test_default_config_path():
    """Verify the default configuration location."""

    assert DEFAULT_CONFIG_PATH == Path("config/monitoring.yaml")


def test_valid_configuration(valid_config):
    """Accept a complete configuration."""

    assert validate_config(valid_config) is None


def test_configuration_is_not_modified(valid_config):
    """Preserve the original configuration during validation."""

    original = deepcopy(valid_config)

    validate_config(valid_config)

    assert valid_config == original


@pytest.mark.parametrize(
    "paths",
    [
        ["/"],
        ["/home"],
        ["/var/log"],
        ["/mnt/data"],
        ["/", "/home", "/var"],
        ["/data storage"],
        ["/srv/application/data"],
    ],
)
def test_valid_disk_paths(paths):
    """Accept absolute filesystem paths."""

    assert validate_disk_paths(paths) is None


@pytest.mark.parametrize(
    ("paths", "error"),
    [
        (None, TypeError),
        ("/", TypeError),
        (123, TypeError),
        (True, TypeError),
        ({}, TypeError),
        (("/",), TypeError),
        ([], ValueError),
        ([""], ValueError),
        (["   "], ValueError),
        (["\t"], ValueError),
        (["home"], ValueError),
        (["./data"], ValueError),
        (["../data"], ValueError),
        (["/tmp\x00file"], ValueError),
        ([123], TypeError),
        ([None], TypeError),
        ([False], TypeError),
        (["/", "relative"], ValueError),
        (["/", 123], TypeError),
    ],
)
def test_invalid_disk_paths(paths, error):
    """Reject invalid disk path configurations."""

    with pytest.raises(error):
        validate_disk_paths(paths)


@pytest.mark.parametrize(
    "config",
    [None, True, False, 10, 10.5, "invalid", [], ()],
)
def test_invalid_configuration_type(config):
    """Require a top-level mapping."""

    with pytest.raises(TypeError, match="mapping"):
        validate_config(config)


def test_empty_configuration():
    """Reject an empty configuration mapping."""

    with pytest.raises(ValueError, match="Missing resource"):
        validate_config({})


@pytest.mark.parametrize(
    "resource",
    ["cpu", "memory", "swap", "disk"],
)
def test_missing_resource(valid_config, resource):
    """Reject missing resource sections."""

    del valid_config[resource]

    with pytest.raises(ValueError, match="Missing resource"):
        validate_config(valid_config)


@pytest.mark.parametrize(
    "resource",
    ["network", "storage", "gpu", "unknown", "CPU"],
)
def test_unknown_resource(valid_config, resource):
    """Reject unsupported resource sections."""

    valid_config[resource] = {}

    with pytest.raises(ValueError, match="Unknown resource"):
        validate_config(valid_config)


@pytest.mark.parametrize(
    "resource",
    ["cpu", "memory", "swap", "disk"],
)
@pytest.mark.parametrize(
    "value",
    [None, True, 50, "invalid", []],
)
def test_invalid_resource_type(valid_config, resource, value):
    """Require a mapping for each resource."""

    valid_config[resource] = value

    with pytest.raises(TypeError, match="mapping"):
        validate_config(valid_config)


@pytest.mark.parametrize(
    "resource",
    ["cpu", "memory", "swap", "disk"],
)
@pytest.mark.parametrize(
    "key",
    ["warning", "critical"],
)
def test_missing_threshold(valid_config, resource, key):
    """Reject missing threshold keys."""

    del valid_config[resource][key]

    with pytest.raises(ValueError, match="Missing keys"):
        validate_config(valid_config)


def test_missing_disk_paths(valid_config):
    """Require disk monitoring paths."""

    del valid_config["disk"]["paths"]

    with pytest.raises(ValueError, match="Missing keys"):
        validate_config(valid_config)


@pytest.mark.parametrize(
    "resource",
    ["cpu", "memory", "swap", "disk"],
)
def test_unknown_setting(valid_config, resource):
    """Reject unknown configuration keys."""

    valid_config[resource]["unexpected"] = True

    with pytest.raises(ValueError, match="Unknown keys"):
        validate_config(valid_config)


@pytest.mark.parametrize(
    "resource",
    ["cpu", "memory", "swap"],
)
def test_paths_only_allowed_for_disk(valid_config, resource):
    """Restrict filesystem paths to disk monitoring."""

    valid_config[resource]["paths"] = ["/"]

    with pytest.raises(ValueError, match="Unknown keys"):
        validate_config(valid_config)


@pytest.mark.parametrize(
    ("warning", "critical"),
    [
        (0, 100),
        (0, 1),
        (50, 80),
        (70.5, 90.5),
        (99, 100),
        (79.9999, 80),
    ],
)
def test_valid_custom_thresholds(valid_config, warning, critical):
    """Accept valid custom warning and critical thresholds."""

    valid_config["cpu"]["warning"] = warning
    valid_config["cpu"]["critical"] = critical

    validate_config(valid_config)


@pytest.mark.parametrize(
    ("warning", "critical", "error"),
    [
        (-1, 90, ValueError),
        (80, 101, ValueError),
        (90, 80, ValueError),
        (80, 80, ValueError),
        (0, 0, ValueError),
        (100, 100, ValueError),
        (True, 90, TypeError),
        (80, False, TypeError),
        ("70", 90, TypeError),
        (80, "90", TypeError),
        (None, 90, TypeError),
        (80, None, TypeError),
        (float("nan"), 90, ValueError),
        (80, float("inf"), ValueError),
    ],
)
def test_invalid_thresholds(valid_config, warning, critical, error):
    """Reject invalid threshold combinations."""

    valid_config["cpu"]["warning"] = warning
    valid_config["cpu"]["critical"] = critical

    with pytest.raises(error):
        validate_config(valid_config)


@pytest.mark.parametrize(
    "resource",
    ["cpu", "memory", "swap", "disk"],
)
def test_every_resource_validates_thresholds(valid_config, resource):
    """Check threshold validation for every resource."""

    valid_config[resource]["warning"] = -1

    with pytest.raises(ValueError):
        validate_config(valid_config)


def test_load_valid_yaml(tmp_path, valid_config):
    """Load a valid temporary YAML document."""

    path = tmp_path / "monitoring.yaml"

    path.write_text(
        yaml.safe_dump(valid_config),
        encoding="utf-8",
    )

    assert load_config(path) == valid_config


def test_load_string_path(tmp_path, valid_config):
    """Support string configuration paths."""

    path = tmp_path / "monitoring.yaml"

    path.write_text(
        yaml.safe_dump(valid_config),
        encoding="utf-8",
    )

    assert load_config(str(path)) == valid_config


def test_load_default_configuration(tmp_path, monkeypatch, valid_config):
    """Load the default relative path from an isolated directory."""

    directory = tmp_path / "config"
    directory.mkdir()

    path = directory / "monitoring.yaml"

    path.write_text(
        yaml.safe_dump(valid_config),
        encoding="utf-8",
    )

    monkeypatch.chdir(tmp_path)

    assert load_config() == valid_config


def test_missing_configuration_file(tmp_path):
    """Propagate missing configuration file errors."""

    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "missing.yaml")


def test_configuration_directory(tmp_path):
    """Reject a directory supplied as a configuration file."""

    with pytest.raises(IsADirectoryError):
        load_config(tmp_path)


def test_configuration_permission_error():
    """Propagate filesystem permission errors."""

    with patch.object(
        Path,
        "open",
        side_effect=PermissionError("Permission denied"),
    ):
        with pytest.raises(PermissionError):
            load_config("restricted.yaml")


@pytest.mark.parametrize(
    "content",
    [
        "",
        "   ",
        "\n",
        "# Empty configuration\n",
        "null\n",
    ],
)
def test_empty_yaml(tmp_path, content):
    """Reject YAML documents without configuration data."""

    path = tmp_path / "empty.yaml"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="cannot be empty"):
        load_config(path)


@pytest.mark.parametrize(
    "content",
    [
        "cpu: [70, 90",
        "cpu: {warning: 70",
        "cpu:\n\twarning: 70",
        "cpu: 'unterminated",
    ],
)
def test_malformed_yaml(tmp_path, content):
    """Reject malformed YAML and preserve the original error."""

    path = tmp_path / "invalid.yaml"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid YAML") as exc:
        load_config(path)

    assert isinstance(exc.value.__cause__, yaml.YAMLError)


@pytest.mark.parametrize(
    "content",
    ["[]", "true", "42", "invalid"],
)
def test_non_mapping_yaml(tmp_path, content):
    """Reject valid YAML with an invalid root structure."""

    path = tmp_path / "invalid.yaml"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(TypeError, match="mapping"):
        load_config(path)


def test_incomplete_yaml(tmp_path):
    """Reject a YAML document missing required resources."""

    path = tmp_path / "incomplete.yaml"

    path.write_text(
        "cpu:\n  warning: 70\n  critical: 90\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Missing resource"):
        load_config(path)


def test_multiple_disk_paths(tmp_path, valid_config):
    """Load multiple filesystem monitoring paths."""

    valid_config["disk"]["paths"] = ["/", "/home", "/var"]

    path = tmp_path / "monitoring.yaml"

    path.write_text(
        yaml.safe_dump(valid_config),
        encoding="utf-8",
    )

    config = load_config(path)

    assert config["disk"]["paths"] == ["/", "/home", "/var"]


@pytest.mark.parametrize(
    ("warning", "critical", "expected"),
    [
        (80, 90, "OK"),
        (70, 90, "WARNING"),
        (50, 70, "CRITICAL"),
    ],
)
def test_yaml_disk_threshold_integration(
    tmp_path, valid_config, warning, critical, expected
):
    """Verify that custom YAML thresholds affect disk classification."""

    valid_config["disk"]["warning"] = warning
    valid_config["disk"]["critical"] = critical

    path = tmp_path / "monitoring.yaml"

    path.write_text(
        yaml.safe_dump(valid_config),
        encoding="utf-8",
    )

    disk = load_config(path)["disk"]

    status = get_disk_status(
        75.0,
        warning=disk["warning"],
        critical=disk["critical"],
    )

    assert status == expected


def test_repository_configuration(valid_config):
    """Verify the default configuration shipped with the repository."""

    root = Path(__file__).resolve().parents[1]
    path = root / "config" / "monitoring.yaml"

    assert load_config(path) == valid_config
