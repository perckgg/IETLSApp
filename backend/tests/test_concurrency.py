"""Parallel calls on a real PostgreSQL server (NFR-02)."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from threading import Barrier, Event
from uuid import UUID

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from quest.enums import AssignmentStatus, Slot
from quest.models import DailyAssignment, LearnerState
from quest.store import claim_first_reminder, get_or_create_assignment, lock_learner_state

WORKERS = 8
DAY = date(2027, 1, 4)
NOW = datetime(2027, 1, 4, 13, 0, tzinfo=UTC)
CLOSES_AT = NOW + timedelta(hours=5)

type Sessions = sessionmaker[Session]
type NewLearner = Callable[[], UUID]


def in_parallel[T](work: Callable[[int], T]) -> list[T]:
    """Run `work` in every worker at the same moment, each with its own connection."""
    barrier = Barrier(WORKERS, timeout=20)

    def run(number: int) -> T:
        barrier.wait()
        return work(number)

    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(run, range(WORKERS), timeout=40))


def make_assignment(sessions: Sessions, user_id: UUID) -> UUID:
    with sessions.begin() as session:
        assignment, _ = get_or_create_assignment(
            session,
            user_id=user_id,
            local_date=DAY,
            slot=Slot.LISTENING,
            pack_id=None,
            steps=[],
            closes_at=CLOSES_AT,
        )
        return assignment.id


@pytest.mark.req("NFR-02")
def test_parallel_requests_get_one_and_the_same_quest(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    for _ in range(10):
        user_id = new_learner()

        def open_quest(number: int, user_id: UUID = user_id) -> tuple[UUID, object, bool]:
            with sessions.begin() as session:
                assignment, created = get_or_create_assignment(
                    session,
                    user_id=user_id,
                    local_date=DAY,
                    slot=Slot.LISTENING,
                    pack_id=None,
                    steps=[{"from_worker": number}],
                    closes_at=CLOSES_AT,
                )
                return assignment.id, assignment.steps_json, created

        results = in_parallel(open_quest)
        assert len({quest_id for quest_id, _, _ in results}) == 1
        # Everyone sees the stored steps, not the steps they computed themselves.
        assert all(steps == results[0][1] for _, steps, _ in results)
        assert sum(created for _, _, created in results) == 1
        with sessions() as session:
            assert (
                session.scalar(
                    select(func.count())
                    .select_from(DailyAssignment)
                    .where(DailyAssignment.user_id == user_id)
                )
                == 1
            )


@pytest.mark.req("NFR-02")
def test_only_one_scheduler_wins_the_reminder(sessions: Sessions, new_learner: NewLearner) -> None:
    for _ in range(10):
        assignment_id = make_assignment(sessions, new_learner())

        def claim(number: int, assignment_id: UUID = assignment_id) -> bool:
            with sessions.begin() as session:
                return claim_first_reminder(session, assignment_id, NOW + timedelta(seconds=number))

        assert sum(in_parallel(claim)) == 1


def test_a_finished_quest_gets_no_reminder(sessions: Sessions, new_learner: NewLearner) -> None:
    assignment_id = make_assignment(sessions, new_learner())
    with sessions.begin() as session:
        assignment = session.get_one(DailyAssignment, assignment_id)
        assignment.status = AssignmentStatus.DONE
        assignment.done_at = NOW
    with sessions.begin() as session:
        assert not claim_first_reminder(session, assignment_id, NOW)


@pytest.mark.req("NFR-02")
def test_updates_under_the_lock_are_never_lost(sessions: Sessions, new_learner: NewLearner) -> None:
    user_id = new_learner()

    def add_one(_: int) -> None:
        for _ in range(5):
            with sessions.begin() as session:
                state = lock_learner_state(session, user_id)
                state.streak = state.streak + 1

    in_parallel(add_one)
    with sessions() as session:
        assert session.get_one(LearnerState, user_id).streak == WORKERS * 5


@pytest.mark.req("NFR-02")
def test_the_lock_waits_and_then_reads_fresh_values(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    """A row loaded before the lock must be refreshed, or the day could be closed twice."""
    user_id = new_learner()
    loaded = Event()

    def close_second() -> date | None:
        with sessions.begin() as session:
            # Keep the object alive: the session forgets rows that nobody references.
            loaded_early = session.get_one(LearnerState, user_id)
            assert loaded_early.last_closed_date is None
            loaded.set()
            lock_learner_state(session, user_id)
            return loaded_early.last_closed_date

    with ThreadPoolExecutor(1) as pool:
        with sessions.begin() as session:
            lock_learner_state(session, user_id).last_closed_date = DAY
            session.flush()
            second = pool.submit(close_second)
            assert loaded.wait(20)
            with pytest.raises(TimeoutError):
                second.result(timeout=0.5)  # still waiting for our lock
        assert second.result(timeout=20) == DAY
