"""Device enrollment secrets, request signing and admin tokens.

Signing scheme "JB1" (what a Hub client or stub must do):
  string_to_sign = "JB1\\n" + METHOD + "\\n" + PATH + "\\n" + TIMESTAMP + "\\n" + NONCE + "\\n" + hex(sha256(body))
  signature      = hex(HMAC-SHA256(key = device secret as its ASCII hex string, msg = string_to_sign))
Headers: X-Jailbird-Device, X-Jailbird-Timestamp (unix seconds), X-Jailbird-Nonce (16-64 hex chars),
         X-Jailbird-Signature.
Chosen so the oldest devices can do it: HMAC-SHA256 and SHA-256 exist in CommonCrypto on every
iOS a jailbreak targets, and in `openssl dgst -hmac` on any jailbroken shell. No TLS needed for
integrity, which is what lets iOS 9-and-older devices check in over plain HTTP at home.

Device secrets are derived, not stored: secret = HMAC(master_key, "device:<id>:<key_version>").
The database therefore holds nothing that lets anyone sign; rotation = bump key_version;
revocation = flag the device. The master key is one file in the data folder.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone

from .config import Settings

SCHEME = "JB1"
NONCE_RE = re.compile(r"^[0-9a-fA-F]{16,64}$")


def load_or_create_master_key(settings: Settings) -> bytes:
    p = settings.master_key_path
    if p.exists():
        return bytes.fromhex(p.read_text().strip())
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    key = secrets.token_bytes(32)
    p.write_text(key.hex())
    try:
        p.chmod(0o600)
    except OSError:  # Windows: ACLs of the user's AppData already restrict it
        pass
    return key


def device_secret(master_key: bytes, device_id: str, key_version: int) -> str:
    return hmac.new(master_key, f"device:{device_id}:{key_version}".encode(), hashlib.sha256).hexdigest()


# PATH is the request path without the query string (e.g. /v1/device/theme, even when ?format=json is sent).
def string_to_sign(method: str, path: str, timestamp: str, nonce: str, body: bytes) -> str:
    return "\n".join([SCHEME, method.upper(), path, timestamp, nonce, hashlib.sha256(body).hexdigest()])


def sign(secret_hex: str, method: str, path: str, timestamp: str, nonce: str, body: bytes) -> str:
    return hmac.new(secret_hex.encode(), string_to_sign(method, path, timestamp, nonce, body).encode(),
                    hashlib.sha256).hexdigest()


class SignatureError(Exception):
    pass


def check_timestamp(ts: str, skew: int, now: datetime | None = None) -> datetime:
    if not ts.isdigit():
        raise SignatureError("bad timestamp")
    t = datetime.fromtimestamp(int(ts), timezone.utc)
    now = now or datetime.now(timezone.utc)
    if abs((now - t).total_seconds()) > skew:
        raise SignatureError("timestamp outside the allowed window (check the device clock)")
    return t


def verify(secret_hex: str, method: str, path: str, timestamp: str, nonce: str, body: bytes, signature: str) -> None:
    if not NONCE_RE.match(nonce or ""):
        raise SignatureError("bad nonce")
    expected = sign(secret_hex, method, path, timestamp, nonce, body)
    if not hmac.compare_digest(expected, (signature or "").lower()):
        raise SignatureError("bad signature")


def new_admin_token() -> str:
    return "jbadm_" + secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def nonce_cutoff(skew: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(seconds=2 * skew)
