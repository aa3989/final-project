"""Versioned PostgreSQL database schema migrations."""

from sqlalchemy import text
from sqlalchemy.engine import Connection


ADVANCED_CALCULATIONS_VERSION = "001_advanced_calculations"


def apply_migrations(connection: Connection) -> None:
    """Apply pending migrations within the caller's transaction."""

    # Store the migrations that have already been applied.
    connection.execute(text("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version VARCHAR(100) PRIMARY KEY,
            applied_at TIMESTAMP WITH TIME ZONE
                NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """))

    # Register the migration only if it has not been applied.
    migration = connection.execute(
        text("""
            INSERT INTO schema_migrations (version)
            VALUES (:version)
            ON CONFLICT (version) DO NOTHING
            RETURNING version
        """),
        {"version": ADVANCED_CALCULATIONS_VERSION},
    ).scalar_one_or_none()

    # Skip migrations that have already been applied.
    if migration is None:
        return

    # Expand the existing calculation type constraint.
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

    # Add database-level modulus-by-zero protection.
    connection.execute(text("""
        ALTER TABLE calculations
        DROP CONSTRAINT IF EXISTS no_modulus_by_zero,
        ADD CONSTRAINT no_modulus_by_zero
            CHECK (type != 'Mod' OR b != 0)
    """))
