from __future__ import annotations

from datetime import date, datetime, timezone


def aware(dt: datetime | None) -> datetime | None:
    """SQLite hands datetimes back without a zone; every stored time is UTC."""
    return dt if dt is None or dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def clean(text: str | None, limit: int) -> str:
    return " ".join((text or "").split())[:limit]


def local(dt: datetime | None, fmt: str = "%H:%M") -> str:
    return aware(dt).astimezone().strftime(fmt) if dt else "-"


def parse_date(text: str | None) -> date | None:
    try:
        return date.fromisoformat(text) if text else None
    except ValueError:
        return None


def num(x: float) -> str:
    """12.0 -> 12, 2.50 -> 2.5"""
    return f"{x:.2f}".rstrip("0").rstrip(".")
