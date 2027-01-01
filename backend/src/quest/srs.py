"""Word review schedule: pure functions around `fsrs`, no HTTP and no database (NFR-01)."""

from datetime import UTC, datetime
from typing import Any, cast

from fsrs import Card, Rating, Scheduler
from fsrs.card import CardDict

type CardState = dict[str, Any]

# Empty learning steps make one day the shortest interval. Fuzzing is random and on by default;
# without it the same answers always give the same schedule (D-17).
_SCHEDULER = Scheduler(learning_steps=(), relearning_steps=(), enable_fuzzing=False)


def learn(known: bool, now: datetime) -> tuple[CardState, datetime]:
    """State and due time of a new card. `known`: the learner pressed "I know this" (D-05)."""
    now = now.astimezone(UTC)
    # Both values are given because the library would otherwise read the real clock.
    # The ID is unused: a card is identified by learner and lemma.
    return _rate(Card(card_id=0, due=now), Rating.Easy if known else Rating.Good, now)


def review(state: CardState, correct: bool, now: datetime) -> tuple[CardState, datetime]:
    """State and due time after one review (D-05)."""
    card = Card.from_dict(cast(CardDict, state))
    return _rate(card, Rating.Good if correct else Rating.Again, now.astimezone(UTC))


def _rate(card: Card, rating: Rating, now: datetime) -> tuple[CardState, datetime]:
    card, _ = _SCHEDULER.review_card(card, rating, now)
    return dict(card.to_dict()), card.due
