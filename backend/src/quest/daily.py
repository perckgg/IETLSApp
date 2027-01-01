"""Hand out, advance and close daily quests (FR-02, FR-04, FR-12, FR-13).

Every function here runs inside a transaction owned by the caller, and starts by locking the
learner's `learner_states` row. The API and the scheduler therefore never act on the same
learner at the same time, and both follow the same rules (02_system_architecture.md, 4.2).

`now` is always passed in, so tests can use a fake clock.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from enum import StrEnum
from typing import Any
from uuid import UUID

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from quest import calendar, core
from quest.enums import AssignmentStatus, PackStatus, Skill, Slot
from quest.events import EventType, record_event
from quest.models import DailyAssignment, LearnerState, Pack, SkillResult, User, WordCard
from quest.store import get_or_create_assignment, lock_learner_state

type Step = dict[str, Any]


class NotOnboardedError(Exception):
    """API: 409 ONBOARDING_REQUIRED."""


class QuestNotFoundError(Exception):
    """The quest does not exist or belongs to someone else. API: 404 NOT_FOUND."""


class DayClosedError(Exception):
    """API: 409 DAY_CLOSED."""


class StepOutOfOrderError(Exception):
    """API: 409 STEP_OUT_OF_ORDER."""


class Creator(StrEnum):
    API = "api"
    SCHEDULER = "scheduler"


class DayOutcome(StrEnum):
    DONE = "done"
    MISSED = "missed"
    NOT_ASSIGNED = "not_assigned"
    PAUSED = "paused"
    REGISTRATION_DAY = "registration_day"


@dataclass(frozen=True)
class QuestPlan:
    """What the quest of `local_date` must contain. The step builder turns it into steps."""

    local_date: date
    tz: str
    slot: Slot
    pack_id: str | None  # empty for comeback and review-only days
    cycle_pos: int | None
    skill: Slot | None  # bài bổ sung: Listening hay Speaking (D-23)


type StepBuilder = Callable[[Session, UUID, QuestPlan], list[Step]]


@dataclass(frozen=True)
class _Learner:
    """Settings of a learner who finished onboarding."""

    user_id: UUID
    tz: str
    send_time: time
    registered_on: date
    paused_from: date | None
    paused_until: date | None

    def paused_on(self, day: date) -> bool:
        return calendar.is_paused(day, self.paused_from, self.paused_until)


def open_quest(
    session: Session, user_id: UUID, now: datetime, build_steps: StepBuilder
) -> DailyAssignment | None:
    """The quest to show now, created if needed. None while the learner is paused."""
    learner, state = _lock(session, user_id)
    _close_due_days(session, learner, state, now)
    quest = _unclosed_quest(session, learner, state)
    day = quest.local_date if quest else _next_day(learner, state, now)
    if learner.paused_on(day):
        return None
    if quest is None:
        quest = _create(session, learner, state, day, now, build_steps, Creator.API)
    if quest.started_at is None:
        quest.started_at = now
        record_event(session, user_id, EventType.QUEST_STARTED, now, assignment_id=quest.id)
    return quest


def run_schedule(
    session: Session, user_id: UUID, now: datetime, build_steps: StepBuilder
) -> DailyAssignment | None:
    """Scheduler work for one learner: close due days, then hand out today's quest if it is time.

    Returns the quest only when this call created it.
    """
    learner, state = _lock(session, user_id)
    _close_due_days(session, learner, state, now)
    if _unclosed_quest(session, learner, state) is not None:
        return None
    day = _next_day(learner, state, now)
    if day != calendar.local_date(now, learner.tz) or learner.paused_on(day):
        return None
    if not calendar.may_assign_on_schedule(now, learner.send_time, learner.tz):
        return None
    return _create(session, learner, state, day, now, build_steps, Creator.SCHEDULER)


def advance_step(
    session: Session, user_id: UUID, assignment_id: UUID, step_index: int, now: datetime
) -> DailyAssignment:
    """Count a step as submitted. The last one completes the quest in the same transaction.

    Passing or failing plays no part here (FR-07). The caller stores the attempt and its
    `step_submitted` event in this same transaction.
    """
    state = lock_learner_state(session, user_id)
    quest = session.execute(
        select(DailyAssignment)
        .where(DailyAssignment.id == assignment_id, DailyAssignment.user_id == user_id)
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if quest is None:
        raise QuestNotFoundError
    if state.last_closed_date is not None and quest.local_date <= state.last_closed_date:
        raise DayClosedError
    if quest.status != AssignmentStatus.OPEN or step_index != quest.step_index:
        raise StepOutOfOrderError
    quest.step_index += 1
    if quest.step_index == len(quest.steps_json):
        _complete(session, state, quest, now)
    return quest


def _complete(session: Session, state: LearnerState, quest: DailyAssignment, now: datetime) -> None:
    quest.status = AssignmentStatus.DONE
    quest.done_at = now
    before = _to_core(state)
    after = core.complete(before, quest.slot)
    _save(state, after)
    record_event(
        session,
        quest.user_id,
        EventType.QUEST_COMPLETED,
        now,
        assignment_id=quest.id,
        local_date=quest.local_date,
        slot=quest.slot,
    )
    if after.pack_index > before.pack_index:
        pack_count = len(_approved_packs(session))
        if after.pack_index >= pack_count:
            record_event(
                session, quest.user_id, EventType.PACKS_EXHAUSTED, now, pack_count=pack_count
            )


def _lock(session: Session, user_id: UUID) -> tuple[_Learner, LearnerState]:
    user = session.get_one(User, user_id)
    if user.registered_on is None:
        raise NotOnboardedError
    state = lock_learner_state(session, user_id)
    session.refresh(user)  # đọc lại sau khi có khóa
    if user.registered_on is None or user.tz is None or user.send_time is None:
        raise NotOnboardedError
    learner = _Learner(
        user_id=user_id,
        tz=user.tz,
        send_time=user.send_time,
        registered_on=user.registered_on,
        paused_from=user.paused_from,
        paused_until=user.paused_until,
    )
    return learner, state


def _first_unclosed_day(learner: _Learner, state: LearnerState) -> date:
    if state.last_closed_date is None:
        return learner.registered_on
    return state.last_closed_date + timedelta(days=1)


def _next_day(learner: _Learner, state: LearnerState, now: datetime) -> date:
    """Today, but never a day that is already closed, which can happen after moving west."""
    return max(calendar.local_date(now, learner.tz), _first_unclosed_day(learner, state))


def _unclosed_quest(
    session: Session, learner: _Learner, state: LearnerState
) -> DailyAssignment | None:
    """After closing due days there is at most one: today's, or yesterday's until 00:30."""
    return session.scalars(
        select(DailyAssignment)
        .where(
            DailyAssignment.user_id == learner.user_id,
            DailyAssignment.local_date >= _first_unclosed_day(learner, state),
        )
        .order_by(DailyAssignment.local_date)
        .limit(1)
        .execution_options(populate_existing=True)
    ).one_or_none()


def _close_due_days(
    session: Session, learner: _Learner, state: LearnerState, now: datetime
) -> None:
    """Close every day that is over, one by one and in order.

    A day with a quest closes at the quest's own closing time. A day without one, or a paused
    day, has nothing left to finish, so it closes as soon as the next day starts.
    """
    today = calendar.local_date(now, learner.tz)
    day = _first_unclosed_day(learner, state)
    quests = {
        quest.local_date: quest
        for quest in session.scalars(
            select(DailyAssignment)
            .where(DailyAssignment.user_id == learner.user_id, DailyAssignment.local_date >= day)
            .execution_options(populate_existing=True)
        )
    }
    while True:
        quest = quests.get(day)
        if quest is None or learner.paused_on(day):
            over = day < today
        else:
            over = now >= quest.closes_at
        if not over:
            return
        _close(session, learner, state, day, quest, now)
        day += timedelta(days=1)


def _close(
    session: Session,
    learner: _Learner,
    state: LearnerState,
    day: date,
    quest: DailyAssignment | None,
    now: datetime,
) -> None:
    outcome = _outcome(learner, day, quest)
    missed = outcome is DayOutcome.MISSED
    if missed and quest is not None:
        quest.status = AssignmentStatus.MISSED
    before = _to_core(state)
    next_is_monday = (day + timedelta(days=1)).weekday() == 0
    after = core.close_day(before, missed, next_is_monday)
    _save(state, after)
    state.last_closed_date = day
    record_event(
        session,
        learner.user_id,
        EventType.DAY_CLOSED,
        now,
        local_date=day,
        outcome=outcome,
        reserve_used=missed and before.reserve_left > 0,
        streak=after.streak,
    )


def _outcome(learner: _Learner, day: date, quest: DailyAssignment | None) -> DayOutcome:
    if quest is not None and quest.status == AssignmentStatus.DONE:
        return DayOutcome.DONE
    if day == learner.registered_on:
        return DayOutcome.REGISTRATION_DAY
    if learner.paused_on(day):
        return DayOutcome.PAUSED
    return DayOutcome.NOT_ASSIGNED if quest is None else DayOutcome.MISSED


def _create(
    session: Session,
    learner: _Learner,
    state: LearnerState,
    day: date,
    now: datetime,
    build_steps: StepBuilder,
    creator: Creator,
) -> DailyAssignment:
    plan = _plan(session, learner, day, _to_core(state))
    steps = build_steps(session, learner.user_id, plan)
    if not steps:
        raise ValueError(f"no steps for a {plan.slot} quest (D-12)")
    quest, created = get_or_create_assignment(
        session,
        user_id=learner.user_id,
        local_date=day,
        slot=plan.slot,
        pack_id=plan.pack_id,
        steps=steps,
        closes_at=calendar.closing_time(day, learner.tz),
    )
    if created:
        record_event(
            session,
            learner.user_id,
            EventType.ASSIGNMENT_CREATED,
            now,
            assignment_id=quest.id,
            local_date=day,
            slot=plan.slot,
            by=creator,
        )
    return quest


def _plan(session: Session, learner: _Learner, day: date, state: core.State) -> QuestPlan:
    user_id = learner.user_id
    packs = _approved_packs(session)
    has_cards = bool(session.scalar(select(exists().where(WordCard.user_id == user_id))))
    slot = core.choose_slot(state, len(packs), has_cards)
    if slot in (Slot.COMEBACK, Slot.REVIEW):
        return QuestPlan(day, learner.tz, slot, pack_id=None, cycle_pos=None, skill=None)
    skill = core.pick_extra(_skill_results(session, user_id)) if slot is Slot.EXTRA else None
    return QuestPlan(day, learner.tz, slot, packs[state.pack_index], state.cycle_pos, skill)


def _approved_packs(session: Session) -> list[str]:
    return list(
        session.scalars(
            select(Pack.id).where(Pack.status == PackStatus.APPROVED).order_by(Pack.order)
        )
    )


def _skill_results(session: Session, user_id: UUID) -> dict[Slot, tuple[int, int]]:
    rows = session.scalars(
        select(SkillResult).where(
            SkillResult.user_id == user_id,
            SkillResult.skill.in_([Skill.LISTENING, Skill.SPEAKING]),
        )
    )
    return {Slot(row.skill.value): (row.correct, row.total) for row in rows}


def _to_core(state: LearnerState) -> core.State:
    return core.State(
        pack_index=state.pack_index,
        cycle_pos=state.cycle_pos,
        missed_in_a_row=state.missed_in_a_row,
        streak=state.streak,
        reserve_left=state.reserve_left,
    )


def _save(state: LearnerState, new: core.State) -> None:
    state.pack_index = new.pack_index
    state.cycle_pos = new.cycle_pos
    state.missed_in_a_row = new.missed_in_a_row
    state.streak = new.streak
    state.reserve_left = new.reserve_left
