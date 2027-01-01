"""Word reviews: FSRS schedule, due by date (D-17), at most 3 words (FR-03, FR-14)."""

import json
from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm import Session, sessionmaker

from quest import calendar, srs
from quest.daily import QuestPlan
from quest.enums import Slot
from quest.models import WordCard
from quest.vocab import add_words, record_reviews, words_to_review

type Sessions = sessionmaker[Session]
type NewLearner = Callable[[], UUID]

VN = "Asia/Ho_Chi_Minh"
MONDAY = date(2027, 1, 4)


def at(day: int, hour: int, minute: int = 0) -> datetime:
    """Local time in Vietnam, where day 0 is Monday 2027-01-04."""
    return datetime.combine(MONDAY + timedelta(days=day), time(hour, minute), ZoneInfo(VN))


def plan(day: int, slot: Slot = Slot.LISTENING, tz: str = VN) -> QuestPlan:
    return QuestPlan(MONDAY + timedelta(days=day), tz, slot, None, None, None)


def add_cards(sessions: Sessions, user_id: UUID, due: dict[str, datetime]) -> None:
    with sessions.begin() as session:
        session.add_all(
            WordCard(user_id=user_id, lemma=lemma, fsrs_state={}, due_at=due_at)
            for lemma, due_at in due.items()
        )


def review_list(sessions: Sessions, user_id: UUID, quest: QuestPlan) -> list[str]:
    with sessions() as session:
        return words_to_review(session, user_id, quest)


# --- Lịch FSRS


@pytest.mark.parametrize(("known", "days"), [(False, 2), (True, 8)])
def test_known_words_come_back_later(known: bool, days: int) -> None:
    assert srs.learn(known, at(0, 20, 20))[1] == at(days, 20, 20)


def test_a_wrong_answer_comes_back_the_next_day_and_a_right_one_later() -> None:
    state, due = srs.learn(False, at(0, 20))
    _, after_wrong = srs.review(state, False, due)
    _, after_right = srs.review(state, True, due)
    assert after_wrong - due == timedelta(days=1)
    assert after_right - due > timedelta(days=2)


def test_right_answers_keep_stretching_the_interval() -> None:
    state, due = srs.learn(False, at(0, 20))
    gaps = [timedelta(0)]
    for _ in range(5):
        reviewed = due
        state, due = srs.review(state, True, reviewed)
        gaps.append(due - reviewed)
    assert gaps == sorted(set(gaps))


def test_the_schedule_is_not_random_and_survives_json() -> None:
    def run() -> list[datetime]:
        state, due = srs.learn(False, at(0, 20))
        dates = [due]
        for correct in (True, True, False, True, True, True):
            state, due = srs.review(json.loads(json.dumps(state)), correct, due)
            dates.append(due)
        return dates

    first = run()
    assert all(run() == first for _ in range(20))


def test_the_schedule_ignores_the_real_clock() -> None:
    state, due = srs.learn(False, datetime(2001, 1, 1, tzinfo=UTC))
    assert due == datetime(2001, 1, 3, tzinfo=UTC)
    assert state["last_review"] == "2001-01-01T00:00:00+00:00"
    assert state["card_id"] == 0


# --- Hạn ôn theo ngày


@pytest.mark.req("FR-03")
def test_a_word_learned_late_in_the_evening_is_due_on_the_right_day(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    """Learned at 20:20, due two days later at 20:20, while the quest is created at 20:00."""
    user_id = new_learner()
    with sessions.begin() as session:
        add_words(session, user_id, {"absorb": False}, at(0, 20, 20))
    assert review_list(sessions, user_id, plan(1)) == []
    assert review_list(sessions, user_id, plan(2)) == ["absorb"]


def test_the_last_minute_of_the_day_belongs_to_that_day(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    user_id = new_learner()
    add_cards(sessions, user_id, {"today": at(0, 23, 59), "tomorrow": at(1, 0)})
    assert review_list(sessions, user_id, plan(0)) == ["today"]
    assert review_list(sessions, user_id, plan(1)) == ["today", "tomorrow"]


def test_the_learners_time_zone_decides_the_day(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    user_id = new_learner()
    add_cards(sessions, user_id, {"absorb": at(1, 6)})  # vẫn là 18:00 thứ Hai ở New York
    assert review_list(sessions, user_id, plan(0)) == []
    assert review_list(sessions, user_id, plan(0, tz="America/New_York")) == ["absorb"]


def test_a_day_ends_at_local_midnight_even_when_clocks_change() -> None:
    sunday = date(2027, 3, 14)  # ngày này ở New York chỉ dài 23 giờ
    start = calendar.end_of_day(sunday - timedelta(days=1), "America/New_York")
    assert calendar.end_of_day(sunday, "America/New_York") - start == timedelta(hours=23)


# --- Tối đa 3 từ


@pytest.mark.req("FR-03", "FR-14")
def test_eighty_overdue_words_still_give_three_and_no_total(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    user_id = new_learner()
    add_cards(sessions, user_id, {f"word-{n:02}": at(0, 8) - timedelta(hours=n) for n in range(80)})
    for slot in Slot:
        words = review_list(sessions, user_id, plan(0, slot))
        assert words == ["word-79", "word-78", "word-77"]  # quá hạn lâu nhất trước


def test_words_due_at_the_same_time_are_taken_in_alphabetical_order(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    user_id = new_learner()
    add_cards(sessions, user_id, dict.fromkeys(["d", "b", "c", "a"], at(0, 8)))
    assert review_list(sessions, user_id, plan(0)) == ["a", "b", "c"]


@pytest.mark.req("FR-13")
@pytest.mark.parametrize("slot", [Slot.COMEBACK, Slot.REVIEW])
def test_review_only_quests_fill_up_with_words_due_soonest(
    sessions: Sessions, new_learner: NewLearner, slot: Slot
) -> None:
    user_id = new_learner()
    due = {"late": at(9, 8), "due": at(0, 8), "soon": at(3, 8), "later": at(5, 8)}
    add_cards(sessions, user_id, due)
    assert review_list(sessions, user_id, plan(0, slot)) == ["due", "soon", "later"]
    assert review_list(sessions, user_id, plan(0)) == ["due"]


def test_fewer_than_three_cards_are_all_taken(sessions: Sessions, new_learner: NewLearner) -> None:
    user_id = new_learner()
    add_cards(sessions, user_id, {"only": at(9, 8)})
    assert review_list(sessions, user_id, plan(0, Slot.COMEBACK)) == ["only"]


def test_words_of_another_learner_are_never_given(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    add_cards(sessions, new_learner(), {"absorb": at(0, 8)})
    assert review_list(sessions, new_learner(), plan(0)) == []


# --- Ghi kết quả


def test_reviews_are_saved_and_move_the_due_date(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    user_id = new_learner()
    with sessions.begin() as session:
        add_words(session, user_id, {"absorb": False, "density": False}, at(0, 20))
    with sessions.begin() as session:
        record_reviews(session, user_id, {"absorb": True, "density": False}, at(2, 20))
    with sessions() as session:
        right = session.get_one(WordCard, (user_id, "absorb"))
        wrong = session.get_one(WordCard, (user_id, "density"))
    assert wrong.due_at == at(3, 20) < right.due_at
    for card in (right, wrong):
        assert isinstance(card.fsrs_state, dict)
        assert datetime.fromisoformat(card.fsrs_state["due"]) == card.due_at


def test_adding_a_word_again_keeps_its_schedule(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    user_id = new_learner()
    for day in (0, 5):
        with sessions.begin() as session:
            add_words(session, user_id, {"absorb": False}, at(day, 20))
    with sessions() as session:
        assert session.get_one(WordCard, (user_id, "absorb")).due_at == at(2, 20)


def test_reviewing_an_unknown_word_changes_nothing(
    sessions: Sessions, new_learner: NewLearner
) -> None:
    user_id = new_learner()
    with sessions.begin() as session:
        add_words(session, user_id, {"absorb": False}, at(0, 20))
    with pytest.raises(NoResultFound), sessions.begin() as session:
        record_reviews(session, user_id, {"absorb": True, "missing": True}, at(2, 20))
    with sessions() as session:
        assert session.get_one(WordCard, (user_id, "absorb")).due_at == at(2, 20)
