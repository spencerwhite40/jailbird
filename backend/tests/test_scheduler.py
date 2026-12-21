"""Recurring jobs: blobs saved once per signed version, signing changes recorded, alerts logged, kill switch pauses."""
import os
import stat
import sys
from datetime import timedelta

import pytest
import httpx
from fastapi.testclient import TestClient

import test_firmware as tf
from jailbird_server import control, scheduler
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.db import session
from jailbird_server.firmware import Firmware
from jailbird_server.models import Device, Schedule, utcnow
from jailbird_server.tls import ensure_certs
from test_blobs import FAKE


def setup(settings, tmp_path, monkeypatch, api=tf.api):
    fake = tmp_path / "tsschecker"
    fake.write_text(FAKE.format(py=sys.executable))
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("JAILBIRD_TSSCHECKER", str(fake))
    ensure_certs(settings)
    app = create_app(settings, "https")
    fw = Firmware(settings, lambda: httpx.Client(transport=httpx.MockTransport(api)))
    fw_cache_off = fw.device
    fw.device = lambda ident, fresh=False: fw_cache_off(ident, True)
    app.state.firmware = fw
    c = TestClient(app, client=("192.168.1.42", 1))
    h = {"Authorization": f"Bearer {_new_token(settings, 't')}"}
    with session(settings) as s:
        s.add(Device(name="ipod", product_type="iPod4,1", os_version="6.1.6", os_build="10B500",
                     diagnostics={"usb": {"identity": {"UniqueChipID": 0xABC, "HardwareModel": "N81AP"}}}))
        s.commit()
    return app, c, h


@pytest.mark.skipif(os.name == "nt", reason="fake tsschecker is a shebang script")
def test_blobs_once_and_pause(settings, tmp_path, monkeypatch):
    app, c, h = setup(settings, tmp_path, monkeypatch)
    sch = c.post("/v1/admin/schedules", headers=h, json={"kind": "blobs", "every_minutes": 60}).json()
    assert c.post("/v1/admin/schedules", headers=h, json={"kind": "nope"}).status_code == 422
    assert scheduler.tick(settings, app.state.firmware) == [sch["id"]]
    first = c.get("/v1/admin/schedules", headers=h).json()[0]
    assert first["last_result"]["saved"][0]["versions"] == ["6.1.6"]
    assert scheduler.tick(settings, app.state.firmware) == []            # not due again yet
    again = c.post(f"/v1/admin/schedules/{sch['id']}/run", headers=h).json()
    assert again["last_result"] == {"ok": True, "saved": [], "skipped": []}   # already have that blob

    control.stop(settings, "t", "pause")
    later = utcnow() + timedelta(hours=2)
    assert scheduler.tick(settings, app.state.firmware, later) == []
    control.resume(settings, "t")
    assert scheduler.tick(settings, app.state.firmware, later) == [sch["id"]]
    c.post(f"/v1/admin/schedules/{sch['id']}/remove", headers=h)
    assert scheduler.tick(settings, app.state.firmware, later + timedelta(days=1)) == []


def test_signing_change_is_audited(settings, tmp_path, monkeypatch):
    state = {"signed": True}

    def api(req):
        r = tf.api(req)
        if req.url.path == "/v4/device/iPod4,1":
            d = r.json() if hasattr(r, "json") else None
            import json
            d = json.loads(r.content)
            d["firmwares"][0]["signed"] = state["signed"]
            return httpx.Response(200, json=d)
        return r
    app, c, h = setup(settings, tmp_path, monkeypatch, api)
    sid = c.post("/v1/admin/schedules", headers=h, json={"kind": "signing", "every_minutes": 15}).json()["id"]
    c.post(f"/v1/admin/schedules/{sid}/run", headers=h)
    state["signed"] = False                                              # Apple stops signing 6.1.6
    r = c.post(f"/v1/admin/schedules/{sid}/run", headers=h).json()["last_result"]
    assert r["changes"] == [{"identifier": "iPod4,1", "opened": [], "closed": ["6.1.6 (10B500)"]}]
    ev = c.get("/v1/admin/audit", headers=h, params={"action": "schedule.signing_changed"}).json()
    assert ev[0]["detail"]["closed"] == ["6.1.6 (10B500)"]


def test_alerts_kind(settings, tmp_path, monkeypatch):
    app, c, h = setup(settings, tmp_path, monkeypatch)
    sid = c.post("/v1/admin/schedules", headers=h, json={"kind": "alerts", "every_minutes": 15}).json()["id"]
    out = c.post(f"/v1/admin/schedules/{sid}/run", headers=h).json()["last_result"]
    assert out["ok"] and out["counts"]["info"] == 1                     # never checked in
    with session(settings) as s:
        assert s.get(Schedule, sid).next_run > utcnow()


def test_tools_release_watch(settings, tmp_path, monkeypatch):
    tags = {"v": "1.0"}

    def gh(req):
        return httpx.Response(200, json=[{"tag_name": tags["v"]}]) if "palera1n/palera1n" in req.url.path \
            else httpx.Response(404, json={})
    app, c, h = setup(settings, tmp_path, monkeypatch)
    app.state.firmware.github_client_factory = lambda: httpx.Client(transport=httpx.MockTransport(gh))
    sid = c.post("/v1/admin/schedules", headers=h, json={"kind": "tools", "every_minutes": 60}).json()["id"]
    first = c.post(f"/v1/admin/schedules/{sid}/run", headers=h).json()["last_result"]
    assert first["latest"]["palera1n/palera1n"] == "1.0" and first["new"] == []
    tags["v"] = "2.0"
    r = c.post(f"/v1/admin/schedules/{sid}/run", headers=h).json()["last_result"]
    assert r["new"] == [{"repo": "palera1n/palera1n", "was": "1.0", "now": "2.0"}]
    assert c.get("/v1/admin/audit", headers=h, params={"action": "knowledge.tool_release"}).json()
