"""jb.update_watch: flag devices whose best jailbreak route changed (a new tool or exploit landed in the toolbox's
matrix/recipes, or the device's iOS changed). The route is summarized from the toolbox's own decision path
(knowledge.jb_plan) and kept on the device record; a difference from the last snapshot is reported."""
from __future__ import annotations

from typing import Any

from . import knowledge as kn


def summarize(plan: dict) -> dict[str, Any]:
    p = plan.get("plan") or {}
    row = plan.get("matrix_row") or {}
    return {"action": p.get("action"), "recipe": p.get("recipe"), "overall": p.get("overall"),
            "requires": p.get("requires"), "wipes_device": p.get("wipes_device"),
            "steps": [f"{s.get('phase')}:{s.get('tool')}" for s in plan.get("steps", [])],
            "alternatives": sorted(a.get("tool") for a in row.get("alternatives", []) if a.get("tool"))}


def check(devices: list[Any], host: str = "generic-windows-amd-desktop") -> list[dict[str, Any]]:
    """For each device with a known model and iOS: its route now, the last snapshot, and what changed.
    Returns rows; the caller stores row['route'] as the device's new snapshot."""
    rows = []
    for d in devices:
        if not d.product_type or not d.os_version:
            rows.append({"device_id": d.id, "name": d.name, "note": "model or iOS unknown"})
            continue
        try:
            now = summarize(kn.jb_plan(d.product_type, d.os_version, d.os_build, host))
        except Exception as e:  # noqa: BLE001 - per-device
            rows.append({"device_id": d.id, "name": d.name, "error": str(e)[:300]})
            continue
        last = (d.extra or {}).get("route_snapshot")
        changed = {k: {"was": last.get(k), "now": now[k]} for k in now if last and last.get(k) != now[k]} if last else {}
        rows.append({"device_id": d.id, "name": d.name, "identifier": d.product_type, "ios": d.os_version,
                     "route": now, "first_snapshot": last is None, "changed": changed})
    return rows
