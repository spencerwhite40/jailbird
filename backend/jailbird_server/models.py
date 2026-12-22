"""Fleet registry schema. Device-agnostic: nothing here knows about particular hardware.
`diagnostics` and `extra` are open JSON so later phases add fields without migrations."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return uuid.uuid4().hex


class Device(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    name: str = Field(index=True)
    platform: str = Field(default="ios", index=True)          # ios | android (CLAUDE.md: from day one)
    udid: Optional[str] = Field(default=None, index=True)
    product_type: Optional[str] = None                        # e.g. iPhone12,3 — as reported, never assumed
    chip: Optional[str] = None                                # e.g. A13 / CPID
    os_version: Optional[str] = None
    os_build: Optional[str] = None
    package_scheme: Optional[str] = None                      # iphoneos-arm | iphoneos-arm64 | iphoneos-arm64e
    jailbreak: Optional[str] = None                           # as reported by the device/Hub
    key_version: int = 1                                      # bump to rotate the device secret
    revoked: bool = False
    enrolled_at: datetime = Field(default_factory=utcnow)
    last_seen: Optional[datetime] = None
    last_transport: Optional[str] = None                      # https | http-legacy
    battery_level: Optional[float] = None                     # 0-100
    battery_health: Optional[float] = None                    # % of design capacity
    battery_cycles: Optional[int] = None
    packages: Optional[list[Any]] = Field(default=None, sa_column=Column(JSON))
    diagnostics: Optional[dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    extra: Optional[dict[str, Any]] = Field(default=None, sa_column=Column(JSON))


class CheckIn(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    device_id: str = Field(foreign_key="device.id", index=True)
    received_at: datetime = Field(default_factory=utcnow, index=True)
    transport: str
    remote_addr: Optional[str] = None
    os_version: Optional[str] = None
    os_build: Optional[str] = None
    battery_level: Optional[float] = None
    battery_health: Optional[float] = None
    battery_cycles: Optional[int] = None
    battery_temperature_c: Optional[float] = None
    charging: Optional[bool] = None
    payload: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))


class Nonce(SQLModel, table=True):
    """Seen request nonces, kept for the clock-skew window, so a signed request can't be replayed."""
    device_id: str = Field(primary_key=True)
    nonce: str = Field(primary_key=True)
    seen_at: datetime = Field(default_factory=utcnow, index=True)


class AdminToken(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    label: str
    token_sha256: str = Field(index=True, unique=True)       # only the hash is stored
    created_at: datetime = Field(default_factory=utcnow)
    revoked: bool = False
    last_used: Optional[datetime] = None


class AuditEvent(SQLModel, table=True):
    """Every admin action and every enrollment/revocation (CLAUDE.md: every action is audited)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    at: datetime = Field(default_factory=utcnow, index=True)
    actor: str
    action: str
    target: Optional[str] = None
    detail: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))


class PairingCode(SQLModel, table=True):
    """One-time code an owner creates (admin API / MCP fleet_register / CLI) and types into a device's
    `ark enroll`. Short-lived, single use; the plain code is kept only until used or expired, because the
    server must recompute the device's HMAC proof (JBP1) from it."""
    id: str = Field(default_factory=new_id, primary_key=True)
    code: str = Field(index=True)
    name: Optional[str] = None                     # name for the device that enrolls with it
    created_at: datetime = Field(default_factory=utcnow)
    expires_at: datetime
    used_at: Optional[datetime] = None
    device_id: Optional[str] = None


class ThemeAssignment(SQLModel, table=True):
    """Which theme a group of devices runs (Phase 4: pushed at runtime, no reinstall). The newest active
    assignment whose selector matches a device wins; a device-specific selector (`name=...`) beats `all` when newer."""
    id: str = Field(default_factory=new_id, primary_key=True)
    selector: str = Field(default="all")
    theme_id: str
    name: str
    version: str
    respring: bool = False
    active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=utcnow, index=True)


class Playbook(SQLModel, table=True):
    """Phase 6: a versioned jailbreak playbook for one device model + iOS build + host computer, generated from the
    toolbox's own decision path. A new version (content changed) starts untested; only a recorded passing run on
    a real device marks it tested, and only tested playbooks may run unattended (spec, Phase 6)."""
    id: str = Field(default_factory=new_id, primary_key=True)
    key: str = Field(index=True)                    # "<identifier>|<build>|<host profile>"
    version: int
    content_sha256: str
    status: str = Field(default="untested", index=True)   # untested | tested | retired
    created_at: datetime = Field(default_factory=utcnow)
    doc: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))


class PlaybookRun(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    playbook_id: str = Field(foreign_key="playbook.id", index=True)
    device_id: Optional[str] = Field(default=None, index=True)
    outcome: str                                    # passed | failed | partial
    at: datetime = Field(default_factory=utcnow)
    actor: str = "admin"
    notes: str = ""
    step_results: list[Any] = Field(default_factory=list, sa_column=Column(JSON))


class Schedule(SQLModel, table=True):
    """A recurring backend job (spec: schedule.*): blob saving while versions are signed, the signing watch, fleet
    alerts. Runs inside `jailbird serve`; paused while the kill switch is on."""
    id: str = Field(default_factory=new_id, primary_key=True)
    kind: str = Field(index=True)                   # blobs | signing | alerts
    every_minutes: int = 1440
    select: str = "all"
    enabled: bool = True
    created_at: datetime = Field(default_factory=utcnow)
    last_run: Optional[datetime] = None
    next_run: datetime = Field(default_factory=utcnow, index=True)
    last_result: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))


class Host(SQLModel, table=True):
    """A computer the fleet uses to run tools (catalog: host.*, mac.*): the Windows desktop, a Linux box, the
    MacBook. The backend reaches it over SSH with its own key (shown by host_add for the host's authorized_keys);
    the host key is pinned on first contact like a device's."""
    id: str = Field(default_factory=new_id, primary_key=True)
    name: str = Field(index=True)
    address: str
    port: int = 22
    user: str
    os: str = "linux"                                # windows | macos | linux
    profile: Optional[str] = None                    # toolbox/hosts/profiles/<profile>.json, for jb_plan
    hostkey: Optional[str] = None
    added_at: datetime = Field(default_factory=utcnow)
    retired: bool = False


class LogNote(SQLModel, table=True):
    """ARKOS day log: one signed line. The day's automatic facts are computed, never stored."""
    id: Optional[int] = Field(default=None, primary_key=True)
    at: datetime = Field(default_factory=utcnow, index=True)
    who: str
    text: str
    source: str = "os"                                         # os:<addr> | admin:<label>


# ---------------- ARKOS (docs/ARKOS.md). Everything a person enters is its own dated row with a random id and an
# origin, so rows written on two nodes that could not see each other can later be merged without overwriting.
class Person(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    name: str = Field(index=True, unique=True)
    level: str = "full"                                        # admin | full | simple
    family: bool = False
    pin_salt: Optional[str] = None                             # no PIN: simple level only
    pin_hash: Optional[str] = None
    failed: int = 0
    locked_until: Optional[datetime] = None
    active: bool = True
    last_seen: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utcnow)


class Trip(SQLModel, table=True):
    """A sign-out: who left, for where, due back when."""
    id: str = Field(default_factory=new_id, primary_key=True)
    person: str = Field(index=True)
    place: str
    with_whom: str = ""
    left_at: datetime = Field(default_factory=utcnow, index=True)
    back_by: datetime
    returned_at: Optional[datetime] = Field(default=None, index=True)
    origin: str = "server"


class Message(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    at: datetime = Field(default_factory=utcnow, index=True)
    channel: str = Field(index=True)                           # ALL | FAMILY | EMERGENCY | dm:<a>|<b> (names sorted)
    sender: str
    text: str
    origin: str = "server"


class ReadMark(SQLModel, table=True):
    id: str = Field(primary_key=True)                          # <person>|<channel>
    at: datetime = Field(default_factory=utcnow)


class SosCall(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    at: datetime = Field(default_factory=utcnow, index=True)
    who: str
    where_text: str = ""
    source: str = ""
    acked_by: Optional[str] = None
    acked_at: Optional[datetime] = None
    closed_by: Optional[str] = None
    closed_at: Optional[datetime] = Field(default=None, index=True)
    origin: str = "server"


class AlertState(SQLModel, table=True):
    """When a NEEDS SOMEONE or SOS item was first seen, who took it, and what has been notified."""
    key: str = Field(primary_key=True)
    first_seen: datetime = Field(default_factory=utcnow)
    acked_by: Optional[str] = None
    acked_at: Optional[datetime] = None
    notified_at: Optional[datetime] = None
    escalated_at: Optional[datetime] = None


class StockItem(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    name: str = Field(index=True)
    category: str = Field(index=True)
    unit: str = ""
    shelf: str = Field(default="", index=True)
    par: Optional[float] = None
    expires: Optional[str] = None                              # YYYY-MM-DD
    active: bool = True
    created_at: datetime = Field(default_factory=utcnow)


class StockEvent(SQLModel, table=True):
    """use | add | count. Quantity on hand is derived: the latest count, plus adds, minus uses after it."""
    id: str = Field(default_factory=new_id, primary_key=True)
    item_id: str = Field(index=True)
    at: datetime = Field(default_factory=utcnow, index=True)
    kind: str
    qty: float
    who: str = ""
    undone_at: Optional[datetime] = None
    origin: str = "server"


class SiteEvent(SQLModel, table=True):
    """The site's own history: things that happened, repairs made, upkeep done. Ask reads it."""
    id: str = Field(default_factory=new_id, primary_key=True)
    at: datetime = Field(default_factory=utcnow, index=True)
    kind: str = "event"                                        # event | repair | upkeep
    title: str
    text: str = ""
    equipment: str = ""
    who: str = ""
    origin: str = "server"


class UpkeepJob(SQLModel, table=True):
    id: str = Field(default_factory=new_id, primary_key=True)
    name: str = Field(index=True)
    every_days: int = 30
    last_done: Optional[str] = None                            # YYYY-MM-DD
    note: str = ""
    active: bool = True


class Sensor(SQLModel, table=True):
    """Anything that reports a number: a tank level board, a freezer probe, an inverter bridge."""
    id: str = Field(default_factory=new_id, primary_key=True)
    key: str = Field(index=True, unique=True)                  # e.g. water.tank, shed.temp, power.battery
    name: str
    area: str = "site"                                         # power | water | temp | site
    unit: str = ""
    low: Optional[float] = None                                # NEEDS SOMEONE below this
    high: Optional[float] = None                               # ... or above this
    stale_minutes: int = 30
    depletes: bool = False                                     # a stock that runs down: show days left
    token_sha256: str = ""
    active: bool = True


class Reading(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    sensor_id: str = Field(index=True)
    at: datetime = Field(default_factory=utcnow, index=True)
    value: float
