from fastapi.testclient import TestClient

from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.tls import ensure_certs


def test_status_and_logs(settings):
    ensure_certs(settings)
    c = TestClient(create_app(settings, "https"), client=("192.168.1.45", 1))
    h = {"Authorization": f"Bearer {_new_token(settings, 't')}"}
    st = c.get("/v1/admin/status", headers=h).json()
    assert st["control"] == {"stopped": False} and st["fleet"]["devices"] == 0 and st["notify_channel"] == "audit-only"
    assert st["storage_bytes"]["database"] > 0 and st["disk"]["free"] > 0
    assert c.get("/v1/admin/logs", headers=h).json()["lines"] == []
    log = settings.data_dir / "logs"
    log.mkdir(parents=True)
    (log / "backend.log").write_text("a INFO start\nb ERROR boom\nc INFO ok\n")
    assert c.get("/v1/admin/logs", headers=h, params={"match": "error"}).json()["lines"] == ["b ERROR boom"]
    assert c.get("/v1/admin/logs", headers=h, params={"lines": 1}).json()["lines"] == ["c INFO ok"]
