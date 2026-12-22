"""Everything that needs attention, at three levels and no more:

  sos     someone called for help: everyone, loudly, until it is closed
  needs   NEEDS SOMEONE: goes to the person on call and the stations, stays lit until someone takes it, and
          passes to everyone if nobody has after `escalate_minutes`
  note    worth knowing, silent

Items are worked out fresh each time from what is true now; only when each was first seen and who took it is stored.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlmodel import select

from .. import alerts as fleet_alerts
from ..models import AlertState, SosCall, utcnow
from . import people, sensors, stores, upkeep
from .util import aware, local

ESCALATE_MINUTES = 10


def open_sos(s) -> list[SosCall]:
    return s.exec(select(SosCall).where(SosCall.closed_at == None).order_by(SosCall.at)).all()  # noqa: E711


def gather(s, cfg: dict, alert_settings: dict | None, now: datetime | None = None, remember: bool = True) -> dict[str, Any]:
    now = now or utcnow()
    today = now.astimezone().date()
    items: list[dict[str, Any]] = []

    def add(key, level, area, title, line):
        items.append({"key": key, "level": level, "area": area, "title": title, "line": line})

    for c in open_sos(s):
        where = f" at {c.where_text}" if c.where_text else ""
        took = f" - {c.acked_by} is responding" if c.acked_by else ""
        add(f"sos:{c.id}", "sos", "people", f"SOS from {c.who}", f"{local(c.at)}{where}{took}")
    pb = people.board(s, cfg, now)
    for r in pb["overdue"]:
        add(f"overdue:{r['trip_id']}", "needs", "people", f"{r['name']} is overdue",
            f"went to {r['place']}, due back {r['back_by']}")
    for a in fleet_alerts.evaluate(s, alert_settings)["alerts"]:
        level = "needs" if a["severity"] == "critical" else "note"
        add(f"fleet:{a['device_id']}:{a['rule']}", level, "network", f"{a['name']}: {a['rule'].replace('_', ' ')}", a["message"])
    for sn in sensors.view(s, now):
        if sn["state"] in ("low", "high"):
            add(f"sensor:{sn['key']}:{sn['state']}", "needs", "systems", f"{sn['name']} {sn['state']}",
                f"{sn['text']} (limit {sn[sn['state']]})")
        elif sn["state"] in ("stale", "never"):
            add(f"sensor:{sn['key']}:stale", "note", "systems", f"{sn['name']}: no reading",
                "never reported" if sn["state"] == "never" else f"last heard {sn['age_minutes']} min ago")
    st = stores.summary(s, now)
    for r in st["low"]:
        add(f"stock:{r['id']}:low", "note", "stores", f"{r['name']} {'OUT' if r['out'] else 'low'}",
            f"{r['have_text']} on shelf {r['shelf'] or '-'}, par {r['par']:g}")
    for r in st["expiring"]:
        when = "expired" if r["expires_in_days"] < 0 else f"expires in {r['expires_in_days']} d"
        add(f"stock:{r['id']}:exp", "note", "stores", f"{r['name']} {when}", f"shelf {r['shelf'] or '-'}")
    for j in upkeep.jobs(s, today):
        if j["overdue"] or j["never_done"]:
            add(f"upkeep:{j['id']}", "note", "systems", f"Upkeep due: {j['name']}",
                "never done" if j["never_done"] else f"{-j['due_in_days']} d overdue")

    escalate = int(cfg.get("escalate_minutes", ESCALATE_MINUTES))
    states = {a.key: a for a in s.exec(select(AlertState))}
    live = set()
    for it in items:
        if it["level"] == "note":
            it.update(since=None, acked_by=None, escalated=False)
            continue
        live.add(it["key"])
        st_ = states.get(it["key"])
        if st_ is None:
            st_ = AlertState(key=it["key"], first_seen=now)
            if remember:
                s.add(st_)
        since = aware(st_.first_seen)
        it["since"] = since.isoformat()
        it["minutes"] = int((now - since).total_seconds() // 60)
        it["acked_by"] = st_.acked_by
        it["escalated"] = st_.acked_by is None and (it["level"] == "sos" or now - since >= timedelta(minutes=escalate))
    if remember:
        for key, st_ in states.items():           # gone: forget it, so a recurrence starts fresh
            if key not in live:
                s.delete(st_)
    order = {"sos": 0, "needs": 1, "note": 2}
    items.sort(key=lambda i: (order[i["level"]], i["title"]))
    counts = {k: sum(1 for i in items if i["level"] == k) for k in order}
    return {"items": items, "counts": counts, "on_call": cfg.get("on_call") or "", "escalate_minutes": escalate}


def ack(s, key: str, who: str) -> AlertState:
    st = s.get(AlertState, key)
    if st is None:
        raise ValueError("that item is no longer open")
    st.acked_by, st.acked_at = who, utcnow()
    s.add(st)
    if key.startswith("sos:"):
        c = s.get(SosCall, key[4:])
        if c and not c.acked_by:
            c.acked_by, c.acked_at = who, utcnow()
            s.add(c)
    return st


def notify_new(s, settings, cfg: dict, alert_settings: dict | None, send, now: datetime | None = None) -> dict[str, int]:
    """Called by the scheduler: tell the person on call about each new NEEDS SOMEONE item, and everyone once it
    escalates. `send(title, message, level)` is the notify channel."""
    now = now or utcnow()
    g = gather(s, cfg, alert_settings, now)
    s.flush()
    sent = {"new": 0, "escalated": 0}
    for it in g["items"]:
        if it["level"] == "note":
            continue
        st = s.get(AlertState, it["key"])
        if st is None:
            continue
        if st.notified_at is None:
            to = "everyone" if it["level"] == "sos" else (g["on_call"] or "whoever is on call")
            send(f"ARK: {it['title']}", f"{it['line']}\nFor: {to}", "critical" if it["level"] == "sos" else "action")
            st.notified_at = now
            sent["new"] += 1
        if it["escalated"] and it["level"] == "needs" and st.escalated_at is None:
            send(f"ARK: nobody has taken: {it['title']}", f"{it['line']}\nOpen for {it['minutes']} min. For: everyone", "critical")
            st.escalated_at = now
            sent["escalated"] += 1
        s.add(st)
    return sent
