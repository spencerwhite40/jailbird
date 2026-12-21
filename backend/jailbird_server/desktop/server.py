"""ARK Command Center (Phase 5 v1): a local web app on 127.0.0.1, served by the same package as the backend and the
MCP server, so it runs on Windows, macOS and Linux with nothing else to install. It is a thin client:

- fleet, device detail, health history, pairing, theme push -> the backend admin API (same calls as the MCP tools)
- devices plugged into THIS machine -> the USB layer (usbdev), recorded into the fleet's health history
- the Claude pane -> Claude Code CLI run headless in the repo (`claude -p --output-format stream-json`), streamed
  to the page; conversations continue with --resume

Only this machine can reach it (127.0.0.1), and every API call needs the random session token minted at launch
(in the URL fragment the launcher opens), so other web pages in the same browser can't drive it.
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field

from .. import knowledge as kn
from .. import mcp_server as tools

HERE = Path(__file__).resolve().parent


class PairIn(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120)
    ttl_minutes: int = Field(default=15, ge=1, le=1440)


class PushIn(BaseModel):
    source: str
    select: str = "all"
    respring: bool = False


class ClaudeIn(BaseModel):
    prompt: str = Field(min_length=1, max_length=20000)
    session_id: Optional[str] = Field(default=None, pattern="^[A-Za-z0-9-]{8,64}$")


def create_desktop(session_token: str | None = None, claude_bin: str | None = None) -> FastAPI:
    token = session_token or secrets.token_urlsafe(24)
    app = FastAPI(title="ARK Command Center", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.token = token

    def auth(x_ark_session: str = Header(default="")) -> None:
        if not secrets.compare_digest(x_ark_session, token):
            raise HTTPException(401, "missing or wrong session token (open the link `jailbird desktop` printed)")

    def call(fn, *a, **kw) -> Any:
        try:
            return fn(*a, **kw)
        except RuntimeError as e:
            raise HTTPException(502, str(e))
        except kn.KnowledgeError as e:
            raise HTTPException(404, str(e))

    @app.get("/", response_class=HTMLResponse)
    def page():
        return (HERE / "index.html").read_text(encoding="utf-8")

    @app.get("/api/fleet", dependencies=[Depends(auth)])
    def fleet(select: str = "all"):
        return call(tools.fleet_list, select)

    @app.get("/api/control", dependencies=[Depends(auth)])
    def control_get():
        return call(tools.control_status)

    @app.post("/api/control/{what}", dependencies=[Depends(auth)])
    def control_set(what: str):
        # The owner's console: the one place besides the CLI that can resume after a kill-switch stop.
        if what == "stop":
            return call(tools.control_stop_all, "stopped from the Command Center")
        if what == "resume":
            return call(tools.backend.post, "/v1/admin/control/resume")
        raise HTTPException(404)

    @app.get("/api/ops", dependencies=[Depends(auth)])
    def ops():
        return {"status": call(tools.backend_status), "schedules": call(tools.schedule_list),
                "audit": call(tools.audit_query, None, None, None, None, 15),
                "hosts": call(tools.host_list)["hosts"], "mirrors": call(tools.repo_mirror_jobs)[:5],
                "fw_jobs": call(tools.fw_jobs)[:5]}

    @app.get("/api/signing", dependencies=[Depends(auth)])
    def signing(select: str = "all"):
        return call(tools.fw_signing_watch, select)

    @app.get("/api/alerts", dependencies=[Depends(auth)])
    def alerts():
        return call(tools.fleet_alerts)

    @app.get("/api/device/{device}", dependencies=[Depends(auth)])
    def device(device: str):
        return {"device": call(tools.fleet_get, device), "history": call(tools.fleet_health_history, device, 90)}

    @app.post("/api/pair", dependencies=[Depends(auth)])
    def pair(body: PairIn):
        return call(tools.fleet_register, body.name, body.ttl_minutes)

    @app.get("/api/usb", dependencies=[Depends(auth)])
    def usb():
        try:
            devs = tools.device_list()
        except RuntimeError as e:
            return {"available": False, "error": str(e), "devices": []}
        return {"available": True, "devices": devs}

    @app.post("/api/usb/{udid}/diag", dependencies=[Depends(auth)])
    def usb_diag(udid: str):
        return call(tools.diag_full, udid, True)

    @app.get("/api/themes", dependencies=[Depends(auth)])
    def themes():
        return {"sources": call(tools.theme_list), "assignments": call(tools.theme_assignments)}

    @app.post("/api/themes/push", dependencies=[Depends(auth)])
    def theme_push(body: PushIn):
        return call(tools.theme_push, body.source, body.select, body.respring, False)

    @app.get("/api/repo", dependencies=[Depends(auth)])
    def repo():
        return call(tools.repo_list)

    @app.get("/api/plan", dependencies=[Depends(auth)])
    def plan(target: str, version: Optional[str] = None, host: str = "generic-windows-amd-desktop"):
        return call(tools.jb_plan, target, version, None, host, False)

    @app.post("/api/claude", dependencies=[Depends(auth)])
    def claude(body: ClaudeIn):
        exe = claude_bin or shutil.which("claude")
        if not exe:
            raise HTTPException(503, "Claude Code CLI not found: install it, then `claude mcp add jailbird ...` "
                                     "(the setup script does this)")
        args = [exe, "-p", body.prompt, "--output-format", "stream-json", "--verbose"]
        if body.session_id:
            args += ["--resume", body.session_id]
        try:
            cwd = str(kn.repo_root())
        except kn.KnowledgeError:
            cwd = os.getcwd()
        proc = subprocess.Popen(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace")

        def stream():
            try:
                for line in proc.stdout:          # one JSON event per line -> one SSE message
                    line = line.strip()
                    if line:
                        yield f"data: {line}\n\n"
                rc = proc.wait()
                yield f"data: {json.dumps({'type': 'ark_done', 'exit_status': rc})}\n\n"
            finally:
                if proc.poll() is None:
                    proc.kill()

        return StreamingResponse(stream(), media_type="text/event-stream")

    return app


def run(port: int = 8765, open_browser: bool = True) -> None:
    import uvicorn
    import webbrowser
    app = create_desktop()
    url = f"http://127.0.0.1:{port}/#{app.state.token}"
    print(f"ARK Command Center: {url}")
    if open_browser:
        webbrowser.open(url)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
