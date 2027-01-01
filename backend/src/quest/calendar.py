"""Learning days on the learner's own clock. Pure functions: callers pass the current time."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

GRACE_END = time(0, 30)  # ai đang làm dở lúc nửa đêm có thêm 30 phút
LATEST_START = timedelta(hours=3)  # D-13


def local_date(now: datetime, tz: str) -> date:
    return now.astimezone(ZoneInfo(tz)).date()


def _moment(day: date, clock: time, tz: str) -> datetime:
    """In UTC, because Python ignores clock changes when two times share a time zone."""
    return datetime.combine(day, clock, ZoneInfo(tz)).astimezone(UTC)


def closing_time(day: date, tz: str) -> datetime:
    """A day closes at 00:30 the next morning."""
    return _moment(day + timedelta(days=1), GRACE_END, tz)


def end_of_day(day: date, tz: str) -> datetime:
    """Local midnight after `day`. A card due before this moment is due on that day, whatever
    the hour (D-17)."""
    return _moment(day + timedelta(days=1), time(0), tz)


def may_assign_on_schedule(now: datetime, send_time: time, tz: str) -> bool:
    """Whether the scheduler may hand out today's quest now: on time, or at most 3 hours late.

    A send time before 00:30 waits until 00:30, when the previous day closes.
    """
    planned = _moment(local_date(now, tz), max(send_time, GRACE_END), tz)
    return timedelta(0) <= now - planned <= LATEST_START


def is_paused(day: date, paused_from: date | None, paused_until: date | None) -> bool:
    """Both ends are included. Without an end, the pause lasts until the learner resumes."""
    if paused_from is None or day < paused_from:
        return False
    return paused_until is None or day <= paused_until
