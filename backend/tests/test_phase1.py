"""Phase 1 acceptance tests: enrollment, signed check-in over both listeners, replay/forgery/revocation,
home-network guard, selectors, history, and the fleet MCP tools end to end."""
import json
import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from checkin_stub import sign
from jailbird_server import security
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.models import Device
from jailbird_server.netguard import is_allowed
from jailbird_server.selectors import SelectorError, matches, parse

LAN = ("192.168.1.50", 50000)


def client(settings, listener="https", addr=LAN):
    return TestClient(create_app(settings, listener), client=addr)


@pytest.fixture
def token(settings):
    security.load_or_create_master_key(settings)
    return _new_token(settings, "test")


def enroll(c, token, **kw):
    r = c.post("/v1/admin/devices", json={"name": kw.pop("name", "dev1"), **kw},
               headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200, r.text
    return r.json()


def signed_post(c, dev_id, secret, payload, ts=None, nonce=None):
    body = json.dumps(payload).encode()
    ts = ts or str(int(time.time()))
    nonce = nonce or "ab" * 16
    return c.post("/v1/checkin", content=body, headers={
        "X-Jailbird-Device": dev_id, "X-Jailbird-Timestamp": ts, "X-Jailbird-Nonce": nonce,
        "X-Jailbird-Signature": sign(secret, "POST", "/v1/checkin", ts, nonce, body)})


def test_enroll_and_checkin_https(settings, token):
    c = client(settings)
    e = enroll(c, token, name="se-test", udid="U1", platform="ios")
    dev, secret = e["device"]["id"], e["secret"]
    r = signed_post(c, dev, secret, {"udid": "U1", "product_type": "iPhone8,4", "os_version": "15.7",
                                     "os_build": "19H12", "package_scheme": "iphoneos-arm64",
                                     "battery": {"level": 80, "health": 89.5, "cycles": 400, "charging": True},
                                     "packages": [{"id": "openssh", "version": "9.0"}],
                                     "diagnostics": {"nand": "ok"}, "anything_new": {"x": 1}})
    assert r.status_code == 200, r.text
    d = c.get(f"/v1/admin/devices/{dev}", headers={"Authorization": f"Bearer {token}"}).json()
    assert d["product_type"] == "iPhone8,4" and d["os_version"] == "15.7" and d["battery_health"] == 89.5
    assert d["packages"][0]["id"] == "openssh" and d["diagnostics"] == {"nand": "ok"}
    assert d["last_transport"] == "https" and d["last_checkin"]["payload"]["anything_new"] == {"x": 1}


def test_legacy_listener_accepts_checkin_but_no_admin(settings, token):
    https, legacy = client(settings), client(settings, "http-legacy")
    e = enroll(https, token, name="ipod")
    assert signed_post(legacy, e["device"]["id"], e["secret"], {"os_version": "6.1.6"}).status_code == 200
    assert legacy.get("/v1/admin/devices", headers={"Authorization": f"Bearer {token}"}).status_code == 404
    assert legacy.get("/v1/health").json()["listener"] == "http-legacy"
    assert https.get(f"/v1/admin/devices/{e['device']['id']}",
                     headers={"Authorization": f"Bearer {token}"}).json()["last_transport"] == "http-legacy"


def test_forgery_replay_skew_and_revocation(settings, token):
    c = client(settings)
    e = enroll(c, token)
    dev, secret = e["device"]["id"], e["secret"]
    assert signed_post(c, dev, "0" * 64, {}).status_code == 401                    # wrong secret
    old = str(int(time.time()) - 3600)
    assert signed_post(c, dev, secret, {}, ts=old).status_code == 401              # outside window
    assert signed_post(c, dev, secret, {}, nonce="cd" * 16).status_code == 200
    assert signed_post(c, dev, secret, {}, nonce="cd" * 16).status_code == 409     # replay
    body = b'{"os_version":"1"}'
    ts, nonce = str(int(time.time())), "ef" * 16
    sig = sign(secret, "POST", "/v1/checkin", ts, nonce, b"{}")                    # signed a different body
    r = c.post("/v1/checkin", content=body, headers={"X-Jailbird-Device": dev, "X-Jailbird-Timestamp": ts,
                                                     "X-Jailbird-Nonce": nonce, "X-Jailbird-Signature": sig})
    assert r.status_code == 401
    h = {"Authorization": f"Bearer {token}"}
    assert c.post(f"/v1/admin/devices/{dev}/revoke", headers=h).status_code == 200
    assert signed_post(c, dev, secret, {}, nonce="aa" * 16).status_code == 401     # revoked
    new = c.post(f"/v1/admin/devices/{dev}/rotate", headers=h).json()["secret"]
    assert new != secret
    assert signed_post(c, dev, secret, {}, nonce="bb" * 16).status_code == 401     # old secret dead
    assert signed_post(c, dev, new, {}, nonce="bb" * 16).status_code == 200


def test_identity_change_rejected(settings, token):
    c = client(settings)
    e = enroll(c, token, udid="REAL")
    assert signed_post(c, e["device"]["id"], e["secret"], {"udid": "OTHER"}).status_code == 409


def test_admin_requires_token_and_home_network(settings, token):
    c = client(settings)
    assert c.get("/v1/admin/devices").status_code == 401
    assert c.get("/v1/admin/devices", headers={"Authorization": "Bearer nope"}).status_code == 401
    outside = client(settings, addr=("8.8.8.8", 1234))
    assert outside.get("/v1/health").status_code == 403
    assert client(settings, addr=("127.0.0.1", 1)).get("/v1/health").status_code == 200


def test_netguard():
    for ok in ("127.0.0.1", "10.0.0.5", "172.16.3.4", "192.168.0.2", "fe80::1", "::1", "fd00::5", "::ffff:192.168.1.9"):
        assert is_allowed(ok, []), ok
    for bad in ("8.8.8.8", "1.1.1.1", "100.64.1.1", "2001:4860::8888", None, "garbage"):
        assert not is_allowed(bad, []), bad
    assert is_allowed("100.64.1.1", ["100.64.0.0/10"])


def test_selectors():
    now = datetime.now(timezone.utc)
    a = Device(name="iPod", platform="ios", chip="A4", os_version="6.1.6", last_seen=now - timedelta(hours=2))
    b = Device(name="SE", platform="ios", chip="A9", os_version="15.7", last_seen=now - timedelta(days=3))
    assert matches(a, parse("os<10")) and not matches(b, parse("os<10"))
    assert matches(b, parse("chip=a9 os>=13 os<16"))
    assert matches(a, parse("seen_within=1d")) and not matches(b, parse("seen_within=1d"))
    assert matches(a, parse("name~ip*")) and matches(a, parse("all"))
    with pytest.raises(SelectorError):
        parse("color=red")


def test_history(settings, token):
    c = client(settings)
    e = enroll(c, token)
    for i, lvl in enumerate((90, 80, 70)):
        assert signed_post(c, e["device"]["id"], e["secret"], {"battery": {"level": lvl}},
                           nonce=f"{i:032x}").status_code == 200
    h = c.get(f"/v1/admin/devices/{e['device']['id']}/history",
              headers={"Authorization": f"Bearer {token}"}).json()
    assert h["count"] == 3 and h["points"][0]["battery_level"] == 70


def test_mcp_fleet_tools(settings, token):
    """The MCP tools against the real API (in-process transport)."""
    import asyncio
    from jailbird_server import mcp_server

    c = client(settings, addr=("127.0.0.1", 1))
    e = enroll(c, token, name="ipad2")
    assert signed_post(c, e["device"]["id"], e["secret"], {"os_version": "9.3.5", "chip": "A5",
                                                           "battery": {"level": 55}}).status_code == 200
    c.headers["Authorization"] = f"Bearer {token}"   # TestClient is an httpx.Client
    mcp_server.backend._client = c
    names = [t.name for t in asyncio.run(mcp_server.mcp.list_tools())]
    assert names[:4] == ["fleet_list", "fleet_get", "fleet_select", "fleet_health_history"]
    assert mcp_server.fleet_list("os<10")["count"] == 1
    assert mcp_server.fleet_select("chip=A5")["devices"][0]["name"] == "ipad2"
    assert mcp_server.fleet_get("ipad2")["os_version"] == "9.3.5"
    assert mcp_server.fleet_health_history("ipad2")["points"][0]["battery_level"] == 55
    with pytest.raises(RuntimeError):
        mcp_server.fleet_get("nope")


def test_partial_battery_report_keeps_health(settings, token):
    c = client(settings)
    e = enroll(c, token)
    h = {"Authorization": f"Bearer {token}"}
    assert signed_post(c, e["device"]["id"], e["secret"], {"battery": {"level": 90, "health": 88, "cycles": 300}},
                       nonce="01" * 16).status_code == 200
    assert signed_post(c, e["device"]["id"], e["secret"], {"battery": {"level": 60}}, nonce="02" * 16).status_code == 200
    d = c.get(f"/v1/admin/devices/{e['device']['id']}", headers=h).json()
    assert (d["battery_level"], d["battery_health"], d["battery_cycles"]) == (60, 88, 300)
