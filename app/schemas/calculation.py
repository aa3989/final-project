# app/schemas/calculation.py
from uuid import UUID
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    model_validator,
)

from app.models.calculation import CalculationType
from app.operations import power, modulus

class CalculationCreate(BaseModel):
    a: FiniteFloat = Field(..., strict=True)
    b: FiniteFloat = Field(..., strict=True)
    type: CalculationType

    @model_validator(mode="after")
    def validate_division(self):
        if self.type == CalculationType.DIVIDE and self.b == 0:
            raise ValueError("Cannot divide by zero")
        return self

    @model_validator(mode="after")
    def validate_advanced_operations(self):
        """
        Validate exponentiation and modulus operations.

        Reuse the arithmetic functions to prevent invalid
        mathematical operations before database persistence.

        Raises:
            ValueError: If the operation is mathematically
            invalid or exceeds the supported numeric range.
        """

        if self.type == CalculationType.POWER:
            power(self.a, self.b)

        elif self.type == CalculationType.MODULUS:
            modulus(self.a, self.b)

        return self
        

class CalculationRead(BaseModel):
    id: int
    user_id: UUID
    a: float
    b: float
    type: CalculationType
    result: float

    model_config = ConfigDict(from_attributes=True)


