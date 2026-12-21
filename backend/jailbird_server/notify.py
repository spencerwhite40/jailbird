"""notify.send: tell the owner something (action done, decision needed, physical step needed, critical alert).

Every notification is recorded in the audit log (`notify.<level>`), so the Command Center and `audit_query` always
have it. Delivery beyond that is optional and the owner's choice, set in settings.json `notify`:

    {"kind": "ntfy", "url": "http://<home-server>:2586/ark"}      # ntfy (self-hostable; phone app subscribes)
    {"kind": "webhook", "url": "https://..."}                      # JSON POST {title, message, level, tags}

Nothing is sent anywhere until that is set. Message text is capped and never includes secrets the backend holds.
"""
from __future__ import annotations

from typing import Any

import httpx

from .config import Settings

LEVELS = ("info", "action", "decision", "physical", "critical")
NTFY_PRIORITY = {"info": "default", "action": "default", "decision": "high", "physical": "high", "critical": "urgent"}


def send(settings: Settings, title: str, message: str, level: str = "info",
         client: httpx.Client | None = None) -> dict[str, Any]:
    if level not in LEVELS:
        raise ValueError(f"level is one of {', '.join(LEVELS)}")
    title, message = title.strip()[:120], message.strip()[:2000]
    cfg = getattr(settings, "notify", None) or {}
    out: dict[str, Any] = {"title": title, "level": level, "delivered": False, "channel": cfg.get("kind") or "audit-only"}
    if not cfg.get("url") or cfg.get("kind") not in ("ntfy", "webhook"):
        out["note"] = "recorded in the audit log only: no delivery channel set (settings.json `notify`)"
        return out
    own = client is None
    c = client or httpx.Client(timeout=15)
    try:
        if cfg["kind"] == "ntfy":
            r = c.post(cfg["url"], content=message.encode(),
                       headers={"Title": title.encode("ascii", "replace").decode(), "Priority": NTFY_PRIORITY[level],
                                "Tags": f"ark,{level}"})
        else:
            r = c.post(cfg["url"], json={"title": title, "message": message, "level": level, "source": "ark"})
        out["delivered"] = r.status_code < 400
        out["status"] = r.status_code
    except httpx.HTTPError as e:
        out["error"] = str(e)[:300]
    finally:
        if own:
            c.close()
    return out
