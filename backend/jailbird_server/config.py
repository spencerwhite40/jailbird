"""Settings. Everything the server keeps lives in one data folder, so moving the server
to another machine (laptop -> AI server) is copying that folder."""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path


def default_data_dir() -> Path:
    env = os.environ.get("JAILBIRD_DATA")
    if env:
        return Path(env)
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "Jailbird"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "jailbird"


@dataclass
class Settings:
    data_dir: Path = field(default_factory=default_data_dir)
    https_port: int = 8443          # devices on iOS 10+, desktop app, MCP server
    http_port: int = 8080           # legacy devices (iOS 9 and below): check-in + health only
    bind_host: str = "0.0.0.0"
    # "Home network only": client addresses must be loopback or private (RFC 1918 / ULA / link-local).
    # Extra CIDRs can be allowed explicitly (e.g. a VPN range decided in Phase 5).
    extra_allowed_cidrs: list[str] = field(default_factory=list)
    clock_skew_seconds: int = 300   # signed requests older/newer than this are rejected
    # Folders scanned for theme sources (each subfolder with a theme.json). Empty: <data>/themes only.
    theme_dirs: list[str] = field(default_factory=list)
    # Append playbook runs to the repo's toolbox/hosts/test_log.jsonl (the evidence lives with the code).
    log_runs_to_repo: bool = True
    # Fleet alert thresholds (alerts.DEFAULTS lists the keys); only the keys set here override.
    alerts: dict = field(default_factory=dict)
    # tsschecker binary for SHSH blobs; empty: JAILBIRD_TSSCHECKER or PATH.
    tsschecker: str = ""
    # Notification delivery: {} = audit log only; {"kind": "ntfy"|"webhook", "url": "..."} (see notify.py).
    notify: dict = field(default_factory=dict)
    # Owner's autonomy setting for destructive actions (ssh_run, ssh_run_group, host_exec, repo_remove, USB power and
    # app removal): "allow" (default) or "dry_run_only" (they only ever report what they would do). Set it with
    # `jailbird control autonomy ...`; the MCP server cannot change it.
    autonomy: dict = field(default_factory=lambda: {"destructive": "allow"})
    # ARKOS (what people see on a device): {"site_name": "...", "day_one": "YYYY-MM-DD" (day 1 of the day log),
    # "counters": {"Rain": "YYYY-MM-DD", ...} (days-since counters)}. Set with the arkos_settings tool.
    arkos: dict = field(default_factory=dict)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "jailbird.db"

    @property
    def master_key_path(self) -> Path:
        return self.data_dir / "master.key"

    @property
    def tls_dir(self) -> Path:
        return self.data_dir / "tls"

    @property
    def repo_dir(self) -> Path:
        return self.data_dir / "repo"

    def theme_roots(self) -> list[Path]:
        return [Path(p).expanduser() for p in self.theme_dirs] or [self.data_dir / "themes"]

    @property
    def settings_path(self) -> Path:
        return self.data_dir / "settings.json"

    def save(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        d = asdict(self)
        d.pop("data_dir")
        self.settings_path.write_text(json.dumps(d, indent=2))

    @classmethod
    def load(cls, data_dir: Path | None = None) -> "Settings":
        s = cls(data_dir=Path(data_dir) if data_dir else default_data_dir())
        if s.settings_path.exists():
            for k, v in json.loads(s.settings_path.read_text()).items():
                if hasattr(s, k):
                    setattr(s, k, v)
        return s
