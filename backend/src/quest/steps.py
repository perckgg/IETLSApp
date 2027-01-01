"""Build and grade quest steps in the database: word review and check questions (FR-06).

Call these inside the transaction that holds the learner's lock. To submit a step, call
`advance_step` and the grading function in one transaction: if either raises, nothing is saved.
"""

from collections.abc import Sequence
from datetime import datetime
from random import Random
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from quest import grading
from quest.daily import QuestPlan, Step
from quest.enums import ItemKind, PackStatus, Skill, UiLang
from quest.grading import JsonObject, Question, Word
from quest.models import Item, Pack, PackWord, SkillResult
from quest.vocab import record_reviews, words_to_review


def build_review_step(
    session: Session, user_id: UUID, plan: QuestPlan, random: Random
) -> Step | None:
    """None when no word is due: a quest only holds steps with real content."""
    lemmas = words_to_review(session, user_id, plan)
    if not lemmas:
        return None
    packs = {
        row.lemma: row.pack_id
        for row in session.scalars(
            select(PackWord)
            .join(Pack)
            .where(Pack.status == PackStatus.APPROVED, PackWord.lemma.in_(lemmas))
        )
    }
    cards = []
    for lemma in lemmas:
        # Wrong options come from the pack that taught the word, which can be an earlier one.
        words = {
            row.lemma: Word(row.lemma, row.meaning_en, row.meaning_vi, row.source_sentence)
            for row in session.scalars(
                select(PackWord).where(PackWord.pack_id == packs[lemma]).order_by(PackWord.lemma)
            )
        }
        cards.append(grading.make_review_card(words[lemma], list(words.values()), random))
    return {"kind": "review", "cards": cards}


def review_step_for_client(step: Step, lang: UiLang) -> JsonObject:
    return {
        "kind": "review",
        "cards": [grading.review_card_for_client(card, lang) for card in step["cards"]],
    }


def grade_review_step(
    session: Session,
    user_id: UUID,
    step: Step,
    answers: Sequence[tuple[str, int]],
    lang: UiLang,
    now: datetime,
) -> list[JsonObject]:
    """Grade, reschedule the words and count the vocab results (D-15)."""
    results = grading.grade_review(step["cards"], answers, lang)
    record_reviews(session, user_id, {r["lemma"]: r["ok"] for r in results}, now)
    add_skill_results(session, user_id, Skill.VOCAB, [r["ok"] for r in results])
    return results


def build_check_step(session: Session, pack_id: str, cycle_pos: int) -> Step:
    """Stores the question IDs only. Answers stay in `items`."""
    item_ids = session.scalars(
        select(Item.id)
        .where(Item.pack_id == pack_id, Item.cycle_pos == cycle_pos, Item.kind == ItemKind.CHECK)
        .order_by(Item.id)
    ).all()
    if not item_ids:
        raise ValueError(f"pack {pack_id} has no check questions at position {cycle_pos}")
    return {"kind": "check", "item_ids": list(item_ids)}


def check_step_for_client(session: Session, step: Step) -> JsonObject:
    return {
        "kind": "check",
        "questions": [
            grading.question_for_client(question) for question in _questions(session, step)
        ],
    }


def grade_check_step(
    session: Session,
    user_id: UUID,
    step: Step,
    answers: Sequence[tuple[str, str]],
    lang: UiLang,
) -> list[JsonObject]:
    """Grade the questions. Only those with audio count, as listening results (D-15)."""
    questions = _questions(session, step)
    results = grading.grade_check(questions, answers, lang)
    heard = [
        result["ok"]
        for question, result in zip(questions, results, strict=True)
        if question.payload.get("audio")
    ]
    add_skill_results(session, user_id, Skill.LISTENING, heard)
    return results


def add_skill_results(session: Session, user_id: UUID, skill: Skill, ok: Sequence[bool]) -> None:
    """Add to the totals behind `pick_extra`. Call once per exercise, for its first submission."""
    if not ok:
        return
    row = insert(SkillResult).values(user_id=user_id, skill=skill, correct=sum(ok), total=len(ok))
    session.execute(
        row.on_conflict_do_update(
            index_elements=["user_id", "skill"],
            set_={
                "correct": SkillResult.correct + row.excluded.correct,
                "total": SkillResult.total + row.excluded.total,
            },
        ),
        execution_options={"populate_existing": True},
    )


def _questions(session: Session, step: Step) -> list[Question]:
    """In the order stored in the step."""
    item_ids: list[str] = step["item_ids"]
    items = {item.id: item for item in session.scalars(select(Item).where(Item.id.in_(item_ids)))}
    return [_question(items[item_id]) for item_id in item_ids]


def _question(item: Item) -> Question:
    payload, answer = _object(item.payload_json), _object(item.answer_json)
    return Question(
        item_id=item.id,
        pack_id=item.pack_id,
        payload=payload,
        answer=answer["value"],
        explanation_en=item.explanation_en or "",
        explanation_vi=item.explanation_vi or "",
    )


def _object(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TypeError("expected a JSON object")
    return value
