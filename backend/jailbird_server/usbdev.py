"""USB device access for the MCP server (catalog: device.*, diag.*), on the machine the device is plugged into.
pymobiledevice3 (pure Python; optional extra `usb`) talks to Apple's lockdown and diagnostics services through
usbmuxd (Apple Mobile Device Support / iTunes on Windows, built in on macOS, usbmuxd on Linux). No jailbreak needed.

Every reading can be stored in the fleet registry (the device's health history) via the backend; reboot,
shutdown and recovery are destructive for tethered/semi-tethered jailbreaks (the jailbreak is gone until re-run),
so the MCP tools require confirm=True for them.
"""
from __future__ import annotations

import asyncio
from typing import Any

IDENTITY_KEYS = ("DeviceName", "ProductType", "HardwareModel", "ProductVersion", "BuildVersion", "CPUArchitecture",
                 "ChipID", "BoardId", "UniqueChipID", "UniqueDeviceID", "SerialNumber", "ModelNumber", "RegionInfo",
                 "ActivationState", "PasswordProtected", "WiFiAddress", "BluetoothAddress", "BasebandVersion",
                 "FirmwareVersion", "DeviceClass", "TimeZone")


class UsbError(RuntimeError):
    pass


def _lib():
    try:
        from pymobiledevice3 import lockdown, usbmux  # noqa: F401
        return lockdown, usbmux
    except ImportError:
        raise UsbError("USB support isn't installed: pip install -e .[usb] in backend/ (pymobiledevice3)") from None


def run(coro):
    return asyncio.run(coro)


async def list_devices() -> list[dict[str, Any]]:
    _, usbmux = _lib()
    try:
        devs = await usbmux.list_devices()
    except Exception as e:  # noqa: BLE001  usbmuxd missing/not running
        raise UsbError(f"usbmuxd not reachable ({e}). Windows: install Apple Devices or iTunes; Linux: usbmuxd.") from None
    return [{"udid": d.serial, "connection": d.connection_type} for d in devs]


async def _lockdown(udid: str | None):
    lockdown, _ = _lib()
    try:
        return await lockdown.create_using_usbmux(serial=udid, autopair=True, connection_type="USB")
    except Exception as e:  # noqa: BLE001
        raise UsbError(f"can't open the device ({type(e).__name__}: {e}). Unlock it and tap Trust if asked.") from None


async def info(udid: str | None = None) -> dict[str, Any]:
    ld = await _lockdown(udid)
    try:
        allv = ld.all_values or {}
        out = {k: allv.get(k) for k in IDENTITY_KEYS if allv.get(k) is not None}
        try:
            disk = await ld.get_value(domain="com.apple.disk_usage")
            out["storage"] = {k: disk.get(k) for k in ("TotalDiskCapacity", "TotalDataCapacity", "TotalDataAvailable")
                              if disk and disk.get(k) is not None}
        except Exception:  # noqa: BLE001  not on every iOS
            pass
        try:
            batt = await ld.get_value(domain="com.apple.mobile.battery")
            if batt:
                out["battery_basic"] = {"level": batt.get("BatteryCurrentCapacity"), "charging": batt.get("BatteryIsCharging")}
        except Exception:  # noqa: BLE001
            pass
        return out
    finally:
        await ld.close()


async def battery(udid: str | None = None) -> dict[str, Any]:
    from pymobiledevice3.services.diagnostics import DiagnosticsService
    ld = await _lockdown(udid)
    try:
        async with DiagnosticsService(ld) as d:
            b = await d.get_battery_info()
        if b is None:
            return {"available": False}
        out = {k: getattr(b, k) for k in ("level", "is_charging", "external_connected", "fully_charged", "cycle_count",
                                          "design_capacity", "full_charge_capacity", "temperature", "voltage",
                                          "instant_amperage")}
        if b.design_capacity and b.full_charge_capacity:
            out["health_percent"] = round(100 * b.full_charge_capacity / b.design_capacity, 1)
        return {"available": True, **out}
    finally:
        await ld.close()


async def crash_reports(udid: str | None = None, limit: int = 200) -> list[str]:
    from pymobiledevice3.services.crash_reports import CrashReportsManager
    ld = await _lockdown(udid)
    try:
        return (await CrashReportsManager(ld).ls("/", depth=-1))[:limit]
    finally:
        await ld.close()


async def pull_crash_reports(dest: str, udid: str | None = None, match: str | None = None) -> str:
    from pymobiledevice3.services.crash_reports import CrashReportsManager
    ld = await _lockdown(udid)
    try:
        await CrashReportsManager(ld).pull(dest, "/", erase=False, match=match, progress_bar=False)
        return dest
    finally:
        await ld.close()


async def apps(udid: str | None = None) -> list[dict[str, Any]]:
    from pymobiledevice3.services.installation_proxy import InstallationProxyService
    ld = await _lockdown(udid)
    try:
        async with InstallationProxyService(ld) as ip:
            res = await ip.get_apps(application_type="Any")
        return sorted(({"bundle_id": k, "name": v.get("CFBundleDisplayName") or v.get("CFBundleName"),
                        "version": v.get("CFBundleShortVersionString"), "type": v.get("ApplicationType")}
                       for k, v in res.items()), key=lambda a: a["bundle_id"])
    finally:
        await ld.close()


async def screenshot(dest: str, udid: str | None = None) -> str:
    from pymobiledevice3.services.screenshot import ScreenshotService
    ld = await _lockdown(udid)
    try:
        async with ScreenshotService(ld) as s:
            png = await s.take_screenshot()
    except Exception as e:  # noqa: BLE001
        raise UsbError(f"screenshot needs the developer disk image mounted (iOS < 17) or developer mode: {e}") from None
    finally:
        await ld.close()
    with open(dest, "wb") as f:
        f.write(png)
    return dest


async def power(action: str, udid: str | None = None) -> dict[str, Any]:
    from pymobiledevice3.services.diagnostics import DiagnosticsService
    ld = await _lockdown(udid)
    try:
        if action == "recovery":
            await ld.enter_recovery()
        else:
            async with DiagnosticsService(ld) as d:
                await getattr(d, {"reboot": "restart", "shutdown": "shutdown"}[action])()
        return {"ok": True, "action": action}
    finally:
        try:
            await ld.close()
        except Exception:  # noqa: BLE001  the device may already be gone
            pass


async def syslog(udid: str | None = None, seconds: float = 10, max_lines: int = 2000,
                 match: str | None = None) -> dict[str, Any]:
    """Capture the live system log for a few seconds (bounded by time and line count), optionally filtered."""
    from pymobiledevice3.services.syslog import SyslogService
    seconds, max_lines = max(1.0, min(seconds, 120.0)), max(1, min(max_lines, 20000))
    needle = (match or "").lower()
    lines: list[str] = []
    ld = await _lockdown(udid)
    try:
        async with SyslogService(ld) as svc:
            async def pump():
                async for line in svc.watch():
                    text = line if isinstance(line, str) else line.decode("utf-8", "replace")
                    if not needle or needle in text.lower():
                        lines.append(text)
                        if len(lines) >= max_lines:
                            return
            try:
                await asyncio.wait_for(pump(), timeout=seconds)
            except asyncio.TimeoutError:
                pass
    finally:
        await ld.close()
    return {"seconds": seconds, "count": len(lines), "truncated": len(lines) >= max_lines, "lines": lines}


def _media_path(path: str) -> str:
    """AFC sees only the media partition (/var/mobile/Media): DCIM, Downloads, iTunes_Control, Books..."""
    p = "/" + (path or "/").strip().lstrip("/")
    if ".." in p.split("/"):
        raise UsbError("paths may not contain ..")
    return p


async def files_list(path: str = "/", udid: str | None = None) -> dict[str, Any]:
    from pymobiledevice3.services.afc import AfcService
    p = _media_path(path)
    ld = await _lockdown(udid)
    try:
        async with AfcService(ld) as afc:
            names = sorted(await afc.listdir(p))
            entries = []
            for n in names[:2000]:
                full = p.rstrip("/") + "/" + n
                try:
                    st = await afc.stat(full)
                    entries.append({"name": n, "type": "dir" if st.get("st_ifmt") == "S_IFDIR" else "file",
                                    "bytes": int(st.get("st_size", 0))})
                except Exception:  # noqa: BLE001
                    entries.append({"name": n})
        return {"path": p, "count": len(names), "entries": entries}
    finally:
        await ld.close()


async def files_pull(path: str, dest: str, udid: str | None = None) -> dict[str, Any]:
    from pymobiledevice3.services.afc import AfcService
    p = _media_path(path)
    ld = await _lockdown(udid)
    try:
        async with AfcService(ld) as afc:
            data = await afc.get_file_contents(p)
    finally:
        await ld.close()
    with open(dest, "wb") as f:
        f.write(data)
    import hashlib
    return {"path": p, "dest": dest, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


async def profiles(udid: str | None = None) -> dict[str, Any]:
    from pymobiledevice3.services.mobile_config import MobileConfigService
    ld = await _lockdown(udid)
    try:
        async with MobileConfigService(ld) as mc:
            res = await mc.get_profile_list()
    finally:
        await ld.close()
    meta = (res or {}).get("ProfileMetadata", {})
    return {"count": len(meta), "profiles": [{"identifier": k, "name": v.get("PayloadDisplayName"),
                                              "organization": v.get("PayloadOrganization"),
                                              "description": v.get("PayloadDescription")} for k, v in meta.items()]}


async def app_install(ipa_path: str, udid: str | None = None) -> dict[str, Any]:
    """Install an .ipa over USB (installation_proxy). Unsigned or ad-hoc IPAs install only where the device
    accepts them (AppSync Unified on a jailbroken device, or a valid signature)."""
    import hashlib
    import os
    from pymobiledevice3.services.installation_proxy import InstallationProxyService
    if not os.path.isfile(ipa_path) or not ipa_path.lower().endswith((".ipa", ".tipa")):
        raise UsbError(f"not an .ipa file on this machine: {ipa_path}")
    with open(ipa_path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    ld = await _lockdown(udid)
    try:
        async with InstallationProxyService(ld) as ip:
            await ip.install_from_local(ipa_path)
    except UsbError:
        raise
    except Exception as e:  # noqa: BLE001
        raise UsbError(f"install failed: {e}") from None
    finally:
        await ld.close()
    return {"installed": ipa_path, "sha256": sha}


async def app_remove(bundle_id: str, udid: str | None = None) -> dict[str, Any]:
    import re
    from pymobiledevice3.services.installation_proxy import InstallationProxyService
    if not re.fullmatch(r"[A-Za-z0-9.\-]{3,200}", bundle_id or ""):
        raise UsbError("not a bundle identifier")
    ld = await _lockdown(udid)
    try:
        async with InstallationProxyService(ld) as ip:
            await ip.uninstall(bundle_id)
    finally:
        await ld.close()
    return {"removed": bundle_id}


# --- USB tunnels (catalog: ssh.tunnel) ------------------------------------------------------------------------
# A local TCP port forwarded to a port on a USB-connected device through usbmuxd (what iproxy does), so SSH works
# over the cable: devices with no Wi-Fi, a checkra1n/palera1n device in a fresh boot, or a broken network config.
import threading as _threading

_TUNNELS: dict[int, dict[str, Any]] = {}


def tunnel_start(udid: str | None, device_port: int = 22, local_port: int = 2222) -> dict[str, Any]:
    from pymobiledevice3.tcp_forwarder import UsbmuxTcpForwarder
    if local_port in _TUNNELS:
        t = _TUNNELS[local_port]
        return {"already_running": True, **{k: t[k] for k in ("udid", "device_port", "local_port")}}
    if not (1024 <= local_port <= 65535 and 1 <= device_port <= 65535):
        raise UsbError("local_port must be 1024-65535")
    ready, err = _threading.Event(), {}
    holder: dict[str, Any] = {}

    def run():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        listening = asyncio.Event()
        fwd = UsbmuxTcpForwarder(udid, device_port, local_port, listening_event=listening, usbmux_connection_type="USB")
        holder.update(loop=loop, fwd=fwd)

        async def main():
            task = asyncio.ensure_future(fwd.start("127.0.0.1"))
            waiter = asyncio.ensure_future(listening.wait())
            done, _ = await asyncio.wait({task, waiter}, return_when=asyncio.FIRST_COMPLETED)
            if task in done and task.exception():
                err["e"] = task.exception()
            ready.set()
            await task
        try:
            loop.run_until_complete(main())
        except Exception as e:  # noqa: BLE001
            err.setdefault("e", e)
            ready.set()
        finally:
            _TUNNELS.pop(local_port, None)
            loop.close()

    th = _threading.Thread(target=run, name=f"usb-tunnel-{local_port}", daemon=True)
    th.start()
    if not ready.wait(10) or err:
        raise UsbError(f"tunnel did not start: {err.get('e', 'timeout')}")
    _TUNNELS[local_port] = {"udid": udid, "device_port": device_port, "local_port": local_port, **holder, "thread": th}
    return {"udid": udid, "device_port": device_port, "local_port": local_port,
            "ssh": f"ssh -p {local_port} root@127.0.0.1"}


def tunnel_stop(local_port: int) -> dict[str, Any]:
    t = _TUNNELS.get(local_port)
    if not t:
        return {"stopped": False, "note": "no tunnel on that port"}
    t["loop"].call_soon_threadsafe(t["fwd"].stop)
    t["thread"].join(5)
    return {"stopped": True, "local_port": local_port}


def tunnel_list() -> list[dict[str, Any]]:
    return [{k: t[k] for k in ("udid", "device_port", "local_port")} for t in _TUNNELS.values()]


# --- backups (catalog: device.backup) ---------------------------------------------------------------------------
_BACKUPS: dict[str, dict[str, Any]] = {}


def backup_start(dest: str, udid: str | None = None, full: bool = True) -> dict[str, Any]:
    """Local iTunes-format backup (mobilebackup2) into dest/<udid>/, in a background thread. If the device has
    backup encryption on, the backup is encrypted with the password set on the device; this tool never takes one."""
    import os
    import time
    import uuid
    from pymobiledevice3.services.mobilebackup2 import Mobilebackup2Service
    os.makedirs(dest, exist_ok=True)
    job = {"id": uuid.uuid4().hex[:12], "udid": udid, "dest": dest, "full": full, "state": "running",
           "percent": 0.0, "error": None, "started": time.time()}
    _BACKUPS[job["id"]] = job

    def run():
        async def go():
            ld = await _lockdown(udid)
            try:
                async with Mobilebackup2Service(ld) as mb:
                    await mb.backup(full=full, backup_directory=dest,
                                    progress_callback=lambda p: job.__setitem__("percent", round(float(p), 1)))
            finally:
                await ld.close()
        try:
            asyncio.run(go())
            job.update(state="done", percent=100.0, finished=time.time())
        except Exception as e:  # noqa: BLE001 - reported on the job
            job.update(state="failed", error=f"{type(e).__name__}: {e}"[:500], finished=time.time())
    _threading.Thread(target=run, name=f"backup-{job['id']}", daemon=True).start()
    return {k: v for k, v in job.items()}


def backup_jobs() -> list[dict[str, Any]]:
    return sorted((dict(j) for j in _BACKUPS.values()), key=lambda j: -j["started"])


async def pair_status(udid: str | None = None) -> dict[str, Any]:
    ld = await _lockdown(udid)
    try:
        ok = await ld.validate_pairing() if asyncio.iscoroutinefunction(ld.validate_pairing) else ld.validate_pairing()
        return {"paired": bool(ok), "udid": getattr(ld, "udid", udid)}
    finally:
        await ld.close()


def checkin_payload(identity: dict, batt: dict | None) -> dict:
    """Shape a USB reading like a device check-in, for the fleet registry's health history."""
    b = batt or {}
    return {"udid": identity.get("UniqueDeviceID"), "product_type": identity.get("ProductType"),
            "os_version": identity.get("ProductVersion"), "os_build": identity.get("BuildVersion"),
            "chip": f"0x{identity['ChipID']:04x}" if isinstance(identity.get("ChipID"), int) else None,
            "battery": {"level": b.get("level"), "health": b.get("health_percent"), "cycles": b.get("cycle_count"),
                        "temperature_c": b.get("temperature"), "charging": b.get("is_charging")} if b.get("available") else None,
            "diagnostics": {"source": "usb", "identity": identity, "battery": b}}
