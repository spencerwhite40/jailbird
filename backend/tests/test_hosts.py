"""Host registry + host_exec over SSH (same in-process SSH stand-in as the device tests)."""
from fastapi.testclient import TestClient

from jailbird_server import remote
from jailbird_server.app import create_app
from test_phase3 import _free_port
from test_phase5_ssh import FakeDevice, token  # noqa: F401


def test_hosts(settings, token):  # noqa: F811
    c = TestClient(create_app(settings, "https"), client=("192.168.1.50", 1))
    h = {"Authorization": f"Bearer {token}"}
    _, pub = remote.keypair(settings)
    srv = FakeDevice(pub, _free_port()).start()
    try:
        r = c.post("/v1/admin/hosts", headers=h, json={"name": "macbook", "address": "127.0.0.1", "port": srv.port,
                                                        "user": "spencer", "os": "macos", "profile": "macbook-air"}).json()
        assert r["backend_public_key"] == pub and "Remote Login" in r["install_key_at"]
        assert c.post("/v1/admin/hosts", headers=h, json={"name": "macbook", "address": "x", "user": "u"}).status_code == 409
        assert c.post("/v1/admin/hosts", headers=h, json={"name": "bad", "address": "a;b", "user": "u"}).status_code == 422

        out = c.post("/v1/admin/hosts/macbook/exec", headers=h, json={"command": "echo hello"}).json()
        assert out["stdout"] == "hello\n" and out["exit_status"] == 0
        assert c.get("/v1/admin/hosts", headers=h).json()["hosts"][0]["hostkey"].startswith("SHA256:")

        dry = c.post("/v1/admin/hosts/macbook/exec", headers=h,
                     json={"applescript": 'tell application "iTunes" to quit\nreturn "ok"', "dry_run": True}).json()
        assert dry["command"] == """osascript -e 'tell application "iTunes" to quit' -e 'return "ok"'"""
        assert c.post("/v1/admin/hosts/macbook/exec", headers=h, json={}).status_code == 400

        c.post("/v1/admin/hosts", headers=h, json={"name": "pc", "address": "127.0.0.1", "user": "sw", "os": "windows"})
        assert c.post("/v1/admin/hosts/pc/exec", headers=h, json={"applescript": "x"}).status_code == 400
        assert c.post("/v1/admin/hosts/pc/retire", headers=h).json() == {"retired": "pc"}
        assert c.post("/v1/admin/hosts/pc/exec", headers=h, json={"command": "echo"}).status_code == 404
        ev = c.get("/v1/admin/audit", headers=h, params={"action": "host.exec"}).json()
        assert ev[0]["detail"]["command"] == "echo hello"
    finally:
        srv.stop()
