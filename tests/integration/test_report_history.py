
"""Integration tests for calculation history and pagination."""

from datetime import datetime
from uuid import uuid4

import pytest
from sqlalchemy import null

from app.models.calculation import Calculation
from app.schemas.report import HistoryFilters
from app.services.reports import get_calculation_history


@pytest.fixture
def history_calculations(db_session, test_user):
    """Create records with mixed timestamps and operations."""

    records = [
        (
            "oldest", "Add", 10, 5, 15,
            "2026-11-30T23:59:59.999999+00:00",
        ),
        (
            "newest", "Power", 2, 5, 32,
            "2026-12-02T00:00:00+00:00",
        ),
        (
            "start", "Sub", 10, 5, 5,
            "2026-12-01T00:00:00+00:00",
        ),
        (
            "tie_first", "Multiply", 10, 5, 50,
            "2026-12-01T23:59:59.999999+00:00",
        ),
        (
            "tie_second", "Divide", 10, 5, 2,
            "2026-12-01T23:59:59.999999+00:00",
        ),
        (
            "legacy_first", "Mod", 17, 5, 2,
            None,
        ),
        (
            "legacy_second", "Add", 5, 5, 10,
            None,
        ),
    ]

    ids = {}

    for name, operation, a, b, result, timestamp in records:

        calculation = Calculation(
            user_id=test_user.id,
            a=a,
            b=b,
            type=operation,
            result=result,
            created_at=(
                datetime.fromisoformat(timestamp)
                if timestamp is not None
                else null()
            ),
        )

        db_session.add(calculation)
        db_session.flush()

        ids[name] = calculation.id

    return test_user.id, ids


def expected_history_order(ids):
    """Return the expected deterministic record ordering."""

    return [
        ids["newest"],
        ids["tie_second"],
        ids["tie_first"],
        ids["start"],
        ids["oldest"],
        ids["legacy_second"],
        ids["legacy_first"],
    ]


def test_unfiltered_history(
    db_session,
    history_calculations,
):
    """Verify chronological and legacy record ordering."""

    user_id, ids = history_calculations

    history = get_calculation_history(
        db_session,
        user_id,
        HistoryFilters(),
    )

    assert history.total == 7
    assert history.page == 1
    assert history.page_size == 10
    assert history.total_pages == 1

    assert [
        item.id for item in history.items
    ] == expected_history_order(ids)

    assert all(
        item.user_id == user_id
        for item in history.items
    )

    assert history.items[0].type.value == "Power"
    assert history.items[0].result == 32

    assert history.items[0].created_at is not None
    assert history.items[-1].created_at is None
    assert history.items[-2].created_at is None


@pytest.mark.parametrize(
    "page,page_size,expected_pages",
    [
        (1, 3, 3),
        (2, 3, 3),
        (3, 3, 3),
        (4, 3, 3),
        (1, 100, 1),
    ],
)
def test_history_pagination(
    db_session,
    history_calculations,
    page,
    page_size,
    expected_pages,
):
    """Verify pagination, partial pages and out-of-range pages."""

    user_id, ids = history_calculations

    history = get_calculation_history(
        db_session,
        user_id,
        HistoryFilters(
            page=page,
            page_size=page_size,
        ),
    )

    ordered_ids = expected_history_order(ids)

    offset = (page - 1) * page_size

    expected_ids = ordered_ids[
        offset:offset + page_size
    ]

    assert history.total == 7
    assert history.page == page
    assert history.page_size == page_size
    assert history.total_pages == expected_pages

    assert [
        item.id for item in history.items
    ] == expected_ids

    assert len(history.items) <= page_size


@pytest.mark.parametrize(
    "operation,expected_count",
    [
        ("Add", 2),
        ("Sub", 1),
        ("Multiply", 1),
        ("Divide", 1),
        ("Power", 1),
        ("Mod", 1),
    ],
)
def test_history_operation_filter(
    db_session,
    history_calculations,
    operation,
    expected_count,
):
    """Verify filtering for all six calculation types."""

    user_id, _ = history_calculations

    history = get_calculation_history(
        db_session,
        user_id,
        HistoryFilters(
            operation=operation,
        ),
    )

    assert history.total == expected_count

    assert len(history.items) == expected_count

    assert all(
        item.type.value == operation
        for item in history.items
    )


@pytest.mark.parametrize(
    "start_date,end_date,expected_names",
    [
        (
            "2026-12-01",
            "2026-12-01",
            ["tie_second", "tie_first", "start"],
        ),
        (
            "2026-12-02",
            None,
            ["newest"],
        ),
        (
            None,
            "2026-11-30",
            ["oldest"],
        ),
        (
            None,
            "9999-12-31",
            [
                "newest",
                "tie_second",
                "tie_first",
                "start",
                "oldest",
            ],
        ),
    ],
)
def test_history_date_filter(
    db_session,
    history_calculations,
    start_date,
    end_date,
    expected_names,
):
    """Verify inclusive UTC boundaries and legacy exclusion."""

    user_id, ids = history_calculations

    history = get_calculation_history(
        db_session,
        user_id,
        HistoryFilters(
            start_date=start_date,
            end_date=end_date,
        ),
    )

    assert history.total == len(expected_names)

    assert [
        item.id for item in history.items
    ] == [
        ids[name] for name in expected_names
    ]

    assert all(
        item.created_at is not None
        for item in history.items
    )


@pytest.mark.parametrize(
    "selected_date,expected_count",
    [
        ("2026-12-02", 1),
        ("2026-12-01", 0),
    ],
)
def test_combined_history_filters(
    db_session,
    history_calculations,
    selected_date,
    expected_count,
):
    """Verify operation and date filters work together."""

    user_id, ids = history_calculations

    history = get_calculation_history(
        db_session,
        user_id,
        HistoryFilters(
            operation="Power",
            start_date=selected_date,
            end_date=selected_date,
        ),
    )

    assert history.total == expected_count

    assert len(history.items) == expected_count

    assert history.total_pages == expected_count

    if expected_count:
        assert history.items[0].id == ids["newest"]
        assert history.items[0].result == 32
    else:
        assert history.items == []


def test_empty_user_history(
    db_session,
    test_user,
):
    """Verify history for a user without calculations."""

    history = get_calculation_history(
        db_session,
        test_user.id,
        HistoryFilters(),
    )

    assert history.items == []
    assert history.total == 0
    assert history.total_pages == 0
    assert history.page == 1
    assert history.page_size == 10


def test_history_user_id_isolation(
    db_session,
    history_calculations,
):
    """Verify an unrelated ID cannot retrieve saved records."""

    history = get_calculation_history(
        db_session,
        uuid4(),
        HistoryFilters(),
    )

    assert history.items == []
    assert history.total == 0
    assert history.total_pages == 0
