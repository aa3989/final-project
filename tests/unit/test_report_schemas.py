"""Unit tests for reporting schemas and filter validation."""

from datetime import date, datetime, timezone
from uuid import uuid4

import pytest

from pydantic import ValidationError

from app.models.calculation import CalculationType
from app.schemas.report import (
    ReportFilters,
    HistoryFilters,
    OperationSummary,
    ReportStatistics,
    HistoryItem,
    HistoryPage,
)


def test_default_report_filters():
    """Reporting filters are optional."""

    filters = ReportFilters()

    assert filters.operation is None
    assert filters.start_date is None
    assert filters.end_date is None


@pytest.mark.parametrize(
    "operation",
    list(CalculationType),
)
def test_valid_operation_filter(operation):
    """All six calculation types can be filtered."""

    filters = ReportFilters(
        operation=operation.value
    )

    assert filters.operation == operation


@pytest.mark.parametrize(
    "start_date,end_date",
    [
        ("2026-12-01", "2026-12-08"),
        ("2026-12-08", "2026-12-08"),
        ("2026-12-01", None),
        (None, "2026-12-08"),
        (None, None),
    ],
)
def test_valid_date_ranges(start_date, end_date):
    """Accept valid and open-ended date ranges."""

    filters = ReportFilters(
        start_date=start_date,
        end_date=end_date,
    )

    assert filters.start_date == (
        date.fromisoformat(start_date)
        if start_date else None
    )

    assert filters.end_date == (
        date.fromisoformat(end_date)
        if end_date else None
    )


def test_invalid_date_range():
    """Reject a start date after the end date."""

    with pytest.raises(
        ValidationError,
        match="Start date cannot be after end date",
    ):
        ReportFilters(
            start_date="2026-12-08",
            end_date="2026-12-01",
        )


@pytest.mark.parametrize(
    "payload",
    [
        {"operation": "Unknown"},
        {"operation": "power"},
        {"start_date": "invalid"},
        {"end_date": "2026-02-30"},
        {"user_id": str(uuid4())},
    ],
)
def test_invalid_report_filters(payload):
    """Reject unsupported or unexpected filters."""

    with pytest.raises(ValidationError):
        ReportFilters(**payload)


def test_default_history_pagination():
    """Verify default pagination settings."""

    filters = HistoryFilters()

    assert filters.page == 1
    assert filters.page_size == 10


@pytest.mark.parametrize(
    "page,page_size",
    [
        (1, 1),
        (2, 10),
        (5, 25),
        (1, 100),
        (1_000_000, 100),
    ],
)
def test_valid_history_pagination(page, page_size):
    """Accept supported pagination values."""

    filters = HistoryFilters(
        page=page,
        page_size=page_size,
    )

    assert filters.page == page
    assert filters.page_size == page_size


@pytest.mark.parametrize(
    "payload",
    [
        {"page": 0},
        {"page": -1},
        {"page": 1_000_001},
        {"page_size": 0},
        {"page_size": -1},
        {"page_size": 101},
        {"page": "invalid"},
        {"page_size": "invalid"},
    ],
)
def test_invalid_history_pagination(payload):
    """Reject invalid pagination values."""

    with pytest.raises(ValidationError):
        HistoryFilters(**payload)


def test_history_filters_inherit_date_validation():
    """History filters also reject reversed dates."""

    with pytest.raises(
        ValidationError,
        match="Start date cannot be after end date",
    ):
        HistoryFilters(
            start_date="2026-12-08",
            end_date="2026-12-01",
        )


def test_operation_summary():
    """Verify operation distribution fields."""

    summary = OperationSummary(
        type=CalculationType.POWER,
        count=2,
        percentage=50,
    )

    assert summary.type == CalculationType.POWER
    assert summary.count == 2
    assert summary.percentage == 50.0


@pytest.mark.parametrize(
    "count,percentage",
    [
        (-1, 10),
        (1, -1),
        (1, 101),
        (1, float("nan")),
        (1, float("inf")),
    ],
)
def test_invalid_operation_summary(count, percentage):
    """Reject invalid operation statistics."""

    with pytest.raises(ValidationError):
        OperationSummary(
            type=CalculationType.ADD,
            count=count,
            percentage=percentage,
        )


def test_empty_report_statistics():
    """Represent an empty report without misleading values."""

    statistics = ReportStatistics(
        total_calculations=0,
        operation_distribution=[
            OperationSummary(
                type=operation,
                count=0,
                percentage=0,
            )
            for operation in CalculationType
        ],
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
    "field",
    [
        "average_result",
        "minimum_result",
        "maximum_result",
    ],
)
@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_nonfinite_report_statistics(field, value):
    """Prevent nonfinite statistics from reaching JSON."""

    payload = {
        "total_calculations": 1,
        "operation_distribution": [],
        field: value,
    }

    with pytest.raises(ValidationError):
        ReportStatistics(**payload)


@pytest.mark.parametrize(
    "created_at",
    [
        None,
        datetime(
            2026, 12, 8, 12, 0,
            tzinfo=timezone.utc,
        ),
    ],
)
def test_history_item(created_at):
    """Support both legacy and timestamped records."""

    item = HistoryItem(
        id=1,
        user_id=uuid4(),
        a=2,
        b=5,
        type=CalculationType.POWER,
        result=32,
        created_at=created_at,
    )

    assert item.created_at == created_at
    assert item.result == 32
    assert item.type == CalculationType.POWER


def test_empty_history_page():
    """Represent history with no matching records."""

    history = HistoryPage(
        items=[],
        total=0,
        page=1,
        page_size=10,
        total_pages=0,
    )

    assert history.items == []
    assert history.total == 0
    assert history.total_pages == 0
