"""Unit tests for advanced Calculation Factory behavior."""

import pytest

from app.models.calculation import CalculationType
from app.operations import power, modulus
from app.operations.factory import CalculationFactory


# ============================================================
# FACTORY OPERATION MAPPING
# ============================================================

@pytest.mark.parametrize(
    "operation,expected_function",
    [
        ("Power", power),
        ("Mod", modulus),
        (CalculationType.POWER, power),
        (CalculationType.MODULUS, modulus),
    ],
)
def test_factory_advanced_operation_mapping(
    operation,
    expected_function,
):
    """Verify factory mappings for advanced operations."""

    selected_function = CalculationFactory.get_operation(
        operation
    )

    assert selected_function is expected_function


# ============================================================
# FACTORY EXECUTION
# ============================================================

@pytest.mark.parametrize(
    "operation,a,b,expected",
    [
        (CalculationType.POWER, 2, 5, 32),
        (CalculationType.POWER, 2, -3, 0.125),
        (CalculationType.POWER, 9, 0.5, 3),
        (CalculationType.MODULUS, 17, 5, 2),
        (CalculationType.MODULUS, -17, 5, 3),
        (CalculationType.MODULUS, 5.5, 2, 1.5),
    ],
)
def test_factory_executes_advanced_operations(
    operation,
    a,
    b,
    expected,
):
    """Verify execution using CalculationType enum members."""

    result = CalculationFactory.calculate(
        a,
        b,
        operation,
    )

    assert result == pytest.approx(expected)


# ============================================================
# FACTORY ERROR PROPAGATION
# ============================================================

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
            "Power",
            float("inf"),
            2,
            "Operands must be finite numbers",
        ),
        (
            "Mod",
            float("nan"),
            5,
            "Operands must be finite numbers",
        ),
    ],
)
def test_factory_propagates_advanced_operation_errors(
    operation,
    a,
    b,
    message,
):
    """Verify the factory preserves mathematical errors."""

    with pytest.raises(ValueError, match=message):
        CalculationFactory.calculate(a, b, operation)


# ============================================================
# FACTORY INVALID OPERATION TYPES
# ============================================================

@pytest.mark.parametrize(
    "operation",
    [
        "Unknown",
        "power",
        "mod",
        "",
        None,
    ],
)
def test_factory_rejects_unsupported_operation_types(
    operation,
):
    """Reject values outside the supported calculation enum."""

    with pytest.raises(
        ValueError,
        match="Unsupported calculation type",
    ):
        CalculationFactory.get_operation(operation)
