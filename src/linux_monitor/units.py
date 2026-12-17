"""Shared byte validation and unit conversion utilities."""

BYTES_PER_GIB = 1024**3


def validate_bytes(value: int, name: str) -> None:
    """Validate a non-negative integer byte count."""

    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")

    if value < 0:
        raise ValueError(f"{name} cannot be negative")


def bytes_to_gib(value: int) -> float:
    """Convert bytes to gibibytes without display rounding."""

    validate_bytes(value, "Memory value")

    return value / BYTES_PER_GIB
