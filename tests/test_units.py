"""Tests for shared byte validation and unit conversion utilities."""

import pytest

from linux_monitor import memory
from linux_monitor.units import (
    BYTES_PER_GIB,
    bytes_to_gib,
    validate_bytes,
)


def test_bytes_per_gib_constant():
    """Verify the exact number of bytes in one GiB."""

    assert BYTES_PER_GIB == 1_073_741_824


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, 0.0),
        (1, 1 / 1_073_741_824),
        (1024, 1 / 1_048_576),
        (1_048_576, 1 / 1024),
        (536_870_912, 0.5),
        (1_073_741_824, 1.0),
        (1_610_612_736, 1.5),
        (2_147_483_648, 2.0),
        (4_294_967_296, 4.0),
        (8_589_934_592, 8.0),
        (16 * 1024**3, 16.0),
        (64 * 1024**3, 64.0),
        (256 * 1024**3, 256.0),
        (1024**4, 1024.0),
        (4 * 1024**4, 4096.0),
        (16 * 1024**4, 16384.0),
        (1024**5, 1_048_576.0),
    ],
)
def test_byte_conversion(value, expected):
    """Convert valid byte counts to GiB."""

    result = bytes_to_gib(value)

    assert result == expected
    assert isinstance(result, float)


@pytest.mark.parametrize(
    "value",
    [
        0,
        1,
        4096,
        1024**2,
        1024**3,
        1024**4,
        1024**5,
        2**63 - 1,
    ],
)
def test_validate_non_negative_bytes(value):
    """Accept non-negative integer byte counts."""

    assert validate_bytes(value, "Disk capacity") is None


@pytest.mark.parametrize(
    "value",
    [
        True,
        False,
        None,
        "1024",
        "",
        1.0,
        10.5,
        float("nan"),
        float("inf"),
        float("-inf"),
        [],
        {},
        (),
        set(),
        b"1024",
        1 + 2j,
    ],
)
def test_invalid_byte_types(value):
    """Reject values that are not valid integer byte counts."""

    with pytest.raises(TypeError, match="must be an integer"):
        validate_bytes(value, "Disk capacity")


@pytest.mark.parametrize(
    "value",
    [
        -1,
        -1024,
        -(1024**2),
        -(1024**3),
        -(1024**4),
        -(2**63),
    ],
)
def test_negative_byte_counts(value):
    """Reject negative byte counts."""

    with pytest.raises(ValueError, match="cannot be negative"):
        validate_bytes(value, "Disk capacity")


@pytest.mark.parametrize(
    "value",
    [
        True,
        False,
        None,
        "1024",
        1024.0,
        [],
        {},
    ],
)
def test_conversion_rejects_invalid_types(value):
    """Ensure conversion validates input types."""

    with pytest.raises(TypeError):
        bytes_to_gib(value)


@pytest.mark.parametrize(
    "value",
    [
        -1,
        -4096,
        -(1024**3),
    ],
)
def test_conversion_rejects_negative_values(value):
    """Ensure conversion rejects negative values."""

    with pytest.raises(ValueError):
        bytes_to_gib(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1, 0.0000000009313225746154785),
        (4096, 0.000003814697265625),
        (52_568_743_936, 48.958457946777344),
        (36_896_923_648, 34.362937927246094),
        (12_968_226_816, 12.07760238647461),
    ],
)
def test_conversion_precision(value, expected):
    """Preserve precision without display rounding."""

    assert bytes_to_gib(value) == pytest.approx(
        expected,
        rel=1e-14,
        abs=0.0,
    )


@pytest.mark.parametrize(
    "name",
    [
        "Total memory",
        "Available memory",
        "Total swap",
        "Disk capacity",
        "Available disk space",
    ],
)
def test_type_error_contains_metric_name(name):
    """Include the supplied metric name in type errors."""

    with pytest.raises(TypeError) as error:
        validate_bytes("invalid", name)

    assert str(error.value) == f"{name} must be an integer"


@pytest.mark.parametrize(
    "name",
    [
        "Total memory",
        "Available memory",
        "Total swap",
        "Disk capacity",
        "Available disk space",
    ],
)
def test_value_error_contains_metric_name(name):
    """Include the supplied metric name in value errors."""

    with pytest.raises(ValueError) as error:
        validate_bytes(-1, name)

    assert str(error.value) == f"{name} cannot be negative"


def test_legacy_conversion_import():
    """Preserve the previous memory module conversion API."""

    assert memory.bytes_to_gib is bytes_to_gib


def test_legacy_conversion_constant():
    """Preserve the previous memory module constant."""

    assert memory.BYTES_PER_GIB == BYTES_PER_GIB


@pytest.mark.parametrize(
    "value",
    [
        0,
        1,
        4096,
        1024**2,
        1024**3,
        1024**4,
    ],
)
def test_conversion_round_trip(value):
    """Recover exactly representable original byte counts."""

    converted = bytes_to_gib(value)

    assert converted * BYTES_PER_GIB == value
