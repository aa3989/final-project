# app/operations/factory.py

"""
Calculation Factory module.

Maps supported calculation types to their corresponding
arithmetic functions and provides a unified interface
for executing calculations.

Supported operations:
- Addition
- Subtraction
- Multiplication
- Division
- Exponentiation
- Modulus
"""

from collections.abc import Callable

from app.models.calculation import CalculationType
from app.operations import (
    add,
    subtract,
    multiply,
    divide,
    power,
    modulus,
)


class CalculationFactory:
    """Factory for selecting and executing arithmetic operations."""

    OPERATIONS: dict[CalculationType, Callable] = {
        CalculationType.ADD: add,
        CalculationType.SUBTRACT: subtract,
        CalculationType.MULTIPLY: multiply,
        CalculationType.DIVIDE: divide,
        CalculationType.POWER: power,
        CalculationType.MODULUS: modulus,
    }

    @classmethod
    def get_operation(cls, operation_type):
        """Return the function associated with a calculation type."""

        try:
            selected_type = CalculationType(operation_type)
            return cls.OPERATIONS[selected_type]

        except (ValueError, KeyError):
            raise ValueError(
                f"Unsupported calculation type: {operation_type}"
            ) from None

    @classmethod
    def calculate(cls, a, b, operation_type):
        """Select and execute the requested arithmetic operation."""

        operation = cls.get_operation(operation_type)
        return operation(a, b)
