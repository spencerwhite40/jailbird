"""notify: audit-only by default, ntfy/webhook delivery when configured, allowed during a stop."""
import httpx
from fastapi.testclient import TestClient

from jailbird_server import control, notify
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.tls import ensure_certs


def test_channels(settings):
    seen = []

    def h(req):
        seen.append(req)
        return httpx.Response(200)
    cl = httpx.Client(transport=httpx.MockTransport(h))
    assert notify.send(settings, "t", "m")["channel"] == "audit-only"
    settings.notify = {"kind": "ntfy", "url": "http://home:2586/ark"}
    out = notify.send(settings, "DFU needed", "hold power + home", "physical", cl)
    assert out["delivered"] and seen[-1].headers["Priority"] == "high" and seen[-1].content == b"hold power + home"
    settings.notify = {"kind": "webhook", "url": "http://home/hook"}
    assert notify.send(settings, "x", "y", "critical", cl)["delivered"]
    assert b'"level":"critical"' in seen[-1].content.replace(b" ", b"")
    try:
        notify.send(settings, "x", "y", "loud")
        raise AssertionError
    except ValueError:
        pass


def test_api_audited_and_works_when_stopped(settings):
    ensure_certs(settings)
    c = TestClient(create_app(settings, "https"), client=("192.168.1.43", 1))
    h = {"Authorization": f"Bearer {_new_token(settings, 't')}"}
    control.stop(settings, "t", "x")
    r = c.post("/v1/admin/notify", headers=h, json={"title": "need you", "message": "pick a route", "level": "decision"})
    assert r.status_code == 200 and r.json()["channel"] == "audit-only"
    ev = c.get("/v1/admin/audit", headers=h, params={"action": "notify."}).json()[0]
    assert ev["action"] == "notify.decision" and ev["detail"]["title"] == "need you"
