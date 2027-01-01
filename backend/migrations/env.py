"""Alembic entry point. The database address comes from DATABASE_URL, or from a test."""

from alembic import context

from quest.config import Settings
from quest.db import make_engine
from quest.models import Base


def run() -> None:
    url = context.config.attributes.get("database_url")
    if url is None:
        url = Settings().database_url.get_secret_value()
    engine = make_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    raise SystemExit("Offline mode is not supported: run migrations against a real database.")
run()
