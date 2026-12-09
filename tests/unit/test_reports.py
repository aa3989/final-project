
"""Unit tests for calculation reporting services."""

from datetime import datetime, timezone
from decimal import Decimal
from sys import float_info
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from sqlalchemy import select
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Session

from app.models.calculation import (
    Calculation,
    CalculationType,
)
from app.schemas.report import (
    ReportFilters,
    HistoryFilters,
    ReportStatistics,
    HistoryPage,
)
from app.services.reports import (
    build_report_conditions,
    get_report_statistics,
    get_calculation_history,
)


@pytest.fixture
def mock_db():
    """Provide a mocked SQLAlchemy database session."""

    return MagicMock(spec=Session)


@pytest.fixture
def user_id():
    """Provide a unique calculation owner."""

    return uuid4()


# ==========================================
# Report filter construction
# ==========================================


@pytest.mark.parametrize(
    "payload,expected_conditions",
    [
        ({}, 1),
        ({"operation": "Power"}, 2),
        ({"start_date": "2026-12-01"}, 2),
        ({"end_date": "2026-12-08"}, 2),
        (
            {
                "operation": "Mod",
                "start_date": "2026-12-01",
                "end_date": "2026-12-08",
            },
            4,
        ),
    ],
)
def test_build_report_conditions(
    user_id,
    payload,
    expected_conditions,
):
    """Verify ownership and optional filter conditions."""

    filters = ReportFilters(**payload)

    conditions = build_report_conditions(
        user_id,
        filters,
    )

    assert len(conditions) == expected_conditions

    statement = select(Calculation).where(
        *conditions
    )

    compiled = statement.compile(
        dialect=postgresql.dialect()
    )

    sql = str(compiled)
    values = list(compiled.params.values())

    # Ownership must always be enforced.
    assert "calculations.user_id =" in sql
    assert user_id in values

    if filters.operation is not None:
        assert "calculations.type =" in sql
        assert filters.operation.value in values

    if filters.start_date is not None:
        expected_start = datetime(
            2026, 12, 1, 0, 0, 0,
            tzinfo=timezone.utc,
        )

        assert "calculations.created_at >=" in sql
        assert expected_start in values

    if filters.end_date is not None:
        expected_end = datetime(
            2026, 12, 8, 23, 59, 59, 999999,
            tzinfo=timezone.utc,
        )

        assert "calculations.created_at <=" in sql
        assert expected_end in values


# ==========================================
# Statistics aggregation
# ==========================================


def test_statistics_response_mapping(
    mock_db,
    user_id,
):
    """Map aggregate query results into report statistics."""

    mock_db.execute.return_value.one.return_value = (
        6,
        Decimal("17.666666666666667"),
        2.0,
        50.0,
        1, 1, 1, 1, 1, 1,
    )

    statistics = get_report_statistics(
        mock_db,
        user_id,
        ReportFilters(),
    )

    assert isinstance(statistics, ReportStatistics)

    assert statistics.total_calculations == 6

    assert statistics.average_result == pytest.approx(
        106 / 6
    )

    assert statistics.minimum_result == 2
    assert statistics.maximum_result == 50

    assert len(statistics.operation_distribution) == 6

    assert [
        item.type
        for item in statistics.operation_distribution
    ] == list(CalculationType)

    assert all(
        item.count == 1
        for item in statistics.operation_distribution
    )

    assert all(
        item.percentage == pytest.approx(100 / 6)
        for item in statistics.operation_distribution
    )

    # Statistics should require only one database query.
    mock_db.execute.assert_called_once()

    statement = mock_db.execute.call_args.args[0]

    compiled = statement.compile(
        dialect=postgresql.dialect()
    )

    sql = str(compiled).upper()

    assert "COUNT(" in sql
    assert "AVG(" in sql
    assert "CAST(" in sql
    assert "NUMERIC" in sql
    assert "MIN(" in sql
    assert "MAX(" in sql

    assert sql.count("FILTER (WHERE") == 6

    assert user_id in compiled.params.values()


def test_statistics_empty_response(
    mock_db,
    user_id,
):
    """Handle aggregate results for an empty dataset."""

    mock_db.execute.return_value.one.return_value = (
        0,
        None,
        None,
        None,
        0, 0, 0, 0, 0, 0,
    )

    statistics = get_report_statistics(
        mock_db,
        user_id,
        ReportFilters(),
    )

    assert statistics.total_calculations == 0

    assert statistics.average_result is None
    assert statistics.minimum_result is None
    assert statistics.maximum_result is None

    assert len(statistics.operation_distribution) == 6

    assert all(
        item.count == 0
        and item.percentage == 0
        for item in statistics.operation_distribution
    )


@pytest.mark.parametrize(
    "average,minimum,maximum,expected",
    [
        (
            Decimal("1.79769313486232E+308"),
            float_info.max,
            float_info.max,
            float_info.max,
        ),
        (
            Decimal("-1.79769313486232E+308"),
            -float_info.max,
            -float_info.max,
            -float_info.max,
        ),
    ],
)
def test_statistics_average_float_boundaries(
    mock_db,
    user_id,
    average,
    minimum,
    maximum,
    expected,
):
    """Keep converted averages within observed result bounds."""

    mock_db.execute.return_value.one.return_value = (
        2,
        average,
        minimum,
        maximum,
        2, 0, 0, 0, 0, 0,
    )

    statistics = get_report_statistics(
        mock_db,
        user_id,
        ReportFilters(operation="Add"),
    )

    assert statistics.average_result == expected

    assert (
        statistics.minimum_result
        <= statistics.average_result
        <= statistics.maximum_result
    )

    assert statistics.operation_distribution[0].count == 2

    assert (
        statistics.operation_distribution[0].percentage
        == 100
    )


# ==========================================
# History response and pagination
# ==========================================


@pytest.mark.parametrize(
    "total,page,page_size,item_count,expected_pages",
    [
        (7, 1, 3, 3, 3),
        (7, 2, 3, 3, 3),
        (7, 3, 3, 1, 3),
        (7, 4, 3, 0, 3),
        (0, 1, 10, 0, 0),
    ],
)
def test_history_pagination_metadata(
    mock_db,
    user_id,
    total,
    page,
    page_size,
    item_count,
    expected_pages,
):
    """Verify pagination metadata and database query limits."""

    offset = (page - 1) * page_size

    records = [
        SimpleNamespace(
            id=total - offset - index,
            user_id=user_id,
            a=2.0,
            b=5.0,
            type="Power",
            result=32.0,
            created_at=datetime(
                2026, 12, 8, 12, 0,
                tzinfo=timezone.utc,
            ),
        )
        for index in range(item_count)
    ]

    count_result = MagicMock()
    count_result.scalar_one.return_value = total

    history_result = MagicMock()

    history_result.scalars.return_value.all.return_value = (
        records
    )

    mock_db.execute.side_effect = [
        count_result,
        history_result,
    ]

    history = get_calculation_history(
        mock_db,
        user_id,
        HistoryFilters(
            page=page,
            page_size=page_size,
        ),
    )

    assert isinstance(history, HistoryPage)

    assert history.total == total
    assert history.page == page
    assert history.page_size == page_size
    assert history.total_pages == expected_pages

    assert len(history.items) == item_count

    assert [
        item.id for item in history.items
    ] == [
        record.id for record in records
    ]

    assert all(
        item.user_id == user_id
        for item in history.items
    )

    assert all(
        item.result == 32
        for item in history.items
    )

    # One count query and one paginated retrieval query.
    assert mock_db.execute.call_count == 2

    count_statement = (
        mock_db.execute.call_args_list[0].args[0]
    )

    history_statement = (
        mock_db.execute.call_args_list[1].args[0]
    )

    count_sql = str(
        count_statement.compile(
            dialect=postgresql.dialect()
        )
    ).upper()

    assert "COUNT(" in count_sql

    compiled = history_statement.compile(
        dialect=postgresql.dialect()
    )

    history_sql = str(compiled).upper()

    assert "LIMIT" in history_sql
    assert "OFFSET" in history_sql

    assert "CREATED_AT DESC NULLS LAST" in history_sql
    assert "ID DESC" in history_sql

    assert user_id in compiled.params.values()
    assert offset in compiled.params.values()
    assert page_size in compiled.params.values()


def test_history_legacy_timestamp_mapping(
    mock_db,
    user_id,
):
    """Preserve unknown creation timestamps in responses."""

    record = SimpleNamespace(
        id=1,
        user_id=user_id,
        a=17.0,
        b=5.0,
        type="Mod",
        result=2.0,
        created_at=None,
    )

    count_result = MagicMock()
    count_result.scalar_one.return_value = 1

    history_result = MagicMock()

    history_result.scalars.return_value.all.return_value = [
        record
    ]

    mock_db.execute.side_effect = [
        count_result,
        history_result,
    ]

    history = get_calculation_history(
        mock_db,
        user_id,
        HistoryFilters(),
    )

    assert history.total == 1
    assert history.total_pages == 1

    assert history.items[0].created_at is None
    assert history.items[0].type == CalculationType.MODULUS
    assert history.items[0].result == 2

    serialized = history.model_dump(mode="json")

    assert serialized["items"][0]["created_at"] is None
