"""Messages. Channels ALL, FAMILY and EMERGENCY, plus direct messages between two people. Stored on the server and
copied with it: anyone with access to the server can read every message, and people are told so."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlmodel import select

from ..models import Message, Person, ReadMark, utcnow
from .util import aware, clean, local

CHANNELS = ("ALL", "FAMILY", "EMERGENCY")
MAX_TEXT = 500
EPOCH = datetime(2000, 1, 1, tzinfo=timezone.utc)


def dm(a: str, b: str) -> str:
    x, y = sorted([a, b])
    return f"dm:{x}|{y}"


def can_read(channel: str, name: str | None, level: str, family: bool) -> bool:
    if channel in ("ALL", "EMERGENCY"):
        return True
    if channel == "FAMILY":
        return family or level in ("admin", "open")
    if channel.startswith("dm:"):
        return bool(name) and name in channel[3:].split("|")
    return False


def can_post(channel: str, name: str | None, level: str, family: bool) -> bool:
    if level == "simple":
        return channel in ("ALL", "EMERGENCY")
    return can_read(channel, name, level, family)


def post(s, channel: str, sender: str, text: str) -> Message:
    text = clean(text, MAX_TEXT)
    if not text:
        raise ValueError("an empty message was not sent")
    m = Message(channel=channel, sender=clean(sender, 24) or "someone", text=text)
    s.add(m)
    return m


def read(s, channel: str, limit: int = 50) -> list[dict[str, Any]]:
    rows = s.exec(select(Message).where(Message.channel == channel).order_by(Message.at.desc()).limit(limit)).all()
    return [{"id": m.id, "at": local(m.at, "%a %H:%M"), "when": aware(m.at).isoformat(), "sender": m.sender, "text": m.text}
            for m in reversed(rows)]


def mark_read(s, name: str, channel: str) -> None:
    key = f"{name}|{channel}"
    row = s.get(ReadMark, key) or ReadMark(id=key)
    row.at = utcnow()
    s.add(row)


def channels_for(s, name: str | None, level: str, family: bool) -> list[dict[str, Any]]:
    """Every channel this person can read, with how many messages arrived since they last looked."""
    names = [c for c in CHANNELS if can_read(c, name, level, family)]
    if name and level != "simple":
        others = [p.name for p in s.exec(select(Person).where(Person.active == True).order_by(Person.name)) if p.name != name]  # noqa: E712
        names += [dm(name, o) for o in others]
    out = []
    for c in names:
        mark = s.get(ReadMark, f"{name}|{c}") if name else None
        since = aware(mark.at) if mark else EPOCH
        new = s.exec(select(Message).where(Message.channel == c, Message.at > since, Message.sender != (name or ""))).all()
        last = s.exec(select(Message).where(Message.channel == c).order_by(Message.at.desc()).limit(1)).first()
        label = c if not c.startswith("dm:") else next(n for n in c[3:].split("|") if n != name)
        out.append({"channel": c, "label": label, "new": len(new), "direct": c.startswith("dm:"),
                    "last": f"{last.sender}: {last.text}"[:60] if last else ""})
    return out
