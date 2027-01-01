"""Word cards in the database: what to review today, and what each answer changes.

Call these inside the transaction that already holds the learner's lock (`open_quest`,
`run_schedule`, `advance_step`), so a card is never updated twice at once.
"""

from collections.abc import Mapping
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from quest import calendar, srs
from quest.daily import QuestPlan
from quest.enums import Slot
from quest.models import WordCard

MAX_REVIEW_WORDS = 3


def words_to_review(session: Session, user_id: UUID, plan: QuestPlan) -> list[str]:
    """At most 3 words, the earliest due first (FR-03).

    Comeback and review-only days have nothing but review, so they also take words that are not
    due yet (D-12). How many words are overdue is never computed, so it cannot leak (FR-14).
    """
    query = select(WordCard.lemma).where(WordCard.user_id == user_id)
    if plan.slot not in (Slot.COMEBACK, Slot.REVIEW):
        query = query.where(WordCard.due_at < calendar.end_of_day(plan.local_date, plan.tz))
    return list(
        session.scalars(query.order_by(WordCard.due_at, WordCard.lemma).limit(MAX_REVIEW_WORDS))
    )


def add_words(session: Session, user_id: UUID, known: Mapping[str, bool], now: datetime) -> None:
    """Create a card for each new word. A word that already has a card keeps its schedule."""
    for lemma, is_known in known.items():
        state, due_at = srs.learn(is_known, now)
        session.execute(
            insert(WordCard)
            .values(user_id=user_id, lemma=lemma, fsrs_state=state, due_at=due_at)
            .on_conflict_do_nothing(index_elements=["user_id", "lemma"])
        )


def record_reviews(
    session: Session, user_id: UUID, correct: Mapping[str, bool], now: datetime
) -> None:
    """Move each reviewed card to its next date. Every word must already have a card."""
    for lemma, is_correct in correct.items():
        card = session.get_one(WordCard, (user_id, lemma), populate_existing=True)
        card.fsrs_state, card.due_at = srs.review(dict(card.fsrs_state), is_correct, now)
