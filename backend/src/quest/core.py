"""Business core: pure functions, no HTTP and no database (NFR-01).

This is the contract of 02_system_architecture.md, section 4.1. Code decides quests, streaks,
shields and target words. Nothing here depends on an LLM.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace

from quest.enums import Slot

CYCLE = (
    Slot.LISTENING,
    Slot.SPEAKING,
    Slot.LISTENING,
    Slot.SPEAKING,
    Slot.SPEAKING,
    Slot.CHECK,
    Slot.EXTRA,
)
WEEKLY_RESERVE = 2


@dataclass(frozen=True)
class State:
    pack_index: int = 0
    cycle_pos: int = 0  # vị trí trong CYCLE, 0..6
    missed_in_a_row: int = 0
    streak: int = 0
    reserve_left: int = WEEKLY_RESERVE


def choose_slot(s: State, pack_count: int, has_cards: bool) -> Slot:
    """has_cards: the learner has at least one word card. Without one there is nothing to
    review, so no comeback quest is given (D-12)."""
    if s.missed_in_a_row >= 2 and has_cards:
        return Slot.COMEBACK
    if s.pack_index >= pack_count:
        return Slot.REVIEW
    return CYCLE[s.cycle_pos]


def complete(s: State, slot: Slot) -> State:
    """Call as soon as the last step is submitted."""
    s = replace(s, streak=s.streak + 1, missed_in_a_row=0)
    if slot in (Slot.COMEBACK, Slot.REVIEW):
        return s  # không đẩy chu kỳ
    if s.cycle_pos + 1 < len(CYCLE):
        return replace(s, cycle_pos=s.cycle_pos + 1)
    return replace(s, pack_index=s.pack_index + 1, cycle_pos=0)


def close_day(s: State, missed: bool, next_is_monday: bool) -> State:
    """Call when a day closes. missed is False when the quest was done or never given, when the
    learner was paused, and on the registration day."""
    if missed:
        s = replace(s, missed_in_a_row=s.missed_in_a_row + 1)
        if s.reserve_left > 0:
            s = replace(s, reserve_left=s.reserve_left - 1)
        else:
            s = replace(s, streak=0)
    return replace(s, reserve_left=WEEKLY_RESERVE) if next_is_monday else s


def pick_extra(results: Mapping[Slot, tuple[int, int]]) -> Slot:
    """results[skill] = (correct, total). A tie goes to Speaking."""

    def score(skill: Slot) -> float:
        correct, total = results.get(skill, (0, 0))
        return (correct + 2) / (total + 4)

    return min((Slot.SPEAKING, Slot.LISTENING), key=score)


def tokenize(text: str) -> list[str]:
    """Lower case. Anything but letters, digits and straight quotes ends a word (D-07)."""
    text = text.lower().replace("\u2019", "'")
    words = (t.strip("'") for t in re.findall(r"[^\W_]+(?:'[^\W_]+)*", text))
    return [w.removesuffix("'s") for w in words if w]


def words_hit(transcript: str, forms: Mapping[str, Iterable[str]]) -> set[str]:
    """Count target words in code, never by asking the LLM. Accepts multi-word phrases."""
    tokens = tokenize(transcript)

    def said(form: str) -> bool:
        want = tokenize(form)
        n = len(want)
        return n > 0 and any(tokens[i : i + n] == want for i in range(len(tokens) - n + 1))

    return {word for word, accepted in forms.items() if any(said(f) for f in accepted)}
