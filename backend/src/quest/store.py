"""The three concurrency patterns of 02_system_architecture.md, section 4.4.

PostgreSQL decides who wins. Nothing here relies on memory shared between workers.
None of these functions commits: the caller owns the transaction.
"""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from quest.enums import AssignmentStatus, Slot
from quest.models import DailyAssignment, Json, LearnerState


def lock_learner_state(session: Session, user_id: UUID) -> LearnerState:
    """Lock the learner's row until the transaction ends. Call it before reading anything else.

    `populate_existing` matters: without it, a row already loaded in this session would keep the
    values read before the lock.
    """
    return session.execute(
        select(LearnerState)
        .where(LearnerState.user_id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one()


def get_or_create_assignment(
    session: Session,
    *,
    user_id: UUID,
    local_date: date,
    slot: Slot,
    pack_id: str | None,
    steps: Json,
    closes_at: datetime,
) -> tuple[DailyAssignment, bool]:
    """Return the stored quest of that day, and whether this call created it (FR-02).

    The stored row can come from another process, so never return the values passed in.
    """
    created = session.execute(
        insert(DailyAssignment)
        .values(
            user_id=user_id,
            local_date=local_date,
            slot=slot,
            pack_id=pack_id,
            steps_json=steps,
            closes_at=closes_at,
        )
        .on_conflict_do_nothing(index_elements=["user_id", "local_date"])
        .returning(DailyAssignment.id)
    ).scalar_one_or_none()
    assignment = session.execute(
        select(DailyAssignment).where(
            DailyAssignment.user_id == user_id, DailyAssignment.local_date == local_date
        )
    ).scalar_one()
    return assignment, created is not None


def claim_first_reminder(session: Session, assignment_id: UUID, now: datetime) -> bool:
    """True for exactly one caller. Commit before sending, so no transaction waits on Discord."""
    claimed = session.execute(
        update(DailyAssignment)
        .where(
            DailyAssignment.id == assignment_id,
            DailyAssignment.sent_at.is_(None),
            DailyAssignment.status == AssignmentStatus.OPEN,
        )
        .values(sent_at=now)
        .returning(DailyAssignment.id)
        .execution_options(synchronize_session=False)
    ).scalar_one_or_none()
    return claimed is not None
