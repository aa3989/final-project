
"""Integration tests for PostgreSQL schema migrations."""

from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.migrations import (
    ADVANCED_CALCULATIONS_VERSION,
    CALCULATION_REPORTS_VERSION,
    apply_migrations,
)


@pytest.fixture
def legacy_database(db_session):
    """Create an isolated schema representing the old database."""

    engine = db_session.get_bind()
    schema = f"migration_test_{uuid4().hex}"

    with engine.connect() as connection:
        transaction = connection.begin()

        try:
            # Isolate migration tests from the application tables.
            connection.execute(
                text(f'CREATE SCHEMA "{schema}"')
            )

            connection.execute(
                text(f'SET LOCAL search_path TO "{schema}"')
            )

            # Reproduce the original four-operation constraints.
            connection.execute(text("""
                CREATE TABLE calculations (
                    id SERIAL PRIMARY KEY,
                    a DOUBLE PRECISION NOT NULL,
                    b DOUBLE PRECISION NOT NULL,
                    type VARCHAR(20) NOT NULL,
                    result DOUBLE PRECISION NOT NULL,

                    CONSTRAINT valid_calculation_type
                        CHECK (
                            type IN (
                                'Add',
                                'Sub',
                                'Multiply',
                                'Divide'
                            )
                        ),

                    CONSTRAINT no_division_by_zero
                        CHECK (type != 'Divide' OR b != 0)
                )
            """))

            # Existing calculation that must survive migration.
            connection.execute(text("""
                INSERT INTO calculations (a, b, type, result)
                VALUES (10, 5, 'Add', 15)
            """))

            yield connection

        finally:
            # Remove the disposable test schema and all its changes.
            transaction.rollback()


def test_migration_preserves_existing_data(legacy_database):
    """Verify existing calculations survive the schema upgrade."""

    apply_migrations(legacy_database)

    result = legacy_database.execute(text("""
        SELECT a, b, type, result
        FROM calculations
        WHERE id = 1
    """)).one()

    assert tuple(result) == (10, 5, "Add", 15)


@pytest.mark.parametrize(
    "operation,a,b,result",
    [
        ("Power", 2, 5, 32),
        ("Power", 2, -3, 0.125),
        ("Mod", 17, 5, 2),
        ("Mod", -17, 5, 3),
    ],
)
def test_migration_accepts_new_operations(
    legacy_database,
    operation,
    a,
    b,
    result,
):
    """Verify migrated tables accept the additional operations."""

    apply_migrations(legacy_database)

    stored_result = legacy_database.execute(
        text("""
            INSERT INTO calculations (a, b, type, result)
            VALUES (:a, :b, :type, :result)
            RETURNING result
        """),
        {
            "a": a,
            "b": b,
            "type": operation,
            "result": result,
        },
    ).scalar_one()

    assert stored_result == pytest.approx(result)


@pytest.mark.parametrize(
    "operation,b",
    [
        ("Mod", 0),
        ("Divide", 0),
        ("Unknown", 5),
    ],
)
def test_migration_rejects_invalid_operations(
    legacy_database,
    operation,
    b,
):
    """Verify both new and existing constraints remain enforced."""

    apply_migrations(legacy_database)

    with pytest.raises(IntegrityError):
        with legacy_database.begin_nested():
            legacy_database.execute(
                text("""
                    INSERT INTO calculations (a, b, type, result)
                    VALUES (10, :b, :type, 0)
                """),
                {
                    "b": b,
                    "type": operation,
                },
            )


def test_migration_is_repeatable(legacy_database):
    """Verify migrations are not applied more than once."""

    apply_migrations(legacy_database)
    apply_migrations(legacy_database)

    count = legacy_database.execute(
        text("""
            SELECT COUNT(*)
            FROM schema_migrations
            WHERE version = :version
        """),
        {"version": ADVANCED_CALCULATIONS_VERSION},
    ).scalar_one()

    assert count == 1

    calculation_count = legacy_database.execute(
        text("SELECT COUNT(*) FROM calculations")
    ).scalar_one()

    assert calculation_count == 1


def test_migration_failure_rolls_back(legacy_database):
    """Verify a failed migration does not leave partial changes."""

    with pytest.raises(IntegrityError):
        with legacy_database.begin_nested():
            # Simulate an unexpected legacy record.
            legacy_database.execute(text("""
                ALTER TABLE calculations
                DROP CONSTRAINT valid_calculation_type
            """))

            legacy_database.execute(text("""
                INSERT INTO calculations (a, b, type, result)
                VALUES (10, 5, 'Unknown', 0)
            """))

            apply_migrations(legacy_database)

    # The failed migration must not leave its tracking table.
    tracking_table = legacy_database.execute(
        text("SELECT to_regclass('schema_migrations')")
    ).scalar_one()

    assert tracking_table is None

    # The original calculation must remain intact.
    count = legacy_database.execute(
        text("SELECT COUNT(*) FROM calculations")
    ).scalar_one()

    assert count == 1


@pytest.fixture
def advanced_database(legacy_database):
    """Reproduce a database with only migration 001 applied."""

    apply_migrations(legacy_database)

    legacy_database.execute(
        text("""
            DELETE FROM schema_migrations
            WHERE version = :version
        """),
        {"version": CALCULATION_REPORTS_VERSION},
    )

    legacy_database.execute(text("""
        ALTER TABLE calculations
        DROP COLUMN created_at
    """))

    return legacy_database


def test_reports_migration_preserves_legacy_dates(
    legacy_database,
):
    """Legacy calculations retain unknown creation dates."""

    apply_migrations(legacy_database)

    record = legacy_database.execute(text("""
        SELECT a, b, type, result, created_at
        FROM calculations
        WHERE id = 1
    """)).one()

    assert tuple(record) == (
        10, 5, "Add", 15, None
    )


def test_reports_migration_timestamps_new_records(
    legacy_database,
):
    """New records receive a timezone-aware timestamp."""

    apply_migrations(legacy_database)

    created_at = legacy_database.execute(text("""
        INSERT INTO calculations (a, b, type, result)
        VALUES (2, 5, 'Power', 32)
        RETURNING created_at
    """)).scalar_one()

    assert created_at is not None
    assert created_at.tzinfo is not None
    assert created_at.utcoffset() is not None

    database_time = legacy_database.execute(
        text("SELECT CURRENT_TIMESTAMP")
    ).scalar_one()

    assert created_at == database_time


def test_reports_migration_preserves_timestamp_on_edit(
    legacy_database,
):
    """Editing a calculation does not reset its creation date."""

    apply_migrations(legacy_database)

    calculation_id, original_timestamp = (
        legacy_database.execute(text("""
            INSERT INTO calculations (
                a, b, type, result, created_at
            )
            VALUES (
                2, 5, 'Power', 32,
                TIMESTAMPTZ '2026-01-01 12:00:00+00'
            )
            RETURNING id, created_at
        """)).one()
    )

    updated_timestamp = legacy_database.execute(
        text("""
            UPDATE calculations
            SET a = 17,
                b = 5,
                type = 'Mod',
                result = 2
            WHERE id = :calculation_id
            RETURNING created_at
        """),
        {"calculation_id": calculation_id},
    ).scalar_one()

    assert updated_timestamp == original_timestamp


def test_reports_migration_after_advanced_calculations(
    advanced_database,
):
    """Migration 002 runs even when migration 001 exists."""

    original_applied_at = advanced_database.execute(
        text("""
            SELECT applied_at
            FROM schema_migrations
            WHERE version = :version
        """),
        {"version": ADVANCED_CALCULATIONS_VERSION},
    ).scalar_one()

    apply_migrations(advanced_database)

    versions = advanced_database.execute(text("""
        SELECT version
        FROM schema_migrations
        ORDER BY version
    """)).scalars().all()

    assert versions == [
        ADVANCED_CALCULATIONS_VERSION,
        CALCULATION_REPORTS_VERSION,
    ]

    applied_at = advanced_database.execute(
        text("""
            SELECT applied_at
            FROM schema_migrations
            WHERE version = :version
        """),
        {"version": ADVANCED_CALCULATIONS_VERSION},
    ).scalar_one()

    assert applied_at == original_applied_at

    created_at = advanced_database.execute(text("""
        SELECT created_at
        FROM calculations
        WHERE id = 1
    """)).scalar_one()

    assert created_at is None


def test_reports_migration_is_repeatable(
    legacy_database,
):
    """Repeated initialization preserves migration history."""

    apply_migrations(legacy_database)

    original_records = legacy_database.execute(text("""
        SELECT version, applied_at
        FROM schema_migrations
        ORDER BY version
    """)).all()

    apply_migrations(legacy_database)
    apply_migrations(legacy_database)

    final_records = legacy_database.execute(text("""
        SELECT version, applied_at
        FROM schema_migrations
        ORDER BY version
    """)).all()

    assert len(final_records) == 2
    assert final_records == original_records

    calculation_count = legacy_database.execute(
        text("SELECT COUNT(*) FROM calculations")
    ).scalar_one()

    assert calculation_count == 1


def test_reports_migration_failure_rolls_back(
    advanced_database,
):
    """A failed second migration preserves the first migration."""

    # Simulate an incompatible existing column.
    advanced_database.execute(text("""
        ALTER TABLE calculations
        ADD COLUMN created_at INTEGER
    """))

    with pytest.raises(DBAPIError):
        with advanced_database.begin_nested():
            apply_migrations(advanced_database)

    versions = advanced_database.execute(text("""
        SELECT version
        FROM schema_migrations
        ORDER BY version
    """)).scalars().all()

    assert versions == [
        ADVANCED_CALCULATIONS_VERSION,
    ]

    record = advanced_database.execute(text("""
        SELECT a, b, type, result
        FROM calculations
        WHERE id = 1
    """)).one()

    assert tuple(record) == (
        10, 5, "Add", 15
    )
