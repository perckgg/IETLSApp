"""Database schema, from docs/new_docs/02_system_architecture.md section 3.1.

Change it only together with an Alembic migration.
"""

from datetime import date, datetime, time
from decimal import Decimal
from enum import StrEnum
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Identity,
    Index,
    MetaData,
    Numeric,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from quest.enums import (
    AiCallStatus,
    AssignmentStatus,
    AttemptMode,
    ItemKind,
    PackStatus,
    Skill,
    Slot,
    UiLang,
    UiMode,
)

type Json = dict[str, Any] | list[Any]


def _values(enum: type[StrEnum]) -> list[str]:
    return [member.value for member in enum]


def _one_of(enum: type[StrEnum], name: str) -> Enum:
    """Text column with a CHECK. Easier to extend in a migration than a native Postgres enum."""
    return Enum(
        enum,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        values_callable=_values,
    )


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {  # noqa: RUF012
        str: Text(),
        datetime: DateTime(timezone=True),
        Json: JSONB(none_as_null=True),
    }


def _user_pk() -> Mapped[UUID]:
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)


def _user_fk() -> Mapped[UUID]:
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"))


class User(Base):
    """Created at first login. Fields set by onboarding are empty until then."""

    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    display_name: Mapped[str]
    discord_user_id: Mapped[str] = mapped_column(unique=True)
    discord_dm_channel_id: Mapped[str | None]
    dm_failed_at: Mapped[datetime | None]
    tz: Mapped[str | None]
    send_time: Mapped[time | None]
    anchor_habit: Mapped[str | None]
    ui_mode: Mapped[UiMode] = mapped_column(
        _one_of(UiMode, "ui_mode"), server_default=UiMode.SYSTEM.value
    )
    ui_lang: Mapped[UiLang] = mapped_column(
        _one_of(UiLang, "ui_lang"), server_default=UiLang.EN.value
    )
    registered_on: Mapped[date | None]
    voice_consent_at: Mapped[datetime | None]
    paused_from: Mapped[date | None]
    paused_until: Mapped[date | None]


class LearnerState(Base):
    """Matches `State` in the business core. Lock this row first, then read anything else."""

    __tablename__ = "learner_states"
    __table_args__ = (
        CheckConstraint("pack_index >= 0", name="pack_index"),
        CheckConstraint("cycle_pos BETWEEN 0 AND 6", name="cycle_pos"),
        CheckConstraint("missed_in_a_row >= 0", name="missed_in_a_row"),
        CheckConstraint("streak >= 0", name="streak"),
        CheckConstraint("reserve_left BETWEEN 0 AND 2", name="reserve_left"),
    )

    user_id: Mapped[UUID] = _user_pk()
    pack_index: Mapped[int] = mapped_column(server_default=text("0"))
    cycle_pos: Mapped[int] = mapped_column(server_default=text("0"))
    missed_in_a_row: Mapped[int] = mapped_column(server_default=text("0"))
    streak: Mapped[int] = mapped_column(server_default=text("0"))
    reserve_left: Mapped[int] = mapped_column(server_default=text("2"))
    last_closed_date: Mapped[date | None]


class SkillResult(Base):
    __tablename__ = "skill_results"
    __table_args__ = (CheckConstraint("correct BETWEEN 0 AND total", name="correct"),)

    user_id: Mapped[UUID] = _user_pk()
    skill: Mapped[Skill] = mapped_column(_one_of(Skill, "skill"), primary_key=True)
    correct: Mapped[int] = mapped_column(server_default=text("0"))
    total: Mapped[int] = mapped_column(server_default=text("0"))


class Pack(Base):
    __tablename__ = "packs"
    __table_args__ = (
        CheckConstraint(
            "status <> 'approved' OR (approved_by IS NOT NULL AND approved_at IS NOT NULL)",
            name="approval",
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    order: Mapped[int] = mapped_column(unique=True)
    topic: Mapped[str]
    title: Mapped[str]
    source_url: Mapped[str]
    license: Mapped[str]
    credit: Mapped[str]
    status: Mapped[PackStatus] = mapped_column(
        _one_of(PackStatus, "status"), server_default=PackStatus.DRAFT.value
    )
    approved_by: Mapped[str | None]
    approved_at: Mapped[datetime | None]


class PackWord(Base):
    __tablename__ = "pack_words"
    __table_args__ = (CheckConstraint("introduced_at BETWEEN 0 AND 6", name="introduced_at"),)

    pack_id: Mapped[str] = mapped_column(
        ForeignKey("packs.id", ondelete="CASCADE"), primary_key=True
    )
    lemma: Mapped[str] = mapped_column(primary_key=True)
    meaning_en: Mapped[str]
    meaning_vi: Mapped[str]
    accepted_forms_json: Mapped[Json]
    source_sentence: Mapped[str]
    introduced_at: Mapped[int]


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (
        CheckConstraint("cycle_pos BETWEEN 0 AND 6", name="cycle_pos"),
        Index(None, "pack_id", "cycle_pos"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    pack_id: Mapped[str] = mapped_column(ForeignKey("packs.id", ondelete="CASCADE"))
    cycle_pos: Mapped[int]
    kind: Mapped[ItemKind] = mapped_column(_one_of(ItemKind, "kind"))
    payload_json: Mapped[Json]
    answer_json: Mapped[Json | None]
    explanation_en: Mapped[str | None]
    explanation_vi: Mapped[str | None]


class DailyAssignment(Base):
    """`steps_json` holds review answers: strip them before sending steps to a client."""

    __tablename__ = "daily_assignments"
    __table_args__ = (
        UniqueConstraint("user_id", "local_date"),
        CheckConstraint("step_index >= 0", name="step_index"),
        CheckConstraint("(status = 'done') = (done_at IS NOT NULL)", name="done_at"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[UUID] = _user_fk()
    local_date: Mapped[date]
    slot: Mapped[Slot] = mapped_column(_one_of(Slot, "slot"))
    # Empty for comeback and review-only days, which belong to no pack.
    pack_id: Mapped[str | None] = mapped_column(ForeignKey("packs.id"))
    steps_json: Mapped[Json]
    step_index: Mapped[int] = mapped_column(server_default=text("0"))
    status: Mapped[AssignmentStatus] = mapped_column(
        _one_of(AssignmentStatus, "status"), server_default=AssignmentStatus.OPEN.value
    )
    sent_at: Mapped[datetime | None]
    reminded_at: Mapped[datetime | None]
    started_at: Mapped[datetime | None]
    # Fixed when the quest is created, so a new time zone only affects later quests.
    closes_at: Mapped[datetime]
    done_at: Mapped[datetime | None]


class Attempt(Base):
    """`graded` is empty while grading runs, then true or false."""

    __tablename__ = "attempts"
    __table_args__ = (
        UniqueConstraint("user_id", "client_attempt_id"),
        Index(None, "assignment_id"),
        CheckConstraint("step_index >= 0", name="step_index"),
        CheckConstraint("turn_index IN (1, 2)", name="turn_index"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[UUID] = _user_fk()
    assignment_id: Mapped[UUID] = mapped_column(
        ForeignKey("daily_assignments.id", ondelete="CASCADE")
    )
    # Empty for steps that cover several items, such as review and check.
    item_id: Mapped[str | None] = mapped_column(ForeignKey("items.id"))
    step_index: Mapped[int]
    turn_index: Mapped[int | None]
    mode: Mapped[AttemptMode | None] = mapped_column(_one_of(AttemptMode, "mode"))
    client_attempt_id: Mapped[UUID]
    response_json: Mapped[Json | None]
    transcript: Mapped[str | None]
    duration_sec: Mapped[float | None]
    graded: Mapped[bool | None]
    passed: Mapped[bool | None]
    feedback_json: Mapped[Json | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class WordCard(Base):
    __tablename__ = "word_cards"
    __table_args__ = (Index(None, "user_id", "due_at"),)

    user_id: Mapped[UUID] = _user_pk()
    lemma: Mapped[str] = mapped_column(primary_key=True)
    fsrs_state: Mapped[Json]
    due_at: Mapped[datetime]


class AiUsage(Base):
    """One row per AI call, failed calls included.

    Deleting a learner keeps the cost but cuts the link to them.
    """

    __tablename__ = "ai_usage_ledger"
    __table_args__ = (Index(None, "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    attempt_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("attempts.id", ondelete="SET NULL"), index=True
    )
    feature: Mapped[str]
    model: Mapped[str]
    tokens_in: Mapped[int]
    tokens_out: Mapped[int]
    audio_sec: Mapped[float]
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6))
    status: Mapped[AiCallStatus] = mapped_column(_one_of(AiCallStatus, "status"))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Event(Base):
    """Append-only. Write through `quest.events.record_event`, never directly."""

    __tablename__ = "events"
    __table_args__ = (Index(None, "user_id", "at"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    user_id: Mapped[UUID] = _user_fk()
    type: Mapped[str]
    at: Mapped[datetime]
    data_json: Mapped[Json]
