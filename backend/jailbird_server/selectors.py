"""Group selectors, shared by the API and the MCP tools.

Syntax: space-separated terms, all must match. `all` (or empty) matches every device.
  key=value   key!=value   key~glob*   os>=15   os<17   seen_within=7d
Keys: name, platform, chip, product_type, os (version compare), build, package_scheme,
      jailbreak, revoked (true/false), seen_within (Nm/Nh/Nd).
Example: "platform=ios chip=A9 os>=13 os<15"
"""
from __future__ import annotations

import fnmatch
import re
from datetime import datetime, timedelta, timezone

from .models import Device

TERM = re.compile(r"^(?P<key>[a-z_]+)(?P<op>>=|<=|!=|=|>|<|~)(?P<val>.+)$")
FIELDS = {"name": "name", "platform": "platform", "chip": "chip", "product_type": "product_type",
          "build": "os_build", "package_scheme": "package_scheme", "jailbreak": "jailbreak"}


class SelectorError(ValueError):
    pass


def _ver(s: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", s or "")) or (0,)


def _cmp(a, op, b) -> bool:
    return {"=": a == b, "!=": a != b, ">=": a >= b, "<=": a <= b, ">": a > b, "<": a < b}[op]


def _duration(v: str) -> timedelta:
    m = re.fullmatch(r"(\d+)([mhd])", v)
    if not m:
        raise SelectorError(f"bad duration {v!r} (use e.g. 30m, 12h, 7d)")
    n, u = int(m[1]), m[2]
    return timedelta(minutes=n) if u == "m" else timedelta(hours=n) if u == "h" else timedelta(days=n)


def parse(selector: str | None) -> list[tuple[str, str, str]]:
    terms = []
    for raw in (selector or "").split():
        if raw.lower() == "all":
            continue
        m = TERM.match(raw)
        if not m:
            raise SelectorError(f"can't parse {raw!r}")
        key, op, val = m["key"], m["op"], m["val"]
        if key not in FIELDS and key not in ("os", "revoked", "seen_within"):
            raise SelectorError(f"unknown key {key!r}")
        terms.append((key, op, val))
    return terms


def matches(d: Device, terms: list[tuple[str, str, str]], now: datetime | None = None) -> bool:
    now = now or datetime.now(timezone.utc)
    for key, op, val in terms:
        if key == "os":
            if op == "~":
                if not fnmatch.fnmatch(d.os_version or "", val):
                    return False
            elif d.os_version is None or not _cmp(_ver(d.os_version), op, _ver(val)):
                return False
        elif key == "revoked":
            want = val.lower() in ("1", "true", "yes")
            if (d.revoked == want) != (op == "="):
                return False
        elif key == "seen_within":
            if d.last_seen is None:
                return False
            last = d.last_seen if d.last_seen.tzinfo else d.last_seen.replace(tzinfo=timezone.utc)
            if now - last > _duration(val):
                return False
        else:
            have = (getattr(d, FIELDS[key]) or "")
            if op == "~":
                ok = fnmatch.fnmatch(have.lower(), val.lower())
            elif op in ("=", "!="):
                ok = (have.lower() == val.lower()) == (op == "=")
            else:
                raise SelectorError(f"{key} only supports =, != and ~")
            if not ok:
                return False
    return True
