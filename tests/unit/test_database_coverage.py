"""Unit tests for database session and initialization helpers."""
import runpy
import importlib
from pathlib import Path
from unittest.mock import MagicMock, patch

from app import database
from app import database_init


def test_get_db_yields_and_closes_session():
    """Verify get_db provides a session and closes it afterward."""

    mock_session = MagicMock()

    with patch.object(
        database,
        "SessionLocal",
        return_value=mock_session
    ):
        db_generator = database.get_db()

        # Get the database session
        session = next(db_generator)

        assert session is mock_session

        # Complete the generator to trigger cleanup
        try:
            next(db_generator)
        except StopIteration:
            pass
        else:
            raise AssertionError("Expected generator to finish")

        mock_session.close.assert_called_once()


def test_init_db_creates_tables():
    """Verify initialization creates tables and applies migrations."""

    with (
        patch.object(database_init.engine, "begin") as mock_begin,
        patch.object(
            database_init.Base.metadata, "create_all"
        ) as mock_create_all,
        patch.object(
            database_init, "apply_migrations"
        ) as mock_migrations,
    ):
        connection = mock_begin.return_value.__enter__.return_value

        database_init.init_db()

        mock_begin.assert_called_once_with()
        connection.execute.assert_called_once()
        mock_create_all.assert_called_once_with(bind=connection)
        mock_migrations.assert_called_once_with(connection)

def test_drop_db_removes_tables():
    """Verify drop_db calls SQLAlchemy's drop_all."""

    with patch.object(
        database_init.Base.metadata,
        "drop_all"
    ) as mock_drop_all:

        database_init.drop_db()

        mock_drop_all.assert_called_once_with(
            bind=database_init.engine
        )





def test_database_init_module_entrypoint():
    """Cover database initialization when run as __main__."""

    module_path = Path(database_init.__file__)

    # Retrieve the current modules to avoid stale references
    # caused by other tests reloading database modules.
    database_module = importlib.import_module("app.database")
    migrations_module = importlib.import_module("app.migrations")

    with (
        patch.object(
            database_module, "engine"
        ) as mock_engine,
        patch.object(
            database_module.Base.metadata, "create_all"
        ) as mock_create_all,
        patch.object(
            migrations_module, "apply_migrations"
        ) as mock_migrations,
    ):
        connection = (
            mock_engine.begin.return_value.__enter__.return_value
        )

        runpy.run_path(
            str(module_path),
            run_name="__main__",
        )

        # Verify transactional initialization.
        mock_engine.begin.assert_called_once_with()

        # Verify the PostgreSQL advisory lock.
        connection.execute.assert_called_once()

        lock_statement = connection.execute.call_args.args[0]

        assert str(lock_statement) == (
            "SELECT pg_advisory_xact_lock(601, 26)"
        )

        # Verify table creation and migration execution.
        mock_create_all.assert_called_once_with(
            bind=connection
        )

        mock_migrations.assert_called_once_with(
            connection
        )
