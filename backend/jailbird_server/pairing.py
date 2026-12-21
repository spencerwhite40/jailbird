"""JBP1: enrolling a device with a one-time pairing code, safe over plain HTTP.

Devices below iOS 10 can't validate the server certificate, so enrollment always runs over the home-network
HTTP listener (newer devices use the same path, then pin the home CA it delivers). Nothing secret crosses the
wire in the clear:

  device -> server   nonce N (32 hex), proof = HMAC-SHA256(key=CODE, "JBP1\\nenroll\\n" + N), device facts
                     (the code itself is never sent)
  server -> device   K = SHA256hex("JBP1\\nkey\\n" + CODE + "\\n" + N)                (64 hex = AES-256 key)
                     iv (32 hex), ct = base64(AES-256-CBC(K, iv, payload)), mac = HMAC-SHA256(key=K, iv + ct)

CODE is the normalized code (uppercase, no dashes). HMAC keys are the ASCII strings, matching
`openssl dgst -sha256 -hmac <string>`; decryption is `openssl enc -d -aes-256-cbc -K <K> -iv <iv> -a -A`. Both
exist in OpenSSL 0.9.8, so the shell agent works on every jailbreak era. The payload is KEY=value lines.

Codes: 12 characters from a 32-letter alphabet (60 bits; an eavesdropper who records an exchange can't feasibly
brute-force the code offline), 15-minute default lifetime, single use. Failed proofs are rate-limited per address.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time
from collections import defaultdict, deque

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O/1/I: typed by hand on a phone keyboard
CODE_LEN = 12
SCHEME = "JBP1"


def new_code() -> str:
    raw = "".join(secrets.choice(ALPHABET) for _ in range(CODE_LEN))
    return "-".join(raw[i:i + 4] for i in range(0, CODE_LEN, 4))


def normalize(code: str) -> str:
    return "".join(ch for ch in code.upper() if ch.isalnum())


def _hmac(key: str, msg: str) -> str:
    return hmac.new(key.encode(), msg.encode(), hashlib.sha256).hexdigest()


def proof(code: str, nonce: str) -> str:
    return _hmac(normalize(code), f"{SCHEME}\nenroll\n{nonce}")


def session_key(code: str, nonce: str) -> str:
    return hashlib.sha256(f"{SCHEME}\nkey\n{normalize(code)}\n{nonce}".encode()).hexdigest()


def seal(code: str, nonce: str, payload: dict[str, str]) -> dict[str, str]:
    for k, v in payload.items():
        if "\n" in str(v) or "=" in k:
            raise ValueError(f"payload value for {k} must be one line")
    text = "".join(f"{k}={v}\n" for k, v in payload.items()).encode()
    key = session_key(code, nonce)
    iv = secrets.token_hex(16)
    p = padding.PKCS7(128).padder()
    enc = Cipher(algorithms.AES(bytes.fromhex(key)), modes.CBC(bytes.fromhex(iv))).encryptor()
    ct = base64.b64encode(enc.update(p.update(text) + p.finalize()) + enc.finalize()).decode()
    return {"scheme": SCHEME, "iv": iv, "ct": ct, "mac": _hmac(key, iv + ct)}


def open_sealed(code: str, nonce: str, box: dict[str, str]) -> dict[str, str]:
    """The device side, in Python (tests, desktop app, reference client)."""
    key = session_key(code, nonce)
    if not hmac.compare_digest(_hmac(key, box["iv"] + box["ct"]), box["mac"]):
        raise ValueError("enrollment response failed its MAC check")
    dec = Cipher(algorithms.AES(bytes.fromhex(key)), modes.CBC(bytes.fromhex(box["iv"]))).decryptor()
    u = padding.PKCS7(128).unpadder()
    text = u.update(dec.update(base64.b64decode(box["ct"])) + dec.finalize()) + u.finalize()
    return dict(line.split("=", 1) for line in text.decode().splitlines() if "=" in line)


class Throttle:
    """Failed enrollment proofs per client address: at most `limit` per `window` seconds."""
    def __init__(self, limit: int = 10, window: int = 600):
        self.limit, self.window = limit, window
        self.fails: dict[str, deque] = defaultdict(deque)

    def blocked(self, addr: str) -> bool:
        q = self.fails[addr]
        while q and q[0] < time.time() - self.window:
            q.popleft()
        return len(q) >= self.limit

    def fail(self, addr: str) -> None:
        self.fails[addr].append(time.time())
