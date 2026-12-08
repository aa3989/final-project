"""Unit tests for Power and modulus operations."""

import pytest

from app.operations import power, modulus


# ============================================================
# EXPONENTIATION: VALID OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "a,b,expected",
    [
        (2, 5, 32),
        (3, 4, 81),
        (2, -3, 0.125),
        (9, 0.5, 3),
        (16, 0.25, 2),
        (-2, 3, -8),
        (-2, 4, 16),
        (-2, -3, -0.125),
        (5, 0, 1),
        (0, 0, 1),
        (0, 5, 0),
        (1, 1000, 1),
        (2.5, 2, 6.25),
        (0.5, 3, 0.125),
        (10, 100, 1e100),
    ],
)
def test_power_valid_operations(a, b, expected):
    """Verify valid exponentiation results."""

    result = power(a, b)

    assert isinstance(result, float)
    assert result == pytest.approx(expected)


# ============================================================
# EXPONENTIATION: INVALID OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "a,b,message",
    [
        (
            0,
            -1,
            "Zero cannot be raised to a negative power",
        ),
        (
            0,
            -0.5,
            "Zero cannot be raised to a negative power",
        ),
        (
            -4,
            0.5,
            "Complex number results are not supported",
        ),
        (
            -8,
            0.25,
            "Complex number results are not supported",
        ),
        (
            10,
            1000,
            "Result exceeds the supported numeric range",
        ),
        (
            2,
            1024,
            "Result exceeds the supported numeric range",
        ),
    ],
)
def test_power_invalid_operations(a, b, message):
    """Reject undefined or unsupported exponentiation."""

    with pytest.raises(ValueError, match=message):
        power(a, b)


# ============================================================
# MODULUS: VALID OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "a,b,expected",
    [
        (17, 5, 2),
        (10, 5, 0),
        (5, 10, 5),
        (0, 5, 0),
        (5.5, 2, 1.5),
        (7.5, 2.5, 0),
        (8.75, 2.5, 1.25),
        (-17, 5, 3),
        (17, -5, -3),
        (-17, -5, -2),
        (-5.5, 2, 0.5),
        (5.5, -2, -0.5),
        (10, 1, 0),
        (10, -1, 0),
    ],
)
def test_modulus_valid_operations(a, b, expected):
    """Verify modulus results using Python's sign convention."""

    result = modulus(a, b)

    assert isinstance(result, float)
    assert result == pytest.approx(expected)


# ============================================================
# MODULUS: INVALID OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "a,b",
    [
        (10, 0),
        (10, -0.0),
        (0, 0),
        (-10, 0),
    ],
)
def test_modulus_by_zero(a, b):
    """Reject modulus operations with a zero divisor."""

    with pytest.raises(
        ValueError,
        match="Cannot calculate modulus by zero",
    ):
        modulus(a, b)


# ============================================================
# NONFINITE OPERAND VALIDATION
# ============================================================

@pytest.mark.parametrize(
    "operation",
    [power, modulus],
    ids=["power", "modulus"],
)
@pytest.mark.parametrize(
    "a,b",
    [
        (float("nan"), 2),
        (2, float("nan")),
        (float("inf"), 2),
        (2, float("inf")),
        (float("-inf"), 2),
        (2, float("-inf")),
    ],
)
def test_advanced_operations_reject_nonfinite(
    operation,
    a,
    b,
):
    """Reject NaN and positive or negative infinity."""

    with pytest.raises(
        ValueError,
        match="Operands must be finite numbers",
    ):
        operation(a, b)


# ============================================================
# OPERAND CONVERSION OVERFLOW
# ============================================================

@pytest.mark.parametrize(
    "operation",
    [power, modulus],
    ids=["power", "modulus"],
)
@pytest.mark.parametrize(
    "a,b",
    [
        (10**400, 2),
        (2, 10**400),
        (-(10**400), 2),
        (2, -(10**400)),
    ],
)
def test_advanced_operations_reject_operand_overflow(
    operation,
    a,
    b,
):
    """Reject integers outside the floating-point range."""

    with pytest.raises(
        ValueError,
        match="Operands exceed the supported numeric range",
    ):
        operation(a, b)
