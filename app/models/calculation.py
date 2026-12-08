from enum import Enum

from enum import Enum

from sqlalchemy import (
    Column,
    Float,
    Integer,
    String,
    CheckConstraint,
    ForeignKey,
    DateTime,
    func,
)
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class CalculationType(str, Enum):
    ADD = "Add"
    SUBTRACT = "Sub"
    MULTIPLY = "Multiply"
    DIVIDE = "Divide"
    POWER = "Power"
    MODULUS = "Mod"


class Calculation(Base):
    __tablename__ = "calculations"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    a = Column(Float, nullable=False)
    b = Column(Float, nullable=False)
    type = Column(String(20), nullable=False)
    result = Column(Float, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        nullable=True,
        server_default=func.now(),
    )    

    __table_args__ = (
        CheckConstraint(
            "type IN ('Add', 'Sub', 'Multiply', 'Divide', 'Power', 'Mod')",
            name="valid_calculation_type",
        ),
        CheckConstraint(
            "type != 'Divide' OR b != 0",
            name="no_division_by_zero",
        ),
        CheckConstraint(
            "type != 'Mod' OR b != 0",
            name="no_modulus_by_zero",
        )
    )

    def __repr__(self):
        return (
            f"<Calculation(id={self.id}, "
            f"type={self.type}, result={self.result})>"
        )
