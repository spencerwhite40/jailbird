"""Phase 6 groundwork: versioned per-device jailbreak playbooks (spec: "Per-device playbooks versioned in the
backend"; work-out: "every playbook needs a recorded, passing real-device run before it runs unattended").

A playbook is the toolbox's own plan (toolbox/hosts/plan_for_device.py -> recipes -> resolve_env) for one
identifier + iOS build + host profile, frozen with a content hash. Regenerating after the toolbox data changed
makes a new version, which starts untested. Runs are recorded here and appended to toolbox/hosts/test_log.jsonl
(TEST_PLAN.md format) so the repo keeps the evidence.
"""
from __future__ import annotations

import hashlib
import json
from datetime import timezone

from sqlmodel import select

from . import knowledge as kn
from .config import Settings
from .db import session
from .models import Device, Playbook, PlaybookRun, utcnow

OUTCOMES = ("passed", "failed", "partial")


class PlaybookError(ValueError):
    pass


def _doc_from_plan(plan: dict) -> dict:
    phases = []
    for s in plan.get("steps", []):
        env = s.get("env") or {}
        if isinstance(env, list):
            env = env[0] if env else {}
        phases.append({k: s.get(k) for k in ("phase", "tool", "route", "target", "target_ipsw", "recipe", "recipe_status",
                                              "note") if s.get(k) is not None} | {
            "variants": env.get("variants_chosen"), "runnable_as_is": env.get("runnable_as_is"),
            "blockers": env.get("blockers", []), "setup": env.get("setup", []),
            "device_steps": env.get("device_steps", []), "steps": env.get("steps", []),
            "fallback_ladder": env.get("fallback_ladder", [])})
    return {"device": plan.get("device"), "host": plan.get("host"), "plan": plan.get("plan"),
            "result": plan.get("result"), "matrix_row": plan.get("matrix_row"),
            "device_context": plan.get("device_context"), "phases": phases,
            "dev_platform": plan.get("dev_platform")}


def generate(settings: Settings, target: str, version: str | None = None, build: str | None = None,
             host: str = "generic-windows-amd-desktop", with_requirements: bool = False) -> dict:
    with session(settings) as s:
        dev = s.get(Device, target) or s.exec(select(Device).where(Device.name == target)).first()
        if dev:
            if not dev.product_type:
                raise PlaybookError(f"fleet device {target} hasn't reported its model")
            target, version, build = dev.product_type, version or dev.os_version, build or dev.os_build
    ident = kn.resolve_identifier(target)
    plan = kn.jb_plan(ident, version, build, host, with_requirements)
    doc = _doc_from_plan(plan)
    blob = json.dumps(doc, sort_keys=True, default=str).encode()
    sha = hashlib.sha256(blob).hexdigest()
    key = f"{ident}|{(plan.get('device') or {}).get('build') or build or version}|{host}"
    with session(settings) as s:
        latest = s.exec(select(Playbook).where(Playbook.key == key).order_by(Playbook.version.desc())).first()
        if latest and latest.content_sha256 == sha:
            return {**view(latest), "unchanged": True}
        pb = Playbook(key=key, version=(latest.version + 1) if latest else 1, content_sha256=sha, doc=doc)
        s.add(pb)
        s.commit()
        s.refresh(pb)
        return {**view(pb), "unchanged": False}


def view(pb: Playbook, full: bool = True) -> dict:
    out = {"id": pb.id, "key": pb.key, "version": pb.version, "status": pb.status,
           "unattended_allowed": pb.status == "tested", "content_sha256": pb.content_sha256,
           "created_at": pb.created_at.isoformat()}
    if full:
        out["doc"] = pb.doc
    return out


def listing(settings: Settings, ident: str | None = None) -> list[dict]:
    with session(settings) as s:
        q = select(Playbook).order_by(Playbook.key, Playbook.version.desc())
        rows = [p for p in s.exec(q) if not ident or p.key.startswith(ident + "|")]
        runs = {}
        for r in s.exec(select(PlaybookRun)):
            runs.setdefault(r.playbook_id, []).append(r.outcome)
        return [{**view(p, full=False), "runs": runs.get(p.id, [])} for p in rows]


def get(settings: Settings, playbook_id: str) -> dict:
    with session(settings) as s:
        pb = s.get(Playbook, playbook_id)
        if not pb:
            raise PlaybookError("no such playbook")
        runs = s.exec(select(PlaybookRun).where(PlaybookRun.playbook_id == pb.id).order_by(PlaybookRun.at)).all()
        return {**view(pb), "runs": [r.model_dump(mode="json") for r in runs]}


def record_run(settings: Settings, playbook_id: str, outcome: str, device: str | None = None, notes: str = "",
               step_results: list | None = None, actor: str = "admin", log_to_repo: bool = True) -> dict:
    if outcome not in OUTCOMES:
        raise PlaybookError(f"outcome must be one of {', '.join(OUTCOMES)}")
    with session(settings) as s:
        pb = s.get(Playbook, playbook_id)
        if not pb:
            raise PlaybookError("no such playbook")
        dev_id = None
        if device:
            dev = s.get(Device, device) or s.exec(select(Device).where(Device.name == device)).first()
            if not dev:
                raise PlaybookError(f"no fleet device {device}")
            dev_id = dev.id
        run = PlaybookRun(playbook_id=pb.id, device_id=dev_id, outcome=outcome, notes=notes,
                          step_results=step_results or [], actor=actor)
        s.add(run)
        if outcome == "passed" and pb.status == "untested":
            pb.status = "tested"
            s.add(pb)
        s.commit()
        ident, build, host = pb.key.split("|")
        phases = (pb.doc or {}).get("phases") or [{}]
        entry = {"at": run.at.replace(tzinfo=run.at.tzinfo or timezone.utc).isoformat(), "layer": "playbook",
                 "host_profile": host, "device": ident, "build": build,
                 "recipe": next((p.get("recipe") for p in phases if p.get("recipe")), None),
                 "variant": next((p.get("variants") for p in phases if p.get("variants")), None),
                 "playbook": f"{pb.key} v{pb.version}", "result": "pass" if outcome == "passed" else outcome,
                 "fleet_device": dev_id, "notes": notes}
        logged = None
        if log_to_repo:
            try:
                log = kn.repo_root() / "toolbox" / "hosts" / "test_log.jsonl"
                with log.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, default=str) + "\n")
                logged = str(log)
            except (kn.KnowledgeError, OSError):
                logged = None
        return {"run": run.model_dump(mode="json"), "playbook_status": pb.status,
                "unattended_allowed": pb.status == "tested", "test_log": logged}


def retire(settings: Settings, playbook_id: str) -> dict:
    with session(settings) as s:
        pb = s.get(Playbook, playbook_id)
        if not pb:
            raise PlaybookError("no such playbook")
        pb.status = "retired"
        s.add(pb)
        s.commit()
        return view(pb, full=False)


def assert_unattended_ok(settings: Settings, playbook_id: str) -> None:
    """The gate any future executor must call before running a playbook without a person watching."""
    with session(settings) as s:
        pb = s.get(Playbook, playbook_id)
        if not pb or pb.status != "tested":
            raise PlaybookError("this playbook version has no recorded passing real-device run: it may only run "
                                "attended (spec Phase 6)")
