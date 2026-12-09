
"""Versioned PostgreSQL database schema migrations."""

from sqlalchemy import text
from sqlalchemy.engine import Connection


ADVANCED_CALCULATIONS_VERSION = "001_advanced_calculations"
CALCULATION_REPORTS_VERSION = "002_calculation_reports"


def register_migration(
    connection: Connection,
    version: str,
) -> bool:
    """Register a pending migration within the transaction."""

    migration = connection.execute(
        text("""
            INSERT INTO schema_migrations (version)
            VALUES (:version)
            ON CONFLICT (version) DO NOTHING
            RETURNING version
        """),
        {"version": version},
    ).scalar_one_or_none()

    return migration is not None


def migrate_advanced_calculations(
    connection: Connection,
) -> None:
    """Enable exponentiation and modulus calculations."""

    connection.execute(text("""
        ALTER TABLE calculations
        DROP CONSTRAINT IF EXISTS valid_calculation_type,
        ADD CONSTRAINT valid_calculation_type
            CHECK (
                type IN (
                    'Add',
                    'Sub',
                    'Multiply',
                    'Divide',
                    'Power',
                    'Mod'
                )
            )
    """))

    connection.execute(text("""
        ALTER TABLE calculations
        DROP CONSTRAINT IF EXISTS no_modulus_by_zero,
        ADD CONSTRAINT no_modulus_by_zero
            CHECK (type != 'Mod' OR b != 0)
    """))


def migrate_calculation_reports(
    connection: Connection,
) -> None:
    """Add creation timestamps without inventing legacy dates."""

    # Existing calculations retain unknown creation dates.
    connection.execute(text("""
        ALTER TABLE calculations
        ADD COLUMN IF NOT EXISTS
            created_at TIMESTAMP WITH TIME ZONE
    """))

    # Only future inserts receive an automatic timestamp.
    connection.execute(text("""
        ALTER TABLE calculations
        ALTER COLUMN created_at
        SET DEFAULT CURRENT_TIMESTAMP
    """))


def apply_migrations(connection: Connection) -> None:
    """Apply pending migrations within the caller's transaction."""

    connection.execute(text("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version VARCHAR(100) PRIMARY KEY,
            applied_at TIMESTAMP WITH TIME ZONE
                NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """))

    migrations = (
        (
            ADVANCED_CALCULATIONS_VERSION,
            migrate_advanced_calculations,
        ),
        (
            CALCULATION_REPORTS_VERSION,
            migrate_calculation_reports,
        ),
    )

    for version, migrate in migrations:
        if register_migration(connection, version):
            migrate(connection)
