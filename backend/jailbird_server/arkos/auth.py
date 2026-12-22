"""Who is holding the device. A PIN is identity, not security: it says who is writing, which sets the name on what
they enter and what they may do. Sessions are a signed cookie so they work in the oldest browsers and over the
legacy HTTP listener. Until the first person is added the site is in open mode: anyone at home may write, signing
with a typed name."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from datetime import timedelta
from typing import Optional

from sqlmodel import select

from ..models import Person, utcnow

COOKIE = "ark_s"
SESSION_DAYS = 30
LEVELS = ("admin", "full", "simple")
PBKDF2_ROUNDS = 60_000
MAX_FAILS = 5


@dataclass
class Identity:
    name: str
    level: str                      # admin | full | simple | open
    person_id: Optional[str] = None

    @property
    def can_write(self) -> bool:    # stock records, upkeep, events, the day log
        return self.level in ("admin", "full", "open")

    @property
    def is_admin(self) -> bool:
        return self.level in ("admin", "open")


def hash_pin(pin: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), PBKDF2_ROUNDS).hex()


def set_pin(p: Person, pin: Optional[str]) -> None:
    if pin is None or pin == "":
        p.pin_salt = p.pin_hash = None
        return
    if not pin.isdigit() or not (4 <= len(pin) <= 12):
        raise ValueError("a PIN is 4 to 12 digits")
    if p.level == "admin" and len(pin) < 6:
        raise ValueError("an admin PIN is at least 6 digits")
    p.pin_salt = secrets.token_hex(16)
    p.pin_hash = hash_pin(pin, p.pin_salt)
    p.failed, p.locked_until = 0, None


def _aware(dt):
    from datetime import timezone
    return dt if dt is None or dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def check_pin(s, p: Person, pin: str) -> tuple[bool, str]:
    """True on success. Wrong guesses slow down: after MAX_FAILS the person is locked for a minute, doubling each time."""
    now = utcnow()
    locked = _aware(p.locked_until)
    if locked and locked > now:
        return False, f"too many wrong tries: wait {int((locked - now).total_seconds()) + 1} s"
    if p.pin_hash is None:
        ok = p.level == "simple"
    else:
        ok = hmac.compare_digest(hash_pin(pin or "", p.pin_salt), p.pin_hash)
    if ok:
        p.failed, p.locked_until = 0, None
        s.add(p)
        return True, ""
    p.failed += 1
    if p.failed >= MAX_FAILS:
        p.locked_until = now + timedelta(seconds=60 * 2 ** min(p.failed - MAX_FAILS, 6))
    s.add(p)
    return False, "wrong PIN"


def _sig(master: bytes, body: str) -> str:
    return hmac.new(master, ("arkos-session|" + body).encode(), hashlib.sha256).hexdigest()[:32]


def make_cookie(master: bytes, person_id: str, now: float | None = None) -> str:
    exp = int((now or time.time()) + SESSION_DAYS * 86400)
    body = f"{person_id}.{exp}"
    return f"{body}.{_sig(master, body)}"


def read_cookie(master: bytes, value: str | None, now: float | None = None) -> Optional[str]:
    try:
        pid, exp, sig = (value or "").split(".")
        if not hmac.compare_digest(sig, _sig(master, f"{pid}.{exp}")) or int(exp) < (now or time.time()):
            return None
        return pid
    except ValueError:
        return None


def form_key(master: bytes, cookie: str | None) -> str:
    """Hidden field on every form of a signed-in person, so another page cannot post as them."""
    return hmac.new(master, ("arkos-form|" + (cookie or "")).encode(), hashlib.sha256).hexdigest()[:24]


def people_exist(s) -> bool:
    return s.exec(select(Person).where(Person.active == True)).first() is not None  # noqa: E712


def identify(s, master: bytes, cookie: str | None, typed_name: str | None = None) -> Optional[Identity]:
    """The signed-in person; in open mode, whoever typed a name; else nobody."""
    if not people_exist(s):
        name = " ".join((typed_name or "").split())[:24]
        return Identity(name or "someone", "open")
    pid = read_cookie(master, cookie)
    if not pid:
        return None
    p = s.get(Person, pid)
    if not p or not p.active:
        return None
    return Identity(p.name, p.level, p.id)
