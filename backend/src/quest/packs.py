"""Topic packs: the JSON format and the rules V-01 to V-18 (FR-05, FR-18).

From 03_content_pedagogy_spec.md, sections 1, 3 and 4. No files and no database here: the caller
passes the parsed JSON and the real length of each audio file.
"""

import re
from collections import Counter
from collections.abc import Collection, Iterable, Iterator, Mapping
from dataclasses import dataclass
from itertools import pairwise
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from quest.core import tokenize, words_hit

CHECK_POS, EXTRA_POS = 5, 6
# Positions of each kind of exercise (03 sections 1.1 and 1.2).
INTRO_AT = [0, 1, 2, 3, 4]
LISTENING_AT = [0, 2, EXTRA_POS]
SPEAKING_AT = [1, 3, 4, EXTRA_POS]
CHECK_COUNT = 8
NEW_WORDS = {0: 3, 1: 2, 2: 3, 3: 2, 4: 2}
PASSAGE_WORDS = (40, 60)
ARTICLE_WORDS = (200, 300)
DICTATED = 3
AUDIO_SEC = (60, 90)
# `duration_sec` is a whole number, so it can be off by less than a second.
DURATION_MARGIN_SEC = 1.0

# These end up in URLs and folder names (D-20).
type Slug = Annotated[str, Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
type AudioName = Annotated[str, Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*\.mp3$")]
type Position = Annotated[int, Field(ge=0, le=6)]


@dataclass(frozen=True)
class Problem:
    """One broken rule. `where` is the item, the word or the field to fix."""

    rule: str
    where: str
    message: str

    def __str__(self) -> str:
        return f"{self.rule}  {self.where}: {self.message}"


# --- Định dạng (mục 3). A text that a V-rule asks for defaults to empty, so that leaving it out
# is reported under that rule. Anything else that does not fit is V-18.


class _Part(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Source(_Part):
    url: str = ""
    license: str = ""
    credit: str = ""


class TargetWord(_Part):
    lemma: str
    meaning_en: str = ""
    meaning_vi: str = ""
    accepted_forms: list[str]
    source_sentence: str = ""
    introduced_at: Position


class IntroPayload(_Part):
    passage: str = ""
    words: list[str] = []


class ListeningPayload(_Part):
    audio: AudioName
    duration_sec: int
    sentence_count: int
    sentence_at: list[Annotated[list[float], Field(min_length=2, max_length=2)]]


class Idea(_Part):
    id: str = Field(min_length=1)
    rule: str = Field(min_length=1)


class Win(_Part):
    min_target_words: int = Field(ge=1)
    ideas: list[Idea] = []


class Turn(_Part):
    turn_index: int
    prompt_en: str = ""
    hint_en: str = ""
    hint_vi: str = ""
    win: Win
    reply_en: str = ""
    reply_vi: str = ""


class SpeakingPayload(_Part):
    title_en: str = ""
    title_vi: str = ""
    role_en: str = ""
    role_vi: str = ""
    turns: list[Turn]


class CheckPayload(_Part):
    type: Literal["true_false_not_given", "multiple_choice"]
    passage: str | None = None
    audio: AudioName | None = None
    question: str = ""
    options: list[str] = []


class ListeningAnswer(_Part):
    sentences: list[str]


class CheckAnswer(_Part):
    value: str


class _Item(_Part):
    item_id: Slug
    cycle_pos: Position


class IntroItem(_Item):
    kind: Literal["intro"]
    payload: IntroPayload


class ListeningItem(_Item):
    kind: Literal["listening"]
    payload: ListeningPayload
    answer: ListeningAnswer | None = None
    explanation_en: str = ""
    explanation_vi: str = ""


class SpeakingItem(_Item):
    kind: Literal["speaking"]
    payload: SpeakingPayload


class CheckItem(_Item):
    kind: Literal["check"]
    payload: CheckPayload
    answer: CheckAnswer | None = None
    explanation_en: str = ""
    explanation_vi: str = ""


type AnyItem = Annotated[
    IntroItem | ListeningItem | SpeakingItem | CheckItem, Field(discriminator="kind")
]


class PackFile(_Part):
    """`status` is only informative: the real one is in the database, one per environment."""

    schema_version: Literal[4]
    pack_id: Slug
    topic: str = Field(min_length=1)
    status: Literal["draft", "approved"]
    source: Source
    target_words: list[TargetWord]
    items: list[AnyItem]

    @property
    def intros(self) -> list[IntroItem]:
        return [item for item in self.items if isinstance(item, IntroItem)]

    @property
    def listenings(self) -> list[ListeningItem]:
        return [item for item in self.items if isinstance(item, ListeningItem)]

    @property
    def speakings(self) -> list[SpeakingItem]:
        return [item for item in self.items if isinstance(item, SpeakingItem)]

    @property
    def checks(self) -> list[CheckItem]:
        return [item for item in self.items if isinstance(item, CheckItem)]

    @property
    def audio_names(self) -> set[str]:
        used = {item.payload.audio for item in self.listenings}
        return used | {item.payload.audio for item in self.checks if item.payload.audio}


def parse_pack(data: object) -> PackFile | list[Problem]:
    """The pack, or where its JSON does not fit the format."""
    try:
        return PackFile.model_validate(data)
    except ValidationError as error:
        return [
            Problem(
                "V-17" if details["type"].startswith("union_tag") else "V-18",  # unknown `kind`
                _place(data, details["loc"]),
                details["msg"],
            )
            for details in error.errors()
        ]


def _place(data: object, loc: tuple[int | str, ...]) -> str:
    """Path to the bad field. Items are named by their ID, not by their position in the list."""
    parts: list[str] = []
    here: Any = data
    for step in loc:
        if isinstance(here, list) and isinstance(step, int) and step < len(here):
            here = here[step]
            name = None
            if isinstance(here, dict):
                name = here.get("item_id") or here.get("lemma")
            parts.append(str(name or step))
        elif isinstance(here, dict) and step in here:
            here = here[step]
            parts.append(str(step))
        elif step not in ("intro", "listening", "speaking", "check"):  # the union adds its tag
            parts.append(str(step))
    return ".".join(parts) or "pack.json"


# --- Quy tắc (mục 4)


def find_problems(pack: PackFile, audio: Mapping[str, float | None]) -> list[Problem]:
    """Every broken rule. `audio` maps file names to seconds, or None for an unreadable file.

    V-11 and V-07 also compare with other packs: see `clashes`.
    """
    return [
        *_source(pack),
        *_amounts(pack),
        *_required_fields(pack),
        *_words(pack),
        *_speaking(pack),
        *_audio(pack, audio),
        *_dictation(pack),
        *_checks(pack),
        *_both_languages(pack),
    ]


def clashes(pack: PackFile, lemmas: Collection[str], item_ids: Collection[str]) -> list[Problem]:
    """Words and item IDs that another pack already uses."""
    taken = {_plain(lemma) for lemma in lemmas}
    return [
        Problem("V-11", word.lemma, "already taught by another pack")
        for word in pack.target_words
        if _plain(word.lemma) in taken
    ] + [
        Problem("V-07", item.item_id, "item_id already used by another pack")
        for item in pack.items
        if item.item_id in item_ids
    ]


def _source(pack: PackFile) -> Iterator[Problem]:
    for field in ("url", "license", "credit"):
        if _blank(getattr(pack.source, field)):
            yield Problem("V-01", f"source.{field}", "missing")


def _amounts(pack: PackFile) -> Iterator[Problem]:
    for kind, items, want in (
        ("intro", pack.intros, INTRO_AT),
        ("listening", pack.listenings, LISTENING_AT),
        ("speaking", pack.speakings, SPEAKING_AT),
        ("check", pack.checks, [CHECK_POS] * CHECK_COUNT),
    ):
        got = sorted(item.cycle_pos for item in items)
        extra = [pos for pos in got if pos == EXTRA_POS]
        if kind in ("listening", "speaking") and len(extra) != 1:
            yield Problem("V-17", kind, f"need exactly 1 at cycle_pos 6, found {len(extra)}")
        if got != want:
            yield Problem("V-02", kind, f"need cycle_pos {want}, found {got}")

    new_words = Counter(word.introduced_at for word in pack.target_words)
    if new_words != NEW_WORDS:
        found = dict(sorted(new_words.items()))
        yield Problem("V-02", "target_words", f"need {NEW_WORDS} by position, found {found}")

    lengths = {item.item_id: len(item.payload.passage.split()) for item in pack.intros}
    for item_id, length in lengths.items():
        if not PASSAGE_WORDS[0] <= length <= PASSAGE_WORDS[1]:
            yield Problem("V-02", item_id, f"passage has {length} words, need 40-60")
    total = sum(lengths.values())
    if not ARTICLE_WORDS[0] <= total <= ARTICLE_WORDS[1]:
        yield Problem("V-02", "intro", f"the article has {total} words, need 200-300")

    reading = [item for item in pack.checks if item.payload.passage]
    hearing = [item for item in pack.checks if item.payload.audio]
    words = [item for item in pack.checks if not item.payload.passage and not item.payload.audio]
    for name, found_items in (("reading", reading), ("listening", hearing), ("vocabulary", words)):
        if not found_items:
            yield Problem("V-02", "check", f"no {name} question")


def _required_fields(pack: PackFile) -> Iterator[Problem]:
    for item in pack.intros:
        want = {word.lemma for word in pack.target_words if word.introduced_at == item.cycle_pos}
        if _blank(item.payload.passage):
            yield Problem("V-03", item.item_id, "passage is missing")
        if set(item.payload.words) != want or len(item.payload.words) != len(want):
            yield Problem("V-03", item.item_id, f"words must be {sorted(want)}")
    for check in pack.checks:
        if _blank(check.payload.question):
            yield Problem("V-03", check.item_id, "question is missing")
    graded: list[ListeningItem | CheckItem] = [*pack.listenings, *pack.checks]
    for answered in graded:
        if answered.answer is None:
            yield Problem("V-03", answered.item_id, "answer is missing")
        for lang in ("en", "vi"):
            if _blank(getattr(answered, f"explanation_{lang}")):
                yield Problem("V-03", answered.item_id, f"explanation_{lang} is missing")


def _words(pack: PackFile) -> Iterator[Problem]:
    passages: dict[int, list[str]] = {}
    for item in pack.intros:
        passages.setdefault(item.cycle_pos, []).append(item.payload.passage)

    for word in pack.target_words:
        here = passages.get(word.introduced_at, [])
        if not any(_uses(passage, word) for passage in here):
            yield Problem("V-04", word.lemma, f"not in the passage at {word.introduced_at}")
        sentence = word.source_sentence
        if _blank(sentence) or not any(sentence in passage for passage in here):
            yield Problem("V-13", word.lemma, "source_sentence is not in its passage")
        elif not _uses(sentence, word):
            yield Problem("V-13", word.lemma, "source_sentence does not contain the word")
        if word.lemma not in word.accepted_forms:
            yield Problem("V-10", word.lemma, "accepted_forms must include the lemma")
        for form in word.accepted_forms:
            if not tokenize(form):
                yield Problem("V-10", word.lemma, f"form {form!r} has no word in it")
        if _uses(word.meaning_en, word):
            yield Problem("V-16", word.lemma, "meaning_en contains the word itself")
        for other in pack.target_words:
            if other is not word and any(
                _inside(tokenize(small), tokenize(big))
                for small in word.accepted_forms
                for big in other.accepted_forms
            ):
                yield Problem("V-12", word.lemma, f"is part of {other.lemma!r}")

    for rule, field in (("V-09", "meaning_en"), ("V-09", "meaning_vi"), ("V-11", "lemma")):
        values = {word.lemma: getattr(word, field) for word in pack.target_words}
        texts = [getattr(word, field) for word in pack.target_words]
        for text in _repeated(texts):
            shared = [lemma for lemma, value in values.items() if _plain(value) == text]
            yield Problem(rule, ", ".join(shared), f"same {field}: {text!r}")


def _speaking(pack: PackFile) -> Iterator[Problem]:
    for item in pack.speakings:
        turns = item.payload.turns
        known = sum(word.introduced_at <= item.cycle_pos for word in pack.target_words)
        if [turn.turn_index for turn in turns] != [1, 2]:
            yield Problem("V-05", item.item_id, "need exactly turns 1 and 2")
        for turn in turns:
            where = f"{item.item_id} turn {turn.turn_index}"
            for field in ("prompt_en", "reply_en", "reply_vi"):
                if _blank(getattr(turn, field)):
                    yield Problem("V-05", where, f"{field} is missing")
            if not turn.win.ideas:
                yield Problem("V-05", where, "need at least one idea")
            if len({idea.id for idea in turn.win.ideas}) != len(turn.win.ideas):
                yield Problem("V-18", where, "two ideas have the same id")
            if turn.win.min_target_words > known:
                asked = turn.win.min_target_words
                yield Problem("V-06", where, f"asks for {asked} words, only {known} taught so far")


def _audio(pack: PackFile, audio: Mapping[str, float | None]) -> Iterator[Problem]:
    for item_id in _repeated(item.item_id for item in pack.items):
        yield Problem("V-07", item_id, "item_id is used twice")
    for name in sorted(pack.audio_names):
        if name not in audio:
            yield Problem("V-07", name, "file not found")
            continue
        seconds = audio[name]
        if seconds is None:
            yield Problem("V-07", name, "not a readable MP3 file")
        elif not AUDIO_SEC[0] <= seconds <= AUDIO_SEC[1]:
            yield Problem("V-07", name, f"lasts {seconds:.1f} s, need 60-90")
    for item in pack.listenings:
        seconds = audio.get(item.payload.audio)
        said = item.payload.duration_sec
        if seconds is not None and abs(said - seconds) >= DURATION_MARGIN_SEC:
            yield Problem("V-07", item.item_id, f"duration_sec is {said}, file is {seconds:.1f} s")


def _dictation(pack: PackFile) -> Iterator[Problem]:
    for item in pack.listenings:
        payload, sentences = item.payload, item.answer.sentences if item.answer else []
        if payload.sentence_count != DICTATED or len(sentences) != payload.sentence_count:
            yield Problem(
                "V-14", item.item_id, f"need {DICTATED} sentences, found {len(sentences)}"
            )
        for sentence in sentences:
            if len(tokenize(sentence)) < 5:
                yield Problem("V-14", item.item_id, f"fewer than 5 words: {sentence!r}")
            if re.search(r"\d", sentence):
                yield Problem("V-14", item.item_id, f"has a digit: {sentence!r}")
        times = payload.sentence_at
        if len(times) != len(sentences):
            yield Problem("V-14", item.item_id, "sentence_at needs one pair for each sentence")
        edges = [0.0, *(edge for pair in times for edge in pair), float(payload.duration_sec)]
        in_order = all(a <= b for a, b in pairwise(edges))
        if not in_order or any(start >= end for start, end in times):
            yield Problem(
                "V-14", item.item_id, "sentence_at must rise, not overlap and stay inside the audio"
            )


def _checks(pack: PackFile) -> Iterator[Problem]:
    done = {
        _words_of(text)
        for text in (
            *(turn.prompt_en for item in pack.speakings for turn in item.payload.turns),
            *(line for item in pack.listenings if item.answer for line in item.answer.sentences),
        )
    }
    asked: set[tuple[str, str, str]] = set()
    for item in pack.checks:
        payload = item.payload
        question = _words_of(payload.question)
        key = (question, _words_of(payload.passage or ""), payload.audio or "")
        if key in asked or question in done:
            yield Problem("V-08", item.item_id, "this question was already used in the pack")
        asked.add(key)
        if len(set(payload.options)) != len(payload.options):
            yield Problem("V-15", item.item_id, "options repeat")
        if item.answer is not None and item.answer.value not in payload.options:
            yield Problem("V-15", item.item_id, "the answer is not one of the options")


def _both_languages(pack: PackFile) -> Iterator[Problem]:
    """Explanations are in V-03 and replies in V-05."""
    parts: list[tuple[str, object, tuple[str, ...]]] = [
        *((word.lemma, word, ("meaning",)) for word in pack.target_words),
        *((item.item_id, item.payload, ("title", "role")) for item in pack.speakings),
        *(
            (f"{item.item_id} turn {turn.turn_index}", turn, ("hint",))
            for item in pack.speakings
            for turn in item.payload.turns
        ),
    ]
    for where, part, fields in parts:
        for field in fields:
            for lang in ("en", "vi"):
                if _blank(getattr(part, f"{field}_{lang}")):
                    yield Problem("V-16", where, f"{field}_{lang} is missing")


def _uses(text: str, word: TargetWord) -> bool:
    return bool(words_hit(text, {word.lemma: word.accepted_forms}))


def _inside(small: list[str], big: list[str]) -> bool:
    size = len(small)
    return size > 0 and any(big[i : i + size] == small for i in range(len(big) - size + 1))


def _repeated(texts: Iterable[str]) -> list[str]:
    return [text for text, count in Counter(map(_plain, texts)).items() if text and count > 1]


def _plain(text: str) -> str:
    return " ".join(text.casefold().split())


def _words_of(text: str) -> str:
    return " ".join(tokenize(text))


def _blank(text: str) -> bool:
    return not text.strip()
