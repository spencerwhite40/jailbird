"""jb.update_watch: first run snapshots, a later change is reported and audited."""
from fastapi.testclient import TestClient

from jailbird_server import routes
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.db import session
from jailbird_server.models import Device
from jailbird_server.tls import ensure_certs


def test_watch(settings, monkeypatch):
    ensure_certs(settings)
    c = TestClient(create_app(settings, "https"), client=("192.168.1.44", 1))
    h = {"Authorization": f"Bearer {_new_token(settings, 't')}"}
    with session(settings) as s:
        s.add(Device(name="ipod", product_type="iPod4,1", os_version="6.1.6", os_build="10B500"))
        s.add(Device(name="blank"))
        s.commit()
    r = c.post("/v1/admin/jb/update-watch", headers=h).json()
    ipod = next(x for x in r["devices"] if x["name"] == "ipod")
    assert ipod["first_snapshot"] and ipod["route"]["recipe"] == "Aquila" and ipod["route"]["overall"] == "untethered"
    assert "p0sixspwn" in ipod["route"]["alternatives"] and r["changed"] == 0

    real = routes.summarize
    monkeypatch.setattr(routes, "summarize", lambda p: {**real(p), "recipe": "NewTool"})
    r = c.post("/v1/admin/jb/update-watch", headers=h).json()
    ipod = next(x for x in r["devices"] if x["name"] == "ipod")
    assert ipod["changed"] == {"recipe": {"was": "Aquila", "now": "NewTool"}} and r["changed"] == 1
    ev = c.get("/v1/admin/audit", headers=h, params={"action": "jb.route_changed"}).json()
    assert ev[0]["detail"]["devices"][0]["name"] == "ipod"
