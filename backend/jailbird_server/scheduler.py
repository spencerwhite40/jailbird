"""Recurring jobs inside the backend process. One thread wakes every minute, runs whatever is due, writes the
result onto the schedule and into the audit log. Everything a job does goes through the same modules the API
uses, so a scheduled run and a manual one behave the same.

Kinds
- blobs    save SHSH blobs for every currently signed version not yet saved, for each matching device whose
           ECID is on record (the reason to schedule it: signing windows close without notice)
- signing  fleet signing snapshot; when what Apple signs for a model changes, it is recorded as a
           `schedule.signing_changed` audit event with what opened and what closed
- alerts   fleet alerts; critical ones are recorded as a `schedule.alert` audit event
- tools    newest release tag of every repo in toolbox/vault/github_tool_repos.json; a new release is recorded as
           `knowledge.tool_release` and notified (then archive_fill kind=github picks it up)
- arkos    ARKOS open items: tells the person on call about each new NEEDS SOMEONE or SOS item, and everyone once
           one has gone untaken past the escalation time; also drops sensor readings older than 400 days
- backup   copies the database and settings (arkos/backup.py), and on to the second drive when one is set
- library  indexes new and changed files in the library folders for Ask
- routes   re-plan every matching device; a changed best route (new tool/exploit in the toolbox) is recorded
           as `jb.route_changed` and notified
"""
from __future__ import annotations

import threading
from datetime import timedelta
from typing import Any

from sqlmodel import select

from . import alerts, blobs, control, selectors
from .config import Settings
from .db import session
from .models import AuditEvent, Device, Schedule, utcnow

KINDS = ("blobs", "signing", "alerts", "routes", "tools", "arkos", "backup", "library")


def _devices(s, sel: str) -> list[Device]:
    terms = selectors.parse(sel)
    return [d for d in s.exec(select(Device).where(Device.revoked == False)) if selectors.matches(d, terms)]  # noqa: E712


def run_job(settings: Settings, firmware, sch: Schedule) -> dict[str, Any]:
    with session(settings) as s:
        devs = _devices(s, sch.select)
        for d in devs:
            s.expunge(d)
    if sch.kind == "arkos":
        from .arkos import board, sensors
        fresh = Settings.load(settings.data_dir)
        with session(settings) as s:
            sent = board.notify_new(s, settings, fresh.arkos or {}, fresh.alerts,
                                    lambda title, message, level: _notify(settings, title, message, level))
            sent["readings_dropped"] = sensors.prune(s)
            s.commit()
        return sent
    if sch.kind == "backup":
        from .arkos import backup
        out = backup.run(settings)
        if out["copy_error"]:
            _notify(settings, "ARK: backup not copied to the second drive", out["copy_error"], "action")
        return out
    if sch.kind == "library":
        from .arkos import library
        out = library.index(settings)
        return {k: out[k] for k in ("documents", "passages", "added", "updated", "removed", "missing_folders")}
    if sch.kind == "alerts":
        with session(settings) as s:
            out = alerts.evaluate(s, settings.alerts)
            crit = [a for a in out["alerts"] if a["severity"] == "critical"]
            for a in crit:
                s.add(AuditEvent(actor="scheduler", action="schedule.alert", target=a["device_id"], detail=a))
            s.commit()
        if crit:
            _notify(settings, "ARK: critical fleet alert", "\n".join(f"{a['name']}: {a['message']}" for a in crit), "critical")
        return {"counts": out["counts"]}
    if sch.kind == "signing":
        snap = firmware.fleet_signing(devs)
        now = {r["identifier"]: sorted(r["signed_now"]) for r in snap["devices"] if r.get("identifier")}
        before = (sch.last_result or {}).get("signed", {})
        changes = []
        for ident, signed in now.items():
            if ident in before and before[ident] != signed:
                changes.append({"identifier": ident, "opened": sorted(set(signed) - set(before[ident])),
                                "closed": sorted(set(before[ident]) - set(signed))})
        if changes:
            _notify(settings, "ARK: signing changed", "\n".join(
                f"{c['identifier']}: closed {', '.join(c['closed']) or '-'}; opened {', '.join(c['opened']) or '-'}"
                for c in changes), "decision")
            with session(settings) as s:
                for c in changes:
                    s.add(AuditEvent(actor="scheduler", action="schedule.signing_changed", target=c["identifier"], detail=c))
                s.commit()
        return {"signed": now, "changes": changes, "errors": snap["errors"]}
    if sch.kind == "blobs":
        saved, skipped = [], []
        for d in devs:
            try:
                have = {b.get("version") for b in blobs.listing(settings, d)["blobs"]}
                info = firmware.device(d.product_type)
                want = sorted({f["version"] for f in info["firmwares"] if f["signed"]} - have)
                if not want:
                    continue
                out = blobs.save(settings, d, want)
                saved.append({"device": d.name, "versions": want, "new_files": out["new_files"]})
            except Exception as e:  # noqa: BLE001 - one device's problem shouldn't stop the rest
                skipped.append({"device": d.name, "reason": str(e)[:300]})
        if saved:
            with session(settings) as s:
                s.add(AuditEvent(actor="scheduler", action="fw.blobs_save", detail={"saved": saved}))
                s.commit()
        return {"saved": saved, "skipped": skipped}
    if sch.kind == "tools":
        import json as _json
        from . import knowledge as kn
        from .archive import _client
        repos = _json.loads((kn.repo_root() / "toolbox/vault/github_tool_repos.json").read_text())["repos"]
        before = (sch.last_result or {}).get("latest", {})
        latest, new, errors = {}, [], []
        with (getattr(firmware, "github_client_factory", None) or _client)() as c:
            for repo in repos:
                r = c.get(f"https://api.github.com/repos/{repo}/releases", params={"per_page": 1})
                if r.status_code != 200:
                    errors.append(f"{repo}: HTTP {r.status_code}")
                    if repo in before:
                        latest[repo] = before[repo]
                    continue
                rel = r.json()
                tag = rel[0].get("tag_name") if rel else None
                latest[repo] = tag
                if repo in before and tag and tag != before[repo]:
                    new.append({"repo": repo, "was": before[repo], "now": tag})
        if new:
            with session(settings) as s:
                s.add(AuditEvent(actor="scheduler", action="knowledge.tool_release", detail={"new": new}))
                s.commit()
            _notify(settings, "ARK: new tool release", "\n".join(f"{n['repo']}: {n['was']} -> {n['now']}" for n in new),
                    "info")
        return {"latest": latest, "new": new, "errors": errors[:20]}
    if sch.kind == "routes":
        from . import routes
        rows = routes.check(devs)
        with session(settings) as s:
            for r in rows:
                if "route" in r:
                    d = s.get(Device, r["device_id"])
                    d.extra = {**(d.extra or {}), "route_snapshot": r["route"]}
                    s.add(d)
            changed = [r for r in rows if r.get("changed")]
            if changed:
                s.add(AuditEvent(actor="scheduler", action="jb.route_changed",
                                 detail={"devices": [{"name": r["name"], "changed": r["changed"]} for r in changed]}))
            s.commit()
        if changed:
            _notify(settings, "ARK: better jailbreak route", "\n".join(
                f"{r['name']}: " + "; ".join(f"{k} {v['was']} -> {v['now']}" for k, v in r["changed"].items())
                for r in changed), "decision")
        return {"checked": len(rows), "changed": [r["name"] for r in changed]}
    raise ValueError(f"unknown kind {sch.kind}")


def _notify(settings: Settings, title: str, message: str, level: str) -> None:
    from . import notify
    out = notify.send(settings, title, message, level)
    with session(settings) as s:
        s.add(AuditEvent(actor="scheduler", action=f"notify.{level}", detail={"title": title, "message": message,
                                                                             "delivered": out["delivered"]}))
        s.commit()


def tick(settings: Settings, firmware, now=None) -> list[str]:
    """Run every due, enabled schedule once. Returns the ids that ran."""
    if control.stopped(settings):
        return []
    now = now or utcnow()
    with session(settings) as s:
        due = [x.id for x in s.exec(select(Schedule).where(Schedule.enabled == True, Schedule.next_run <= now))]  # noqa: E712
    ran = []
    for sid in due:
        run_now(settings, firmware, sid, now)
        ran.append(sid)
    return ran


def run_now(settings: Settings, firmware, sid: str, now=None) -> Schedule:
    now = now or utcnow()
    with session(settings) as s:
        sch = s.get(Schedule, sid)
        s.expunge(sch)
    try:
        result = {"ok": True, **run_job(settings, firmware, sch)}
    except Exception as e:  # noqa: BLE001 - stored on the schedule
        result = {"ok": False, "error": str(e)[:500]}
    if sch.kind == "signing" and not result.get("ok"):
        result["signed"] = (sch.last_result or {}).get("signed", {})   # keep the baseline across a failed run
    with session(settings) as s:
        sch = s.get(Schedule, sid)
        sch.last_run, sch.next_run, sch.last_result = now, now + timedelta(minutes=sch.every_minutes), result
        s.add(sch)
        s.add(AuditEvent(actor="scheduler", action=f"schedule.run.{sch.kind}", target=sch.id,
                         detail={k: v for k, v in result.items() if k != "signed"}))
        s.commit()
        s.refresh(sch)
        s.expunge(sch)
        return sch


def start(settings: Settings, firmware, interval: float = 60) -> threading.Event:
    stop = threading.Event()

    def loop():
        while not stop.wait(interval):
            try:
                tick(settings, firmware)
            except Exception:  # noqa: BLE001 - the loop must survive anything
                pass
    threading.Thread(target=loop, name="ark-scheduler", daemon=True).start()
    return stop
