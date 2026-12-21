"""Remote shell on enrolled devices (Phase 5 groundwork; catalog: ssh.run). The backend is the one that connects.

- Identity: one Ed25519 key in <data>/ssh/id_ed25519, made on first use. Its public key goes to each device in the
  sealed enrollment payload (JBP1) and the ARK agent installs it for root, tagged "ark-project" so re-pairing
  replaces it. The private key never leaves the backend and never passes through the model.
- Address: where the device last checked in from (its LAN address), unless an ssh_host override is set; port 22
  (OpenSSH) unless ssh_port is set; user root.
- Host keys: trusted on first use and pinned per device (device.extra.ssh_hostkey). A different key later is
  refused (possible impersonation) until an admin clears the pin (re-imaged device, new jailbreak).
- Every command goes to the audit log with its exit status; output is capped.
"""
from __future__ import annotations

import asyncio
import shlex

import asyncssh

from .config import Settings

MAX_OUTPUT = 200_000
TAG = "ark-project"


class RemoteError(RuntimeError):
    pass


def keypair(settings: Settings) -> tuple[str, str]:
    d = settings.data_dir / "ssh"
    d.mkdir(parents=True, exist_ok=True)
    key = d / "id_ed25519"
    if not key.exists():
        k = asyncssh.generate_private_key("ssh-ed25519", comment=TAG)
        k.write_private_key(str(key))
        k.write_public_key(str(key) + ".pub")
        try:
            key.chmod(0o600)
        except OSError:
            pass
    pub = (d / "id_ed25519.pub").read_text().split()
    return str(key), f"{pub[0]} {pub[1]} {TAG}"


def fingerprint(k: asyncssh.SSHKey) -> str:
    return k.get_fingerprint("sha256")


async def _run(settings: Settings, host: str, port: int, user: str, command: str, timeout: float,
               pinned: str | None) -> dict:
    keyfile, _ = keypair(settings)
    seen: dict[str, str] = {}

    class Pin(asyncssh.SSHClient):
        def validate_host_public_key(self, host_, addr, port_, key):  # noqa: N802 (asyncssh API)
            fp = fingerprint(key)
            seen["fp"] = fp
            return pinned is None or fp == pinned

    try:
        conn, _ = await asyncio.wait_for(asyncssh.create_connection(
            Pin, host, port, username=user, client_keys=[keyfile], known_hosts=(), agent_path=None,  # () = trust
            # nothing by default, so asyncssh asks validate_host_public_key (None would skip host checks entirely)
            config=None, preferred_auth="publickey"), timeout=min(timeout, 20))
    except asyncssh.HostKeyNotVerifiable:
        raise RemoteError(f"host key changed for {host}:{port} (now {seen.get('fp')}, pinned {pinned}); refusing. "
                          "If the device was re-imaged, clear the pin (ssh_forget_hostkey) and try again.") from None
    except (OSError, asyncio.TimeoutError, asyncssh.Error) as e:
        raise RemoteError(f"can't reach {user}@{host}:{port}: {e}") from None
    async with conn:
        try:
            r = await asyncio.wait_for(conn.run(command, check=False), timeout=timeout)
        except asyncio.TimeoutError:
            raise RemoteError(f"command timed out after {timeout:.0f}s") from None
    out, err = str(r.stdout or ""), str(r.stderr or "")
    return {"exit_status": r.exit_status, "stdout": out[:MAX_OUTPUT], "stderr": err[:MAX_OUTPUT],
            "truncated": len(out) > MAX_OUTPUT or len(err) > MAX_OUTPUT, "host_key": seen.get("fp")}


def run(settings: Settings, host: str, port: int, user: str, command: str, timeout: float = 60,
        pinned: str | None = None) -> dict:
    return asyncio.run(_run(settings, host, port, user, command, timeout, pinned))


MAX_FILE = 50_000_000


async def _connect(settings: Settings, host: str, port: int, user: str, pinned: str | None, seen: dict):
    keyfile, _ = keypair(settings)

    class Pin(asyncssh.SSHClient):
        def validate_host_public_key(self, host_, addr, port_, key):  # noqa: N802
            seen["fp"] = fingerprint(key)
            return pinned is None or seen["fp"] == pinned

    try:
        conn, _ = await asyncio.wait_for(asyncssh.create_connection(
            Pin, host, port, username=user, client_keys=[keyfile], known_hosts=(), agent_path=None, config=None,
            preferred_auth="publickey"), timeout=20)
        return conn
    except asyncssh.HostKeyNotVerifiable:
        raise RemoteError(f"host key changed for {host}:{port}; refusing (clear the pin after a re-image)") from None
    except (OSError, asyncio.TimeoutError, asyncssh.Error) as e:
        raise RemoteError(f"can't reach {user}@{host}:{port}: {e}") from None


async def _get(settings, host, port, user, pinned, path) -> dict:
    seen: dict = {}
    async with await _connect(settings, host, port, user, pinned, seen) as conn:
        async with conn.start_sftp_client() as sftp:
            try:
                st = await sftp.stat(path)
            except asyncssh.SFTPError as e:
                raise RemoteError(f"{path}: {e.reason}") from None
            if st.size and st.size > MAX_FILE:
                raise RemoteError(f"{path} is {st.size} bytes (limit {MAX_FILE})")
            async with sftp.open(path, "rb") as f:
                data = await f.read()
    return {"data": data, "host_key": seen.get("fp")}


async def _put(settings, host, port, user, pinned, path, data: bytes, mode: int | None) -> dict:
    import time
    seen: dict = {}
    backup = None
    async with await _connect(settings, host, port, user, pinned, seen) as conn:
        async with conn.start_sftp_client() as sftp:
            parent = path.rsplit("/", 1)[0] if "/" in path else ""
            if parent and not await sftp.exists(parent):
                await sftp.makedirs(parent, exist_ok=True)
            if await sftp.exists(path):
                backup = f"{path}.ark-bak-{time.strftime('%Y%m%d%H%M%S')}"
                await sftp.rename(path, backup)
            tmp = path + ".ark-tmp"
            async with sftp.open(tmp, "wb") as f:
                await f.write(data)
            if mode is not None:
                await sftp.chmod(tmp, mode)
            await sftp.rename(tmp, path)
    return {"written": path, "bytes": len(data), "backup": backup, "host_key": seen.get("fp")}


def get_file(settings, host, port, user, pinned, path) -> dict:
    return asyncio.run(_get(settings, host, port, user, pinned, path))


def put_file(settings, host, port, user, pinned, path, data, mode=None) -> dict:
    return asyncio.run(_put(settings, host, port, user, pinned, path, data, mode))


def quote(argv: list[str]) -> str:
    return " ".join(shlex.quote(a) for a in argv)
