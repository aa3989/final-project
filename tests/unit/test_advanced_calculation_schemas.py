
"""Unit tests for advanced calculation request validation."""

import pytest
from pydantic import ValidationError

from app.models.calculation import CalculationType
from app.schemas.calculation import CalculationCreate


@pytest.mark.parametrize(
    "operation,a,b",
    [
        ("Power", 2, 5),
        ("Power", 2, -3),
        ("Power", 9, 0.5),
        ("Power", -2, 3),
        ("Power", 5, 0),
        ("Power", 0, 0),
        ("Mod", 17, 5),
        ("Mod", -17, 5),
        ("Mod", 17, -5),
        ("Mod", -17, -5),
        ("Mod", 5.5, 2),
        ("Mod", 0, 5),
    ],
)
def test_valid_advanced_calculation_schema(
    operation,
    a,
    b,
):
    """Accept mathematically valid advanced calculations."""

    calculation = CalculationCreate(
        a=a,
        b=b,
        type=operation,
    )

    assert calculation.a == a
    assert calculation.b == b
    assert calculation.type == CalculationType(operation)


@pytest.mark.parametrize(
    "operation,a,b,message",
    [
        (
            "Power",
            0,
            -1,
            "Zero cannot be raised to a negative power",
        ),
        (
            "Power",
            -4,
            0.5,
            "Complex number results are not supported",
        ),
        (
            "Power",
            10,
            1000,
            "Result exceeds the supported numeric range",
        ),
        (
            "Mod",
            10,
            0,
            "Cannot calculate modulus by zero",
        ),
        (
            "Mod",
            10,
            -0.0,
            "Cannot calculate modulus by zero",
        ),
    ],
    ids=[
        "zero-negative-exponent",
        "complex-result",
        "exponentiation-overflow",
        "modulus-by-zero",
        "modulus-by-negative-zero",
    ],
)
def test_invalid_advanced_calculation_schema(
    operation,
    a,
    b,
    message,
):
    """Reject unsupported mathematical operations."""

    with pytest.raises(
        ValidationError,
        match=message,
    ):
        CalculationCreate(
            a=a,
            b=b,
            type=operation,
        )


@pytest.mark.parametrize(
    "operation,a,b",
    [
        ("Power", float("inf"), 2),
        ("Power", float("-inf"), 2),
        ("Power", 2, float("nan")),
        ("Mod", float("nan"), 5),
        ("Mod", 5, float("inf")),
        ("Mod", 5, float("-inf")),
    ],
)
def test_nonfinite_advanced_calculation_operands(
    operation,
    a,
    b,
):
    """Reject nonfinite operands."""

    with pytest.raises(ValidationError):
        CalculationCreate(
            a=a,
            b=b,
            type=operation,
        )


def test_unsupported_calculation_type():
    """Reject operation types outside the supported enum."""

    with pytest.raises(ValidationError):
        CalculationCreate(
            a=10,
            b=5,
            type="Unknown",
        )
