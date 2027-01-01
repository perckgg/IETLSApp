"""Automatic grading (FR-06): pure functions, no HTTP, no database and no LLM (NFR-01).

Rules come from 03_content_pedagogy_spec.md, section 8. Result shapes come from
04_api_contract_ux_flows.md, section 2.2. Right or wrong never touches the streak (FR-07).

Dictation is not here yet: its rules may change after T-03 (D-14).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from random import Random
from typing import Any

from quest.enums import UiLang

type JsonObject = dict[str, Any]

WRONG_OPTIONS = 3


class AnswerInvalidError(Exception):
    """An answer is missing, repeated, unknown or not among the options.

    API: 422 ANSWER_INVALID. Nothing may be saved.
    """


@dataclass(frozen=True)
class Word:
    """A target word of an approved pack."""

    lemma: str
    meaning_en: str
    meaning_vi: str
    source_sentence: str


@dataclass(frozen=True)
class Question:
    """An approved check question. `payload` can be shown before answering; the rest cannot."""

    item_id: str
    pack_id: str
    payload: Mapping[str, Any]
    answer: str
    explanation_en: str
    explanation_vi: str


def match_answers[T](expected: Sequence[str], answers: Sequence[tuple[str, T]]) -> dict[str, T]:
    """Answers by key. Every expected key must appear exactly once, and nothing else."""
    found = dict(answers)
    if len(answers) != len(found) or found.keys() != set(expected):
        raise AnswerInvalidError
    return found


# --- Ôn từ (D-05)


def make_review_card(word: Word, pack_words: Sequence[Word], random: Random) -> JsonObject:
    """Four options, fixed once and stored with both languages, so that reloading, another
    device or another language always shows the same options in the same order.

    The stored card holds the answer: send `review_card_for_client` instead.
    """
    candidates = [other for other in pack_words if _different_meaning(word, other)]
    if len(candidates) < WRONG_OPTIONS:
        raise ValueError(f"not enough different meanings to ask about {word.lemma!r}")
    choices = [word, *random.sample(candidates, WRONG_OPTIONS)]
    random.shuffle(choices)
    return {
        "lemma": word.lemma,
        "options": [
            {"option_id": number, "en": choice.meaning_en, "vi": choice.meaning_vi}
            for number, choice in enumerate(choices, start=1)
        ],
        "correct_option_id": choices.index(word) + 1,
        "source_sentence": word.source_sentence,
    }


def review_card_for_client(card: JsonObject, lang: UiLang) -> JsonObject:
    return {
        "lemma": card["lemma"],
        "options": [
            {"option_id": option["option_id"], "text": option[lang.value]}
            for option in card["options"]
        ],
    }


def grade_review(
    cards: Sequence[JsonObject], answers: Sequence[tuple[str, int]], lang: UiLang
) -> list[JsonObject]:
    """`answers` holds (lemma, option_id). Results follow the order of the cards."""
    chosen = match_answers([card["lemma"] for card in cards], answers)
    results = []
    for card in cards:
        meanings = {option["option_id"]: option[lang.value] for option in card["options"]}
        option_id = chosen[card["lemma"]]
        if option_id not in meanings:
            raise AnswerInvalidError
        results.append(
            {
                "lemma": card["lemma"],
                "ok": option_id == card["correct_option_id"],
                "correct_option_id": card["correct_option_id"],
                "correct": meanings[card["correct_option_id"]],
                "explanation": card["source_sentence"],
            }
        )
    return results


def _different_meaning(word: Word, other: Word) -> bool:
    """Compared like rule V-09, in both languages: a learner must never see two right options."""
    return _plain(word.meaning_en) != _plain(other.meaning_en) and _plain(
        word.meaning_vi
    ) != _plain(other.meaning_vi)


def _plain(meaning: str) -> str:
    return " ".join(meaning.casefold().split())


# --- Câu Kiểm tra


def question_for_client(question: Question) -> JsonObject:
    """Only the listed fields, so a field added to a pack cannot give the answer away."""
    audio = question.payload.get("audio")
    return {
        "item_id": question.item_id,
        "type": question.payload["type"],
        "passage": question.payload.get("passage"),
        "audio_url": f"/api/audio/{question.pack_id}/{audio}" if audio else None,
        "question": question.payload["question"],
        "options": list(question.payload["options"]),
    }


def grade_check(
    questions: Sequence[Question], answers: Sequence[tuple[str, str]], lang: UiLang
) -> list[JsonObject]:
    """`answers` holds (item_id, value). A value must be exactly one of the options."""
    chosen = match_answers([question.item_id for question in questions], answers)
    results = []
    for question in questions:
        value = chosen[question.item_id]
        if value not in question.payload["options"]:
            raise AnswerInvalidError
        results.append(
            {
                "item_id": question.item_id,
                "ok": value == question.answer,
                "correct": question.answer,
                "explanation": (
                    question.explanation_vi if lang is UiLang.VI else question.explanation_en
                ),
            }
        )
    return results
