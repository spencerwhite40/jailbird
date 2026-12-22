"""What ARKOS shows, as plain data. Nothing here knows about HTML or about particular devices: every row comes from
what devices report and from what people enter."""
from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlmodel import select

from .. import alerts
from ..models import AuditEvent, CheckIn, Device, LogNote, utcnow

AREAS = ("people", "messages", "site", "stores", "ask")
NOT_BUILT = ("people", "messages", "stores", "ask")       # dimmed on the home board until their slice lands
MAX_NOTE = 280
MAX_WHO = 24


def local_today() -> date:
    return datetime.now().astimezone().date()


def parse_day(text: str | None) -> date | None:
    try:
        return date.fromisoformat(text) if text else None
    except ValueError:
        return None


def day_number(day_one: date | None, today: date) -> int | None:
    """Day 1 is the day the owner set. Before it (or with none set) there is no count."""
    if day_one is None or today < day_one:
        return None
    return (today - day_one).days + 1


def tally(n: int) -> list[int]:
    """Day-of-month as tally groups: 22 -> [5, 5, 5, 5, 2]."""
    return [5] * (n // 5) + ([n % 5] if n % 5 else [])


def age(then: datetime | None, now: datetime) -> str:
    if then is None:
        return "never"
    if then.tzinfo is None:
        then = then.replace(tzinfo=timezone.utc)
    s = max(0, int((now - then).total_seconds()))
    if s < 90:
        return "now"
    if s < 5400:
        return f"{s // 60} min"
    if s < 172800:
        return f"{s // 3600} h"
    return f"{s // 86400} d"


def _local_day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, datetime.min.time()).astimezone()
    return start.astimezone(timezone.utc), (start + timedelta(days=1)).astimezone(timezone.utc)


def network(s, alert_settings: dict | None) -> dict[str, Any]:
    now = utcnow()
    found = alerts.evaluate(s, alert_settings)
    by_dev: dict[str, list[dict]] = {}
    for a in found.get("alerts", []):
        by_dev.setdefault(a.get("device_id") or "", []).append(a)
    rows = []
    devices = s.exec(select(Device).where(Device.revoked == False).order_by(Device.name)).all()  # noqa: E712
    for d in devices:
        extra = d.extra or {}
        mine = by_dev.get(d.id, [])
        rows.append({
            "id": d.id, "name": d.name, "role": extra.get("role") or "-", "who": extra.get("who") or "-",
            "battery": None if d.battery_level is None else round(d.battery_level),
            "health": None if d.battery_health is None else round(d.battery_health),
            "seen": age(d.last_seen, now), "os": d.os_version or "-",
            "alerts": [a.get("rule") for a in mine],
            "worst": min((alerts.SEVERITY_ORDER.get(a.get("severity"), 9) for a in mine), default=None),
        })
    day_start, _ = _local_day_bounds(local_today())
    seen_today = sum(1 for d in devices if d.last_seen and _aware(d.last_seen) >= day_start)
    return {"devices": rows, "total": len(devices), "seen_today": seen_today,
            "alerts": found.get("alerts", []), "counts": found.get("counts", {})}


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def daylog(s, cfg: dict, day: date | None = None) -> dict[str, Any]:
    today = local_today()
    day = day or today
    day_one = parse_day(cfg.get("day_one"))
    start, end = _local_day_bounds(day)
    notes = s.exec(select(LogNote).where(LogNote.at >= start, LogNote.at < end).order_by(LogNote.at)).all()
    checkins = s.exec(select(CheckIn).where(CheckIn.received_at >= start, CheckIn.received_at < end)).all()
    events = s.exec(select(AuditEvent).where(AuditEvent.at >= start, AuditEvent.at < end)).all()
    facts = []
    seen = {c.device_id for c in checkins}
    if seen:
        facts.append(("Devices heard", str(len(seen))))
    levels = [c.battery_level for c in checkins if c.battery_level is not None]
    if levels:
        facts.append(("Device batteries", f"low {round(min(levels))}% - high {round(max(levels))}%"))
    enrolled = sum(1 for e in events if e.action in ("device.enroll", "pairing.enroll"))
    if enrolled:
        facts.append(("Devices added", str(enrolled)))
    actions = sum(1 for e in events if not e.action.startswith("arkos."))
    if actions:
        facts.append(("Admin actions", str(actions)))
    since = []
    for name, when in sorted((cfg.get("counters") or {}).items()):
        d0 = parse_day(when)
        if d0 and d0 <= today:
            since.append((name, (today - d0).days))
    return {
        "date": day.isoformat(), "weekday": calendar.day_name[day.weekday()], "month": calendar.month_name[day.month],
        "is_today": day == today, "day": day_number(day_one, day), "day_one": day_one.isoformat() if day_one else None,
        "tally": tally(day.day), "facts": facts, "since": since,
        "notes": [{"at": _aware(n.at).astimezone().strftime("%H:%M"), "who": n.who, "text": n.text} for n in notes],
        "prev": (day - timedelta(days=1)).isoformat(), "next": (day + timedelta(days=1)).isoformat() if day < today else None,
    }


def add_note(s, who: str, text: str, source: str) -> LogNote:
    who = " ".join((who or "").split())[:MAX_WHO]
    text = " ".join((text or "").split())[:MAX_NOTE]
    if not who or not text:
        raise ValueError("a note needs a name and some text")
    n = LogNote(who=who, text=text, source=source)
    s.add(n)
    return n


def home(s, cfg: dict, alert_settings: dict | None) -> dict[str, Any]:
    net = network(s, alert_settings)
    log = daylog(s, cfg)
    c = net["counts"]
    faults = sum(int(v) for v in c.values())
    if net["total"] == 0:
        site = {"state": "no devices", "line": "pair one from the network screen", "alert": False}
    elif faults:
        first = net["alerts"][0]
        site = {"state": f"{faults} fault" + ("" if faults == 1 else "s"),
                "line": f"{first.get('name', '?')}: {str(first.get('rule', '?')).replace('_', ' ')}", "alert": True}
    else:
        site = {"state": "all ok", "line": f"{net['seen_today']} of {net['total']} devices heard today", "alert": False}
    return {"site_name": cfg.get("site_name") or "ARK", "day": log["day"], "date": log["date"], "weekday": log["weekday"],
            "site": site, "notes_today": len(log["notes"]), "not_built": list(NOT_BUILT)}
