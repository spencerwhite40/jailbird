"""ARK Command Center: session-token gate, fleet/pair/themes/plan through the same tools as MCP, USB reporting
when usbmuxd is absent, and the Claude pane streaming a (fake) Claude Code CLI's stream-json as SSE."""
import json
import os
import stat
import sys

import pytest
from fastapi.testclient import TestClient

from jailbird_server import security
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.desktop.server import create_desktop
from jailbird_server.tls import ensure_certs


@pytest.fixture
def desk(settings, tmp_path):
    from jailbird_server import mcp_server
    security.load_or_create_master_key(settings)
    ensure_certs(settings)
    tok = _new_token(settings, "test")
    be = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    be.headers["Authorization"] = f"Bearer {tok}"
    mcp_server.backend._client = be
    fake = tmp_path / "claude"
    fake.write_text(f"""#!{sys.executable}
import json, sys
args = sys.argv[1:]
sid = "11111111-2222-3333-4444-555555555555"
print(json.dumps({{"type": "system", "subtype": "init", "session_id": sid}}))
print(json.dumps({{"type": "assistant", "message": {{"content": [
    {{"type": "text", "text": "got: " + args[args.index("-p") + 1]}},
    {{"type": "tool_use", "name": "mcp__jailbird__fleet_list", "input": {{"select": "all"}}}}]}}}}))
print(json.dumps({{"type": "result", "result": "done", "session_id": sid, "resumed": "--resume" in args}}))
""")
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    app = create_desktop("sess-token-123", claude_bin=str(fake))
    return TestClient(app), {"X-ARK-Session": "sess-token-123"}


def test_page_and_token_gate(desk):
    c, h = desk
    assert "ARK Command Center" in c.get("/").text
    assert c.get("/api/fleet").status_code == 401
    assert c.get("/api/fleet", headers={"X-ARK-Session": "wrong"}).status_code == 401
    assert c.get("/api/fleet", headers=h).json()["count"] == 0


def test_pair_themes_plan_usb(desk):
    c, h = desk
    p = c.post("/api/pair", json={"name": "ipod"}, headers=h).json()
    assert len(p["code"]) == 14
    assert "assignments" in c.get("/api/themes", headers=h).json()
    plan = c.get("/api/plan", params={"target": "iPhone8,4", "version": "15.8.3"}, headers=h).json()
    assert plan["plan"]["recipe"]
    assert c.get("/api/plan", params={"target": "iPhone SE", "version": "15.8.3"}, headers=h).status_code in (404, 502)
    u = c.get("/api/usb", headers=h).json()
    assert "devices" in u                       # no usbmuxd here: reported, not a crash


@pytest.mark.skipif(os.name == "nt", reason="fake claude is a shebang script")
def test_claude_pane_streams(desk):
    c, h = desk
    r = c.post("/api/claude", json={"prompt": "list the fleet"}, headers=h)
    events = [json.loads(line[6:]) for line in r.text.splitlines() if line.startswith("data: ")]
    assert events[0]["session_id"].startswith("1111")
    texts = [x["text"] for e in events if e["type"] == "assistant" for x in e["message"]["content"] if x["type"] == "text"]
    assert texts == ["got: list the fleet"]
    assert events[-1] == {"type": "ark_done", "exit_status": 0}
    r2 = c.post("/api/claude", json={"prompt": "again", "session_id": events[0]["session_id"]}, headers=h)
    assert '"resumed": true' in r2.text
    assert c.post("/api/claude", json={"prompt": "x", "session_id": "bad id!"}, headers=h).status_code == 422


def test_ops_control_and_alerts(desk):
    c, h = desk
    o = c.get("/api/ops", headers=h).json()
    assert o["status"]["control"]["stopped"] is False and o["schedules"] == []
    assert c.post("/api/control/stop", headers=h).json()["stopped"]
    assert c.get("/api/control", headers=h).json()["reason"] == "stopped from the Command Center"
    assert c.post("/api/control/resume", headers=h).json()["stopped"] is False     # the owner's console can resume
    assert c.post("/api/control/other", headers=h).status_code == 404
    assert c.get("/api/alerts", headers=h).json()["count"] == 0
    assert c.get("/api/signing", headers=h).json() == {"devices": [], "errors": []}
