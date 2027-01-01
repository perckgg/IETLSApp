"""Event log behind M1-M4 (FR-19). The list mirrors 02_system_architecture.md section 3.3."""

from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy.orm import Session

from quest.models import Event

type EventValue = str | int | bool | UUID | date | datetime | None


class EventType(StrEnum):
    ASSIGNMENT_CREATED = "assignment_created"
    QUEST_STARTED = "quest_started"
    STEP_SUBMITTED = "step_submitted"
    QUEST_COMPLETED = "quest_completed"
    DAY_CLOSED = "day_closed"
    REMINDER_SENT = "reminder_sent"
    REMINDER_FAILED = "reminder_failed"
    EVIDENCE_MISMATCH = "evidence_mismatch"
    PAUSED = "paused"
    RESUMED = "resumed"
    PACKS_EXHAUSTED = "packs_exhausted"


FIELDS: dict[EventType, frozenset[str]] = {
    EventType.ASSIGNMENT_CREATED: frozenset({"assignment_id", "local_date", "slot", "by"}),
    EventType.QUEST_STARTED: frozenset({"assignment_id"}),
    EventType.STEP_SUBMITTED: frozenset(
        {"assignment_id", "step_index", "kind", "turn_index", "attempt_id"}
    ),
    EventType.QUEST_COMPLETED: frozenset({"assignment_id", "local_date", "slot"}),
    EventType.DAY_CLOSED: frozenset({"local_date", "outcome", "reserve_used", "streak"}),
    EventType.REMINDER_SENT: frozenset({"assignment_id", "nth", "planned_at"}),
    EventType.REMINDER_FAILED: frozenset({"assignment_id", "discord_code"}),
    EventType.EVIDENCE_MISMATCH: frozenset({"attempt_id", "idea_id"}),
    EventType.PAUSED: frozenset({"paused_from", "paused_until"}),
    EventType.RESUMED: frozenset({"paused_from", "paused_until"}),
    EventType.PACKS_EXHAUSTED: frozenset({"pack_count"}),
}


def _to_json(value: EventValue) -> str | int | bool | None:
    if isinstance(value, date):  # datetime is a date too
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    return value


def record_event(
    session: Session, user_id: UUID, type_: EventType, at: datetime, **data: EventValue
) -> None:
    """Add an event to the current transaction, so it commits with the change it describes.

    Only the fields listed for the type are accepted. That keeps the metrics complete and keeps
    transcripts, answers and tokens out of the log.
    """
    if at.tzinfo is None:
        raise ValueError("event time must carry a time zone")
    if data.keys() != FIELDS[type_]:
        raise ValueError(
            f"{type_} needs exactly {sorted(FIELDS[type_])}, got {sorted(data.keys())}"
        )
    session.add(
        Event(
            user_id=user_id,
            type=type_.value,
            at=at,
            data_json={key: _to_json(value) for key, value in data.items()},
        )
    )
