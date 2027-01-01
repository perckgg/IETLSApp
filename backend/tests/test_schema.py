from collections.abc import Callable
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from alembic import command
from sqlalchemy import Engine, func, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.schema import CreateTable

from conftest import alembic_config
from quest.db import make_engine
from quest.enums import AiCallStatus, Slot
from quest.events import EventType, record_event
from quest.ledger import record_ai_usage
from quest.models import AiUsage, Attempt, Base, DailyAssignment, Event, LearnerState, User

NOW = datetime(2027, 1, 4, 13, 0, tzinfo=UTC)


def test_migrations_build_the_schema_from_an_empty_database(empty_database_url: str) -> None:
    config = alembic_config(empty_database_url)
    command.upgrade(config, "head")
    engine = make_engine(empty_database_url)
    try:
        assert set(inspect(engine).get_table_names()) == {
            *Base.metadata.tables,
            "alembic_version",
        }
        command.check(config)  # raises when models and migrations differ
        command.downgrade(config, "base")
        assert inspect(engine).get_table_names() == ["alembic_version"]
        command.upgrade(config, "head")
    finally:
        engine.dispose()


def test_every_moment_is_stored_with_a_time_zone(engine: Engine) -> None:
    with engine.connect() as connection:
        naive = connection.execute(
            text(
                "SELECT table_name, column_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND data_type = 'timestamp without time zone'"
            )
        ).all()
    assert naive == []


def test_check_constraints_match_the_models(engine: Engine) -> None:
    """`alembic check` does not compare CHECK constraints, so compare their names here."""
    for table in Base.metadata.sorted_tables:
        stored = {c["name"] for c in inspect(engine).get_check_constraints(table.name)}

        ddl = str(CreateTable(table).compile(engine))
        for name in stored:
            assert name is not None and name in ddl
        assert len(stored) == ddl.count(" CHECK (")


@pytest.mark.parametrize(
    ("column", "value"),
    [("cycle_pos", 7), ("reserve_left", 3), ("reserve_left", -1), ("streak", -1)],
)
def test_impossible_learner_states_are_rejected(
    sessions: sessionmaker[Session], new_learner: Callable[[], UUID], column: str, value: int
) -> None:
    user_id = new_learner()
    with pytest.raises(IntegrityError), sessions.begin() as session:
        state = session.get_one(LearnerState, user_id)
        setattr(state, column, value)


def test_a_pack_cannot_be_approved_without_a_reviewer(engine: Engine) -> None:
    with pytest.raises(IntegrityError, match="ck_packs_approval"), engine.begin() as connection:
        connection.execute(
            text(
                'INSERT INTO packs (id, "order", topic, title, source_url, license, credit, status)'
                " VALUES ('p', 1, 't', 't', 'u', 'l', 'c', 'approved')"
            )
        )


def test_deleting_a_learner_removes_personal_data_and_keeps_anonymous_cost(
    sessions: sessionmaker[Session], new_learner: Callable[[], UUID]
) -> None:
    user_id = new_learner()
    with sessions.begin() as session:
        assignment = DailyAssignment(
            user_id=user_id,
            local_date=date(2027, 1, 4),
            slot=Slot.SPEAKING,
            steps_json=[],
            closes_at=NOW,
        )
        session.add(assignment)
        session.flush()
        attempt = Attempt(
            user_id=user_id,
            assignment_id=assignment.id,
            step_index=0,
            client_attempt_id=uuid4(),
            transcript="private words",
        )
        session.add(attempt)
        session.flush()
        record_event(session, user_id, EventType.PACKS_EXHAUSTED, NOW, pack_count=2)
        feature = f"delete-test-{user_id}"
        record_ai_usage(
            session,
            user_id=user_id,
            attempt_id=attempt.id,
            feature=feature,
            model="m",
            status=AiCallStatus.OK,
            at=NOW,
            cost_usd=Decimal("0.002100"),
        )
    with sessions.begin() as session:
        session.delete(session.get_one(User, user_id))
    with sessions() as session:
        for table in (LearnerState, DailyAssignment, Attempt, Event):
            left = session.scalar(
                select(func.count()).select_from(table).where(table.user_id == user_id)
            )
            assert left == 0, table.__tablename__
        usage = session.scalars(select(AiUsage).where(AiUsage.feature == feature)).one()
        assert (usage.user_id, usage.attempt_id) == (None, None)
        assert usage.cost_usd == Decimal("0.002100")
