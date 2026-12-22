"""Site sensors. Anything that can make an HTTP request can report a number: a tank level board, a freezer probe,
a bridge reading the inverter. Each sensor has its own token; a reading is one row. ARKOS only watches: nothing
here switches anything.

Which hardware sends the readings is not decided here and needs real boards to finish; this is the receiving half.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta
from typing import Any, Optional

from sqlmodel import select

from .. import security
from ..models import Reading, Sensor, utcnow
from .util import aware, clean, num

AREAS = ("power", "water", "temp", "site")
KEEP_DAYS = 400


def set_sensor(s, key: str, name: str | None = None, area: str | None = None, unit: str | None = None,
               low: float | None = None, high: float | None = None, stale_minutes: int | None = None,
               depletes: bool | None = None, active: bool | None = None, new_token: bool = False) -> tuple[Sensor, str | None]:
    """Create or change a sensor. A token is returned once, when the sensor is created or a new one is asked for."""
    key = clean(key, 40).lower().replace(" ", "-")
    if not key or not all(c.isalnum() or c in ".-_" for c in key):
        raise ValueError("key uses letters, digits, dot, dash and underscore, e.g. water.tank")
    sn = s.exec(select(Sensor).where(Sensor.key == key)).first()
    token = None
    if sn is None:
        sn = Sensor(key=key, name=clean(name, 40) or key)
        new_token = True
    if name is not None:
        sn.name = clean(name, 40) or key
    if area is not None:
        if area not in AREAS:
            raise ValueError(f"area is one of {', '.join(AREAS)}")
        sn.area = area
    if unit is not None:
        sn.unit = clean(unit, 8)
    for field, value in (("low", low), ("high", high)):
        if value is not None:
            setattr(sn, field, float(value))
    if stale_minutes is not None:
        if not 1 <= stale_minutes <= 100_000:
            raise ValueError("stale_minutes is between 1 and 100000")
        sn.stale_minutes = stale_minutes
    if depletes is not None:
        sn.depletes = depletes
    if active is not None:
        sn.active = active
    if new_token:
        token = secrets.token_urlsafe(24)
        sn.token_sha256 = security.hash_token(token)
    s.add(sn)
    return sn, token


def record(s, key: str, token: str, value: float, at: datetime | None = None) -> Reading:
    sn = s.exec(select(Sensor).where(Sensor.key == key)).first()
    if sn is None or not sn.active or not token or not secrets.compare_digest(sn.token_sha256, security.hash_token(token)):
        raise PermissionError("unknown sensor or wrong token")
    if value != value or abs(value) > 1e12:
        raise ValueError("value must be a finite number")
    r = Reading(sensor_id=sn.id, value=float(value), at=at or utcnow())
    s.add(r)
    return r


def _days_left(rows: list[Reading], now: datetime) -> Optional[float]:
    """For a stock that runs down (tank, propane): days until zero at the average fall over the last week."""
    week = [r for r in rows if aware(r.at) >= now - timedelta(days=7)]
    if len(week) < 2:
        return None
    span = (aware(week[-1].at) - aware(week[0].at)).total_seconds() / 86400
    fall = week[0].value - week[-1].value
    if span < 2 or fall <= 0:
        return None
    return week[-1].value / (fall / span)


def view(s, now: datetime | None = None) -> list[dict[str, Any]]:
    now = now or utcnow()
    out = []
    for sn in s.exec(select(Sensor).where(Sensor.active == True).order_by(Sensor.area, Sensor.name)):  # noqa: E712
        rows = s.exec(select(Reading).where(Reading.sensor_id == sn.id, Reading.at >= now - timedelta(days=7))
                      .order_by(Reading.at)).all()
        last = rows[-1] if rows else s.exec(select(Reading).where(Reading.sensor_id == sn.id)
                                            .order_by(Reading.at.desc()).limit(1)).first()
        age_min = None if last is None else (now - aware(last.at)).total_seconds() / 60
        stale = last is None or age_min > sn.stale_minutes
        state = "ok"
        if last is None:
            state = "never"
        elif stale:
            state = "stale"
        elif sn.low is not None and last.value < sn.low:
            state = "low"
        elif sn.high is not None and last.value > sn.high:
            state = "high"
        days = _days_left(rows, now) if sn.depletes and not stale else None
        out.append({"key": sn.key, "name": sn.name, "area": sn.area, "unit": sn.unit, "low": sn.low, "high": sn.high,
                    "value": None if last is None else last.value,
                    "text": "-" if last is None else (f"{num(last.value)}{sn.unit}" if sn.unit in ("%", "°F", "°C")
                                                      else f"{num(last.value)} {sn.unit}".strip()),
                    "age_minutes": None if age_min is None else round(age_min), "state": state,
                    "days_left": None if days is None else round(days, 1),
                    "day": [r.value for r in rows if aware(r.at) >= now - timedelta(days=1)][-48:]})
    return out


def prune(s, now: datetime | None = None) -> int:
    old = s.exec(select(Reading).where(Reading.at < (now or utcnow()) - timedelta(days=KEEP_DAYS))).all()
    for r in old:
        s.delete(r)
    return len(old)
