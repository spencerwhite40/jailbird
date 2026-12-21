"""Admin token storage for local clients (MCP server, desktop app, CLI).
Primary: the OS keychain via `keyring` (Windows Credential Manager, macOS Keychain, Secret Service).
Fallback when no keychain backend exists (headless Linux): a file readable only by the owner,
inside the data folder. The server itself only ever stores a token's SHA-256."""
from __future__ import annotations

import os

from .config import Settings

SERVICE = "jailbird"


def _file(settings: Settings):
    return settings.data_dir / "admin_token"


def save_token(settings: Settings, token: str, account: str = "admin") -> str:
    try:
        import keyring
        from keyring.backends import fail
        if not isinstance(keyring.get_keyring(), fail.Keyring):
            keyring.set_password(SERVICE, account, token)
            return "os-keychain"
    except Exception:  # noqa: BLE001
        pass
    p = _file(settings)
    p.write_text(token)
    try:
        p.chmod(0o600)
    except OSError:
        pass
    return str(p)


def load_token(settings: Settings, account: str = "admin") -> str | None:
    if os.environ.get("JAILBIRD_TOKEN"):
        return os.environ["JAILBIRD_TOKEN"]
    try:
        import keyring
        t = keyring.get_password(SERVICE, account)
        if t:
            return t
    except Exception:  # noqa: BLE001
        pass
    p = _file(settings)
    return p.read_text().strip() if p.exists() else None
