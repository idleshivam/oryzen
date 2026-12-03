import math
from datetime import datetime, timezone


def _utc_naive(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def clock_hours_remaining(
    free_until: datetime | None,
    completed_at: datetime | None = None,
    now: datetime | None = None,
) -> float | None:
    if free_until is None or completed_at is not None:
        return None
    current_time = _utc_naive(now or datetime.now(timezone.utc))
    return round((_utc_naive(free_until) - current_time).total_seconds() / 3600, 1)


def clock_penalty_exposure(
    free_until: datetime | None,
    daily_rate: float,
    completed_at: datetime | None = None,
    now: datetime | None = None,
) -> float:
    if free_until is None:
        return 0.0
    clock_end = _utc_naive(completed_at) if completed_at else _utc_naive(
        now or datetime.now(timezone.utc)
    )
    overdue_seconds = (clock_end - _utc_naive(free_until)).total_seconds()
    if overdue_seconds <= 0:
        return 0.0
    overdue_days = math.ceil(overdue_seconds / 86400)
    return round(overdue_days * daily_rate, 2)


def clock_escalation(
    free_until: datetime | None,
    completed_at: datetime | None = None,
    now: datetime | None = None,
) -> str | None:
    hours_remaining = clock_hours_remaining(free_until, completed_at, now)
    if hours_remaining is None or hours_remaining >= 48:
        return None
    if hours_remaining <= 24:
        return "CRITICAL"
    return "WARNING"


def highest_escalation(*levels: str | None) -> str | None:
    if "CRITICAL" in levels:
        return "CRITICAL"
    if "WARNING" in levels:
        return "WARNING"
    return None
