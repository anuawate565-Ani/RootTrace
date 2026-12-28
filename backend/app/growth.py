from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def _practice_date(value: datetime) -> date:
    # SQLite returns naive UTC timestamps.
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(IST).date()


def practice_growth(times: Iterable[datetime], now: datetime) -> dict[str, int | bool]:
    today = _practice_date(now)
    days = {day for day in map(_practice_date, times) if day <= today}
    previous = None
    streak = best = 0
    for day in sorted(days):
        streak = streak + 1 if previous and (day - previous).days == 1 else 1
        best = max(best, streak)
        previous = day
    if previous and (today - previous).days > 1:
        streak = 0
    return {"days": len(days), "streak": streak, "best": best, "today": today in days}
