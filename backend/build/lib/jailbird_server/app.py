"""HTTP API. Two listeners share this code:
  https       - everything (admin API for the desktop/MCP + device check-in)
  http-legacy - only /v1/health, /v1/checkin and the APT repo (/repo/), for devices that can't validate modern TLS.
                Admin tokens never travel over it.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlmodel import select

from . import __version__, security, selectors
from .config import Settings
from .db import session
from .models import AdminToken, AuditEvent, CheckIn, Device, Nonce, utcnow
from .netguard import is_allowed
from .repo.service import BuildError, RepoService

MAX_BODY = 1_000_000
MAX_DEB = 200_000_000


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

    @app.middleware("http")
    async def home_network_only(request: Request, call_next):
        host = request.client.host if request.client else None
        if not is_allowed(host, settings.extra_allowed_cidrs):
            return JSONResponse({"detail": "home network only"}, status_code=403)
        if legacy and request.url.path not in ("/v1/health", "/v1/checkin") and not request.url.path.startswith("/repo/"):
            return JSONResponse({"detail": "not available on the legacy listener"}, status_code=404)
        return await call_next(request)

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
            return {"ok": True, "device_id": dev.id, "server_time": now.isoformat()}

    # ---------------- admin API (HTTPS only) ----------------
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
        out = _repo_call(repo.remove, body.package, body.version, body.architecture, body.dry_run)
        if not body.dry_run:
            with session(settings) as s:
                audit(s, actor, "repo.remove", body.package, **out)
                s.commit()
        return out

    @app.post("/v1/admin/repo/rebuild")
    def repo_rebuild(actor: str = Depends(admin)):
        return _repo_call(repo.rebuild)

    @app.get("/v1/admin/audit")
    def audit_log(limit: int = Query(default=100, ge=1, le=5000), actor: str = Depends(admin)):
        with session(settings) as s:
            rows = s.exec(select(AuditEvent).order_by(AuditEvent.at.desc()).limit(limit)).all()
            return [r.model_dump(mode="json") for r in rows]

    return app
