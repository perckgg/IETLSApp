from collections.abc import Callable
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from quest.enums import AiCallStatus, Slot
from quest.events import FIELDS, EventType, record_event
from quest.ledger import record_ai_usage
from quest.models import AiUsage, Event

NOW = datetime(2027, 1, 4, 13, 0, tzinfo=UTC)
QUEST = UUID("00000000-0000-0000-0000-000000000001")

type Sessions = sessionmaker[Session]
type NewLearner = Callable[[], UUID]


@pytest.mark.req("FR-19")
def test_event_is_stored_with_its_data(sessions: Sessions, new_learner: NewLearner) -> None:
    user_id = new_learner()
    with sessions.begin() as session:
        record_event(
            session,
            user_id,
            EventType.QUEST_COMPLETED,
            NOW,
            assignment_id=QUEST,
            local_date=date(2027, 1, 4),
            slot=Slot.SPEAKING,
        )
    with sessions() as session:
        event = session.scalars(select(Event).where(Event.user_id == user_id)).one()
    assert (event.type, event.at) == ("quest_completed", NOW)
    assert event.data_json == {
        "assignment_id": str(QUEST),
        "local_date": "2027-01-04",
        "slot": "speaking",
    }


@pytest.mark.req("FR-19")
def test_event_disappears_when_its_change_is_rolled_back(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    user_id = new_learner()
    with pytest.raises(RuntimeError), sessions.begin() as session:
        record_event(session, user_id, EventType.QUEST_STARTED, NOW, assignment_id=QUEST)
        session.flush()
        raise RuntimeError("the change failed")
    with sessions() as session:
        assert session.scalars(select(Event).where(Event.user_id == user_id)).all() == []


def test_every_event_type_lists_its_fields() -> None:
    assert set(FIELDS) == set(EventType)


def test_event_rejects_extra_or_missing_fields_and_naive_time(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    user_id = new_learner()
    with sessions() as session:
        with pytest.raises(ValueError, match="needs exactly"):
            record_event(
                session,
                user_id,
                EventType.QUEST_STARTED,
                NOW,
                assignment_id=QUEST,
                transcript="private words",
            )
        with pytest.raises(ValueError, match="needs exactly"):
            record_event(session, user_id, EventType.QUEST_STARTED, NOW)
        with pytest.raises(ValueError, match="time zone"):
            record_event(
                session,
                user_id,
                EventType.QUEST_STARTED,
                NOW.replace(tzinfo=None),
                assignment_id=QUEST,
            )


@pytest.mark.req("FR-19")
def test_ledger_keeps_failed_calls_and_exact_cost(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    user_id = new_learner()
    with sessions.begin() as session:
        for status, cost in [(AiCallStatus.OK, "0.002104"), (AiCallStatus.TIMEOUT, "0")]:
            record_ai_usage(
                session,
                user_id=user_id,
                attempt_id=None,
                feature="speaking",
                model="test-model",
                status=status,
                at=NOW,
                tokens_in=3680,
                tokens_out=400,
                audio_sec=90.0,
                cost_usd=Decimal(cost),
            )
    with sessions() as session:
        rows = session.scalars(select(AiUsage).where(AiUsage.user_id == user_id)).all()
    assert {(row.status, row.cost_usd) for row in rows} == {
        (AiCallStatus.OK, Decimal("0.002104")),
        (AiCallStatus.TIMEOUT, Decimal("0")),
    }
