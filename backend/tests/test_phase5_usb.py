"""Phase 5 USB tools, with pymobiledevice3's lockdown/diagnostics replaced by fakes that return what the library
returns (its API as of 11.x), plus the fleet-registry recording path end to end."""
import asyncio
import types

import pytest
from fastapi.testclient import TestClient

from jailbird_server import pairing, security, usbdev
from jailbird_server.app import create_app
from jailbird_server.cli import _new_token
from jailbird_server.tls import ensure_certs
from test_phase3 import enroll, pair

pytest.importorskip("pymobiledevice3")


@pytest.fixture
def token(settings):
    security.load_or_create_master_key(settings)
    ensure_certs(settings)
    return _new_token(settings, "test")


class FakeLockdown:
    closed = 0

    def __init__(self):
        self.all_values = {"UniqueDeviceID": "00008030-AAA", "ProductType": "iPhone12,3", "ProductVersion": "18.7",
                           "BuildVersion": "22H20", "ChipID": 0x8030, "UniqueChipID": 123456789,
                           "SerialNumber": "F2LXX", "ActivationState": "Activated", "PasswordProtected": False,
                           "DeviceName": "Test 11 Pro"}
        self.recovery = False

    async def get_value(self, domain=None, key=None):
        if domain == "com.apple.disk_usage":
            return {"TotalDataCapacity": 100, "TotalDataAvailable": 40}
        if domain == "com.apple.mobile.battery":
            return {"BatteryCurrentCapacity": 77, "BatteryIsCharging": True}
        return self.all_values

    async def enter_recovery(self):
        self.recovery = True

    async def close(self):
        FakeLockdown.closed += 1


class FakeDiag:
    restarted = False

    def __init__(self, ld):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get_battery_info(self):
        from pymobiledevice3.services.diagnostics import BatteryInfo
        return BatteryInfo.from_ioregistry({"CurrentCapacity": 77, "IsCharging": 1, "CycleCount": 412,
                                            "DesignCapacity": 3046, "FullChargeCapacity": 2589, "Temperature": 3050,
                                            "Voltage": 4100})

    async def restart(self):
        FakeDiag.restarted = True


@pytest.fixture
def fake_usb(monkeypatch):
    ld = FakeLockdown()

    async def create_using_usbmux(**kw):
        assert kw["connection_type"] == "USB"
        return ld

    async def list_devices():
        return [types.SimpleNamespace(serial="00008030-AAA", connection_type="USB")]

    from pymobiledevice3 import lockdown, usbmux
    from pymobiledevice3.services import diagnostics
    monkeypatch.setattr(lockdown, "create_using_usbmux", create_using_usbmux)
    monkeypatch.setattr(usbmux, "list_devices", list_devices)
    monkeypatch.setattr(diagnostics, "DiagnosticsService", FakeDiag)
    return ld


def test_info_battery_power(fake_usb):
    assert usbdev.run(usbdev.list_devices()) == [{"udid": "00008030-AAA", "connection": "USB"}]
    i = usbdev.run(usbdev.info())
    assert i["ProductType"] == "iPhone12,3" and i["storage"]["TotalDataAvailable"] == 40 and i["battery_basic"]["level"] == 77
    b = usbdev.run(usbdev.battery())
    assert b["cycle_count"] == 412 and b["health_percent"] == 85.0 and b["temperature"] == 30.5
    usbdev.run(usbdev.power("recovery"))
    assert fake_usb.recovery
    usbdev.run(usbdev.power("reboot"))
    assert FakeDiag.restarted and FakeLockdown.closed >= 4         # every call closes its lockdown session


def test_mcp_power_needs_confirm(fake_usb):
    from jailbird_server import mcp_server as m
    tools = {t.name: t for t in asyncio.run(m.mcp.list_tools())}
    assert tools["device_power"].annotations.destructive_hint and tools["device_info"].annotations.read_only_hint
    FakeDiag.restarted = False
    out = m.device_power("reboot")
    assert out["dry_run"] and not FakeDiag.restarted
    with pytest.raises(RuntimeError):
        m.device_power("erase", confirm=True)


def test_diag_full_records_health(fake_usb, settings, token, monkeypatch):
    from jailbird_server import mcp_server as m
    monkeypatch.setattr(usbdev, "crash_reports", lambda udid=None, limit=100: asyncio.sleep(0, result=["panic-full-1.ips"]))
    c = TestClient(create_app(settings, "https"), client=("127.0.0.1", 1))
    c.headers["Authorization"] = f"Bearer {token}"
    m.backend._client = c
    first = m.diag_full()                                            # not enrolled yet: reported, nothing stored
    assert first["fleet"]["enrolled"] is False and first["dev_platform"]["identifier"] == "iPhone12,3"
    assert first["crash_reports"] == ["panic-full-1.ips"] and "plan" in first["jb_plan"]
    p = pair(c, c.headers["Authorization"].split()[1], name="11pro")
    pairing.open_sealed(p["code"], "ab" * 16, enroll(c, p["code"], "ab" * 16, udid="00008030-AAA").json())
    second = m.diag_full()
    assert second["fleet"]["enrolled"] and second["fleet"]["name"] == "11pro"
    d = m.fleet_get("11pro")
    assert d["battery_health"] == 85.0 and d["battery_cycles"] == 412 and d["os_build"] == "22H20"
    assert m.fleet_health_history("11pro")["points"][0]["transport"] == "usb"
