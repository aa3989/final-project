
"""Database services for calculation statistics and history."""

from datetime import datetime, time, timezone
from uuid import UUID

from sqlalchemy import Numeric, cast, func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.models.calculation import (
    Calculation,
    CalculationType,
)
from app.schemas.report import (
    ReportFilters,
    OperationSummary,
    ReportStatistics,
)


def build_report_conditions(
    user_id: UUID,
    filters: ReportFilters,
) -> list[ColumnElement[bool]]:
    """Build user-scoped conditions for calculation reports."""

    conditions = [
        Calculation.user_id == user_id,
    ]

    if filters.operation is not None:
        conditions.append(
            Calculation.type == filters.operation.value
        )

    if filters.start_date is not None:
        start_datetime = datetime.combine(
            filters.start_date,
            time.min,
            tzinfo=timezone.utc,
        )

        conditions.append(
            Calculation.created_at >= start_datetime
        )

    if filters.end_date is not None:
        end_datetime = datetime.combine(
            filters.end_date,
            time.max,
            tzinfo=timezone.utc,
        )

        conditions.append(
            Calculation.created_at <= end_datetime
        )

    return conditions


def get_report_statistics(
    db: Session,
    user_id: UUID,
    filters: ReportFilters,
) -> ReportStatistics:
    """Return statistics for the user's matching calculations."""

    conditions = build_report_conditions(
        user_id,
        filters,
    )

    # PostgreSQL NUMERIC avoids overflow when averaging
    # multiple very large floating-point results.
    statement = (
        select(
            func.count(),
            func.avg(
                cast(Calculation.result, Numeric)
            ),
            func.min(Calculation.result),
            func.max(Calculation.result),
            *[
                func.count().filter(
                    Calculation.type == operation.value
                )
                for operation in CalculationType
            ],
        )
        .select_from(Calculation)
        .where(*conditions)
    )

    row = db.execute(statement).one()

    total, average, minimum, maximum, *counts = row

    # Preserve the mathematical bounds of the mean when
    # converting PostgreSQL NUMERIC back to a Python float.
    average_result = (
        None
        if average is None
        else min(
            max(float(average), minimum),
            maximum,
        )
    )

    distribution = [
        OperationSummary(
            type=operation,
            count=count,
            percentage=(
                count / total * 100
                if total
                else 0.0
            ),
        )
        for operation, count in zip(
            CalculationType,
            counts,
            strict=True,
        )
    ]

    return ReportStatistics(
        total_calculations=total,
        average_result=average_result,
        minimum_result=minimum,
        maximum_result=maximum,
        operation_distribution=distribution,
    )
