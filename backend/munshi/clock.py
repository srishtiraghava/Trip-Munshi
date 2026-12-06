"""Simulated clock so the demo can jump time. Unset => real wall-clock time (tz-aware).

Owner: Member B.
"""
from __future__ import annotations

from datetime import datetime, timezone

_now: datetime | None = None


def get_now() -> datetime:
    return _now or datetime.now(timezone.utc)


def set_now(t: datetime) -> datetime:
    global _now
    _now = t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    return _now


def reset() -> None:
    global _now
    _now = None


def is_simulated() -> bool:
    return _now is not None
