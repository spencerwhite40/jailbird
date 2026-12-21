"""Fleet alerts: every rule fires on the data that should trip it and stays quiet otherwise."""
from datetime import timedelta

from fastapi.testclient import TestClient

from jailbird_server import alerts
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.db import session
from jailbird_server.models import CheckIn, Device, utcnow
from jailbird_server.tls import ensure_certs


def _dev(s, name, **kw):
    d = Device(name=name, **kw)
    s.add(d)
    s.commit()
    return d


def _ci(s, d, at, level=None, charging=None, temp=None):
    s.add(CheckIn(device_id=d.id, received_at=at, transport="https", battery_level=level,
                  charging=charging, battery_temperature_c=temp))


def test_rules(settings):
    ensure_certs(settings)
    create_app(settings)            # creates the schema
    now = utcnow()
    with session(settings) as s:
        _dev(s, "silent")                                                   # never checked in
        stale = _dev(s, "stale", last_seen=now - timedelta(hours=3))
        hot = _dev(s, "hot", last_seen=now)
        _ci(s, hot, now, level=60, charging=True, temp=46.5)
        worn = _dev(s, "worn", last_seen=now, battery_health=71, battery_cycles=900)
        _ci(s, worn, now, level=60, charging=True, temp=30)
        node = _dev(s, "node", last_seen=now)
        for h in range(0, 75, 3):                                           # 75 h pinned at 100 % on charge
            _ci(s, node, now - timedelta(hours=h), level=100, charging=True, temp=33)
        fresh = _dev(s, "fresh-node", last_seen=now)
        for h in range(0, 6):                                               # only 6 h of data: not yet
            _ci(s, fresh, now - timedelta(hours=h), level=100, charging=True, temp=33)
        low = _dev(s, "low", last_seen=now)
        _ci(s, low, now, level=9, charging=False, temp=25)
        ok = _dev(s, "ok", last_seen=now, battery_health=95)
        _ci(s, ok, now - timedelta(hours=80), level=100, charging=True)
        _ci(s, ok, now, level=70, charging=False, temp=31)
        gone = _dev(s, "retired", revoked=True)
        s.commit()
        out = alerts.evaluate(s, now=now)

    got = {(a["name"], a["rule"], a["severity"]) for a in out["alerts"]}
    assert got == {
        ("silent", "never_checked_in", "info"),
        ("stale", "stale", "warn"),
        ("hot", "battery_hot", "critical"),
        ("worn", "battery_worn", "warn"),
        ("node", "held_full", "warn"),
        ("low", "low_unplugged", "warn"),
    }
    assert out["alerts"][0]["severity"] == "critical"        # worst first
    assert out["counts"] == {"critical": 1, "warn": 4, "info": 1}
    del gone, stale


def test_thresholds_are_settings(settings):
    ensure_certs(settings)
    create_app(settings)
    now = utcnow()
    with session(settings) as s:
        d = _dev(s, "warm", last_seen=now)
        _ci(s, d, now, level=50, charging=False, temp=38)
        s.commit()
        assert alerts.evaluate(s, now=now)["count"] == 0
        out = alerts.evaluate(s, {"battery_hot_warn_c": 37, "bogus": 1, "low_level": "x"}, now=now)
    assert [(a["rule"], a["severity"]) for a in out["alerts"]] == [("battery_hot", "warn")]
    assert out["thresholds"]["battery_hot_warn_c"] == 37 and "bogus" not in out["thresholds"]


def test_api_and_mcp_tool(settings):
    ensure_certs(settings)
    settings.alerts = {"stale_minutes": 1}
    c = TestClient(create_app(settings, "https"), client=("192.168.1.20", 50000))
    tok = _new_token(settings, "t")
    with session(settings) as s:
        _dev(s, "late", last_seen=utcnow() - timedelta(minutes=5))
    assert c.get("/v1/admin/alerts").status_code == 401
    r = c.get("/v1/admin/alerts", headers={"Authorization": f"Bearer {tok}"}).json()
    assert [a["rule"] for a in r["alerts"]] == ["stale"] and r["thresholds"]["stale_minutes"] == 1

    import asyncio
    from jailbird_server import mcp_server
    tools = {t.name: t for t in asyncio.run(mcp_server.mcp.list_tools())}
    assert tools["fleet_alerts"].annotations.read_only_hint


def test_diag_compare(settings):
    ensure_certs(settings)
    c = TestClient(create_app(settings, "https"), client=("192.168.1.20", 50000))
    tok = _new_token(settings, "t")
    h = {"Authorization": f"Bearer {tok}"}
    now = utcnow()
    with session(settings) as s:
        d = _dev(s, "aging", last_seen=now)
        s.add(CheckIn(device_id=d.id, received_at=now - timedelta(days=60), transport="https", battery_health=92,
                      battery_cycles=300, battery_temperature_c=29, os_build="19H370"))
        s.add(CheckIn(device_id=d.id, received_at=now, transport="https", battery_health=88, battery_cycles=360,
                      battery_temperature_c=34, os_build="19H370"))
        s.commit()
    r = c.get("/v1/admin/devices/aging/compare", headers=h).json()
    assert r["fields"]["battery_health"]["change"] == -4 and r["fields"]["battery_health"]["per_30_days"] == -2.0
    assert r["fields"]["battery_cycles"]["change"] == 60 and r["temperature_c"] == {"min": 29, "max": 34}
    assert r["ios_changed"] is False
