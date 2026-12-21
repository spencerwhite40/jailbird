#!/usr/bin/env python3
"""Reference check-in client: does exactly what the Hub app will do (JB1 signing), using only the
Python standard library, so it runs on any computer or on a jailbroken device with Python.

  python checkin_stub.py --url https://192.168.1.20:8443 --device <id> --secret <secret> \
      --cafile ca.crt --os 15.7 --build 19H12 --product iPhone8,4 --battery 87 --health 91 --cycles 412
  python checkin_stub.py --url http://192.168.1.20:8080 ...      (legacy listener, iOS 9 and below)
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request


def sign(secret: str, method: str, path: str, ts: str, nonce: str, body: bytes) -> str:
    msg = "\n".join(["JB1", method, path, ts, nonce, hashlib.sha256(body).hexdigest()])
    return hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()


def checkin(url: str, device: str, secret: str, payload: dict, cafile: str | None = None, insecure: bool = False):
    body = json.dumps(payload).encode()
    ts, nonce = str(int(time.time())), os.urandom(16).hex()
    req = urllib.request.Request(url.rstrip("/") + "/v1/checkin", data=body, method="POST", headers={
        "Content-Type": "application/json", "X-Jailbird-Device": device, "X-Jailbird-Timestamp": ts,
        "X-Jailbird-Nonce": nonce, "X-Jailbird-Signature": sign(secret, "POST", "/v1/checkin", ts, nonce, body)})
    ctx = None
    if url.startswith("https"):
        ctx = ssl.create_default_context(cafile=cafile)
        if insecure:
            ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
    with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
        return json.loads(r.read())


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", required=True)
    p.add_argument("--device", required=True)
    p.add_argument("--secret", required=True)
    p.add_argument("--cafile")
    p.add_argument("--insecure", action="store_true", help="skip certificate checks (testing only)")
    for f in ("os", "build", "product", "chip", "udid", "scheme", "jailbreak"):
        p.add_argument(f"--{f}")
    p.add_argument("--battery", type=float)
    p.add_argument("--health", type=float)
    p.add_argument("--cycles", type=int)
    a = p.parse_args()
    payload = {k: v for k, v in {"os_version": a.os, "os_build": a.build, "product_type": a.product, "chip": a.chip,
                                 "udid": a.udid, "package_scheme": a.scheme, "jailbreak": a.jailbreak}.items() if v}
    bat = {k: v for k, v in {"level": a.battery, "health": a.health, "cycles": a.cycles}.items() if v is not None}
    if bat:
        payload["battery"] = bat
    try:
        print(json.dumps(checkin(a.url, a.device, a.secret, payload, a.cafile, a.insecure), indent=2))
    except urllib.error.HTTPError as e:
        print(f"{e.code}: {e.read().decode(errors='replace')}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
