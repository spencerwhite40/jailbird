"""Firmware list, fleet signing watch and verified IPSW download, against a mock of the IPSW API."""
import asyncio
import hashlib
import time
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.db import session
from jailbird_server.firmware import Firmware
from jailbird_server.models import Device
from jailbird_server.tls import ensure_certs

IPSW = b"PK\x03\x04 pretend ipsw " * 5000
GOOD_SHA1 = hashlib.sha1(IPSW).hexdigest()


def api(req: httpx.Request) -> httpx.Response:
    if req.url.path == "/v4/device/iPod4,1":
        return httpx.Response(200, json={
            "name": "iPod touch (4th generation)", "identifier": "iPod4,1", "cpid": 35120, "bdid": 8,
            "boards": [{"boardconfig": "n81ap"}],
            "firmwares": [
                {"identifier": "iPod4,1", "version": "6.1.6", "buildid": "10B500", "signed": True, "filesize": len(IPSW),
                 "url": "https://updates.example/iPod4,1_6.1.6_10B500_Restore.ipsw", "sha1sum": GOOD_SHA1,
                 "sha256sum": None, "releasedate": "2014-02-21"},
                {"identifier": "iPod4,1", "version": "6.1.5", "buildid": "10B400", "signed": False, "filesize": len(IPSW),
                 "url": "https://updates.example/iPod4,1_6.1.5_10B400_Restore.ipsw", "sha1sum": "00" * 20,
                 "sha256sum": None, "releasedate": "2013-11-15"}]})
    if req.url.path.startswith("/v4/device/"):
        return httpx.Response(404, json={})
    if req.url.host == "updates.example":
        return httpx.Response(200, content=IPSW)
    return httpx.Response(500)


def factory():
    return httpx.Client(transport=httpx.MockTransport(api))


def wait(fw, job_id):
    for _ in range(200):
        j = fw.jobs[job_id]
        if j["state"] != "running":
            return j
        time.sleep(0.02)
    raise AssertionError("download did not finish")


def test_list_signing_and_verified_download(settings):
    fw = Firmware(settings, factory)
    d = fw.device("iPod4,1")
    assert d["signed"] == ["6.1.6 (10B500)"] and d["boards"] == ["n81ap"] and d["cpid"] == 35120
    assert not any(f["archived"] for f in d["firmwares"])

    plan = fw.fetch("iPod4,1", "10B500", dry_run=True)
    assert plan["dry_run"] and Path(plan["dest"]).parts[-2:] == ("iPod4,1", "iPod4,1_6.1.6_10B500_Restore.ipsw")
    j = wait(fw, fw.fetch("iPod4,1", "10B500")["job_id"])
    assert j["state"] == "done" and j["sha1"] == GOOD_SHA1
    assert fw.fetch("iPod4,1", "10B500")["already_archived"]
    assert fw.device("iPod4,1", fresh=True)["firmwares"][0]["archived"]

    bad = wait(fw, fw.fetch("iPod4,1", "10B400")["job_id"])       # published hash doesn't match
    assert bad["state"] == "failed" and "SHA-1" in bad["error"]
    assert not list((settings.data_dir / "firmware" / "iPod4,1").glob("*10B400*"))   # nothing kept, no .part

    class D:
        def __init__(self, **kw): self.__dict__.update(kw)
    out = fw.fleet_signing([D(id="a", name="old", product_type="iPod4,1", os_version="6.1.6", os_build="10B500"),
                            D(id="b", name="x", product_type=None, os_version=None, os_build=None),
                            D(id="c", name="y", product_type="iPhone99,9", os_version="1", os_build=None)])
    r = out["devices"][0]
    assert r["current_signed"] and r["signed_now"] == ["6.1.6 (10B500)"] and not r["can_restore_to_older"]
    assert "unknown" in out["devices"][1]["note"] and out["errors"][0]["name"] == "y"


def test_api_and_tools(settings):
    ensure_certs(settings)
    app = create_app(settings, "https")
    app.state.firmware = Firmware(settings, factory)
    c = TestClient(app, client=("192.168.1.40", 1))
    h = {"Authorization": f"Bearer {_new_token(settings, 't')}"}
    with session(settings) as s:
        s.add(Device(name="ipod", product_type="iPod4,1", os_version="6.1.5", os_build="10B400"))
        s.commit()
    assert c.get("/v1/admin/fw/iPod4,1", headers=h).json()["signed"] == ["6.1.6 (10B500)"]
    assert c.get("/v1/admin/fw/iPhone99,9", headers=h).status_code == 404
    assert c.get("/v1/admin/fw/bad;id", headers=h).status_code == 404
    sw = c.get("/v1/admin/fw/signing", headers=h, params={"select": "all"}).json()
    assert sw["devices"][0]["current_signed"] is False
    plan = c.post("/v1/admin/fw/fetch", headers=h, json={"identifier": "iPod4,1", "buildid": "10B500", "dry_run": True}).json()
    assert plan["dry_run"] and plan["bytes"] == len(IPSW)
    job = c.post("/v1/admin/fw/fetch", headers=h, json={"identifier": "iPod4,1", "buildid": "10B500"}).json()
    wait(app.state.firmware, job["job_id"])
    assert c.get("/v1/admin/fw/jobs", headers=h).json()[0]["state"] == "done"
    assert c.get("/v1/admin/audit", headers=h, params={"action": "fw."}).json()[0]["detail"]["buildid"] == "10B500"

    from jailbird_server import mcp_server
    tools = {t.name: t for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert tools["fw_list"].annotations.read_only_hint and not tools["fw_fetch"].annotations.read_only_hint
