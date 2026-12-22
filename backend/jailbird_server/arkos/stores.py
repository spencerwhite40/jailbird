"""Stores: the stock keeper. Every use, addition and count is its own dated event; the quantity on hand is worked out
from the events, so nothing is ever overwritten and two devices that were offline cannot collide.

  on hand = the latest count + additions after it - uses after it     (no count yet: additions - uses)
  days left = on hand / (use per day), once there are MIN_HISTORY_DAYS of recorded use; before that, no figure
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Optional

from sqlmodel import select

from ..models import StockEvent, StockItem, utcnow
from .util import aware, clean, local, num, parse_date

CATEGORIES = ("food", "water", "fuel", "medical", "parts", "tools", "seed", "trade goods")
KINDS = ("use", "add", "count")
MIN_HISTORY_DAYS = 14
RATE_WINDOW_DAYS = 30
UNDO_MINUTES = 5
EXPIRY_WARN_DAYS = 60


def set_item(s, name: str, category: str | None = None, unit: str | None = None, shelf: str | None = None,
             par: float | None = None, expires: str | None = None, active: bool | None = None,
             item_id: str | None = None) -> StockItem:
    name = clean(name, 40)
    it = s.get(StockItem, item_id) if item_id else s.exec(select(StockItem).where(StockItem.name == name)).first()
    if it is None:
        if not name:
            raise ValueError("an item needs a name")
        if not category:
            raise ValueError(f"a new item needs a category: {', '.join(CATEGORIES)}")
        it = StockItem(name=name, category="")
    elif name:
        it.name = name
    if category is not None:
        category = clean(category, 20).lower()
        if category not in CATEGORIES:
            raise ValueError(f"category is one of {', '.join(CATEGORIES)}")
        it.category = category
    if unit is not None:
        it.unit = clean(unit, 12)
    if shelf is not None:
        it.shelf = clean(shelf, 12).upper()
    if par is not None:
        if par < 0:
            raise ValueError("par level cannot be negative")
        it.par = par
    if expires is not None:
        if expires and not parse_date(expires):
            raise ValueError("expires is YYYY-MM-DD")
        it.expires = expires or None
    if active is not None:
        it.active = active
    s.add(it)
    return it


def events_for(s, item_id: str) -> list[StockEvent]:
    return s.exec(select(StockEvent).where(StockEvent.item_id == item_id, StockEvent.undone_at == None)  # noqa: E711
                  .order_by(StockEvent.at)).all()


def on_hand(events: list[StockEvent]) -> float:
    qty = 0.0
    for e in events:
        if e.kind == "count":
            qty = e.qty
        elif e.kind == "add":
            qty += e.qty
        elif e.kind == "use":
            qty -= e.qty
    return qty


def last_count(events: list[StockEvent]) -> Optional[datetime]:
    counts = [aware(e.at) for e in events if e.kind == "count"]
    return counts[-1] if counts else None


def use_per_day(events: list[StockEvent], now: datetime) -> Optional[float]:
    uses = [e for e in events if e.kind == "use"]
    if not uses:
        return None
    first = aware(uses[0].at)
    history = (now - first).total_seconds() / 86400
    if history < MIN_HISTORY_DAYS:
        return None
    window = min(history, RATE_WINDOW_DAYS)
    start = now - timedelta(days=window)
    used = sum(e.qty for e in uses if aware(e.at) >= start)
    return used / window if used > 0 else None


def status(it: StockItem, events: list[StockEvent], now: datetime, today: date) -> dict[str, Any]:
    qty = on_hand(events)
    rate = use_per_day(events, now)
    counted = last_count(events)
    exp = parse_date(it.expires)
    exp_days = (exp - today).days if exp else None
    low = it.par is not None and qty < it.par
    return {
        "id": it.id, "name": it.name, "category": it.category, "unit": it.unit, "shelf": it.shelf, "par": it.par,
        "expires": it.expires, "have": qty, "have_text": f"{num(qty)} {it.unit}".strip(),
        "days_left": None if rate is None else max(0, round(qty / rate)), "enough_history": rate is not None,
        "counted_days": None if counted is None else (now - counted).days,
        "low": low, "out": qty <= 0, "expiring": exp_days is not None and exp_days <= EXPIRY_WARN_DAYS,
        "expires_in_days": exp_days,
    }


def all_status(s, now: datetime | None = None, today: date | None = None, category: str | None = None,
               shelf: str | None = None) -> list[dict[str, Any]]:
    now = now or utcnow()
    today = today or now.astimezone().date()
    q = select(StockItem).where(StockItem.active == True)  # noqa: E712
    if category:
        q = q.where(StockItem.category == category)
    if shelf:
        q = q.where(StockItem.shelf == shelf.upper())
    out = []
    for it in s.exec(q.order_by(StockItem.name)):
        out.append(status(it, events_for(s, it.id), now, today))
    return out


def summary(s, now: datetime | None = None) -> dict[str, Any]:
    rows = all_status(s, now)
    cats = []
    for c in CATEGORIES:
        mine = [r for r in rows if r["category"] == c]
        if not mine:
            continue
        timed = [r for r in mine if r["days_left"] is not None]
        first = min(timed, key=lambda r: r["days_left"]) if timed else None
        ages = [r["counted_days"] for r in mine if r["counted_days"] is not None]
        cats.append({"category": c, "items": len(mine), "low": sum(1 for r in mine if r["low"]),
                     "expiring": sum(1 for r in mine if r["expiring"]),
                     "first_out": first["name"] if first else None, "days_left": first["days_left"] if first else None,
                     "oldest_count_days": max(ages) if ages else None,
                     "never_counted": sum(1 for r in mine if r["counted_days"] is None)})
    low = sorted([r for r in rows if r["low"]], key=lambda r: (not r["out"], r["name"]))
    return {"categories": cats, "items": len(rows), "low": low, "expiring": [r for r in rows if r["expiring"]],
            "shelves": sorted({r["shelf"] for r in rows if r["shelf"]})}


def log(s, item_id: str, kind: str, qty: float, who: str, confirm: bool = False) -> StockEvent:
    if kind not in KINDS:
        raise ValueError(f"kind is one of {', '.join(KINDS)}")
    it = s.get(StockItem, item_id)
    if it is None or not it.active:
        raise ValueError("no such item")
    if qty is None or qty < 0 or (qty == 0 and kind != "count") or qty > 1_000_000:
        raise ValueError("the amount must be a number above zero")
    if kind == "use" and not confirm:
        have = on_hand(events_for(s, item_id))
        if qty > have:
            raise OverShelf(f"that is more than the shelf holds ({num(have)} {it.unit}). Send again to record it anyway.".replace("  ", " "))
    e = StockEvent(item_id=item_id, kind=kind, qty=float(qty), who=clean(who, 24))
    s.add(e)
    return e


class OverShelf(ValueError):
    """Taking more than is recorded on the shelf: allowed, but only when confirmed."""


def undo(s, event_id: str, who: str, is_admin: bool = False, now: datetime | None = None) -> StockEvent:
    now = now or utcnow()
    e = s.get(StockEvent, event_id)
    if e is None or e.undone_at is not None:
        raise ValueError("nothing to undo")
    if not is_admin:
        if (now - aware(e.at)) > timedelta(minutes=UNDO_MINUTES):
            raise ValueError(f"only the last {UNDO_MINUTES} minutes can be undone; record a count to correct it")
        if e.who and who and e.who != who:
            raise ValueError("only the person who entered it can undo it")
    e.undone_at = now
    s.add(e)
    return e


def history(s, item_id: str | None = None, limit: int = 100, by_name: bool = True) -> list[dict[str, Any]]:
    q = select(StockEvent).where(StockEvent.undone_at == None)  # noqa: E711
    if item_id:
        q = q.where(StockEvent.item_id == item_id)
    names: dict[str, StockItem] = {}
    out = []
    for e in s.exec(q.order_by(StockEvent.at.desc()).limit(limit)):
        it = names.get(e.item_id) or s.get(StockItem, e.item_id)
        names[e.item_id] = it
        out.append({"id": e.id, "at": local(e.at, "%a %d %b %H:%M"), "when": aware(e.at).isoformat(), "kind": e.kind,
                    "qty": e.qty, "item": it.name if it else "?", "unit": it.unit if it else "", "item_id": e.item_id,
                    "who": e.who if by_name else ""})
    return out


def frequent(s, limit: int = 12) -> list[StockItem]:
    """The most-taken items, for the one-screen quick list."""
    counts: dict[str, int] = {}
    for e in s.exec(select(StockEvent).where(StockEvent.kind == "use", StockEvent.undone_at == None)):  # noqa: E711
        counts[e.item_id] = counts.get(e.item_id, 0) + 1
    items = s.exec(select(StockItem).where(StockItem.active == True).order_by(StockItem.name)).all()  # noqa: E712
    items.sort(key=lambda it: (-counts.get(it.id, 0), it.name))
    return items[:limit]


def find(s, q: str) -> list[dict[str, Any]]:
    q = clean(q, 40).lower()
    return [r for r in all_status(s) if q and (q in r["name"].lower() or q == r["shelf"].lower())]
