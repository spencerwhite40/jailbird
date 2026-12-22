"""Upkeep jobs (every N days) and the site's event and repair log."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from sqlmodel import select

from ..models import SiteEvent, UpkeepJob
from .util import aware, clean, local, parse_date

EVENT_KINDS = ("event", "repair", "upkeep")


def set_job(s, name: str, every_days: int | None = None, last_done: str | None = None, note: str | None = None,
            active: bool | None = None) -> UpkeepJob:
    name = clean(name, 40)
    if not name:
        raise ValueError("a job needs a name")
    j = s.exec(select(UpkeepJob).where(UpkeepJob.name == name)).first() or UpkeepJob(name=name)
    if every_days is not None:
        if not 1 <= every_days <= 3650:
            raise ValueError("every_days is between 1 and 3650")
        j.every_days = every_days
    if last_done is not None:
        if last_done and not parse_date(last_done):
            raise ValueError("last_done is YYYY-MM-DD")
        j.last_done = last_done or None
    if note is not None:
        j.note = clean(note, 200)
    if active is not None:
        j.active = active
    s.add(j)
    return j


def jobs(s, today: date) -> list[dict[str, Any]]:
    out = []
    for j in s.exec(select(UpkeepJob).where(UpkeepJob.active == True)):  # noqa: E712
        last = parse_date(j.last_done)
        due = last + timedelta(days=j.every_days) if last else today
        out.append({"id": j.id, "name": j.name, "every_days": j.every_days, "last_done": j.last_done, "note": j.note,
                    "due": due.isoformat(), "due_in_days": (due - today).days, "overdue": due < today,
                    "never_done": last is None})
    out.sort(key=lambda r: r["due_in_days"])
    return out


def done(s, job_id: str, who: str, today: date) -> UpkeepJob:
    j = s.get(UpkeepJob, job_id)
    if j is None or not j.active:
        raise ValueError("no such job")
    j.last_done = today.isoformat()
    s.add(j)
    s.add(SiteEvent(kind="upkeep", title=j.name, who=clean(who, 24)))
    return j


def add_event(s, kind: str, title: str, text: str = "", equipment: str = "", who: str = "") -> SiteEvent:
    if kind not in EVENT_KINDS:
        raise ValueError(f"kind is one of {', '.join(EVENT_KINDS)}")
    title = clean(title, 80)
    if not title:
        raise ValueError("say what happened")
    e = SiteEvent(kind=kind, title=title, text=clean(text, 2000), equipment=clean(equipment, 40), who=clean(who, 24))
    s.add(e)
    return e


def events(s, limit: int = 100, kind: str | None = None, equipment: str | None = None) -> list[dict[str, Any]]:
    q = select(SiteEvent)
    if kind:
        q = q.where(SiteEvent.kind == kind)
    if equipment:
        q = q.where(SiteEvent.equipment == equipment)
    return [{"id": e.id, "at": local(e.at, "%a %d %b %H:%M"), "when": aware(e.at).isoformat(), "kind": e.kind,
             "title": e.title, "text": e.text, "equipment": e.equipment, "who": e.who}
            for e in s.exec(q.order_by(SiteEvent.at.desc()).limit(limit))]
