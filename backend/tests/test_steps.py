"""Review and check steps on a real database: what is stored, graded and counted."""

from collections.abc import Callable, Iterator
from datetime import date, datetime, time, timedelta
from random import Random
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from quest.daily import QuestPlan, Step, advance_step, open_quest
from quest.enums import ItemKind, PackStatus, Skill, Slot, UiLang
from quest.grading import AnswerInvalidError
from quest.models import (
    DailyAssignment,
    Item,
    Pack,
    PackWord,
    SkillResult,
    User,
    WordCard,
)
from quest.steps import (
    add_skill_results,
    build_check_step,
    build_review_step,
    check_step_for_client,
    grade_check_step,
    grade_review_step,
    review_step_for_client,
)
from quest.vocab import add_words

type Sessions = sessionmaker[Session]
type NewLearner = Callable[[], UUID]

VN = "Asia/Ho_Chi_Minh"
MONDAY = date(2027, 1, 4)
FIRST, SECOND, DRAFT = PACKS = ["steps-1", "steps-2", "steps-draft"]


def at(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(MONDAY + timedelta(days=day), time(hour, minute), ZoneInfo(VN))


def plan(day: int, slot: Slot = Slot.LISTENING) -> QuestPlan:
    return QuestPlan(MONDAY + timedelta(days=day), VN, slot, SECOND, 0, None)


@pytest.fixture(scope="module", autouse=True)
def packs(sessions: Sessions) -> Iterator[None]:
    with sessions.begin() as session:
        for order, pack_id in enumerate(PACKS):
            draft = pack_id == DRAFT
            session.add(
                Pack(
                    id=pack_id,
                    order=2000 + order,
                    topic="t",
                    title="t",
                    source_url="u",
                    license="l",
                    credit="c",
                    status=PackStatus.DRAFT if draft else PackStatus.APPROVED,
                    approved_by=None if draft else "reviewer",
                    approved_at=None if draft else at(0, 8),
                )
            )
            session.flush()
            # The draft repeats the words of the first pack with other meanings.
            words = FIRST if draft else pack_id
            for n in range(6):
                session.add(
                    PackWord(
                        pack_id=pack_id,
                        lemma=f"{words}-word-{n}",
                        meaning_en=f"{pack_id} meaning {n}",
                        meaning_vi=f"{pack_id} nghĩa {n}",
                        accepted_forms_json=[f"{words}-word-{n}"],
                        source_sentence=f"{pack_id} sentence {n}.",
                        introduced_at=0,
                    )
                )
        for n in range(1, 4):
            payload: dict[str, Any] = {
                "type": "multiple_choice",
                "question": f"Question {n}?",
                "options": ["yes", "no"],
            }
            if n > 1:
                payload["audio"] = f"q{n}.mp3"
            session.add(
                Item(
                    id=f"{FIRST}-ck-{n}",
                    pack_id=FIRST,
                    cycle_pos=5,
                    kind=ItemKind.CHECK,
                    payload_json=payload,
                    answer_json={"value": "yes"},
                    explanation_en=f"Because {n}.",
                    explanation_vi=f"Vì {n}.",
                )
            )
    yield
    with sessions.begin() as session:
        session.execute(delete(DailyAssignment).where(DailyAssignment.pack_id.in_(PACKS)))
        session.execute(delete(Pack).where(Pack.id.in_(PACKS)))


@pytest.fixture
def user_id(sessions: Sessions, new_learner: NewLearner) -> UUID:
    """Learned three words of the first pack on Monday; they are due on Wednesday."""
    user_id = new_learner()
    with sessions.begin() as session:
        user = session.get_one(User, user_id)
        user.tz, user.send_time, user.registered_on = VN, time(20), MONDAY
        words = {f"{FIRST}-word-{n}": False for n in range(3)}
        add_words(session, user_id, words, at(0, 20, 20))
    return user_id


def skill_total(sessions: Sessions, user_id: UUID, skill: Skill) -> tuple[int, int] | None:
    with sessions() as session:
        row = session.get(SkillResult, (user_id, skill))
        return (row.correct, row.total) if row else None


def due_dates(sessions: Sessions, user_id: UUID) -> list[datetime]:
    with sessions() as session:
        return list(
            session.scalars(
                select(WordCard.due_at).where(WordCard.user_id == user_id).order_by(WordCard.lemma)
            )
        )


def review(sessions: Sessions, user_id: UUID, day: int = 2, seed: int = 1) -> Step:
    with sessions() as session:
        step = build_review_step(session, user_id, plan(day), Random(seed))
    assert step is not None
    return step


# --- Ôn từ


def test_no_due_word_means_no_review_step(sessions: Sessions, user_id: UUID) -> None:
    with sessions() as session:
        assert build_review_step(session, user_id, plan(1), Random(1)) is None


@pytest.mark.req("FR-06")
def test_options_come_from_the_approved_pack_that_taught_the_word(
    sessions: Sessions, user_id: UUID
) -> None:
    """The learner is already on the second pack, and a draft repeats the same words."""
    for seed in range(20):
        for card in review(sessions, user_id, seed=seed)["cards"]:
            assert all(option["en"].startswith(f"{FIRST} meaning") for option in card["options"])
            assert card["source_sentence"].startswith(f"{FIRST} sentence")


@pytest.mark.req("FR-02")
def test_opening_the_quest_again_shows_the_same_options(sessions: Sessions, user_id: UUID) -> None:
    def build(session: Session, user_id: UUID, plan: QuestPlan) -> list[Step]:
        step = build_review_step(session, user_id, plan, Random())
        return [step or {"kind": "other"}]

    seen = []
    for hour in (9, 10, 21):
        with sessions.begin() as session:
            quest = open_quest(session, user_id, at(2, hour), build)
            assert quest is not None and isinstance(quest.steps_json, list)
            seen.append(review_step_for_client(quest.steps_json[0], UiLang.EN))
    assert len(seen[0]["cards"]) == 3
    assert seen[0] == seen[1] == seen[2]


@pytest.mark.req("FR-06")
def test_graded_reviews_move_the_words_and_count_as_vocab(
    sessions: Sessions, user_id: UUID
) -> None:
    step = review(sessions, user_id)
    answers = [(card["lemma"], card["correct_option_id"]) for card in step["cards"]]
    lemma, right = answers[2]
    answers[2] = (lemma, right % 4 + 1)
    with sessions.begin() as session:
        results = grade_review_step(session, user_id, step, answers, UiLang.VI, at(2, 21))
    assert [result["ok"] for result in results] == [True, True, False]
    assert results[2]["correct"] == f"{FIRST} nghĩa 2"
    dates = due_dates(sessions, user_id)
    assert dates[2] == at(3, 21) < min(dates[:2])
    assert skill_total(sessions, user_id, Skill.VOCAB) == (2, 3)


def test_an_invalid_answer_saves_nothing_and_keeps_the_step_open(
    sessions: Sessions, user_id: UUID
) -> None:
    def build(session: Session, user_id: UUID, plan: QuestPlan) -> list[Step]:
        step = build_review_step(session, user_id, plan, Random(1))
        assert step is not None
        return [step]

    with sessions.begin() as session:
        quest = open_quest(session, user_id, at(2, 9), build)
        assert quest is not None
    before = due_dates(sessions, user_id)
    assert isinstance(quest.steps_json, list)
    step: Step = quest.steps_json[0]
    answers = [(card["lemma"], 1) for card in step["cards"]]
    with pytest.raises(AnswerInvalidError), sessions.begin() as session:
        advance_step(session, user_id, quest.id, 0, at(2, 9))
        grade_review_step(session, user_id, step, answers[:2], UiLang.EN, at(2, 9))
    assert due_dates(sessions, user_id) == before
    assert skill_total(sessions, user_id, Skill.VOCAB) is None
    with sessions.begin() as session:
        assert advance_step(session, user_id, quest.id, 0, at(2, 9)).step_index == 1


# --- Kiểm tra


@pytest.mark.req("FR-06")
def test_check_step_shows_questions_without_answers(sessions: Sessions) -> None:
    with sessions() as session:
        step = build_check_step(session, FIRST, 5)
        shown = check_step_for_client(session, step)
    assert step == {"kind": "check", "item_ids": [f"{FIRST}-ck-{n}" for n in (1, 2, 3)]}
    assert [question["audio_url"] for question in shown["questions"]] == [
        None,
        f"/api/audio/{FIRST}/q2.mp3",
        f"/api/audio/{FIRST}/q3.mp3",
    ]
    assert "Because" not in str(shown) and "answer" not in str(shown)


@pytest.mark.req("FR-06")
def test_only_check_questions_with_audio_count_as_listening(
    sessions: Sessions, user_id: UUID
) -> None:
    with sessions.begin() as session:
        step = build_check_step(session, FIRST, 5)
        answers = [(f"{FIRST}-ck-{n}", value) for n, value in [(3, "no"), (2, "yes"), (1, "no")]]
        results = grade_check_step(session, user_id, step, answers, UiLang.VI)
    assert [(result["ok"], result["explanation"]) for result in results] == [
        (False, "Vì 1."),
        (True, "Vì 2."),
        (False, "Vì 3."),
    ]
    assert skill_total(sessions, user_id, Skill.LISTENING) == (1, 2)
    assert skill_total(sessions, user_id, Skill.VOCAB) is None


def test_a_check_day_without_questions_is_an_error(sessions: Sessions) -> None:
    with pytest.raises(ValueError, match="no check questions"), sessions() as session:
        build_check_step(session, SECOND, 5)


def test_skill_results_add_up(sessions: Sessions, user_id: UUID) -> None:
    for ok in ([True, False], [], [True, True, True]):
        with sessions.begin() as session:
            add_skill_results(session, user_id, Skill.SPEAKING, ok)
    assert skill_total(sessions, user_id, Skill.SPEAKING) == (4, 5)
