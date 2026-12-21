"""Fleet alerts: computed on demand from what devices already report (check-ins and USB reads), so nothing new
runs on a device and nothing is stored. Every threshold is a setting (settings.json `alerts`), never a constant
tied to a device list.

Rules
- never_checked_in / stale      enrolled but silent: the agent checks in every 15 minutes, so the default is
                                four missed check-ins.
- battery_hot                   latest battery temperature at or above the warn / critical threshold.
- battery_worn                  battery health below the threshold (default 80 %, Apple's own service mark).
- held_full                     the device has reported charging at or above `full_level` in every check-in for
                                `held_full_hours`: the always-plugged-node case. Lithium cells kept at 100 % and
                                warm age fastest and can swell; this only reports it, the owner decides the remedy
                                (charge limiter tweak, smart plug, rotation).
- low_unplugged                 low battery and not charging.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlmodel import select

from .models import CheckIn, Device, utcnow

DEFAULTS: dict[str, float] = {
    "stale_minutes": 60,
    "battery_hot_warn_c": 40,
    "battery_hot_critical_c": 45,
    "battery_worn_below": 80,
    "full_level": 95,
    "held_full_hours": 72,
    "low_level": 15,
}

SEVERITY_ORDER = {"critical": 0, "warn": 1, "info": 2}


def thresholds(overrides: dict[str, Any] | None) -> dict[str, float]:
    t = dict(DEFAULTS)
    for k, v in (overrides or {}).items():
        if k in t and isinstance(v, (int, float)):
            t[k] = float(v)
    return t


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def evaluate(s, overrides: dict[str, Any] | None = None, now: datetime | None = None) -> dict[str, Any]:
    t = thresholds(overrides)
    now = _aware(now or utcnow())
    out: list[dict[str, Any]] = []

    def add(d: Device, rule: str, severity: str, message: str, **data: Any) -> None:
        out.append({"device_id": d.id, "name": d.name, "rule": rule, "severity": severity,
                    "message": message, **data})

    for d in s.exec(select(Device).where(Device.revoked == False)).all():  # noqa: E712
        seen = _aware(d.last_seen)
        if seen is None:
            add(d, "never_checked_in", "info", "enrolled but has never checked in")
        elif now - seen > timedelta(minutes=t["stale_minutes"]):
            mins = int((now - seen).total_seconds() // 60)
            add(d, "stale", "warn", f"no check-in for {mins} min (agent runs every 15 min)", minutes=mins,
                last_seen=seen.isoformat())

        last = s.exec(select(CheckIn).where(CheckIn.device_id == d.id)
                      .order_by(CheckIn.received_at.desc()).limit(1)).first()
        temp = last.battery_temperature_c if last else None
        if temp is not None:
            if temp >= t["battery_hot_critical_c"]:
                add(d, "battery_hot", "critical", f"battery at {temp:.1f} °C", temperature_c=temp)
            elif temp >= t["battery_hot_warn_c"]:
                add(d, "battery_hot", "warn", f"battery at {temp:.1f} °C", temperature_c=temp)

        if d.battery_health is not None and d.battery_health < t["battery_worn_below"]:
            add(d, "battery_worn", "warn", f"battery health {d.battery_health:.0f}% of design capacity",
                health=d.battery_health, cycles=d.battery_cycles)

        if last and last.charging is False and last.battery_level is not None \
                and last.battery_level <= t["low_level"]:
            add(d, "low_unplugged", "warn", f"battery {last.battery_level:.0f}% and not charging",
                level=last.battery_level)

        window_start = now - timedelta(hours=t["held_full_hours"])
        rows = s.exec(select(CheckIn).where(CheckIn.device_id == d.id, CheckIn.received_at >= window_start)
                      .order_by(CheckIn.received_at)).all()
        readings = [r for r in rows if r.battery_level is not None]
        if readings:
            first = _aware(readings[0].received_at)
            # The window must actually be covered (first reading near its start), not just a few recent points.
            covered = first - window_start <= timedelta(hours=max(1.0, t["held_full_hours"] * 0.1))
            if covered and all(r.charging and r.battery_level >= t["full_level"] for r in readings):
                add(d, "held_full", "warn",
                    f"held at {t['full_level']:.0f}%+ on charge for {t['held_full_hours']:.0f} h: "
                    "battery ages fastest full and warm; consider a charge limit, smart plug or rotation",
                    hours=t["held_full_hours"], readings=len(readings))

    out.sort(key=lambda a: (SEVERITY_ORDER[a["severity"]], a["name"], a["rule"]))
    counts = {k: sum(1 for a in out if a["severity"] == k) for k in SEVERITY_ORDER}
    return {"count": len(out), "counts": counts, "thresholds": t, "alerts": out}
