"""HTTP API. Two listeners share this code:
  https       - everything (admin API for the desktop/MCP + device check-in)
  http-legacy - only /v1/health, /v1/checkin, /v1/enroll (JBP1, sealed), the APT repo (/repo/), the ARKOS
                screens (/os/) and sensor readings (/v1/reading), for devices that can't validate modern TLS.
                Admin tokens never travel over it.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlmodel import select

from . import __version__, security, selectors
from .config import Settings
from .db import session
from . import pairing
from . import themepush
from . import control
from .models import AdminToken, AuditEvent, CheckIn, Device, Nonce, PairingCode, utcnow
from .netguard import is_allowed
from .knowledge import KnowledgeError as kn_error
from .repo.service import BuildError, RepoService

MAX_BODY = 1_000_000
MAX_DEB = 200_000_000


class VaultImportIn(BaseModel):
    folder: str = Field(min_length=1, description="Folder on the backend machine, e.g. the copied vault-upload")
    accept_unknown: bool = False
    dry_run: bool = False


class PlaybookGenIn(BaseModel):
    target: str = Field(min_length=1, description="Identifier (iPhone8,4), model name, or an enrolled fleet device")
    version: Optional[str] = None
    build: Optional[str] = None
    host: str = "generic-windows-amd-desktop"
    with_requirements: bool = False


class RunIn(BaseModel):
    outcome: str = Field(pattern="^(passed|failed|partial)$")
    device: Optional[str] = None
    notes: str = Field(default="", max_length=20000)
    step_results: list[Any] = Field(default_factory=list)


class SshIn(BaseModel):
    command: str = Field(min_length=1, max_length=20000)
    timeout: float = Field(default=60, gt=0, le=3600)
    dry_run: bool = False


class PkgIn(BaseModel):
    action: str = Field(pattern="^(list|search|show|sources|update|install|remove|upgrade)$")
    packages: list[str] = Field(default_factory=list, max_length=200)
    query: Optional[str] = Field(default=None, max_length=64)
    dry_run: bool = False
    timeout: float = Field(default=600, gt=0, le=3600)


class ProcIn(BaseModel):
    action: str = Field(pattern="^(list|daemons|kill|restart)$")
    name: Optional[str] = Field(default=None, max_length=128)


class FwFetchIn(BaseModel):
    identifier: str = Field(min_length=3, max_length=32)
    buildid: str = Field(min_length=3, max_length=16)
    dry_run: bool = False


class BlobsIn(BaseModel):
    versions: list[str] = Field(default_factory=list, max_length=50)
    dry_run: bool = False


class ScheduleIn(BaseModel):
    kind: str = Field(pattern="^(blobs|signing|alerts|routes|tools|arkos|backup|library)$")
    every_minutes: int = Field(default=1440, ge=1, le=60 * 24 * 30)   # below 15 only for arkos (checked in the route)
    select: str = Field(default="all", min_length=1, max_length=500)


class NotifyIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    message: str = Field(default="", max_length=2000)
    level: str = Field(default="info", pattern="^(info|action|decision|physical|critical)$")


class HostIn(BaseModel):
    name: str = Field(min_length=1, max_length=64, pattern="^[A-Za-z0-9._ -]+$")
    address: str = Field(min_length=1, max_length=255, pattern="^[A-Za-z0-9.:%_-]+$")
    port: int = Field(default=22, ge=1, le=65535)
    user: str = Field(min_length=1, max_length=64, pattern="^[A-Za-z0-9._\\-]+$")
    os: str = Field(default="linux", pattern="^(windows|macos|linux)$")
    profile: Optional[str] = Field(default=None, max_length=100, pattern="^[a-z0-9-]+$")


class HostExecIn(BaseModel):
    command: Optional[str] = Field(default=None, max_length=20000)
    applescript: Optional[str] = Field(default=None, max_length=20000)
    timeout: float = Field(default=120, gt=0, le=3600)
    dry_run: bool = False


class AgentIn(BaseModel):
    command: str = Field(pattern="^(status|info|respring|safemode|theme-sync|checkin)$")


class SourceIn(BaseModel):
    action: str = Field(pattern="^(add|remove)$")
    name: str = Field(min_length=1, max_length=41)
    url: Optional[str] = Field(default=None, max_length=500)
    update: bool = True


class PrepareIn(BaseModel):
    host: Optional[str] = Field(default=None, max_length=64)
    dry_run: bool = True


class MirrorIn(BaseModel):
    base: str = Field(min_length=8, max_length=500)
    dists: Optional[list[str]] = Field(default=None, max_length=20)
    dry_run: bool = True
    limit: Optional[int] = Field(default=None, ge=1, le=1_000_000)


class ArchiveIn(BaseModel):
    kind: str = Field(pattern="^(github|ipsw)$")
    targets: Optional[list[str]] = Field(default=None, max_length=500)
    dry_run: bool = True
    max_gb: float = Field(default=50, gt=0, le=100000)


class StopIn(BaseModel):
    reason: str = Field(default="", max_length=500)


class SshGroupIn(BaseModel):
    select: str = Field(min_length=1)
    command: str = Field(min_length=1, max_length=20000)
    timeout: float = Field(default=60, gt=0, le=3600)
    dry_run: bool = False


class FileGetIn(BaseModel):
    path: str = Field(min_length=1, max_length=1024)


class FilePutIn(BaseModel):
    path: str = Field(min_length=1, max_length=1024)
    content_b64: str
    mode: Optional[str] = Field(default=None, pattern="^[0-7]{3,4}$")
    dry_run: bool = False


class SshSettingsIn(BaseModel):
    ssh_host: Optional[str] = Field(default=None, max_length=255)
    ssh_port: Optional[int] = Field(default=None, ge=1, le=65535)
    ssh_user: Optional[str] = Field(default=None, pattern="^[a-z_][a-z0-9_-]{0,31}$")
    forget_hostkey: bool = False


class PushIn(BaseModel):
    source: str = Field(min_length=1, description="Theme source folder (theme.json) on the server")
    select: str = Field(default="all", description="Fleet selector: which devices get it")
    respring: bool = Field(default=False, description="Devices respring as soon as the new files are in place")
    dry_run: bool = False


class PairingIn(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120, description="Name for the device that enrolls")
    ttl_minutes: int = Field(default=15, ge=1, le=1440)


class DeviceEnrollIn(BaseModel):
    """Sent by `ark enroll` (or any client) with a JBP1 proof of the pairing code. Device facts are as reported."""
    model_config = ConfigDict(extra="ignore")
    nonce: str = Field(pattern="^[0-9a-fA-F]{32,64}$")
    proof: str = Field(pattern="^[0-9a-fA-F]{64}$")
    name: Optional[str] = Field(default=None, max_length=120)
    platform: str = Field(default="ios", pattern="^(ios|android)$")
    udid: Optional[str] = Field(default=None, max_length=100)
    product_type: Optional[str] = Field(default=None, max_length=40)
    chip: Optional[str] = Field(default=None, max_length=40)
    os_version: Optional[str] = Field(default=None, max_length=20)
    os_build: Optional[str] = Field(default=None, max_length=20)
    package_scheme: Optional[str] = Field(default=None, max_length=30)
    jailbreak: Optional[str] = Field(default=None, max_length=60)


class BuildIn(BaseModel):
    source: str = Field(min_length=1, description="Folder on the server with theme.json or package.json")
    schemes: Optional[list[str]] = Field(default=None, description="rootful / rootless / roothide; default all")
    publish: bool = False
    dry_run: bool = False
    kind: str = Field(default="auto", pattern="^(auto|theme|package)$")


class PublishIn(BaseModel):
    files: Optional[list[str]] = Field(default=None, description="Staged file names; default every staged file")
    dry_run: bool = False


class RemoveIn(BaseModel):
    package: str
    version: Optional[str] = None
    architecture: Optional[str] = None
    dry_run: bool = False


class EnrollIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    platform: str = Field(default="ios", pattern="^(ios|android)$")
    udid: Optional[str] = None
    product_type: Optional[str] = None
    chip: Optional[str] = None
    os_version: Optional[str] = None
    os_build: Optional[str] = None
    package_scheme: Optional[str] = None


class Battery(BaseModel):
    model_config = ConfigDict(extra="allow")
    level: Optional[float] = Field(default=None, ge=0, le=100)
    health: Optional[float] = Field(default=None, ge=0, le=200)
    cycles: Optional[int] = Field(default=None, ge=0)
    temperature_c: Optional[float] = None
    charging: Optional[bool] = None


class CheckInIn(BaseModel):
    """Everything optional: a device reports what it can. Unknown fields are kept in `payload`."""
    model_config = ConfigDict(extra="allow")
    udid: Optional[str] = None
    product_type: Optional[str] = None
    chip: Optional[str] = None
    os_version: Optional[str] = None
    os_build: Optional[str] = None
    package_scheme: Optional[str] = None
    jailbreak: Optional[str] = None
    battery: Optional[Battery] = None
    packages: Optional[list[Any]] = None
    diagnostics: Optional[dict[str, Any]] = None
    extra: Optional[dict[str, Any]] = None


def device_view(d: Device) -> dict[str, Any]:
    out = d.model_dump(mode="json", exclude={"key_version"})
    out["package_count"] = len(d.packages or [])
    out.pop("packages", None)
    return out


def create_app(settings: Settings, listener: str = "https") -> FastAPI:
    legacy = listener == "http-legacy"
    app = FastAPI(title="Jailbird backend", version=__version__,
                  docs_url=None if legacy else "/docs", redoc_url=None, openapi_url=None if legacy else "/openapi.json")
    master = security.load_or_create_master_key(settings)
    from .firmware import Firmware, FirmwareError
    app.state.firmware = Firmware(settings)
    from .mirror import Mirror, MirrorError
    app.state.mirror = Mirror(settings)
    from .archive import Archiver, ArchiveError
    app.state.archiver = Archiver(settings, app.state.firmware)
    started = datetime.now(timezone.utc)

    @app.middleware("http")
    async def home_network_only(request: Request, call_next):
        host = request.client.host if request.client else None
        if not is_allowed(host, settings.extra_allowed_cidrs):
            return JSONResponse({"detail": "home network only"}, status_code=403)
        if legacy and request.url.path not in ("/v1/health", "/v1/checkin", "/v1/enroll", "/v1/device/theme", "/v1/reading") \
                and not request.url.path.startswith(("/repo/", "/assets/", "/os/")) and request.url.path != "/os":
            return JSONResponse({"detail": "not available on the legacy listener"}, status_code=404)
        if request.method != "GET" and request.url.path.startswith("/v1/admin/") \
                and not request.url.path.startswith(("/v1/admin/control/", "/v1/admin/notify")) and control.stopped(settings):
            return JSONResponse({"detail": "stopped: every action is halted by the kill switch "
                                 "(control_status says why; the owner resumes with `jailbird control resume`)"},
                                status_code=423)
        return await call_next(request)

    def destructive_gate(dry_run: bool) -> None:
        if not dry_run and Settings.load(settings.data_dir).autonomy.get("destructive") == "dry_run_only":
            raise HTTPException(403, "destructive actions are set to dry-run only by the owner "
                                     "(`jailbird control autonomy destructive allow` lifts it)")

    def audit(s, actor: str, action: str, target: str | None = None, **detail):
        s.add(AuditEvent(actor=actor, action=action, target=target, detail=detail))

    def admin(authorization: str = Header(default="")) -> str:
        if legacy:
            raise HTTPException(404)
        token = authorization.removeprefix("Bearer ").strip()
        if not token:
            raise HTTPException(401, "admin token required")
        with session(settings) as s:
            row = s.exec(select(AdminToken).where(AdminToken.token_sha256 == security.hash_token(token))).first()
            if not row or row.revoked:
                raise HTTPException(401, "invalid admin token")
            row.last_used = utcnow()
            s.add(row)
            s.commit()
            return f"admin:{row.label}"

    @app.get("/v1/health")
    def health():
        return {"ok": True, "service": "jailbird", "version": __version__, "listener": listener,
                "time": datetime.now(timezone.utc).isoformat(), "signing": security.SCHEME}

    # ---------------- device check-in (signed) ----------------
    @app.post("/v1/checkin")
    async def checkin(request: Request,
                      x_jailbird_device: str = Header(default=""),
                      x_jailbird_timestamp: str = Header(default=""),
                      x_jailbird_nonce: str = Header(default=""),
                      x_jailbird_signature: str = Header(default="")):
        body = await request.body()
        if len(body) > MAX_BODY:
            raise HTTPException(413, "body too large")
        with session(settings) as s:
            dev = s.get(Device, x_jailbird_device) if x_jailbird_device else None
            if not dev or dev.revoked:
                raise HTTPException(401, "unknown or revoked device")
            try:
                security.check_timestamp(x_jailbird_timestamp, settings.clock_skew_seconds)
                secret = security.device_secret(master, dev.id, dev.key_version)
                security.verify(secret, "POST", "/v1/checkin", x_jailbird_timestamp, x_jailbird_nonce, body,
                                x_jailbird_signature)
            except security.SignatureError as e:
                raise HTTPException(401, str(e))
            if s.get(Nonce, (dev.id, x_jailbird_nonce.lower())):
                raise HTTPException(409, "replayed request")
            s.add(Nonce(device_id=dev.id, nonce=x_jailbird_nonce.lower()))
            for old in s.exec(select(Nonce).where(Nonce.seen_at < security.nonce_cutoff(settings.clock_skew_seconds))):
                s.delete(old)
            try:
                data = CheckInIn.model_validate(json.loads(body or b"{}"))
            except Exception as e:  # noqa: BLE001
                raise HTTPException(422, f"invalid check-in body: {e}")
            if dev.udid and data.udid and data.udid != dev.udid:
                raise HTTPException(409, "device identity changed: this secret belongs to another device")
            now = utcnow()
            for f in ("udid", "product_type", "chip", "os_version", "os_build", "package_scheme", "jailbreak"):
                v = getattr(data, f)
                if v:
                    setattr(dev, f, v)
            b = data.battery
            if b:  # merge: a partial report (e.g. level only) must not wipe health/cycles
                for src, dst in (("level", "battery_level"), ("health", "battery_health"), ("cycles", "battery_cycles")):
                    if getattr(b, src) is not None:
                        setattr(dev, dst, getattr(b, src))
            if data.packages is not None:
                dev.packages = data.packages
            if data.diagnostics is not None:
                dev.diagnostics = data.diagnostics
            if data.extra is not None:
                dev.extra = data.extra
            dev.last_seen, dev.last_transport = now, listener
            s.add(dev)
            s.add(CheckIn(device_id=dev.id, received_at=now, transport=listener,
                          remote_addr=request.client.host if request.client else None,
                          os_version=data.os_version, os_build=data.os_build,
                          battery_level=b.level if b else None, battery_health=b.health if b else None,
                          battery_cycles=b.cycles if b else None,
                          battery_temperature_c=b.temperature_c if b else None,
                          charging=b.charging if b else None,
                          payload=data.model_dump(mode="json", exclude_none=True)))
            s.commit()
            out = {"ok": True, "device_id": dev.id, "server_time": now.isoformat()}
            t = themepush.for_device(settings, s, dev)
            if t:   # the agent syncs when this differs from what it last applied
                out.update({"theme_name": t[1]["name"], "theme_version": t[1]["version"], "theme_manifest": t[1]["manifest"]})
            return out

    def signed_device(s, request: Request, method: str, path: str, body: bytes) -> Device:
        """JB1 verification for device requests other than check-in (same headers, replay protection)."""
        h = request.headers
        dev = s.get(Device, h.get("x-jailbird-device", "")) if h.get("x-jailbird-device") else None
        if not dev or dev.revoked:
            raise HTTPException(401, "unknown or revoked device")
        nonce = h.get("x-jailbird-nonce", "")
        try:
            security.check_timestamp(h.get("x-jailbird-timestamp", ""), settings.clock_skew_seconds)
            security.verify(security.device_secret(master, dev.id, dev.key_version), method, path,
                            h.get("x-jailbird-timestamp", ""), nonce, body, h.get("x-jailbird-signature", ""))
        except security.SignatureError as e:
            raise HTTPException(401, str(e))
        if s.get(Nonce, (dev.id, nonce.lower())):
            raise HTTPException(409, "replayed request")
        s.add(Nonce(device_id=dev.id, nonce=nonce.lower()))
        return dev

    @app.get("/v1/device/theme")
    def device_theme(request: Request, format: str = Query(default="text", pattern="^(text|json)$")):
        """This device's theme manifest (signed GET). 204 when no theme is assigned to it."""
        from fastapi.responses import PlainTextResponse, Response
        with session(settings) as s:
            dev = signed_device(s, request, "GET", "/v1/device/theme", b"")
            t = themepush.for_device(settings, s, dev)
            s.commit()
            if not t:
                return Response(status_code=204)
            return t[1] if format == "json" else PlainTextResponse(themepush.manifest_text(*t))

    @app.get("/assets/{sha256}")
    def asset(sha256: str):
        """Theme files by content hash (not secret; integrity is the hash the signed manifest names)."""
        import re as _re
        if not _re.fullmatch(r"[0-9a-f]{64}", sha256):
            raise HTTPException(404)
        p = themepush.store(settings) / "blobs" / sha256
        if not p.is_file():
            raise HTTPException(404)
        return FileResponse(p, media_type="application/octet-stream")

    # ---------------- enrollment with a pairing code (JBP1; both listeners) ----------------
    throttle = pairing.Throttle()

    @app.post("/v1/enroll")
    def enroll_device(body: DeviceEnrollIn, request: Request):
        addr = request.client.host if request.client else "?"
        if throttle.blocked(addr):
            raise HTTPException(429, "too many failed enrollment attempts; wait and create a new code")
        now = utcnow()
        with session(settings) as s:
            match = None
            for pc in s.exec(select(PairingCode).where(PairingCode.used_at == None)):  # noqa: E711
                exp = pc.expires_at if pc.expires_at.tzinfo else pc.expires_at.replace(tzinfo=timezone.utc)
                if exp < now:
                    s.delete(pc)
                    continue
                if hmac.compare_digest(pairing.proof(pc.code, body.nonce), body.proof.lower()):
                    match = pc
            if not match:
                s.commit()
                throttle.fail(addr)
                raise HTTPException(401, "pairing code not recognized (wrong, used or expired)")
            facts = body.model_dump(exclude={"nonce", "proof", "name"}, exclude_none=True)
            dev = None
            if body.udid:
                dev = s.exec(select(Device).where(Device.udid == body.udid, Device.revoked == False)).first()  # noqa: E712
            if dev:   # same device enrolling again (agent reinstalled, re-jailbroken): new secret, same record
                dev.key_version += 1
                action = "device.reenroll"
            else:
                dev = Device(name=match.name or body.name or body.product_type or "device", **facts)
                action = "device.enroll"
            for k, v in facts.items():
                setattr(dev, k, v)
            dev.last_seen, dev.last_transport = now, listener
            s.add(dev)
            code = match.code
            match.used_at, match.device_id = now, dev.id
            match.code = ""                        # the plain code is not kept once used
            s.add(match)
            audit(s, "pairing", action, dev.id, name=dev.name, transport=listener, addr=addr)
            s.commit()
            s.refresh(dev)
            ca = settings.tls_dir / "ca.crt"
            from . import remote
            payload = {"SSH_PUBKEY": remote.keypair(settings)[1], "SCHEME": security.SCHEME, "DEVICE_ID": dev.id, "NAME": dev.name.replace("\n", " "),
                       "SECRET": security.device_secret(master, dev.id, dev.key_version),
                       "HTTPS_PORT": str(settings.https_port), "HTTP_PORT": str(settings.http_port),
                       "CA_PEM_B64": base64.b64encode(ca.read_bytes()).decode() if ca.exists() else ""}
            return pairing.seal(code, body.nonce, payload)

    # ---------------- admin API (HTTPS only) ----------------
    @app.post("/v1/admin/pairing")
    def create_pairing(body: PairingIn, actor: str = Depends(admin)):
        from datetime import timedelta
        code = pairing.new_code()
        with session(settings) as s:
            pc = PairingCode(code=pairing.normalize(code), name=body.name,
                             expires_at=utcnow() + timedelta(minutes=body.ttl_minutes))
            s.add(pc)
            audit(s, actor, "pairing.create", pc.id, name=body.name, ttl_minutes=body.ttl_minutes)
            s.commit()
            return {"code": code, "id": pc.id, "name": body.name, "expires_at": pc.expires_at.isoformat(),
                    "on_device": f"ark enroll <server> {code}",
                    "note": "Single use. The device proves the code without sending it (JBP1)."}

    @app.get("/v1/admin/pairing")
    def list_pairing(actor: str = Depends(admin)):
        now = utcnow()
        with session(settings) as s:
            rows = s.exec(select(PairingCode).order_by(PairingCode.created_at.desc()).limit(100)).all()
            out = []
            for r in rows:
                exp = r.expires_at if r.expires_at.tzinfo else r.expires_at.replace(tzinfo=timezone.utc)
                state = "used" if r.used_at else ("expired" if exp < now else "active")
                out.append({"id": r.id, "name": r.name, "state": state, "expires_at": exp.isoformat(),
                            "device_id": r.device_id})
            return out

    @app.post("/v1/admin/pairing/{pairing_id}/cancel")
    def cancel_pairing(pairing_id: str, actor: str = Depends(admin)):
        with session(settings) as s:
            pc = s.get(PairingCode, pairing_id)
            if not pc or pc.used_at:
                raise HTTPException(404, "no active pairing code with that id")
            s.delete(pc)
            audit(s, actor, "pairing.cancel", pairing_id)
            s.commit()
            return {"ok": True}

    @app.post("/v1/admin/devices")
    def enroll(body: EnrollIn, actor: str = Depends(admin)):
        with session(settings) as s:
            if body.udid and s.exec(select(Device).where(Device.udid == body.udid, Device.revoked == False)).first():  # noqa: E712
                raise HTTPException(409, "a device with this UDID is already enrolled")
            dev = Device(**body.model_dump())
            s.add(dev)
            audit(s, actor, "device.enroll", dev.id, name=dev.name)
            s.commit()
            s.refresh(dev)
            return {"device": device_view(dev),
                    "secret": security.device_secret(master, dev.id, dev.key_version),
                    "signing": {"scheme": security.SCHEME, "path": "/v1/checkin",
                                "headers": ["X-Jailbird-Device", "X-Jailbird-Timestamp", "X-Jailbird-Nonce",
                                            "X-Jailbird-Signature"]},
                    "note": "The secret is shown once. Store it on the device; the server can re-derive but never re-sends it."}

    @app.get("/v1/admin/devices")
    def list_devices(select_: str = Query(default="all", alias="select"), actor: str = Depends(admin)):
        try:
            terms = selectors.parse(select_)
        except selectors.SelectorError as e:
            raise HTTPException(400, str(e))
        with session(settings) as s:
            devs = [d for d in s.exec(select(Device).order_by(Device.name)) if selectors.matches(d, terms)]
            return {"count": len(devs), "devices": [device_view(d) for d in devs]}

    def _get(s, device_id: str) -> Device:
        d = s.get(Device, device_id) or s.exec(select(Device).where(Device.name == device_id)).first()
        if not d:
            raise HTTPException(404, "no such device")
        return d

    @app.get("/v1/admin/devices/{device_id}")
    def get_device(device_id: str, actor: str = Depends(admin)):
        with session(settings) as s:
            d = _get(s, device_id)
            out = device_view(d)
            out["packages"] = d.packages or []
            last = s.exec(select(CheckIn).where(CheckIn.device_id == d.id).order_by(CheckIn.received_at.desc())).first()
            out["last_checkin"] = last.model_dump(mode="json") if last else None
            return out

    @app.get("/v1/admin/devices/{device_id}/history")
    def history(device_id: str, days: int = Query(default=30, ge=1, le=3650),
                limit: int = Query(default=500, ge=1, le=10000), actor: str = Depends(admin)):
        from datetime import timedelta
        with session(settings) as s:
            d = _get(s, device_id)
            since = utcnow() - timedelta(days=days)
            rows = s.exec(select(CheckIn).where(CheckIn.device_id == d.id, CheckIn.received_at >= since)
                          .order_by(CheckIn.received_at.desc()).limit(limit)).all()
            return {"device_id": d.id, "name": d.name, "count": len(rows),
                    "points": [{"at": r.received_at.isoformat(), "os_build": r.os_build,
                                "battery_level": r.battery_level, "battery_health": r.battery_health,
                                "battery_cycles": r.battery_cycles, "battery_temperature_c": r.battery_temperature_c,
                                "charging": r.charging, "transport": r.transport} for r in rows]}

    @app.get("/v1/admin/alerts")
    def fleet_alerts(actor: str = Depends(admin)):
        """Battery heat/wear, always-on-charge, low battery and silent devices, from what they already report."""
        from . import alerts
        with session(settings) as s:
            return alerts.evaluate(s, settings.alerts)

    @app.get("/v1/admin/devices/{device_id}/compare")
    def diag_compare(device_id: str, days: int = Query(default=90, ge=1, le=3650), actor: str = Depends(admin)):
        """A device against its own history: first vs latest reading in the window, with the change per field."""
        from datetime import timedelta
        with session(settings) as s:
            d = _get(s, device_id)
            rows = s.exec(select(CheckIn).where(CheckIn.device_id == d.id,
                                                CheckIn.received_at >= utcnow() - timedelta(days=days))
                          .order_by(CheckIn.received_at)).all()
            if len(rows) < 2:
                return {"device_id": d.id, "name": d.name, "readings": len(rows), "note": "need two readings in the window"}
            first, last = rows[0], rows[-1]
            fields = ("battery_health", "battery_cycles", "battery_temperature_c", "os_version", "os_build")
            out = {f: {"was": getattr(first, f), "now": getattr(last, f)} for f in fields}
            for f in ("battery_health", "battery_cycles", "battery_temperature_c"):
                a, b = out[f]["was"], out[f]["now"]
                out[f]["change"] = round(b - a, 2) if a is not None and b is not None else None
            span = (last.received_at - first.received_at).total_seconds() / 86400
            h = out["battery_health"]
            if h["change"] is not None and span >= 1:
                out["battery_health"]["per_30_days"] = round(h["change"] / span * 30, 2)
            temps = [r.battery_temperature_c for r in rows if r.battery_temperature_c is not None]
            return {"device_id": d.id, "name": d.name, "readings": len(rows), "from": first.received_at.isoformat(),
                    "to": last.received_at.isoformat(), "days": round(span, 1), "fields": out,
                    "temperature_c": {"min": min(temps), "max": max(temps)} if temps else None,
                    "ios_changed": first.os_build != last.os_build}

    @app.post("/v1/admin/usb-reading")
    def usb_reading(body: CheckInIn, actor: str = Depends(admin)):
        """A USB read (identity, battery, diagnostics) from the machine the device is plugged into. Stored as a
        `usb` check-in on the enrolled device with that UDID; not enrolled -> reported back, nothing stored."""
        if not body.udid:
            raise HTTPException(400, "reading has no UDID")
        with session(settings) as s:
            dev = s.exec(select(Device).where(Device.udid == body.udid, Device.revoked == False)).first()  # noqa: E712
            if not dev:
                return {"enrolled": False, "udid": body.udid,
                        "note": "not in the fleet yet: fleet_register makes a pairing code for `ark enroll`"}
            now = utcnow()
            for f in ("product_type", "chip", "os_version", "os_build"):
                if getattr(body, f):
                    setattr(dev, f, getattr(body, f))
            b = body.battery
            if b:
                for src, dst in (("level", "battery_level"), ("health", "battery_health"), ("cycles", "battery_cycles")):
                    if getattr(b, src) is not None:
                        setattr(dev, dst, getattr(b, src))
            if body.diagnostics is not None:
                dev.diagnostics = {**(dev.diagnostics or {}), "usb": body.diagnostics}
            s.add(dev)
            s.add(CheckIn(device_id=dev.id, received_at=now, transport="usb", remote_addr=None,
                          os_version=body.os_version, os_build=body.os_build,
                          battery_level=b.level if b else None, battery_health=b.health if b else None,
                          battery_cycles=b.cycles if b else None, battery_temperature_c=b.temperature_c if b else None,
                          charging=b.charging if b else None, payload=body.model_dump(mode="json", exclude_none=True)))
            audit(s, actor, "diag.usb", dev.id)
            s.commit()
            return {"enrolled": True, "device_id": dev.id, "name": dev.name}

    def ssh_target(device_id: str):
        with session(settings) as s:
            d = _get(s, device_id)
            extra = dict(d.extra or {})
            host = extra.get("ssh_host")
            if not host:
                last = s.exec(select(CheckIn).where(CheckIn.device_id == d.id, CheckIn.remote_addr != None)  # noqa: E711
                              .order_by(CheckIn.received_at.desc())).first()
                host = last.remote_addr if last else None
            if not host:
                raise HTTPException(409, "no address for this device yet: it hasn't checked in (or set ssh_host)")
            return d.id, host, int(extra.get("ssh_port", 22)), extra.get("ssh_user", "root"), extra.get("ssh_hostkey")

    def pin_if_new(dev_id: str, pinned, fp):
        if not pinned and fp:
            with session(settings) as s:
                d = s.get(Device, dev_id)
                d.extra = {**(d.extra or {}), "ssh_hostkey": fp}
                s.add(d)
                s.commit()

    @app.post("/v1/admin/devices/{device_id}/files/get")
    def device_file_get(device_id: str, body: FileGetIn, actor: str = Depends(admin)):
        from . import remote
        dev_id, host, port, user, pinned = ssh_target(device_id)
        try:
            out = remote.get_file(settings, host, port, user, pinned, body.path)
        except remote.RemoteError as e:
            raise HTTPException(502, str(e))
        pin_if_new(dev_id, pinned, out["host_key"])
        with session(settings) as s:
            audit(s, actor, "ssh.file_get", dev_id, path=body.path, bytes=len(out["data"]))
            s.commit()
        return {"path": body.path, "bytes": len(out["data"]), "content_b64": base64.b64encode(out["data"]).decode()}

    @app.post("/v1/admin/devices/{device_id}/files/put")
    def device_file_put(device_id: str, body: FilePutIn, actor: str = Depends(admin)):
        from . import remote
        dev_id, host, port, user, pinned = ssh_target(device_id)
        data = base64.b64decode(body.content_b64)
        if body.dry_run:
            return {"dry_run": True, "device_id": dev_id, "path": body.path, "bytes": len(data)}
        try:
            out = remote.put_file(settings, host, port, user, pinned, body.path, data,
                                  int(body.mode, 8) if body.mode else None)
        except remote.RemoteError as e:
            raise HTTPException(502, str(e))
        pin_if_new(dev_id, pinned, out["host_key"])
        with session(settings) as s:
            audit(s, actor, "ssh.file_put", dev_id, path=body.path, bytes=len(data), backup=out["backup"])
            s.commit()
        return {k: v for k, v in out.items() if k != "host_key"}

    @app.post("/v1/admin/devices/{device_id}/ssh")
    def device_ssh(device_id: str, body: SshIn, actor: str = Depends(admin)):
        destructive_gate(body.dry_run)
        from . import remote
        dev_id, host, port, user, pinned = ssh_target(device_id)
        target = {"device_id": dev_id, "host": host, "port": port, "user": user}
        if body.dry_run:
            return {"dry_run": True, **target, "command": body.command, "pinned_host_key": pinned}
        try:
            out = remote.run(settings, host, port, user, body.command, body.timeout, pinned)
        except remote.RemoteError as e:
            with session(settings) as s:
                audit(s, actor, "ssh.run", dev_id, command=body.command, error=str(e), **target)
                s.commit()
            raise HTTPException(502, str(e))
        with session(settings) as s:
            d = s.get(Device, dev_id)
            if not pinned and out.get("host_key"):
                d.extra = {**(d.extra or {}), "ssh_hostkey": out["host_key"]}
                s.add(d)
            audit(s, actor, "ssh.run", dev_id, command=body.command, exit_status=out["exit_status"], **target)
            s.commit()
        return {**target, **out}

    def run_on_device(device_id: str, command: str, timeout: float, actor: str, action: str, **detail) -> dict:
        """One SSH command on one device: pinned host key, audited (also when it fails)."""
        from . import remote
        dev_id, host, port, user, pinned = ssh_target(device_id)
        try:
            out = remote.run(settings, host, port, user, command, timeout, pinned)
        except remote.RemoteError as e:
            with session(settings) as s:
                audit(s, actor, action, dev_id, error=str(e), **detail)
                s.commit()
            raise HTTPException(502, str(e))
        pin_if_new(dev_id, pinned, out.get("host_key"))
        with session(settings) as s:
            audit(s, actor, action, dev_id, exit_status=out["exit_status"], **detail)
            s.commit()
        return {"device_id": dev_id, **{k: v for k, v in out.items() if k != "host_key"}}

    def jb_verify_device(device_id: str, actor: str) -> dict:
        from . import devicectl as dc
        out = run_on_device(device_id, dc.verify_command(), 60, actor, "jb.verify")
        result = {"device_id": out["device_id"], **dc.parse_verify(out["stdout"])}
        with session(settings) as s:          # the device's own answer is the scheme of record
            d = s.get(Device, out["device_id"])
            if result["package_scheme"] and d.package_scheme != result["package_scheme"]:
                result["scheme_updated_from"] = d.package_scheme
                d.package_scheme = result["package_scheme"]
                s.add(d)
                s.commit()
        return result

    @app.get("/v1/admin/devices/{device_id}/jb/verify")
    def jb_verify(device_id: str, actor: str = Depends(admin)):
        """Is the device jailbroken now: root, bootstrap markers, package managers, dpkg/apt, scheme, ARK agent."""
        return jb_verify_device(device_id, actor)

    @app.get("/v1/admin/devices/{device_id}/pkg")
    def device_pkg_read(device_id: str, action: str = "list", query: Optional[str] = None,
                        packages: list[str] = Query(default=[]), actor: str = Depends(admin)):
        """Read-only package calls (list, search, show, sources) — kept on GET so they work during a stop."""
        if action not in ("list", "search", "show", "sources"):
            raise HTTPException(400, "GET is for list, search, show and sources; changes are POSTed")
        return device_pkg(device_id, PkgIn(action=action, packages=packages, query=query), actor)

    @app.get("/v1/admin/devices/{device_id}/proc")
    def device_proc_read(device_id: str, daemons: bool = False, actor: str = Depends(admin)):
        return device_proc(device_id, ProcIn(action="daemons" if daemons else "list"), actor)

    @app.post("/v1/admin/devices/{device_id}/pkg")
    def device_pkg(device_id: str, body: PkgIn, actor: str = Depends(admin)):
        from . import devicectl as dc
        with session(settings) as s:
            scheme = _get(s, device_id).package_scheme
        if not scheme:
            scheme = jb_verify_device(device_id, actor)["package_scheme"]
        if not scheme:
            raise HTTPException(409, "the device did not report a package scheme (dpkg missing?): run jb_verify")
        try:
            cmd = dc.pkg_command(body.action, scheme, body.packages, body.query, body.dry_run)
        except dc.DeviceCtlError as e:
            raise HTTPException(400, str(e))
        out = run_on_device(device_id, cmd, body.timeout, actor, f"pkg.{body.action}",
                            packages=body.packages, query=body.query, dry_run=body.dry_run)
        res = {"device_id": out["device_id"], "action": body.action, "scheme": scheme, "dry_run": body.dry_run,
               "exit_status": out["exit_status"], "ok": out["exit_status"] == 0}
        if body.action == "list":
            res["packages"] = dc.parse_list(out["stdout"])
            res["count"] = len(res["packages"])
        elif body.action == "search":
            res["results"] = dc.parse_search(out["stdout"])
        elif body.action in ("install", "remove", "upgrade"):
            res["plan" if body.dry_run else "changes"] = dc.parse_simulation(out["stdout"]) if body.dry_run else None
            res["output"] = out["stdout"][-8000:]
        else:
            res["output"] = out["stdout"][-20000:]
        return res

    @app.post("/v1/admin/devices/{device_id}/agent")
    def device_agent(device_id: str, body: AgentIn, actor: str = Depends(admin)):
        """Run an ARK agent command on the device over SSH (the agent is the one that knows the device's paths)."""
        argv = {"status": "ark status", "info": "ark info", "respring": "ark respring", "safemode": "ark safemode",
                "theme-sync": "ark theme sync --respring", "checkin": "ark checkin"}[body.command]
        cmd = "PATH=/var/jb/usr/bin:/var/jb/bin:/usr/bin:/bin:/usr/sbin:/sbin; export PATH; " + argv + " 2>&1"
        out = run_on_device(device_id, cmd, 120, actor, f"agent.{body.command}")
        return {"device_id": out["device_id"], "command": argv, "exit_status": out["exit_status"],
                "output": out["stdout"][-20000:]}

    @app.post("/v1/admin/devices/{device_id}/sources")
    def device_sources(device_id: str, body: SourceIn, actor: str = Depends(admin)):
        from . import devicectl as dc
        with session(settings) as s:
            scheme = _get(s, device_id).package_scheme
        if not scheme:
            scheme = jb_verify_device(device_id, actor)["package_scheme"]
        try:
            cmd = dc.source_command(body.action, scheme, body.name, body.url)
        except dc.DeviceCtlError as e:
            raise HTTPException(400, str(e))
        if body.update:
            cmd += " && apt-get update 2>&1 | tail -n 20"
        out = run_on_device(device_id, cmd, 600, actor, f"pkg.source_{body.action}", name=body.name, url=body.url)
        return {"device_id": out["device_id"], "scheme": scheme, "exit_status": out["exit_status"],
                "output": out["stdout"][-8000:]}

    @app.post("/v1/admin/devices/{device_id}/proc")
    def device_proc(device_id: str, body: ProcIn, actor: str = Depends(admin)):
        from . import devicectl as dc
        try:
            cmd = dc.proc_command(body.action, body.name)
        except dc.DeviceCtlError as e:
            raise HTTPException(400, str(e))
        out = run_on_device(device_id, cmd, 60, actor, f"proc.{body.action}", name=body.name)
        res = {"device_id": out["device_id"], "action": body.action, "exit_status": out["exit_status"]}
        if body.action == "list":
            res["processes"] = dc.parse_ps(out["stdout"])
        else:
            res["output"] = out["stdout"][-20000:] + out.get("stderr", "")[-4000:]
        return res

    @app.get("/v1/admin/fw/signing")
    def fw_signing(select_: str = Query(default="all", alias="select"), actor: str = Depends(admin)):
        """For every device matching the selector: is its iOS still signed, and what's signed for its model now."""
        try:
            terms = selectors.parse(select_)
        except selectors.SelectorError as e:
            raise HTTPException(400, str(e))
        with session(settings) as s:
            devs = [d for d in s.exec(select(Device).where(Device.revoked == False)) if selectors.matches(d, terms)]  # noqa: E712
        return app.state.firmware.fleet_signing(devs)

    @app.get("/v1/admin/fw/jobs")
    def fw_jobs(actor: str = Depends(admin)):
        return app.state.firmware.list_jobs()

    @app.get("/v1/admin/fw/{identifier}")
    def fw_list(identifier: str, fresh: bool = False, actor: str = Depends(admin)):
        try:
            return app.state.firmware.device(identifier, fresh)
        except FirmwareError as e:
            raise HTTPException(404 if "unknown" in str(e) or "not a" in str(e) else 502, str(e))

    @app.post("/v1/admin/fw/fetch")
    def fw_fetch(body: FwFetchIn, actor: str = Depends(admin)):
        try:
            out = app.state.firmware.fetch(body.identifier, body.buildid, body.dry_run)
        except FirmwareError as e:
            raise HTTPException(400, str(e))
        if not body.dry_run and out.get("job_id"):
            with session(settings) as s:
                audit(s, actor, "fw.fetch", body.identifier, buildid=body.buildid, job=out["job_id"], url=out["url"])
                s.commit()
        return out

    @app.get("/v1/admin/devices/{device_id}/blobs")
    def blobs_list(device_id: str, actor: str = Depends(admin)):
        from . import blobs
        with session(settings) as s:
            d = _get(s, device_id)
            try:
                return blobs.listing(settings, d)
            except blobs.BlobError as e:
                raise HTTPException(409, str(e))

    @app.post("/v1/admin/devices/{device_id}/blobs/save")
    def blobs_save(device_id: str, body: BlobsIn, actor: str = Depends(admin)):
        """Save SHSH blobs for the named versions, or for every version Apple signs for the model right now."""
        from . import blobs
        with session(settings) as s:
            d = _get(s, device_id)
            s.expunge(d)
        versions = body.versions
        if not versions:
            if not d.product_type:
                raise HTTPException(409, "model unknown: plug the device in and run diag_full once")
            try:
                info = app.state.firmware.device(d.product_type)
            except FirmwareError as e:
                raise HTTPException(502, str(e))
            versions = sorted({f["version"] for f in info["firmwares"] if f["signed"]})
            if not versions:
                raise HTTPException(409, "Apple signs nothing for this model right now")
        try:
            out = blobs.save(settings, d, versions, body.dry_run)
        except blobs.BlobError as e:
            raise HTTPException(409, str(e))
        if not body.dry_run:
            with session(settings) as s:
                audit(s, actor, "fw.blobs_save", d.id, versions=versions, new_files=out["new_files"])
                s.commit()
        return out

    @app.get("/v1/admin/schedules")
    def schedules_list(actor: str = Depends(admin)):
        from .models import Schedule
        with session(settings) as s:
            return [x.model_dump(mode="json") for x in s.exec(select(Schedule).order_by(Schedule.created_at))]

    @app.post("/v1/admin/schedules")
    def schedules_add(body: ScheduleIn, actor: str = Depends(admin)):
        from .models import Schedule
        try:
            selectors.parse(body.select)
        except selectors.SelectorError as e:
            raise HTTPException(400, str(e))
        with session(settings) as s:
            if body.every_minutes < 15 and body.kind != "arkos":
                raise HTTPException(422, "at most every 15 minutes (only the arkos job may run every minute)")
            sch = Schedule(kind=body.kind, every_minutes=body.every_minutes, select=body.select)
            s.add(sch)
            audit(s, actor, "schedule.add", sch.id, **body.model_dump())
            s.commit()
            s.refresh(sch)
            return sch.model_dump(mode="json")

    @app.post("/v1/admin/schedules/{sid}/remove")
    def schedules_remove(sid: str, actor: str = Depends(admin)):
        from .models import Schedule
        with session(settings) as s:
            sch = s.get(Schedule, sid)
            if not sch:
                raise HTTPException(404, "no such schedule")
            sch.enabled = False
            s.add(sch)
            audit(s, actor, "schedule.remove", sid, kind=sch.kind)
            s.commit()
            return {"id": sid, "enabled": False}

    @app.post("/v1/admin/schedules/{sid}/run")
    def schedules_run(sid: str, actor: str = Depends(admin)):
        from .models import Schedule
        from . import scheduler
        with session(settings) as s:
            if not s.get(Schedule, sid):
                raise HTTPException(404, "no such schedule")
        return scheduler.run_now(settings, app.state.firmware, sid).model_dump(mode="json")

    @app.post("/v1/admin/notify")
    def notify_send(body: NotifyIn, actor: str = Depends(admin)):
        from . import notify
        out = notify.send(settings, body.title, body.message, body.level, getattr(app.state, "notify_client", None))
        with session(settings) as s:
            audit(s, actor, f"notify.{body.level}", None, title=body.title, message=body.message,
                  delivered=out["delivered"], channel=out["channel"])
            s.commit()
        return out

    @app.post("/v1/admin/jb/update-watch")
    def jb_update_watch(select_: str = Query(default="all", alias="select"),
                        host: str = "generic-windows-amd-desktop", actor: str = Depends(admin)):
        """Recompute each device's best route and compare with its last snapshot (stored on the device)."""
        from . import routes
        try:
            terms = selectors.parse(select_)
        except selectors.SelectorError as e:
            raise HTTPException(400, str(e))
        with session(settings) as s:
            devs = [d for d in s.exec(select(Device).where(Device.revoked == False)) if selectors.matches(d, terms)]  # noqa: E712
            rows = routes.check(devs, host)
            for r in rows:
                if "route" in r:
                    d = s.get(Device, r["device_id"])
                    d.extra = {**(d.extra or {}), "route_snapshot": r["route"]}
                    s.add(d)
            changed = [r for r in rows if r.get("changed")]
            if changed:
                audit(s, actor, "jb.route_changed", None, devices=[{"name": r["name"], "changed": r["changed"]} for r in changed])
            s.commit()
        return {"count": len(rows), "changed": len(changed), "devices": rows}

    @app.get("/v1/admin/status")
    def backend_status(actor: str = Depends(admin)):
        """The backend itself: version, uptime, listeners, kill switch, fleet and storage use per area."""
        from .models import Schedule

        def size(p) -> int:
            if not p.exists():
                return 0
            if p.is_file():
                return p.stat().st_size
            return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
        with session(settings) as s:
            devices = s.exec(select(Device)).all()
            schedules = s.exec(select(Schedule).where(Schedule.enabled == True)).all()  # noqa: E712
        d = settings.data_dir
        import shutil as _sh
        disk = _sh.disk_usage(d if d.exists() else d.parent)
        return {"version": __version__, "started": started.isoformat(),
                "uptime_seconds": int((datetime.now(timezone.utc) - started).total_seconds()),
                "listeners": {"https": settings.https_port, "http_legacy": settings.http_port, "bind": settings.bind_host},
                "data_dir": str(d), "control": control.status(settings),
                "fleet": {"devices": len(devices), "active": sum(1 for x in devices if not x.revoked)},
                "schedules": [{"kind": x.kind, "every_minutes": x.every_minutes, "last_run": x.last_run and x.last_run.isoformat(),
                               "ok": (x.last_result or {}).get("ok")} for x in schedules],
                "storage_bytes": {k: size(d / k) for k in ("vault", "firmware", "blobs", "repo", "theme_store", "logs")}
                | {"database": size(settings.db_path)},
                "disk": {"total": disk.total, "free": disk.free},
                "notify_channel": (settings.notify or {}).get("kind") or "audit-only"}

    @app.get("/v1/admin/logs")
    def backend_logs(lines: int = Query(default=200, ge=1, le=5000), match: Optional[str] = None,
                     actor: str = Depends(admin)):
        p = settings.data_dir / "logs" / "backend.log"
        if not p.exists():
            return {"lines": [], "note": "no log file yet (it starts with `jailbird serve`)"}
        from collections import deque
        with p.open(encoding="utf-8", errors="replace") as f:
            tail = deque((ln.rstrip("\n") for ln in f if not match or match.lower() in ln.lower()), maxlen=lines)
        return {"lines": list(tail)}

    def _host(s, name_or_id: str):
        from .models import Host
        h = s.get(Host, name_or_id) or s.exec(select(Host).where(Host.name == name_or_id, Host.retired == False)).first()  # noqa: E712
        if not h or h.retired:
            raise HTTPException(404, "no such host")
        return h

    @app.get("/v1/admin/hosts")
    def hosts_list(actor: str = Depends(admin)):
        from .models import Host
        from . import remote
        with session(settings) as s:
            rows = [h.model_dump(mode="json") for h in s.exec(select(Host).where(Host.retired == False))]  # noqa: E712
        return {"backend_public_key": remote.keypair(settings)[1], "hosts": rows}

    @app.post("/v1/admin/hosts")
    def hosts_add(body: HostIn, actor: str = Depends(admin)):
        from .models import Host
        from . import remote
        with session(settings) as s:
            if s.exec(select(Host).where(Host.name == body.name, Host.retired == False)).first():  # noqa: E712
                raise HTTPException(409, "a host with that name exists")
            h = Host(**body.model_dump())
            s.add(h)
            audit(s, actor, "host.add", h.id, **body.model_dump())
            s.commit()
            s.refresh(h)
            out = h.model_dump(mode="json")
        pub = remote.keypair(settings)[1]
        where = {"windows": "C:\\ProgramData\\ssh\\administrators_authorized_keys (admin user) or "
                            "%USERPROFILE%\\.ssh\\authorized_keys; enable OpenSSH Server in Optional Features",
                 "macos": "~/.ssh/authorized_keys; System Settings > General > Sharing > Remote Login",
                 "linux": "~/.ssh/authorized_keys; openssh-server running"}[body.os]
        return {**out, "backend_public_key": pub, "install_key_at": where}

    @app.post("/v1/admin/hosts/{host}/retire")
    def hosts_retire(host: str, actor: str = Depends(admin)):
        with session(settings) as s:
            h = _host(s, host)
            h.retired = True
            s.add(h)
            audit(s, actor, "host.retire", h.id)
            s.commit()
        return {"retired": host}

    @app.post("/v1/admin/hosts/{host}/exec")
    def hosts_exec(host: str, body: HostExecIn, actor: str = Depends(admin)):
        """Run a command (or, on macOS, an AppleScript via osascript) on a registered host over SSH."""
        destructive_gate(body.dry_run)
        from . import remote
        if bool(body.command) == bool(body.applescript):
            raise HTTPException(400, "give exactly one of command or applescript")
        with session(settings) as s:
            h = _host(s, host)
            s.expunge(h)
        if body.applescript:
            if h.os != "macos":
                raise HTTPException(400, "applescript runs on macOS hosts only")
            cmd = "osascript " + " ".join("-e " + remote.quote([ln]) for ln in body.applescript.splitlines() if ln.strip())
        else:
            cmd = body.command
        target = {"host_id": h.id, "host": h.name, "address": h.address, "os": h.os}
        if body.dry_run:
            return {"dry_run": True, **target, "command": cmd, "pinned_host_key": h.hostkey}
        try:
            out = remote.run(settings, h.address, h.port, h.user, cmd, body.timeout, h.hostkey)
        except remote.RemoteError as e:
            with session(settings) as s:
                audit(s, actor, "host.exec", h.id, command=cmd, error=str(e))
                s.commit()
            raise HTTPException(502, str(e))
        with session(settings) as s:
            if not h.hostkey and out.get("host_key"):
                hh = s.get(type(h), h.id)
                hh.hostkey = out["host_key"]
                s.add(hh)
            audit(s, actor, "host.exec", h.id, command=cmd, exit_status=out["exit_status"])
            s.commit()
        return {**target, **{k: v for k, v in out.items() if k != "host_key"}}

    @app.post("/v1/admin/playbooks/{playbook_id}/prepare")
    def jb_prepare(playbook_id: str, body: PrepareIn, actor: str = Depends(admin)):
        """Gather and hash-verify every file the playbook's tools need for its host OS; with a registered host
        and dry_run=False, copy them there (SFTP, ~/ark-work/<playbook>/) and re-check each hash on arrival."""
        from . import playbooks as pbs, prepare, remote
        try:
            pb = pbs.get(settings, playbook_id)
        except pbs.PlaybookError as e:
            raise HTTPException(404, str(e))
        out = prepare.gather(settings, {"id": pb["id"], "key": pb["key"], "doc": pb.get("doc") or pb})
        if not body.host or body.dry_run:
            return {**out, "dry_run": True}
        with session(settings) as s:
            h = _host(s, body.host)
            s.expunge(h)
        staged = []
        for f in out["files"]:
            dest = f"ark-work/{playbook_id[:12]}/{f['file']}"
            data = Path(f["path"]).read_bytes()
            try:
                r = remote.put_file(settings, h.address, h.port, h.user, h.hostkey, dest, data)
                back = remote.get_file(settings, h.address, h.port, h.user, h.hostkey, dest)["data"]
            except remote.RemoteError as e:
                raise HTTPException(502, f"{f['file']}: {e}")
            ok = hashlib.sha256(back).hexdigest() == f["sha256"]
            staged.append({"file": f["file"], "dest": dest, "verified_on_host": ok, "backup": r["backup"]})
        with session(settings) as s:
            audit(s, actor, "jb.prepare", playbook_id, host=h.name, files=[x["dest"] for x in staged],
                  all_verified=all(x["verified_on_host"] for x in staged))
            s.commit()
        return {**out, "dry_run": False, "host": h.name, "staged": staged}

    @app.post("/v1/admin/mirror")
    def repo_mirror(body: MirrorIn, actor: str = Depends(admin)):
        """Mirror an APT repo into the vault in the background, each file checked against the repo's own indexes."""
        try:
            job = app.state.mirror.start(body.base, body.dists, body.dry_run, body.limit)
        except MirrorError as e:
            raise HTTPException(400, str(e))
        if not body.dry_run:
            with session(settings) as s:
                audit(s, actor, "repo.mirror", job["id"], base=body.base, dists=body.dists)
                s.commit()
        return job

    @app.get("/v1/admin/mirror")
    def repo_mirror_jobs(actor: str = Depends(admin)):
        return app.state.mirror.list_jobs()

    @app.post("/v1/admin/archive/fill")
    def archive_fill(body: ArchiveIn, actor: str = Depends(admin)):
        try:
            job = app.state.archiver.start(body.kind, body.targets, body.dry_run, body.max_gb)
        except ArchiveError as e:
            raise HTTPException(400, str(e))
        if not body.dry_run:
            with session(settings) as s:
                audit(s, actor, "archive.fill", job["id"], kind=body.kind, max_gb=body.max_gb)
                s.commit()
        return job

    @app.get("/v1/admin/archive/jobs")
    def archive_jobs(actor: str = Depends(admin)):
        return app.state.archiver.list_jobs()

    @app.get("/v1/admin/control")
    def control_status(actor: str = Depends(admin)):
        return {**control.status(settings), "autonomy": Settings.load(settings.data_dir).autonomy}

    @app.post("/v1/admin/control/stop")
    def control_stop(body: StopIn, actor: str = Depends(admin)):
        """Kill switch: every admin action (anything but reads) is refused until the owner resumes."""
        st = control.stop(settings, actor, body.reason)
        with session(settings) as s:
            audit(s, actor, "control.stop", None, reason=body.reason)
            s.commit()
        return st

    @app.post("/v1/admin/control/resume")
    def control_resume(actor: str = Depends(admin)):
        st = control.resume(settings, actor)
        with session(settings) as s:
            audit(s, actor, "control.resume", None)
            s.commit()
        return st

    @app.post("/v1/admin/ssh/group")
    def ssh_group(body: SshGroupIn, actor: str = Depends(admin)):
        """Same command on every non-revoked device matching a fleet selector, one after another."""
        destructive_gate(body.dry_run)
        from . import remote
        try:
            terms = selectors.parse(body.select)
        except selectors.SelectorError as e:
            raise HTTPException(400, str(e))
        with session(settings) as s:
            ids = [d.id for d in s.exec(select(Device).where(Device.revoked == False))  # noqa: E712
                   if selectors.matches(d, terms)]
        results = []
        for did in ids:
            try:
                dev_id, host, port, user, pinned = ssh_target(did)
            except HTTPException as e:
                results.append({"device_id": did, "error": e.detail})
                continue
            if body.dry_run:
                results.append({"device_id": dev_id, "host": host, "would_run": body.command})
                continue
            try:
                out = remote.run(settings, host, port, user, body.command, body.timeout, pinned)
                pin_if_new(dev_id, pinned, out.get("host_key"))
                results.append({"device_id": dev_id, "host": host, **{k: v for k, v in out.items() if k != "host_key"}})
            except remote.RemoteError as e:
                results.append({"device_id": dev_id, "host": host, "error": str(e)})
        if not body.dry_run:
            with session(settings) as s:
                audit(s, actor, "ssh.group", body.select, command=body.command,
                      results=[{"device_id": r["device_id"], "exit_status": r.get("exit_status"),
                                "error": r.get("error")} for r in results])
                s.commit()
        return {"selector": body.select, "count": len(results), "dry_run": body.dry_run, "results": results}

    @app.post("/v1/admin/devices/{device_id}/ssh/settings")
    def device_ssh_settings(device_id: str, body: SshSettingsIn, actor: str = Depends(admin)):
        with session(settings) as s:
            d = _get(s, device_id)
            extra = dict(d.extra or {})
            for k in ("ssh_host", "ssh_port", "ssh_user"):
                v = getattr(body, k)
                if v is not None:
                    extra[k] = v
            if body.forget_hostkey:
                extra.pop("ssh_hostkey", None)
            d.extra = extra
            s.add(d)
            audit(s, actor, "ssh.settings", d.id, **body.model_dump(exclude_none=True))
            s.commit()
            return {k: extra.get(k) for k in ("ssh_host", "ssh_port", "ssh_user", "ssh_hostkey")}

    @app.post("/v1/admin/devices/{device_id}/revoke")
    def revoke(device_id: str, actor: str = Depends(admin)):
        with session(settings) as s:
            d = _get(s, device_id)
            d.revoked = True
            s.add(d)
            audit(s, actor, "device.revoke", d.id)
            s.commit()
            return {"ok": True, "device_id": d.id, "revoked": True}

    @app.post("/v1/admin/devices/{device_id}/rotate")
    def rotate(device_id: str, actor: str = Depends(admin)):
        with session(settings) as s:
            d = _get(s, device_id)
            d.key_version += 1
            d.revoked = False
            s.add(d)
            audit(s, actor, "device.rotate", d.id, key_version=d.key_version)
            s.commit()
            return {"device_id": d.id, "secret": security.device_secret(master, d.id, d.key_version)}

    # ---------------- APT repo (Phase 2) ----------------
    repo = RepoService(settings)
    repo_types = {".deb": "application/vnd.debian.binary-package", ".gz": "application/gzip",
                  ".bz2": "application/x-bzip2", ".xz": "application/x-xz", ".png": "image/png"}

    @app.get("/repo/{path:path}")
    def repo_file(path: str):
        """Served on both listeners: Cydia on iOS 2-9 reads it over plain HTTP, newer clients over HTTPS."""
        root = settings.repo_dir.resolve()
        if not (root / "Release").exists():
            repo.ensure()
        target = (root / (path or "Release")).resolve()
        if root not in target.parents or not target.is_file():
            raise HTTPException(404)
        media = repo_types.get(target.suffix, "text/plain; charset=utf-8")
        return FileResponse(target, media_type=media)

    def _repo_call(fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except BuildError as e:
            raise HTTPException(400, str(e))

    @app.get("/v1/admin/repo")
    def repo_summary(actor: str = Depends(admin)):
        return repo.summary()

    @app.get("/v1/admin/themes")
    def theme_list(actor: str = Depends(admin)):
        return {"roots": [str(r) for r in settings.theme_roots()], "themes": repo.themes(settings.theme_roots())}

    @app.post("/v1/admin/repo/build")
    def repo_build(body: BuildIn, actor: str = Depends(admin)):
        out = _repo_call(repo.build, body.source, body.schemes, body.publish, body.dry_run, body.kind)
        if not body.dry_run:
            with session(settings) as s:
                audit(s, actor, f"{out['kind']}.build", body.source, schemes=body.schemes, publish=body.publish,
                      built=[b["file"] for b in out["built"]])
                s.commit()
        return out

    @app.post("/v1/admin/repo/upload")
    async def repo_upload(request: Request, actor: str = Depends(admin)):
        data = await request.body()
        if len(data) > MAX_DEB:
            raise HTTPException(413, "package too large")
        out = _repo_call(repo.stage_upload, data)
        with session(settings) as s:
            audit(s, actor, "repo.upload", out["file"], sha256=out["SHA256"])
            s.commit()
        return out

    @app.post("/v1/admin/repo/publish")
    def repo_publish(body: PublishIn, actor: str = Depends(admin)):
        out = _repo_call(repo.publish, body.files, body.dry_run)
        if not body.dry_run:
            with session(settings) as s:
                audit(s, actor, "repo.publish", None, published=[p["file"] for p in out["published"]],
                      errors=out["errors"])
                s.commit()
        return out

    @app.post("/v1/admin/repo/remove")
    def repo_remove(body: RemoveIn, actor: str = Depends(admin)):
        destructive_gate(body.dry_run)
        out = _repo_call(repo.remove, body.package, body.version, body.architecture, body.dry_run)
        if not body.dry_run:
            with session(settings) as s:
                audit(s, actor, "repo.remove", body.package, **out)
                s.commit()
        return out

    @app.post("/v1/admin/repo/rebuild")
    def repo_rebuild(actor: str = Depends(admin)):
        return _repo_call(repo.rebuild)

    # ---------------- theme push (Phase 4) ----------------
    @app.post("/v1/admin/themes/push")
    def theme_push(body: PushIn, actor: str = Depends(admin)):
        try:
            out = themepush.push(settings, body.source, body.select, body.respring, body.dry_run)
        except (themepush.PushError, BuildError) as e:
            raise HTTPException(400, str(e))
        if not body.dry_run:
            with session(settings) as s:
                audit(s, actor, "theme.push", out.get("theme_id"), selector=body.select, version=out.get("version"),
                      respring=body.respring, targets=len(out["targets"]))
                s.commit()
        return out

    @app.get("/v1/admin/themes/assignments")
    def theme_assignments(actor: str = Depends(admin)):
        return themepush.assignments(settings)

    @app.post("/v1/admin/themes/assignments/{assignment_id}/remove")
    def theme_unassign(assignment_id: str, actor: str = Depends(admin)):
        if not themepush.unassign(settings, assignment_id):
            raise HTTPException(404, "no active assignment with that id")
        with session(settings) as s:
            audit(s, actor, "theme.unassign", assignment_id)
            s.commit()
        return {"ok": True}

    # ---------------- playbooks (Phase 6 groundwork) ----------------
    from . import playbooks as pbk

    def _pb(fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except (pbk.PlaybookError, kn_error) as e:
            raise HTTPException(400, str(e))

    @app.post("/v1/admin/playbooks/generate")
    def playbook_generate(body: PlaybookGenIn, actor: str = Depends(admin)):
        out = _pb(pbk.generate, settings, body.target, body.version, body.build, body.host, body.with_requirements)
        if not out.get("unchanged"):
            with session(settings) as s:
                audit(s, actor, "playbook.generate", out["id"], key=out["key"], version=out["version"])
                s.commit()
        return out

    @app.get("/v1/admin/playbooks")
    def playbook_list(identifier: Optional[str] = None, actor: str = Depends(admin)):
        return _pb(pbk.listing, settings, identifier)

    @app.get("/v1/admin/playbooks/{playbook_id}")
    def playbook_get(playbook_id: str, actor: str = Depends(admin)):
        return _pb(pbk.get, settings, playbook_id)

    @app.post("/v1/admin/playbooks/{playbook_id}/runs")
    def playbook_run(playbook_id: str, body: RunIn, actor: str = Depends(admin)):
        out = _pb(pbk.record_run, settings, playbook_id, body.outcome, body.device, body.notes, body.step_results,
                  actor, settings.log_runs_to_repo)
        with session(settings) as s:
            audit(s, actor, "playbook.run", playbook_id, outcome=body.outcome, device=body.device)
            s.commit()
        return out

    @app.post("/v1/admin/playbooks/{playbook_id}/retire")
    def playbook_retire(playbook_id: str, actor: str = Depends(admin)):
        out = _pb(pbk.retire, settings, playbook_id)
        with session(settings) as s:
            audit(s, actor, "playbook.retire", playbook_id)
            s.commit()
        return out

    # ---------------- vault (home server store, hash-verified) ----------------
    from . import vault as vlt

    @app.post("/v1/admin/vault/import")
    def vault_import(body: VaultImportIn, actor: str = Depends(admin)):
        try:
            out = vlt.import_folder(settings, body.folder, body.accept_unknown, body.dry_run)
        except (vlt.VaultError, kn_error) as e:
            raise HTTPException(400, str(e))
        if not body.dry_run:
            with session(settings) as s:
                audit(s, actor, "vault.import", body.folder, **out["counts"])
                s.commit()
        return out

    @app.get("/v1/admin/vault")
    def vault_search_api(q: str = "", actor: str = Depends(admin)):
        return vlt.search(settings, q)

    @app.get("/v1/admin/vault/verify")
    def vault_verify_api(actor: str = Depends(admin)):
        try:
            return vlt.verify(settings)
        except kn_error as e:
            raise HTTPException(400, str(e))

    @app.get("/v1/admin/vault/blob/{sha256}")
    def vault_blob(sha256: str, actor: str = Depends(admin)):
        import re as _re
        if not _re.fullmatch(r"[0-9a-f]{64}", sha256):
            raise HTTPException(404)
        try:
            info = vlt.fetch(settings, sha256)
        except vlt.VaultError as e:
            raise HTTPException(404, str(e))
        return FileResponse(info["path"], media_type="application/octet-stream", filename=info["names"][0])

    @app.get("/v1/admin/audit")
    def audit_log(limit: int = Query(default=100, ge=1, le=5000), action: Optional[str] = None,
                  target: Optional[str] = None, who: Optional[str] = None, days: Optional[float] = Query(default=None, gt=0),
                  actor: str = Depends(admin)):
        """Newest first. action: prefix (e.g. `ssh.` or `pkg.install`); target: device id/name or exact target;
        who: actor substring (e.g. `mcp`); days: only the last N days."""
        from datetime import timedelta
        q = select(AuditEvent)
        if action:
            q = q.where(AuditEvent.action.startswith(action))
        if target:
            with session(settings) as s:
                d = s.get(Device, target) or s.exec(select(Device).where(Device.name == target)).first()
            q = q.where(AuditEvent.target == (d.id if d else target))
        if who:
            q = q.where(AuditEvent.actor.contains(who))
        if days:
            q = q.where(AuditEvent.at >= utcnow() - timedelta(days=days))
        with session(settings) as s:
            rows = s.exec(q.order_by(AuditEvent.at.desc()).limit(limit)).all()
            return [r.model_dump(mode="json") for r in rows]

    from .arkos import admin as arkos_admin, routes as arkos_routes
    arkos_routes.register(app, settings, audit, master)
    arkos_admin.register(app, settings, admin, audit)

    return app
