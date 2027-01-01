"""AI usage ledger (FR-19): one row per call, failed calls included."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from quest.enums import AiCallStatus
from quest.models import AiUsage


def record_ai_usage(
    session: Session,
    *,
    user_id: UUID,
    attempt_id: UUID | None,
    feature: str,
    model: str,
    status: AiCallStatus,
    at: datetime,
    tokens_in: int = 0,
    tokens_out: int = 0,
    audio_sec: float = 0.0,
    cost_usd: Decimal = Decimal(0),
) -> None:
    """Write after the call has returned or failed, never in a transaction held open around it."""
    if at.tzinfo is None:
        raise ValueError("ledger time must carry a time zone")
    session.add(
        AiUsage(
            user_id=user_id,
            attempt_id=attempt_id,
            feature=feature,
            model=model,
            status=status,
            created_at=at,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            audio_sec=audio_sec,
            cost_usd=cost_usd,
        )
    )
