import ast
import sys
from collections.abc import Iterator
from datetime import UTC, date, datetime, time
from pathlib import Path

import pytest

from quest import calendar, core, grading, srs
from quest.core import CYCLE, State, choose_slot, pick_extra, words_hit
from quest.enums import Slot

DAYS = 14
PACKS = 2


def expected(history: list[bool], weekday: int) -> tuple[State, bool]:
    """A second model, written from the rules in words instead of day-by-day updates.

    `history[d]` tells whether day d was done; day 0 is the registration day and falls on
    `weekday`. Returns the state after the last day closed, and whether the learner has cards.
    """
    week = [(weekday + d) // 7 for d in range(len(history) + 1)]
    missed = [d for d, done in enumerate(history) if not done and d > 0]
    # The first two missed days of a calendar week are covered by shields.
    uncovered = [d for i, d in enumerate(missed) if i >= 2 and week[missed[i - 2]] == week[d]]
    since = uncovered[-1] if uncovered else -1
    in_cycle = 0
    for d, done in enumerate(history):
        comeback = d >= 2 and not history[d - 1] and not history[d - 2] and in_cycle > 0
        # Day 0 cannot be missed, so two missed days in a row need d >= 3.
        in_cycle += done and not (comeback and d >= 3)
    trailing = next((i for i, done in enumerate(reversed(history)) if done), len(history))
    used = sum(week[d] == week[len(history)] for d in missed)
    state = State(
        pack_index=in_cycle // len(CYCLE),
        cycle_pos=in_cycle % len(CYCLE),
        missed_in_a_row=min(trailing, max(len(history) - 1, 0)),
        streak=sum(history[since + 1 :]),
        reserve_left=max(2 - used, 0),
    )
    return state, any(history)


def every_history(weekday: int) -> Iterator[tuple[list[bool], State, bool]]:
    """Walk all 2^14 histories as a tree, so shared beginnings are computed once."""
    stack: list[tuple[list[bool], State, bool]] = [([], State(), False)]
    while stack:
        history, state, has_cards = stack.pop()
        yield history, state, has_cards
        day = len(history)
        if day == DAYS:
            continue
        slot = choose_slot(state, PACKS, has_cards)
        assert slot is not Slot.REVIEW, "two packs must last 14 days"
        assert has_cards or slot is not Slot.COMEBACK
        monday_next = (weekday + day + 1) % 7 == 0
        for done in (True, False):
            after = core.complete(state, slot) if done else state
            after = core.close_day(after, not done and day > 0, monday_next)
            stack.append(([*history, done], after, has_cards or done))


@pytest.mark.req("FR-04", "FR-12", "FR-13")
@pytest.mark.parametrize("weekday", range(7))
def test_all_14_day_histories_match_the_second_model(weekday: int) -> None:
    full = 0
    for history, state, has_cards in every_history(weekday):
        assert (state, has_cards) == expected(history, weekday), history
        full += len(history) == DAYS
    assert full == 2**DAYS


@pytest.mark.req("FR-04")
def test_a_pack_follows_the_cycle_then_the_next_pack_starts() -> None:
    state, seen = State(), []
    for _ in range(8):
        slot = choose_slot(state, PACKS, has_cards=True)
        seen.append(slot)
        state = core.complete(state, slot)
    assert seen == [*CYCLE, Slot.LISTENING]
    assert (state.pack_index, state.cycle_pos) == (1, 1)


@pytest.mark.req("FR-04")
def test_without_packs_left_only_review_is_given() -> None:
    state = State(pack_index=PACKS)
    assert choose_slot(state, PACKS, has_cards=True) is Slot.REVIEW
    assert core.complete(state, Slot.REVIEW).cycle_pos == 0


@pytest.mark.parametrize(
    ("results", "slot"),
    [
        ({}, Slot.SPEAKING),
        ({Slot.LISTENING: (3, 6), Slot.SPEAKING: (3, 6)}, Slot.SPEAKING),
        ({Slot.LISTENING: (1, 6), Slot.SPEAKING: (3, 6)}, Slot.LISTENING),
        ({Slot.LISTENING: (6, 6), Slot.SPEAKING: (3, 6)}, Slot.SPEAKING),
        ({Slot.LISTENING: (0, 1)}, Slot.LISTENING),
    ],
)
def test_bonus_quest_trains_the_weaker_skill(
    results: dict[Slot, tuple[int, int]], slot: Slot
) -> None:
    assert pick_extra(results) is slot


FORMS = {
    "heat island": ["heat island", "heat islands"],
    "absorb": ["absorb", "absorbs", "absorbed", "absorbing"],
}


@pytest.mark.parametrize(
    ("transcript", "hit"),
    [
        # 03_content_pedagogy_spec.md, section 8.5
        ("Our city is a heat-island, really.", {"heat island"}),
        ("“Heat islands” are getting hotter.", {"heat island"}),
        ("The heat island’s centre is the hottest part.", {"heat island"}),
        ("It is an island of heat.", set()),
        ("The heat on this island is terrible.", set()),
        # Other punctuation and word boundaries
        ("Roofs ABSORB heat", {"absorb"}),
        ("they absorb…then release", {"absorb"}),
        ("they absorb...then release", {"absorb"}),
        ("(absorbing)", {"absorb"}),
        ("'absorbed'", {"absorb"}),
        ("‘absorbs’", {"absorb"}),
        ("roofs absorb—slowly", {"absorb"}),
        ("absorber", set()),
        ("reabsorb", set()),
        ("heat", set()),
        ("heat, island", {"heat island"}),
        ("a heat island absorbs", {"heat island", "absorb"}),
        ("", set()),
    ],
)
def test_target_words_are_found_in_any_punctuation(transcript: str, hit: set[str]) -> None:
    assert words_hit(transcript, FORMS) == hit


@pytest.mark.req("NFR-01")
def test_the_core_imports_no_http_or_database_code() -> None:
    for module in (core, calendar, srs, grading):
        assert module.__file__ is not None
        tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
        roots = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots |= {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                roots.add(node.module or "")
        allowed = {name for name in roots if name.split(".")[0] in sys.stdlib_module_names}
        assert roots - allowed <= {"quest.enums", "fsrs", "fsrs.card"}


VN = "Asia/Ho_Chi_Minh"


def test_a_day_closes_at_half_past_midnight_local_time() -> None:
    assert calendar.closing_time(date(2027, 1, 4), VN) == datetime(2027, 1, 4, 17, 30, tzinfo=UTC)


@pytest.mark.parametrize(
    ("send_time", "utc_hour", "utc_minute", "allowed"),
    [
        (time(20), 12, 59, False),
        (time(20), 13, 0, True),
        (time(20), 16, 0, True),
        (time(20), 16, 1, False),
        (time(0, 10), 17, 15, False),  # 00:15 in Vietnam: wait for 00:30
        (time(0, 10), 17, 30, True),
    ],
)
def test_schedule_window(send_time: time, utc_hour: int, utc_minute: int, allowed: bool) -> None:
    now = datetime(2027, 1, 4, utc_hour, utc_minute, tzinfo=UTC)
    assert calendar.may_assign_on_schedule(now, send_time, VN) is allowed


def test_schedule_window_counts_real_hours_when_clocks_change() -> None:
    # New York, 14 March 2027: 02:00 jumps to 03:00, so 01:00 plus 3 real hours is 05:00.
    at_five = datetime(2027, 3, 14, 9, 0, tzinfo=UTC)
    assert calendar.may_assign_on_schedule(at_five, time(1), "America/New_York")


@pytest.mark.parametrize(
    ("start", "end", "paused"),
    [
        (None, None, False),
        (date(2027, 1, 4), None, True),
        (date(2027, 1, 5), None, False),
        (date(2027, 1, 1), date(2027, 1, 4), True),
        (date(2027, 1, 1), date(2027, 1, 3), False),
    ],
)
def test_pause_includes_both_ends(start: date | None, end: date | None, paused: bool) -> None:
    assert calendar.is_paused(date(2027, 1, 4), start, end) is paused
