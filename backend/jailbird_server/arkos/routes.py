"""ARKOS routes. /os/* is for people on a device (both listeners, no token: the home-network guard is the gate,
reads are open, the one write is a day-log line that anyone at home may add). /v1/admin/os/* is the same data
for the Command Center and the MCP server."""
from __future__ import annotations

from typing import Callable, Optional
from urllib.parse import parse_qs

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field

from ..config import Settings
from ..db import session
from . import core, html


class NoteIn(BaseModel):
    who: str = Field(min_length=1, max_length=core.MAX_WHO)
    text: str = Field(min_length=1, max_length=core.MAX_NOTE)


class OsSettingsIn(BaseModel):
    site_name: Optional[str] = Field(default=None, max_length=40)
    day_one: Optional[str] = Field(default=None, description="YYYY-MM-DD: day 1 of the day log")
    counters: Optional[dict[str, Optional[str]]] = Field(
        default=None, description='days-since counters, {"Rain": "YYYY-MM-DD"}; a null date removes one')


def register(app: FastAPI, settings: Settings, admin: Callable, audit: Callable) -> None:
    def cfg() -> dict:
        return Settings.load(settings.data_dir).arkos or {}

    def alert_cfg() -> dict:
        return Settings.load(settings.data_dir).alerts

    @app.get("/os", include_in_schema=False)
    def os_root():
        return RedirectResponse("/os/", status_code=302)

    @app.get("/os/", response_class=HTMLResponse)
    def os_home():
        with session(settings) as s:
            return html.home(core.home(s, cfg(), alert_cfg()))

    @app.get("/os/network", response_class=HTMLResponse)
    def os_network():
        with session(settings) as s:
            h = core.home(s, cfg(), alert_cfg())
            return html.network(core.network(s, alert_cfg()), f"DAY {h['day']}" if h["day"] else "DAY -")

    @app.get("/os/log", response_class=HTMLResponse)
    def os_log(day: Optional[str] = Query(default=None, max_length=10)):
        with session(settings) as s:
            return html.daylog(core.daylog(s, cfg(), core.parse_day(day)))

    @app.post("/os/log")
    async def os_log_add(request: Request):
        raw = await request.body()
        if len(raw) > 4096:
            raise HTTPException(413)
        form = parse_qs(raw.decode("utf-8", "replace"))
        who, text = (form.get("who") or [""])[0], (form.get("text") or [""])[0]
        addr = request.client.host if request.client else "?"
        with session(settings) as s:
            try:
                core.add_note(s, who, text, f"os:{addr}")
            except ValueError as e:
                return HTMLResponse(html.daylog(core.daylog(s, cfg()), error=str(e)), status_code=400)
            audit(s, f"os:{addr}", "arkos.log.add", None, who=who[:core.MAX_WHO])
            s.commit()
        return RedirectResponse("/os/log", status_code=303)

    # ---- the same data for the Command Center and the MCP server
    @app.get("/v1/admin/os/home")
    def admin_os_home(actor: str = Depends(admin)):
        with session(settings) as s:
            return {**core.home(s, cfg(), alert_cfg()), "settings": cfg()}

    @app.get("/v1/admin/os/network")
    def admin_os_network(actor: str = Depends(admin)):
        with session(settings) as s:
            return core.network(s, alert_cfg())

    @app.get("/v1/admin/os/log")
    def admin_os_log(day: Optional[str] = Query(default=None, max_length=10), actor: str = Depends(admin)):
        if day and not core.parse_day(day):
            raise HTTPException(422, "day must be YYYY-MM-DD")
        with session(settings) as s:
            return core.daylog(s, cfg(), core.parse_day(day))

    @app.post("/v1/admin/os/log")
    def admin_os_log_add(body: NoteIn, actor: str = Depends(admin)):
        with session(settings) as s:
            try:
                n = core.add_note(s, body.who, body.text, actor)
            except ValueError as e:
                raise HTTPException(422, str(e))
            audit(s, actor, "arkos.log.add", None, who=n.who)
            s.commit()
            return core.daylog(s, cfg())

    @app.post("/v1/admin/os/settings")
    def admin_os_settings(body: OsSettingsIn, actor: str = Depends(admin)):
        st = Settings.load(settings.data_dir)
        cur = dict(st.arkos or {})
        if body.site_name is not None:
            cur["site_name"] = body.site_name.strip()
        if body.day_one is not None:
            if not core.parse_day(body.day_one):
                raise HTTPException(422, "day_one must be YYYY-MM-DD")
            cur["day_one"] = body.day_one
        if body.counters is not None:
            counters = dict(cur.get("counters") or {})
            for name, when in body.counters.items():
                name = " ".join(name.split())[:24]
                if when is None:
                    counters.pop(name, None)
                elif not core.parse_day(when):
                    raise HTTPException(422, f"counter {name!r}: date must be YYYY-MM-DD")
                elif name:
                    counters[name] = when
            cur["counters"] = counters
        st.arkos = cur
        st.save()
        with session(settings) as s:
            audit(s, actor, "arkos.settings", None, **{k: v for k, v in body.model_dump().items() if v is not None})
            s.commit()
        return cur
