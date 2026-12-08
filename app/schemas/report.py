"""Pydantic schemas for calculation reporting and history."""

from datetime import date, datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    model_validator,
)

from app.models.calculation import CalculationType
from app.schemas.calculation import CalculationRead


class ReportFilters(BaseModel):
    """Optional filters applied to calculation reports."""

    operation: CalculationType | None = None

    start_date: date | None = None

    end_date: date | None = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_date_range(self):
        """Ensure the start date does not follow the end date."""

        if (
            self.start_date is not None
            and self.end_date is not None
            and self.start_date > self.end_date
        ):
            raise ValueError(
                "Start date cannot be after end date."
            )

        return self


class HistoryFilters(ReportFilters):
    """Calculation history filters and pagination."""

    page: int = Field(
        default=1,
        ge=1,
        le=1_000_000,
    )

    page_size: int = Field(
        default=10,
        ge=1,
        le=100,
    )


class OperationSummary(BaseModel):
    """Statistics for an individual calculation type."""

    type: CalculationType

    count: int = Field(ge=0)

    percentage: FiniteFloat = Field(
        ge=0,
        le=100,
    )


class ReportStatistics(BaseModel):
    """Aggregated statistics for matching calculations."""

    total_calculations: int = Field(ge=0)

    average_result: FiniteFloat | None = None

    minimum_result: FiniteFloat | None = None

    maximum_result: FiniteFloat | None = None

    operation_distribution: list[OperationSummary]


class HistoryItem(CalculationRead):
    """Saved calculation with its creation timestamp."""

    created_at: datetime | None


class HistoryPage(BaseModel):
    """Paginated calculation history response."""

    items: list[HistoryItem]

    total: int = Field(ge=0)

    page: int = Field(ge=1)

    page_size: int = Field(ge=1, le=100)

    total_pages: int = Field(ge=0)
