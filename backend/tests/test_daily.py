"""Edge cases of 02_system_architecture.md, section 4.3, on a real database with a fake clock.

Days are local days in Vietnam. 2027-01-04 is a Monday.
"""

from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from functools import partial
from threading import Barrier
from typing import Any
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from quest.daily import (
    DayClosedError,
    NotOnboardedError,
    QuestNotFoundError,
    QuestPlan,
    Step,
    StepOutOfOrderError,
    advance_step,
    open_quest,
    run_schedule,
)
from quest.enums import AssignmentStatus, PackStatus, Skill, Slot
from quest.models import (
    DailyAssignment,
    Event,
    LearnerState,
    Pack,
    SkillResult,
    User,
    WordCard,
)
from quest.vocab import add_words, record_reviews, words_to_review

VN = "Asia/Ho_Chi_Minh"
MONDAY = date(2027, 1, 4)


def at(day: int, hour: int, minute: int = 0, tz: str = VN) -> datetime:
    """Local time on day `day`, where day 0 is Monday 2027-01-04."""
    return datetime.combine(MONDAY + timedelta(days=day), time(hour, minute), ZoneInfo(tz))


def two_steps(_: Session, __: UUID, plan: QuestPlan) -> list[Step]:
    """Stands in for the real step builder (T-07, T-08)."""
    return [{"kind": "intro"}, {"kind": str(plan.slot), "skill": plan.skill, "pack": plan.pack_id}]


@dataclass(frozen=True)
class Learner:
    sessions: sessionmaker[Session]
    id: UUID

    def open(self, now: datetime) -> DailyAssignment | None:
        with self.sessions.begin() as session:
            return open_quest(session, self.id, now, two_steps)

    def must_open(self, now: datetime) -> DailyAssignment:
        quest = self.open(now)
        assert quest is not None
        return quest

    def schedule(self, now: datetime) -> DailyAssignment | None:
        with self.sessions.begin() as session:
            return run_schedule(session, self.id, now, two_steps)

    def submit(self, quest: DailyAssignment, step: int, now: datetime) -> DailyAssignment:
        with self.sessions.begin() as session:
            return advance_step(session, self.id, quest.id, step, now)

    def finish(self, now: datetime) -> DailyAssignment:
        quest = self.must_open(now)
        for step in range(quest.step_index, 2):
            quest = self.submit(quest, step, now)
        return quest

    def learn_a_word(self, now: datetime) -> None:
        with self.sessions.begin() as session:
            session.add(WordCard(user_id=self.id, lemma="absorb", fsrs_state={}, due_at=now))

    def change(self, **fields: object) -> None:
        with self.sessions.begin() as session:
            user = session.get_one(User, self.id)
            for name, value in fields.items():
                setattr(user, name, value)

    @property
    def state(self) -> LearnerState:
        with self.sessions() as session:
            return session.get_one(LearnerState, self.id)

    def outcomes(self) -> list[tuple[int, str]]:
        """(day, outcome) of every closed day, in the order they were closed."""
        return [
            ((date.fromisoformat(data["local_date"]) - MONDAY).days, data["outcome"])
            for data in self.events("day_closed")
        ]

    def events(self, type_: str) -> list[dict[str, Any]]:
        with self.sessions() as session:
            rows = session.scalars(
                select(Event)
                .where(Event.user_id == self.id, Event.type == type_)
                .order_by(Event.id)
            )
            return [row.data_json for row in rows if isinstance(row.data_json, dict)]

    def quest_count(self) -> int:
        with self.sessions() as session:
            return (
                session.scalar(
                    select(func.count())
                    .select_from(DailyAssignment)
                    .where(DailyAssignment.user_id == self.id)
                )
                or 0
            )


@pytest.fixture(scope="module", autouse=True)
def packs(sessions: sessionmaker[Session]) -> Iterator[list[str]]:
    """Two approved packs, and a draft that must never be given out."""
    names = ["daily-draft", "daily-1", "daily-2"]
    with sessions.begin() as session:
        for order, name in enumerate(names):
            approved = name != "daily-draft"
            session.add(
                Pack(
                    id=name,
                    order=1000 + order,
                    topic="t",
                    title="t",
                    source_url="u",
                    license="l",
                    credit="c",
                    status=PackStatus.APPROVED if approved else PackStatus.DRAFT,
                    approved_by="reviewer" if approved else None,
                    approved_at=at(0, 8) if approved else None,
                )
            )
    yield names[1:]
    with sessions.begin() as session:
        session.execute(delete(DailyAssignment).where(DailyAssignment.pack_id.in_(names)))
        session.execute(delete(Pack).where(Pack.id.in_(names)))


@pytest.fixture
def learner(sessions: sessionmaker[Session], new_learner: Callable[[], UUID]) -> Learner:
    """Registered on Monday, reminded at 20:00."""
    learner = Learner(sessions, new_learner())
    learner.change(tz=VN, send_time=time(20), registered_on=MONDAY)
    return learner


# --- Giao bài


@pytest.mark.req("FR-02", "NFR-02")
def test_opening_again_returns_the_same_quest_at_the_same_step(learner: Learner) -> None:
    first = learner.must_open(at(0, 9))
    learner.submit(first, 0, at(0, 9, 5))
    again = learner.must_open(at(0, 21))
    assert (again.id, again.step_index) == (first.id, 1)
    assert again.started_at == at(0, 9)
    assert learner.quest_count() == len(learner.events("assignment_created")) == 1
    assert len(learner.events("quest_started")) == 1


@pytest.mark.req("FR-04")
def test_scheduled_quest_waits_for_the_learner_to_start(learner: Learner) -> None:
    assert learner.schedule(at(0, 19, 59)) is None
    quest = learner.schedule(at(0, 20))
    assert quest is not None
    assert (quest.slot, quest.pack_id, quest.started_at) == (Slot.LISTENING, "daily-1", None)
    assert learner.schedule(at(0, 20, 1)) is None
    assert learner.events("assignment_created")[0]["by"] == "scheduler"
    assert learner.must_open(at(0, 20, 5)).id == quest.id


def test_late_scheduler_gives_nothing_but_the_learner_still_can_open(learner: Learner) -> None:
    learner.finish(at(0, 21))
    assert learner.schedule(at(1, 23, 1)) is None
    learner.schedule(at(2, 1))
    assert learner.outcomes() == [(0, "done"), (1, "not_assigned")]
    assert learner.state.reserve_left == 2
    learner.schedule(at(2, 23, 30))
    assert learner.must_open(at(2, 23, 31)).local_date == MONDAY + timedelta(days=2)


def test_send_time_before_half_past_midnight_waits_for_the_previous_day(learner: Learner) -> None:
    learner.change(send_time=time(0, 10))
    learner.must_open(at(0, 20))
    assert learner.schedule(at(1, 0, 10)) is None
    quest = learner.schedule(at(1, 0, 30))
    assert quest is not None and quest.local_date == MONDAY + timedelta(days=1)
    assert learner.outcomes() == [(0, "registration_day")]


@pytest.mark.req("FR-04")
def test_bonus_quest_uses_the_weaker_skill_and_keeps_it(learner: Learner) -> None:
    with learner.sessions.begin() as session:
        session.get_one(LearnerState, learner.id).cycle_pos = 6
        session.add(SkillResult(user_id=learner.id, skill=Skill.LISTENING, correct=0, total=6))
    quest = learner.must_open(at(0, 9))
    assert quest.slot is Slot.EXTRA
    with learner.sessions.begin() as session:
        session.add(SkillResult(user_id=learner.id, skill=Skill.SPEAKING, correct=0, total=60))
    steps = learner.must_open(at(0, 10)).steps_json
    assert isinstance(steps, list) and steps[1]["skill"] == "listening"


def test_a_quest_without_steps_is_refused(learner: Learner) -> None:
    with pytest.raises(ValueError, match="D-12"), learner.sessions.begin() as session:
        open_quest(session, learner.id, at(0, 9), lambda *_: [])
    assert learner.quest_count() == 0


def test_onboarding_comes_first(
    sessions: sessionmaker[Session], new_learner: Callable[[], UUID]
) -> None:
    with pytest.raises(NotOnboardedError):
        Learner(sessions, new_learner()).open(at(0, 9))


# --- Hoàn thành


@pytest.mark.req("FR-04")
def test_last_step_completes_the_quest_and_the_next_day_moves_on(learner: Learner) -> None:
    quest = learner.finish(at(0, 21))
    assert (quest.status, quest.done_at) == (AssignmentStatus.DONE, at(0, 21))
    assert (learner.state.streak, learner.state.cycle_pos) == (1, 1)
    assert learner.events("quest_completed")[0]["slot"] == "listening"
    assert learner.must_open(at(0, 22)).id == quest.id  # không mời học thêm
    assert learner.must_open(at(1, 9)).slot is Slot.SPEAKING


def test_steps_must_be_submitted_in_order_and_once(learner: Learner) -> None:
    quest = learner.must_open(at(0, 9))
    with pytest.raises(StepOutOfOrderError):
        learner.submit(quest, 1, at(0, 9))
    learner.submit(quest, 0, at(0, 9))
    with pytest.raises(StepOutOfOrderError):
        learner.submit(quest, 0, at(0, 9))
    learner.submit(quest, 1, at(0, 9))
    for step in (1, 2):
        with pytest.raises(StepOutOfOrderError):
            learner.submit(quest, step, at(0, 9))
    assert learner.state.streak == 1


def test_a_quest_of_someone_else_is_not_found(
    learner: Learner, sessions: sessionmaker[Session], new_learner: Callable[[], UUID]
) -> None:
    quest = learner.must_open(at(0, 9))
    with pytest.raises(QuestNotFoundError):
        Learner(sessions, new_learner()).submit(quest, 0, at(0, 9))
    with pytest.raises(QuestNotFoundError), sessions.begin() as session:
        advance_step(session, learner.id, uuid4(), 0, at(0, 9))


def test_finishing_the_last_pack_is_recorded_once_then_only_review_is_given(
    learner: Learner,
) -> None:
    learner.learn_a_word(at(0, 9))
    with learner.sessions.begin() as session:
        state = session.get_one(LearnerState, learner.id)
        state.pack_index, state.cycle_pos = 1, 6
    learner.finish(at(0, 9))
    assert learner.events("packs_exhausted") == [{"pack_count": 2}]
    quest = learner.finish(at(1, 9))
    assert (quest.slot, quest.pack_id) == (Slot.REVIEW, None)
    assert len(learner.events("packs_exhausted")) == 1


# --- Ôn từ trong nhiệm vụ


@pytest.mark.req("FR-03")
def test_two_weeks_of_quests_review_exactly_the_words_that_are_due(learner: Learner) -> None:
    """Real FSRS dates, learning at 20:20 while quests are created at 20:00."""
    new_words = [3, 2, 3, 2, 2, 0, 0] * 2
    reviewed_days = 0

    def build(session: Session, user_id: UUID, plan: QuestPlan) -> list[Step]:
        words = words_to_review(session, user_id, plan)
        return [*([{"kind": "review", "words": words}] if words else []), {"kind": "challenge"}]

    for day, count in enumerate(new_words):
        today = MONDAY + timedelta(days=day)
        with learner.sessions() as session:
            cards = session.scalars(select(WordCard).where(WordCard.user_id == learner.id)).all()
        due = [card for card in cards if card.due_at.astimezone(ZoneInfo(VN)).date() <= today]
        due.sort(key=lambda card: (card.due_at, card.lemma))
        with learner.sessions.begin() as session:
            quest = run_schedule(session, learner.id, at(day, 20), build)
        assert quest is not None and isinstance(quest.steps_json, list)
        words = quest.steps_json[0].get("words", [])
        assert words == [card.lemma for card in due[:3]]
        reviewed_days += bool(words)
        now = at(day, 20, 20)
        for step in range(len(quest.steps_json)):
            with learner.sessions.begin() as session:
                advance_step(session, learner.id, quest.id, step, now)
                if step == 0:
                    answers = {word: (day + n) % 3 > 0 for n, word in enumerate(words)}
                    record_reviews(session, learner.id, answers, now)
                    fresh = {f"d{day:02}-{n}": n == 0 for n in range(count)}
                    add_words(session, learner.id, fresh, now)
    assert reviewed_days == 12  # từ ngày thứ ba trở đi


# --- Chốt ngày, Lá chắn, Tái đồng bộ


def test_unfinished_registration_day_costs_nothing(learner: Learner) -> None:
    quest = learner.must_open(at(0, 21))
    learner.schedule(at(1, 0, 30))
    assert learner.outcomes() == [(0, "registration_day")]
    assert (learner.state.reserve_left, learner.state.missed_in_a_row) == (2, 0)
    with pytest.raises(DayClosedError):
        learner.submit(quest, 0, at(1, 0, 31))


def test_a_day_without_a_quest_costs_nothing(learner: Learner) -> None:
    learner.schedule(at(3, 9))
    assert learner.outcomes() == [
        (0, "registration_day"),
        (1, "not_assigned"),
        (2, "not_assigned"),
    ]
    assert learner.state.reserve_left == 2


@pytest.mark.req("FR-12")
def test_shields_cover_two_missed_days_a_week_then_the_streak_resets(learner: Learner) -> None:
    learner.finish(at(0, 21))
    seen = []
    for day in range(1, 7):  # thứ Ba đến Chủ nhật
        learner.schedule(at(day, 20))
        learner.schedule(at(day + 1, 0, 30))
        seen.append((learner.state.streak, learner.state.reserve_left))
    # Sunday closes into Monday, which brings two new shields.
    assert seen == [(1, 1), (1, 0), (0, 0), (0, 0), (0, 0), (0, 2)]
    used = [event["reserve_used"] for event in learner.events("day_closed")]
    assert used == [False, True, True, False, False, False, False]


@pytest.mark.req("FR-12")
def test_unused_shields_do_not_add_up(learner: Learner) -> None:
    for day in range(8):
        learner.finish(at(day, 21))
    learner.schedule(at(8, 1))
    assert (learner.state.streak, learner.state.reserve_left) == (8, 2)


@pytest.mark.req("FR-13")
def test_two_missed_days_bring_a_comeback_quest_then_the_cycle_resumes(learner: Learner) -> None:
    learner.finish(at(0, 21))
    learner.learn_a_word(at(0, 21))
    for day in (1, 2):
        learner.schedule(at(day, 20))
    comeback = learner.finish(at(3, 21))
    assert (comeback.slot, comeback.pack_id) == (Slot.COMEBACK, None)
    assert learner.must_open(at(4, 21)).slot is Slot.SPEAKING
    assert learner.state.missed_in_a_row == 0


@pytest.mark.req("FR-13")
def test_no_comeback_quest_before_the_first_word(learner: Learner) -> None:
    for day in range(3):
        learner.schedule(at(day, 20))
    quest = learner.must_open(at(3, 9))
    assert learner.state.missed_in_a_row == 2
    assert quest.slot is Slot.LISTENING


def test_work_after_midnight_still_counts_for_the_previous_day(learner: Learner) -> None:
    quest = learner.must_open(at(0, 23, 50))
    assert learner.must_open(at(1, 0, 10)).id == quest.id
    assert learner.finish(at(1, 0, 29)).local_date == MONDAY
    assert learner.must_open(at(1, 0, 29)).id == quest.id
    assert learner.must_open(at(1, 0, 30)).local_date == MONDAY + timedelta(days=1)


def test_opening_just_after_midnight_never_creates_a_quest_for_yesterday(
    learner: Learner,
) -> None:
    """It would have only minutes left, and then cost a shield."""
    learner.finish(at(0, 21))
    learner.schedule(at(1, 1))
    quest = learner.must_open(at(2, 0, 10))  # thứ Ba không được giao bài
    assert quest.local_date == MONDAY + timedelta(days=2)
    assert learner.outcomes()[-1] == (1, "not_assigned")


def test_a_late_submission_wins_when_the_day_is_not_closed_yet(learner: Learner) -> None:
    learner.finish(at(0, 21))
    quest = learner.must_open(at(1, 21))
    learner.submit(quest, 0, at(1, 21))
    learner.submit(quest, 1, at(2, 0, 31))
    learner.schedule(at(2, 0, 32))
    assert learner.outcomes() == [(0, "done"), (1, "done")]
    assert (learner.state.streak, learner.state.reserve_left) == (2, 2)


def test_closing_twice_changes_nothing(learner: Learner) -> None:
    learner.finish(at(0, 21))
    learner.schedule(at(1, 20))
    for _ in range(2):
        learner.schedule(at(2, 0, 30))
    assert learner.outcomes() == [(0, "done"), (1, "missed")]
    assert learner.state.reserve_left == 1


def test_days_missed_during_an_outage_are_closed_in_order(learner: Learner) -> None:
    learner.finish(at(0, 21))
    learner.schedule(at(1, 20))
    learner.schedule(at(9, 9))
    assert learner.outcomes() == [
        (0, "done"),
        (1, "missed"),
        *[(day, "not_assigned") for day in range(2, 9)],
    ]
    assert (learner.state.streak, learner.state.reserve_left) == (1, 2)


# --- Tạm dừng và đổi múi giờ


def test_pause_keeps_everything_and_costs_nothing(learner: Learner) -> None:
    learner.finish(at(0, 21))
    learner.must_open(at(1, 9))
    learner.change(paused_from=MONDAY + timedelta(days=1))
    assert learner.open(at(1, 10)) is None
    assert learner.schedule(at(2, 20)) is None
    learner.schedule(at(4, 9))
    assert learner.outcomes() == [(0, "done"), (1, "paused"), (2, "paused"), (3, "paused")]
    learner.change(paused_until=MONDAY + timedelta(days=3))
    quest = learner.must_open(at(4, 10))
    state = learner.state
    assert (quest.slot, state.cycle_pos) == (Slot.SPEAKING, 1)
    assert (state.streak, state.reserve_left, state.missed_in_a_row) == (1, 2, 0)


def test_resuming_on_the_same_day_continues_the_open_step(learner: Learner) -> None:
    quest = learner.must_open(at(0, 9))
    learner.submit(quest, 0, at(0, 9))
    learner.change(paused_from=MONDAY)
    assert learner.open(at(0, 10)) is None
    learner.change(paused_from=None)
    again = learner.must_open(at(0, 11))
    assert (again.id, again.step_index) == (quest.id, 1)


def test_moving_east_does_not_shorten_the_open_quest(learner: Learner) -> None:
    learner.finish(at(0, 21))
    quest = learner.must_open(at(1, 20))
    learner.change(tz="Pacific/Auckland")  # đã là 02:00 thứ Tư ở đó
    assert learner.must_open(at(1, 21)).id == quest.id
    assert learner.finish(at(1, 23)).status is AssignmentStatus.DONE
    assert learner.must_open(at(2, 0, 30)).local_date == MONDAY + timedelta(days=2)
    assert learner.outcomes() == [(0, "done"), (1, "done")]


def test_moving_west_never_reopens_a_closed_day(learner: Learner) -> None:
    learner.finish(at(0, 21))
    learner.schedule(at(1, 0, 30))
    learner.change(tz="America/New_York")  # vẫn là thứ Hai ở đó
    assert learner.schedule(at(0, 20, tz="America/New_York")) is None
    quest = learner.must_open(at(0, 21, tz="America/New_York"))
    assert quest.local_date == MONDAY + timedelta(days=1)
    assert quest.closes_at == at(2, 0, 30, tz="America/New_York")


# --- Gọi song song


def together(*calls: Callable[[], object]) -> list[object]:
    """Run the calls at the same moment. An exception is returned as a result."""
    barrier = Barrier(len(calls), timeout=20)

    def run(call: Callable[[], object]) -> object:
        barrier.wait()
        try:
            return call()
        except (DayClosedError, StepOutOfOrderError) as error:
            return type(error)

    with ThreadPoolExecutor(len(calls)) as pool:
        return list(pool.map(run, calls, timeout=40))


@pytest.mark.req("FR-02", "NFR-02")
def test_two_schedulers_and_two_devices_share_one_quest(
    sessions: sessionmaker[Session], new_learner: Callable[[], UUID]
) -> None:
    now = at(3, 20)  # ba ngày trước chưa chốt
    for _ in range(10):
        learner = Learner(sessions, new_learner())
        learner.change(tz=VN, send_time=time(20), registered_on=MONDAY)
        together(
            partial(learner.schedule, now),
            partial(learner.schedule, now),
            partial(learner.open, now),
            partial(learner.open, now),
        )
        assert learner.quest_count() == 1
        assert len(learner.events("assignment_created")) == 1
        assert len(learner.events("quest_started")) == 1
        assert [day for day, _ in learner.outcomes()] == [0, 1, 2]


@pytest.mark.req("NFR-02")
def test_last_step_against_closing_the_day_has_one_winner(
    sessions: sessionmaker[Session], new_learner: Callable[[], UUID]
) -> None:
    """Never both a streak point and a used shield."""
    now = at(2, 0, 30)
    for round_ in range(40):
        learner = Learner(sessions, new_learner())
        learner.change(tz=VN, send_time=time(20), registered_on=MONDAY)
        learner.finish(at(0, 21))
        quest = learner.must_open(at(1, 21))
        learner.submit(quest, 0, at(1, 21))
        calls: list[Callable[[], object]] = [
            partial(learner.submit, quest, 1, now),
            partial(learner.schedule, now),
        ]
        results = together(*calls[:: 1 if round_ % 2 else -1])
        state = learner.state
        if DayClosedError in results:
            assert (state.streak, state.reserve_left) == (1, 1)
            assert learner.outcomes()[-1] == (1, "missed")
        else:
            assert (state.streak, state.reserve_left) == (2, 2)
            assert learner.outcomes()[-1] == (1, "done")


@pytest.mark.req("NFR-02")
def test_two_devices_cannot_submit_the_same_step_twice(
    sessions: sessionmaker[Session], new_learner: Callable[[], UUID]
) -> None:
    for _ in range(10):
        learner = Learner(sessions, new_learner())
        learner.change(tz=VN, send_time=time(20), registered_on=MONDAY)
        quest = learner.must_open(at(0, 9))
        learner.submit(quest, 0, at(0, 9))
        results = together(
            partial(learner.submit, quest, 1, at(0, 9)),
            partial(learner.submit, quest, 1, at(0, 9)),
        )
        assert results.count(StepOutOfOrderError) == 1
        assert learner.state.streak == 1
