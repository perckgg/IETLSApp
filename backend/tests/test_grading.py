"""Examples from 03_content_pedagogy_spec.md section 8 and 04_api_contract_ux_flows.md 2.2."""

import json
from collections import Counter
from random import Random
from typing import Any

import pytest

from quest.enums import UiLang
from quest.grading import (
    AnswerInvalidError,
    Question,
    Word,
    grade_check,
    grade_review,
    make_review_card,
    question_for_client,
    review_card_for_client,
)

ABSORB = Word(
    "absorb",
    "to take in heat, light or liquid",
    "hấp thụ",
    "Dark roofs and roads absorb sunlight all day and release the heat at night.",
)
PACK = [
    ABSORB,
    Word("heat island", "a city area that is hotter than the land around it", "đảo nhiệt", "s2"),
    Word("density", "how closely packed things are in a place", "mật độ", "s3"),
    Word("ventilation", "the movement of fresh air through a place", "sự thông gió", "s4"),
    Word("shade", "a dark, cool area out of the sun", "bóng râm", "s5"),
]
QUESTION = Question(
    item_id="uh-ck-1",
    pack_id="urban-heat-01",
    payload={
        "type": "true_false_not_given",
        "passage": "Dark roofs absorb sunlight all day and release the heat at night.",
        "question": "Dark roofs cost less than light roofs.",
        "options": ["True", "False", "Not Given"],
        "note_for_reviewers": "the answer is Not Given",
    },
    answer="Not Given",
    explanation_en="The passage says nothing about cost.",
    explanation_vi="Đoạn văn không nói gì về giá.",
)


def card_for(word: Word = ABSORB, seed: int = 1) -> dict[str, Any]:
    return make_review_card(word, PACK, Random(seed))


def wrong_option(card: dict[str, Any]) -> int:
    right: int = card["correct_option_id"]
    return right % 4 + 1


# --- Tạo lựa chọn


@pytest.mark.req("FR-06")
def test_a_card_has_four_different_options_with_one_right_answer() -> None:
    for seed in range(200):
        card = card_for(seed=seed)
        assert [option["option_id"] for option in card["options"]] == [1, 2, 3, 4]
        for lang in ("en", "vi"):
            assert len({option[lang] for option in card["options"]}) == 4
        right = card["options"][card["correct_option_id"] - 1]
        assert (right["en"], right["vi"]) == (ABSORB.meaning_en, ABSORB.meaning_vi)


def test_position_and_wrong_options_give_no_hint() -> None:
    cards = [card_for(seed=seed) for seed in range(2000)]
    positions = Counter(card["correct_option_id"] for card in cards)
    meanings = Counter(option["vi"] for card in cards for option in card["options"])
    del meanings[ABSORB.meaning_vi]
    assert set(positions) == {1, 2, 3, 4} and min(positions.values()) > 400  # đều nhau là 500
    assert len(meanings) == 4 and min(meanings.values()) > 1350  # đều nhau là 1500


@pytest.mark.parametrize(
    "twin",
    [
        Word("soak up", "To take in  heat, light or LIQUID", "thấm", "s"),
        Word("soak up", "to become full of liquid", " Hấp  thụ", "s"),
    ],
)
def test_a_word_with_the_same_meaning_is_never_a_wrong_option(twin: Word) -> None:
    for seed in range(50):
        card = make_review_card(ABSORB, [*PACK, twin], Random(seed))
        shown = [(option["en"], option["vi"]) for option in card["options"]]
        assert (twin.meaning_en, twin.meaning_vi) not in shown


def test_too_few_words_is_an_error_instead_of_a_short_list() -> None:
    with pytest.raises(ValueError, match="absorb"):
        make_review_card(ABSORB, PACK[:3], Random(1))


@pytest.mark.req("FR-22")
def test_changing_language_keeps_the_options_in_place() -> None:
    card = json.loads(json.dumps(card_for()))  # như khi đọc lại từ steps_json
    english = review_card_for_client(card, UiLang.EN)["options"]
    vietnamese = review_card_for_client(card, UiLang.VI)["options"]
    by_meaning = {word.meaning_en: word.meaning_vi for word in PACK}
    assert [(o["option_id"], by_meaning[o["text"]]) for o in english] == [
        (o["option_id"], o["text"]) for o in vietnamese
    ]


def test_the_client_never_receives_the_review_answer() -> None:
    shown = review_card_for_client(card_for(), UiLang.EN)
    assert set(shown) == {"lemma", "options"}
    assert all(set(option) == {"option_id", "text"} for option in shown["options"])


# --- Chấm ôn từ


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(
    ("lang", "meaning"), [(UiLang.EN, ABSORB.meaning_en), (UiLang.VI, ABSORB.meaning_vi)]
)
def test_review_results_show_the_answer_and_the_source_sentence(lang: UiLang, meaning: str) -> None:
    card = card_for()
    right = card["correct_option_id"]
    for option_id, ok in [(right, True), (wrong_option(card), False)]:
        assert grade_review([card], [("absorb", option_id)], lang) == [
            {
                "lemma": "absorb",
                "ok": ok,
                "correct_option_id": right,
                "correct": meaning,
                "explanation": ABSORB.source_sentence,
            }
        ]


def test_results_follow_the_order_of_the_cards() -> None:
    cards = [card_for(word) for word in PACK[:3]]
    answers = [(card["lemma"], card["correct_option_id"]) for card in reversed(cards)]
    results = grade_review(cards, answers, UiLang.EN)
    assert [result["lemma"] for result in results] == ["absorb", "heat island", "density"]
    assert all(result["ok"] for result in results)


@pytest.mark.parametrize(
    "answers",
    [
        [],
        [("absorb", 1)],
        [("absorb", 1), ("absorb", 1)],
        [("absorb", 1), ("density", 1), ("density", 2)],
        [("absorb", 1), ("density", 1), ("shade", 1)],
        [("absorb", 1), ("shade", 1)],
        [("absorb", 0), ("density", 1)],
        [("absorb", 1), ("density", 5)],
    ],
)
def test_incomplete_or_unknown_review_answers_are_refused(answers: list[tuple[str, int]]) -> None:
    with pytest.raises(AnswerInvalidError):
        grade_review([card_for(), card_for(PACK[2])], answers, UiLang.EN)


# --- Câu Kiểm tra


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(
    ("value", "lang", "ok", "explanation"),
    [
        ("Not Given", UiLang.EN, True, QUESTION.explanation_en),
        ("False", UiLang.EN, False, QUESTION.explanation_en),
        ("False", UiLang.VI, False, QUESTION.explanation_vi),
    ],
)
def test_check_results_show_the_answer_and_the_reviewed_explanation(
    value: str, lang: UiLang, ok: bool, explanation: str
) -> None:
    assert grade_check([QUESTION], [("uh-ck-1", value)], lang) == [
        {"item_id": "uh-ck-1", "ok": ok, "correct": "Not Given", "explanation": explanation}
    ]


@pytest.mark.parametrize(
    "answers",
    [
        [],
        [("uh-ck-1", "not given")],
        [("uh-ck-1", "Not Given ")],
        [("uh-ck-1", "Không có thông tin")],
        [("uh-ck-2", "True")],
        [("uh-ck-1", "True"), ("uh-ck-1", "Not Given")],
    ],
)
def test_check_answers_must_match_an_option_exactly(answers: list[tuple[str, str]]) -> None:
    with pytest.raises(AnswerInvalidError):
        grade_check([QUESTION], answers, UiLang.EN)


def test_an_option_inside_the_right_answer_is_still_wrong() -> None:
    payload = {"type": "multiple_choice", "question": "?", "options": ["heat", "heat and light"]}
    question = Question("q", "p", payload, "heat and light", "e", "v")
    assert [r["ok"] for r in grade_check([question], [("q", "heat")], UiLang.EN)] == [False]


def test_the_client_receives_only_the_question() -> None:
    assert question_for_client(QUESTION) == {
        "item_id": "uh-ck-1",
        "type": "true_false_not_given",
        "passage": "Dark roofs absorb sunlight all day and release the heat at night.",
        "audio_url": None,
        "question": "Dark roofs cost less than light roofs.",
        "options": ["True", "False", "Not Given"],
    }


def test_a_listening_question_links_to_its_audio() -> None:
    payload = {"type": "multiple_choice", "audio": "a.mp3", "question": "?", "options": ["x"]}
    question = Question("q", "urban-heat-01", payload, "x", "e", "v")
    shown = question_for_client(question)
    assert (shown["audio_url"], shown["passage"]) == ("/api/audio/urban-heat-01/a.mp3", None)
