"""SHSH blobs: parameters come from the device's USB read, tsschecker is run per version, results are listed."""
import os
import plistlib
import stat
import sys

import pytest
from fastapi.testclient import TestClient

from jailbird_server import blobs
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.db import session
from jailbird_server.firmware import Firmware
from jailbird_server.models import Device
from jailbird_server.tls import ensure_certs
from test_firmware import factory

FAKE = """#!{py}
import sys, os, plistlib
a = sys.argv[1:]; g = lambda k: a[a.index(k) + 1]
path = os.path.join(g("--save-path"), f"{{g('-e')}}_{{g('-d')}}_{{g('-B')}}_{{g('-i')}}-10B500_blob.shsh2")
open(path, "wb").write(plistlib.dumps({{"APTicket": b"x" * 64, "generator": "0x1111111111111111"}}))
print("Saved shsh blobs!")
"""


@pytest.mark.skipif(os.name == "nt", reason="fake tsschecker is a shebang script")
def test_save_and_list(settings, tmp_path, monkeypatch):
    fake = tmp_path / "tsschecker"
    fake.write_text(FAKE.format(py=sys.executable))
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("JAILBIRD_TSSCHECKER", str(fake))
    ensure_certs(settings)
    app = create_app(settings, "https")
    app.state.firmware = Firmware(settings, factory)
    c = TestClient(app, client=("192.168.1.41", 1))
    h = {"Authorization": f"Bearer {_new_token(settings, 't')}"}
    with session(settings) as s:
        s.add(Device(name="bare"))
        s.add(Device(name="ipod", product_type="iPod4,1", diagnostics={"usb": {"identity": {
            "UniqueChipID": 0x1234ABCD5678, "HardwareModel": "N81AP", "ProductType": "iPod4,1"}}}))
        s.commit()
    assert c.post("/v1/admin/devices/bare/blobs/save", headers=h, json={}).status_code == 409
    plan = c.post("/v1/admin/devices/ipod/blobs/save", headers=h, json={"dry_run": True}).json()
    assert plan["ecid"] == "1234ABCD5678" and plan["board"] == "n81ap"
    assert plan["commands"] == [f"tsschecker -d iPod4,1 -B n81ap -e 1234ABCD5678 -i 6.1.6 -s --save-path {plan['dest']}"]
    assert c.post("/v1/admin/devices/ipod/blobs/save", headers=h, json={"versions": ["6.1.6; rm"]}).status_code == 409
    out = c.post("/v1/admin/devices/ipod/blobs/save", headers=h, json={}).json()
    assert out["results"][0]["saved"] and len(out["new_files"]) == 1
    lst = c.get("/v1/admin/devices/ipod/blobs", headers=h).json()
    b = lst["blobs"][0]
    assert lst["count"] == 1 and b["ticket"] == "APTicket" and b["valid_structure"] and b["version"] == "6.1.6"
    assert b["generator"] == "0x1111111111111111" and b["build"] == "10B500"
    assert c.get("/v1/admin/audit", headers=h, params={"action": "fw.blobs"}).json()[0]["detail"]["versions"] == ["6.1.6"]


def test_inspect_rejects_garbage(tmp_path):
    p = tmp_path / "x.shsh2"
    p.write_bytes(b"not a plist")
    assert blobs.inspect(p)["valid_structure"] is False
    p.write_bytes(plistlib.dumps({"ApImg4Ticket": b"1"}))
    assert blobs.inspect(p)["ticket"].startswith("img4")
