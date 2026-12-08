# app/operations.py

"""
Module: app.operations

This module contains arithmetic functions that perform addition, subtraction,
multiplication, division, exponentiation, and modulus of two numbers.
These functions are foundational for building more complex applications,
such as calculators or financial tools.

The module supports integer and floating-point operands. Exponentiation
and modulus include finite operand validation and error handling to prevent
unsupported mathematical operations and numeric overflow.

Functions:
- add(a: Number, b: Number) -> Number:
    Returns the sum of a and b.

- subtract(a: Number, b: Number) -> Number:
    Returns the difference when b is subtracted from a.

- multiply(a: Number, b: Number) -> Number:
    Returns the product of a and b.

- divide(a: Number, b: Number) -> float:
    Returns the quotient when a is divided by b.
    Raises ValueError if b is zero.

- power(a: Number, b: Number) -> float:
    Returns the result of raising a to the power of b.
    Supports positive, negative, zero, and fractional exponents
    where mathematically valid.
    Raises ValueError for nonfinite operands, zero raised to a
    negative exponent, unsupported complex results, or numeric overflow.

- modulus(a: Number, b: Number) -> float:
    Returns the remainder when a is divided by b using Python's
    modulus convention.
    Raises ValueError if b is zero or the operands are nonfinite
    or exceed the supported numeric range.

Internal Helper:
- _finite_operands(a: Number, b: Number) -> tuple[float, float]:
    Converts operands to finite floating-point numbers.
    Raises ValueError for nonfinite operands or numeric overflow.

Type Alias:
- Number = Union[int, float]

Usage:
These functions can be imported and used in other modules or integrated
into APIs through the Calculation Factory to perform arithmetic operations
based on user input.

Examples:
    add(10, 5)       # 15
    subtract(10, 5)  # 5
    multiply(10, 5)  # 50
    divide(10, 5)    # 2.0
    power(2, 5)      # 32.0
    modulus(17, 5)   # 2.0
"""

import math  # Import math module for potential future use in advanced operations
from typing import Union  # Import Union for type hinting multiple possible types

# Define a type alias for numbers that can be either int or float
Number = Union[int, float]

def add(a: Number, b: Number) -> Number:
    """
    Add two numbers and return the result.

    Parameters:
    - a (int or float): The first number to add.
    - b (int or float): The second number to add.

    Returns:
    - int or float: The sum of a and b.

    Example:
    >>> add(2, 3)
    5
    >>> add(2.5, 3)
    5.5
    """
    # Perform addition of a and b
    result = a + b
    return result

def subtract(a: Number, b: Number) -> Number:
    """
    Subtract the second number from the first and return the result.

    Parameters:
    - a (int or float): The number from which to subtract.
    - b (int or float): The number to subtract.

    Returns:
    - int or float: The difference between a and b.

    Example:
    >>> subtract(5, 3)
    2
    >>> subtract(5.5, 2)
    3.5
    """
    # Perform subtraction of b from a
    result = a - b
    return result

def multiply(a: Number, b: Number) -> Number:
    """
    Multiply two numbers and return the product.

    Parameters:
    - a (int or float): The first number to multiply.
    - b (int or float): The second number to multiply.

    Returns:
    - int or float: The product of a and b.

    Example:
    >>> multiply(2, 3)
    6
    >>> multiply(2.5, 4)
    10.0
    """
    # Perform multiplication of a and b
    result = a * b
    return result

def divide(a: Number, b: Number) -> float:
    """
    Divide the first number by the second and return the quotient.

    Parameters:
    - a (int or float): The dividend.
    - b (int or float): The divisor.

    Returns:
    - float: The quotient of a divided by b.

    Raises:
    - ValueError: If b is zero, as division by zero is undefined.

    Example:
    >>> divide(6, 3)
    2.0
    >>> divide(5.5, 2)
    2.75
    >>> divide(5, 0)
    Traceback (most recent call last):
        ...
    ValueError: Cannot divide by zero!
    """
    # Check if the divisor is zero to prevent division by zero
    if b == 0:
        # Raise a ValueError with a descriptive message
        raise ValueError("Cannot divide by zero!")
    
    # Perform division of a by b and return the result as a float
    result = a / b
    return result

def _finite_operands(
    a: Number,
    b: Number,
) -> tuple[float, float]:
    """Convert operands to finite floating-point numbers."""

    try:
        a = float(a)
        b = float(b)
    except OverflowError as exc:
        raise ValueError(
            "Operands exceed the supported numeric range."
        ) from exc

    if not math.isfinite(a) or not math.isfinite(b):
        raise ValueError(
            "Operands must be finite numbers."
        )

    return a, b


def power(a: Number, b: Number) -> float:
    """
    Raise the first number to the power of the second.

    Parameters:
    - a: The base.
    - b: The exponent.

    Returns:
    - float: The exponentiation result.

    Raises:
    - ValueError: If the operation is undefined,
      produces a complex result, or exceeds the
      supported numeric range.

    Examples:
    >>> power(2, 5)
    32.0
    >>> power(2, -3)
    0.125
    >>> power(9, 0.5)
    3.0
    """

    a, b = _finite_operands(a, b)

    # Prevent zero raised to a negative exponent.
    if a == 0 and b < 0:
        raise ValueError(
            "Zero cannot be raised to a negative power."
        )

    # Reject unsupported complex number results.
    if a < 0 and not b.is_integer():
        raise ValueError(
            "Complex number results are not supported."
        )

    # Calculate using floating-point arithmetic.
    try:
        return math.pow(a, b)

    except OverflowError as exc:
        raise ValueError(
            "Result exceeds the supported numeric range."
        ) from exc


def modulus(a: Number, b: Number) -> float:
    """
    Calculate the remainder after division.

    Parameters:
    - a: The dividend.
    - b: The divisor.

    Returns:
    - float: The modulus result.

    Raises:
    - ValueError: If the divisor is zero or
      the operands are not finite numbers.

    Examples:
    >>> modulus(17, 5)
    2.0
    >>> modulus(5.5, 2)
    1.5
    >>> modulus(-17, 5)
    3.0
    """

    a, b = _finite_operands(a, b)

    # Prevent modulus by zero.
    if b == 0:
        raise ValueError(
            "Cannot calculate modulus by zero."
        )

    return a % b
