"""Tests run on a real PostgreSQL server, in databases created for the run and then dropped.

The default address is the dev container in deploy/compose.dev.yml; set TEST_DATABASE_URL to use
another server. Without a server the tests fail. They are never skipped.
"""

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.orm import Session, sessionmaker

from quest.db import make_engine, make_session_factory
from quest.models import LearnerState, User

BACKEND = Path(__file__).resolve().parents[1]
SERVER_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://quest:quest@127.0.0.1:5432/postgres"
)


def alembic_config(database_url: str) -> Config:
    config = Config(str(BACKEND / "alembic.ini"))
    config.attributes["database_url"] = database_url
    return config


@contextmanager
def temporary_database() -> Iterator[str]:
    """An empty database of our own. The dev database is never touched."""
    name = f"quest_test_{uuid4().hex[:12]}"
    server = create_engine(
        SERVER_URL, isolation_level="AUTOCOMMIT", connect_args={"connect_timeout": 5}
    )
    with server.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    try:
        yield make_url(SERVER_URL).set(database=name).render_as_string(hide_password=False)
    finally:
        with server.connect() as connection:
            connection.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
        server.dispose()


@pytest.fixture
def empty_database_url() -> Iterator[str]:
    with temporary_database() as url:
        yield url


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    with temporary_database() as url:
        command.upgrade(alembic_config(url), "head")
        yield url


@pytest.fixture(scope="session")
def engine(database_url: str) -> Iterator[Engine]:
    engine = make_engine(database_url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def sessions(engine: Engine) -> sessionmaker[Session]:
    return make_session_factory(engine)


@pytest.fixture
def new_learner(sessions: sessionmaker[Session]) -> Callable[[], UUID]:
    """Each test makes its own learner, so tests do not need to clean up after each other."""

    def create() -> UUID:
        with sessions.begin() as session:
            user = User(display_name="Test", discord_user_id=uuid4().hex)
            session.add(user)
            session.flush()
            session.add(LearnerState(user_id=user.id))
            return user.id

    return create
