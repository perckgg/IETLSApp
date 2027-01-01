"""Closed sets of values shared by the business core and the database schema."""

from enum import StrEnum


class Slot(StrEnum):
    LISTENING = "listening"
    SPEAKING = "speaking"
    CHECK = "check"
    EXTRA = "extra"  # bài bổ sung cho kỹ năng yếu hơn
    COMEBACK = "comeback"  # Nhiệm vụ Tái đồng bộ
    REVIEW = "review"  # hết gói: chỉ ôn từ


class Skill(StrEnum):
    LISTENING = "listening"
    SPEAKING = "speaking"
    VOCAB = "vocab"


class UiMode(StrEnum):
    SYSTEM = "system"
    MINIMAL = "minimal"


class UiLang(StrEnum):
    EN = "en"
    VI = "vi"


class PackStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"


class ItemKind(StrEnum):
    """No `extra`: bonus items use their real kind with cycle_pos 6 (D-23)."""

    INTRO = "intro"
    LISTENING = "listening"
    SPEAKING = "speaking"
    CHECK = "check"


class AssignmentStatus(StrEnum):
    OPEN = "open"
    DONE = "done"
    MISSED = "missed"


class AttemptMode(StrEnum):
    VOICE = "voice"
    TEXT = "text"


class AiCallStatus(StrEnum):
    OK = "ok"
    INVALID = "invalid"  # trả về sai schema
    TIMEOUT = "timeout"
    ERROR = "error"
