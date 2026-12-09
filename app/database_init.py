"""Initialize and migrate the application's PostgreSQL database."""

from sqlalchemy import text

from app.database import Base, engine
from app.migrations import apply_migrations

import app.models


def init_db():
    """Create missing tables and apply pending schema migrations."""

    with engine.begin() as connection:
        # Prevent concurrent database initialization.
        connection.execute(
            text("SELECT pg_advisory_xact_lock(601, 26)")
        )

        # Create missing tables using the current models.
        Base.metadata.create_all(bind=connection)

        # Apply pending database migrations.
        apply_migrations(connection)


def drop_db():
    """Drop registered tables for testing and development."""

    Base.metadata.drop_all(bind=engine)


if __name__ == "__main__":
    init_db()
