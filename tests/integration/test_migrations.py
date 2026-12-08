
"""Integration tests for PostgreSQL schema migrations."""

from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.migrations import (
    ADVANCED_CALCULATIONS_VERSION,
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
