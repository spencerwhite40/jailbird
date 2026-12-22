"""People: who is on the site, who is out, who is overdue. A person signs out with a place and a return time; if
that time passes (plus a grace period) it becomes a NEEDS SOMEONE item on every board."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Optional

from sqlmodel import select

from ..models import Person, Trip, utcnow
from . import auth
from .util import aware, clean, local

GRACE_MINUTES = 15
DEFAULT_PLACES = ["North field", "Creek", "Barn", "Woodlot", "Gate"]


def set_person(s, name: str, level: str | None = None, pin: str | None = None, family: bool | None = None,
               active: bool | None = None) -> Person:
    name = clean(name, 24)
    if not name:
        raise ValueError("a person needs a name")
    p = s.exec(select(Person).where(Person.name == name)).first()
    new = p is None
    if new:
        p = Person(name=name)
    if level is not None:
        if level not in auth.LEVELS:
            raise ValueError(f"level is one of {', '.join(auth.LEVELS)}")
        p.level = level
    if family is not None:
        p.family = family
    if active is not None:
        p.active = active
    if pin is not None:
        auth.set_pin(p, pin)
    if p.level != "simple" and p.pin_hash is None:
        raise ValueError(f"{p.level} level needs a PIN (only the simple level may go without one)")
    if p.level == "admin" and pin is None and new:
        raise ValueError("an admin needs a PIN")
    s.add(p)
    return p


def view(p: Person) -> dict[str, Any]:
    return {"id": p.id, "name": p.name, "level": p.level, "family": p.family, "active": p.active,
            "has_pin": p.pin_hash is not None, "last_seen": aware(p.last_seen).isoformat() if p.last_seen else None}


def open_trip(s, person: str) -> Optional[Trip]:
    return s.exec(select(Trip).where(Trip.person == person, Trip.returned_at == None)  # noqa: E711
                  .order_by(Trip.left_at.desc())).first()


def parse_back_by(text: str, now: datetime | None = None) -> datetime:
    """HH:MM in local time. A time already past today means tomorrow."""
    now_local = (now or utcnow()).astimezone()
    try:
        hh, mm = text.strip().replace(".", ":").split(":")
        t = now_local.replace(hour=int(hh), minute=int(mm), second=0, microsecond=0)
    except (ValueError, AttributeError):
        raise ValueError("back-by time is HH:MM, for example 16:00")
    if t <= now_local:
        t += timedelta(days=1)
    return t.astimezone(utcnow().tzinfo)


def leave(s, person: str, place: str, back_by: datetime, with_whom: str = "") -> Trip:
    place = clean(place, 40)
    if not place:
        raise ValueError("say where you are going")
    cur = open_trip(s, person)
    if cur:
        cur.returned_at = utcnow()          # leaving again closes the earlier sign-out
        s.add(cur)
    t = Trip(person=person, place=place, back_by=back_by, with_whom=clean(with_whom, 40))
    s.add(t)
    return t


def back(s, person: str) -> Optional[Trip]:
    cur = open_trip(s, person)
    if cur:
        cur.returned_at = utcnow()
        s.add(cur)
    return cur


def extend(s, person: str, minutes: int = 60) -> Optional[Trip]:
    cur = open_trip(s, person)
    if cur:
        cur.back_by = max(aware(cur.back_by), utcnow()) + timedelta(minutes=minutes)
        s.add(cur)
    return cur


def overdue(trip: Trip, now: datetime, grace: int = GRACE_MINUTES) -> bool:
    return trip.returned_at is None and now > aware(trip.back_by) + timedelta(minutes=grace)


def board(s, cfg: dict, now: datetime | None = None) -> dict[str, Any]:
    now = now or utcnow()
    grace = int(cfg.get("grace_minutes", GRACE_MINUTES))
    people = s.exec(select(Person).where(Person.active == True).order_by(Person.name)).all()  # noqa: E712
    trips = {t.person: t for t in s.exec(select(Trip).where(Trip.returned_at == None).order_by(Trip.left_at))}  # noqa: E711
    rows = []
    for name in sorted(set(p.name for p in people) | set(trips)):
        p = next((x for x in people if x.name == name), None)
        t = trips.get(name)
        rows.append({
            "name": name, "level": p.level if p else "-", "out": t is not None,
            "place": t.place if t else "", "with": t.with_whom if t else "",
            "back_by": local(t.back_by) if t else "", "left": local(t.left_at) if t else "",
            "overdue": bool(t and overdue(t, now, grace)), "trip_id": t.id if t else None,
            "last_seen": aware(p.last_seen).isoformat() if p and p.last_seen else None,
        })
    out = [r for r in rows if r["out"]]
    return {"people": rows, "total": len(rows), "out": len(out), "in": len(rows) - len(out),
            "overdue": [r for r in out if r["overdue"]], "on_watch": cfg.get("on_watch") or "",
            "places": cfg.get("places") or DEFAULT_PLACES, "grace_minutes": grace}
