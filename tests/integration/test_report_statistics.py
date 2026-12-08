
"""Integration tests for calculation reporting statistics."""

import math

from datetime import datetime
from sys import float_info
from uuid import uuid4

import pytest

from sqlalchemy import null

from app.models.calculation import (
    Calculation,
    CalculationType,
)
from app.schemas.report import ReportFilters
from app.services.reports import get_report_statistics


@pytest.fixture
def report_calculations(db_session, test_user):
    """Create timestamped and legacy calculation records."""

    records = [
        (
            "Add", 10, 5, 15,
            "2026-11-30T23:59:59.999999+00:00",
        ),
        (
            "Sub", 10, 5, 5,
            "2026-12-01T00:00:00+00:00",
        ),
        (
            "Multiply", 10, 5, 50,
            "2026-12-01T12:00:00+00:00",
        ),
        (
            "Divide", 10, 5, 2,
            "2026-12-01T23:59:59.999999+00:00",
        ),
        (
            "Power", 2, 5, 32,
            "2026-12-02T00:00:00+00:00",
        ),
        (
            "Mod", 17, 5, 2,
            None,
        ),
    ]

    for operation, a, b, result, timestamp in records:
        db_session.add(
            Calculation(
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
        )

    db_session.flush()

    return test_user.id


def test_unfiltered_report_statistics(
    db_session,
    report_calculations,
):
    """Verify statistics across all six operations."""

    statistics = get_report_statistics(
        db_session,
        report_calculations,
        ReportFilters(),
    )

    assert statistics.total_calculations == 6
    assert statistics.average_result == pytest.approx(
        106 / 6
    )
    assert statistics.minimum_result == 2
    assert statistics.maximum_result == 50

    assert len(statistics.operation_distribution) == 6

    for item in statistics.operation_distribution:
        assert item.count == 1
        assert item.percentage == pytest.approx(
            100 / 6
        )

    assert sum(
        item.percentage
        for item in statistics.operation_distribution
    ) == pytest.approx(100)


@pytest.mark.parametrize(
    "operation,expected_result",
    [
        ("Add", 15),
        ("Sub", 5),
        ("Multiply", 50),
        ("Divide", 2),
        ("Power", 32),
        ("Mod", 2),
    ],
)
def test_statistics_operation_filter(
    db_session,
    report_calculations,
    operation,
    expected_result,
):
    """Verify filtering for every calculation type."""

    statistics = get_report_statistics(
        db_session,
        report_calculations,
        ReportFilters(operation=operation),
    )

    assert statistics.total_calculations == 1

    assert statistics.average_result == expected_result
    assert statistics.minimum_result == expected_result
    assert statistics.maximum_result == expected_result

    for item in statistics.operation_distribution:
        if item.type.value == operation:
            assert item.count == 1
            assert item.percentage == 100
        else:
            assert item.count == 0
            assert item.percentage == 0


@pytest.mark.parametrize(
    "start_date,end_date,expected_count",
    [
        ("2026-12-01", "2026-12-01", 3),
        ("2026-12-02", None, 1),
        (None, "2026-11-30", 1),
        (None, "2026-12-01", 4),
        ("2026-12-01", None, 4),
        (None, "9999-12-31", 5),
    ],
)
def test_statistics_date_filter(
    db_session,
    report_calculations,
    start_date,
    end_date,
    expected_count,
):
    """Verify UTC date boundaries and open-ended ranges."""

    statistics = get_report_statistics(
        db_session,
        report_calculations,
        ReportFilters(
            start_date=start_date,
            end_date=end_date,
        ),
    )

    assert (
        statistics.total_calculations
        == expected_count
    )

    assert sum(
        item.count
        for item in statistics.operation_distribution
    ) == expected_count

    # Legacy records have no known creation date.
    modulus = next(
        item
        for item in statistics.operation_distribution
        if item.type == CalculationType.MODULUS
    )

    assert modulus.count == 0


@pytest.mark.parametrize(
    "selected_date,expected_count",
    [
        ("2026-12-02", 1),
        ("2026-12-01", 0),
    ],
)
def test_combined_statistics_filters(
    db_session,
    report_calculations,
    selected_date,
    expected_count,
):
    """Verify operation and date filters work together."""

    statistics = get_report_statistics(
        db_session,
        report_calculations,
        ReportFilters(
            operation="Power",
            start_date=selected_date,
            end_date=selected_date,
        ),
    )

    assert (
        statistics.total_calculations
        == expected_count
    )

    if expected_count:
        assert statistics.average_result == 32
        assert statistics.minimum_result == 32
        assert statistics.maximum_result == 32
    else:
        assert statistics.average_result is None
        assert statistics.minimum_result is None
        assert statistics.maximum_result is None


def test_empty_user_statistics(
    db_session,
    test_user,
):
    """Verify a user with no saved calculations."""

    statistics = get_report_statistics(
        db_session,
        test_user.id,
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


def test_statistics_user_id_isolation(
    db_session,
    report_calculations,
):
    """Verify records are not returned for an unrelated ID."""

    statistics = get_report_statistics(
        db_session,
        uuid4(),
        ReportFilters(),
    )

    assert statistics.total_calculations == 0
    assert statistics.average_result is None
    assert statistics.minimum_result is None
    assert statistics.maximum_result is None

    assert all(
        item.count == 0
        for item in statistics.operation_distribution
    )


@pytest.mark.parametrize(
    "results,expected_average",
    [
        ([1e308, 1e308], 1e308),
        (
            [float_info.max, float_info.max],
            float_info.max,
        ),
        (
            [-float_info.max, float_info.max],
            0.0,
        ),
    ],
)
def test_statistics_large_finite_results(
    db_session,
    test_user,
    results,
    expected_average,
):
    """Verify averages do not overflow for finite results."""

    for result in results:
        db_session.add(
            Calculation(
                user_id=test_user.id,
                a=result,
                b=0,
                type="Add",
                result=result,
            )
        )

    db_session.flush()

    statistics = get_report_statistics(
        db_session,
        test_user.id,
        ReportFilters(),
    )

    assert statistics.total_calculations == len(results)

    assert math.isfinite(
        statistics.average_result
    )

    assert statistics.average_result == pytest.approx(
        expected_average
    )

    assert statistics.minimum_result == min(results)
    assert statistics.maximum_result == max(results)
